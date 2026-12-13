from datetime import datetime, timezone
from contextlib import closing
from database.database import get_connection
VALID_CHECKPOINT_STATUSES = {
    "pending",
    "completed",
    "failed",
    "unknown"
}
def current_time():
    return datetime.now(timezone.utc).isoformat()
class CheckpointManager:
    """Manages persistent workflow checkpoints."""
    def record_checkpoint(self, workflow_id, step_name, status):
        if status not in VALID_CHECKPOINT_STATUSES:
            raise ValueError(f"Invalid checkpoint status: {status}")
        timestamp = current_time()
        with closing(get_connection()) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    INSERT INTO checkpoints (
                        workflow_id,
                        step_name,
                        status,
                        created_at
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    (workflow_id, step_name, status, timestamp)
                )
                checkpoint_id = cursor.lastrowid
                row = connection.execute(
                    """
                    SELECT * FROM checkpoints
                    WHERE checkpoint_id = ?
                    """,
                    (checkpoint_id,)
                ).fetchone()
        return dict(row)
    def get_latest_checkpoint(self, workflow_id):
        with closing(get_connection()) as connection:
            row = connection.execute(
                """
                SELECT * FROM checkpoints
                WHERE workflow_id = ?
                ORDER BY checkpoint_id DESC
                LIMIT 1
                """,
                (workflow_id,)
            ).fetchone()
        return dict(row) if row else None
    def get_workflow_checkpoints(self, workflow_id):
        with closing(get_connection()) as connection:
            rows = connection.execute(
                """
                SELECT * FROM checkpoints
                WHERE workflow_id = ?
                ORDER BY checkpoint_id ASC
                """,
                (workflow_id,)
            ).fetchall()
        return [dict(row) for row in rows]
