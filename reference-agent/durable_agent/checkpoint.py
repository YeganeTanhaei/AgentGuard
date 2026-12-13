"""Checkpoint log — append-only record of agent intent and outcomes."""

import json
import hashlib
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
import duckdb


@dataclass
class Checkpoint:
    """A single checkpoint entry recording agent intent and outcome."""

    run_id: str
    step: int
    timestamp: str
    intent: str  # What the agent decided to do
    tool: str  # Which tool was invoked
    arguments: dict[str, Any]
    idempotency_key: str
    status: str  # "pending", "success", "failure", "cancelled"
    outcome: Optional[Any] = None
    error: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


class CheckpointLog:
    """Append-only checkpoint log backed by JSONL or DuckDB."""

    def __init__(self, run_id: str, storage_path: str | Path = ":memory:"):
        self.run_id = run_id
        self.storage_path = str(storage_path)

        if storage_path == ":memory:":
            self._use_duckdb = True
            self._conn = duckdb.connect(":memory:")
        else:
            self._use_duckdb = str(storage_path).endswith(".duckdb")
            if self._use_duckdb:
                self._conn = duckdb.connect(str(storage_path))
            else:
                self._jsonl_path = Path(storage_path)
                self._jsonl_path.parent.mkdir(parents=True, exist_ok=True)

        self._init_storage()

    def _init_storage(self):
        """Initialize storage schema."""
        if self._use_duckdb:
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS checkpoints (
                    run_id TEXT,
                    step INTEGER,
                    timestamp TEXT,
                    intent TEXT,
                    tool TEXT,
                    arguments TEXT,
                    idempotency_key TEXT UNIQUE,
                    status TEXT,
                    outcome TEXT,
                    error TEXT
                )
            """)

    def append(self, checkpoint: Checkpoint):
        """Append or update a checkpoint in the log."""
        if self._use_duckdb:
            # Use INSERT OR REPLACE to handle pending→success transitions
            self._conn.execute("""
                INSERT OR REPLACE INTO checkpoints
                (run_id, step, timestamp, intent, tool, arguments, idempotency_key, status, outcome, error)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                checkpoint.run_id,
                checkpoint.step,
                checkpoint.timestamp,
                checkpoint.intent,
                checkpoint.tool,
                json.dumps(checkpoint.arguments),
                checkpoint.idempotency_key,
                checkpoint.status,
                json.dumps(checkpoint.outcome) if checkpoint.outcome else None,
                checkpoint.error
            ])
        else:
            # For JSONL, append both pending and success entries (trajectory)
            with open(self._jsonl_path, "a") as f:
                f.write(json.dumps(checkpoint.to_dict()) + "\n")

    def get_all(self) -> list[Checkpoint]:
        """Retrieve all checkpoints for this run."""
        if self._use_duckdb:
            result = self._conn.execute(
                "SELECT * FROM checkpoints WHERE run_id = ? ORDER BY step",
                [self.run_id]
            ).fetchall()
            return [self._row_to_checkpoint(row) for row in result]
        else:
            if not self._jsonl_path.exists():
                return []
            checkpoints = []
            with open(self._jsonl_path) as f:
                for line in f:
                    data = json.loads(line)
                    if data["run_id"] == self.run_id:
                        checkpoints.append(self._dict_to_checkpoint(data))
            return checkpoints

    def get_last_committed(self) -> Optional[Checkpoint]:
        """Get the last successfully committed checkpoint."""
        checkpoints = self.get_all()
        for cp in reversed(checkpoints):
            if cp.status == "success":
                return cp
        return None

    def _row_to_checkpoint(self, row: tuple) -> Checkpoint:
        return Checkpoint(
            run_id=row[0],
            step=row[1],
            timestamp=row[2],
            intent=row[3],
            tool=row[4],
            arguments=json.loads(row[5]),
            idempotency_key=row[6],
            status=row[7],
            outcome=json.loads(row[8]) if row[8] else None,
            error=row[9]
        )

    def _dict_to_checkpoint(self, data: dict) -> Checkpoint:
        return Checkpoint(**data)

    def replay_from(self, step: int) -> list[Checkpoint]:
        """Get checkpoints to replay from a given step."""
        return [cp for cp in self.get_all() if cp.step >= step]

    def close(self):
        """Close database connection."""
        if self._use_duckdb and hasattr(self, "_conn"):
            self._conn.close()
