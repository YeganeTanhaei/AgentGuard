"""Idempotency registry — prevents duplicate tool effects on retry."""

import hashlib
import time
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from typing import Any, Optional
from pathlib import Path
import json


@dataclass
class IdempotencyRecord:
    """Record of an idempotent operation."""

    idempotency_key: str
    run_id: str
    step: int
    tool: str
    created_at: str
    status: str  # "pending", "completed", "failed"
    result: Optional[Any] = None
    error: Optional[str] = None

    def is_expired(self, ttl_hours: int = 24) -> bool:
        created = datetime.fromisoformat(self.created_at.replace("Z", "+00:00"))
        return datetime.now(timezone.utc) > created + timedelta(hours=ttl_hours)


class IdempotencyRegistry:
    """Tracks idempotency keys and their results to prevent duplicate effects."""

    def __init__(self, storage_path: str | Path = ":memory:"):
        self.storage_path = str(storage_path)
        self._records: dict[str, IdempotencyRecord] = {}

        if storage_path != ":memory:":
            self._jsonl_path = Path(storage_path)
            self._jsonl_path.parent.mkdir(parents=True, exist_ok=True)
            self._load()

    def _load(self):
        """Load records from disk."""
        if self._jsonl_path.exists():
            with open(self._jsonl_path) as f:
                for line in f:
                    data = json.loads(line)
                    record = IdempotencyRecord(**data)
                    if not record.is_expired():
                        self._records[record.idempotency_key] = record

    def _save(self):
        """Save records to disk."""
        if self.storage_path != ":memory:":
            with open(self._jsonl_path, "w") as f:
                for record in self._records.values():
                    if not record.is_expired():
                        f.write(json.dumps(asdict(record)) + "\n")

    def generate_key(self, run_id: str, step: int, tool: str, arguments: dict) -> str:
        """Generate an idempotency key from run context."""
        payload = f"{run_id}:{step}:{tool}:{json.dumps(arguments, sort_keys=True)}"
        return hashlib.sha256(payload.encode()).hexdigest()[:32]

    def check(self, idempotency_key: str) -> tuple[bool, Optional[Any]]:
        """
        Check if a key has been processed.
        Returns (is_duplicate, result_if_duplicate).
        """
        if idempotency_key in self._records:
            record = self._records[idempotency_key]
            if record.status == "completed":
                return True, record.result
            elif record.status == "failed":
                return True, None  # Failed ops can be retried
        return False, None

    def register_pending(self, idempotency_key: str, run_id: str, step: int, tool: str):
        """Register a pending operation."""
        record = IdempotencyRecord(
            idempotency_key=idempotency_key,
            run_id=run_id,
            step=step,
            tool=tool,
            created_at=datetime.now(timezone.utc).isoformat(),
            status="pending"
        )
        self._records[idempotency_key] = record
        self._save()

    def mark_completed(self, idempotency_key: str, result: Any):
        """Mark an operation as completed with its result."""
        if idempotency_key in self._records:
            self._records[idempotency_key].status = "completed"
            self._records[idempotency_key].result = result
            self._save()

    def mark_failed(self, idempotency_key: str, error: str):
        """Mark an operation as failed."""
        if idempotency_key in self._records:
            self._records[idempotency_key].status = "failed"
            self._records[idempotency_key].error = error
            self._save()

    def clear_expired(self, ttl_hours: int = 24):
        """Clear expired records."""
        expired = [k for k, v in self._records.items() if v.is_expired(ttl_hours)]
        for k in expired:
            del self._records[k]
        self._save()


# Import needed for _save
from dataclasses import asdict
