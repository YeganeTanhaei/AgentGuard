import json
import uuid
from datetime import datetime, timezone
from contextlib import closing

from database.database import get_connection


VALID_STATUSES = {"pending", "completed", "failed", "unknown"}


def current_time():
    return datetime.now(timezone.utc).isoformat()


class OperationLedger:
    """Persistent operation registry for AgentGuard."""

    def register_operation(
        self,
        workflow_id,
        step_name,
        service_name,
        idempotency_key,
        request_data=None
    ):
        operation_id = str(uuid.uuid4())
        timestamp = current_time()

        with closing(get_connection()) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    INSERT OR IGNORE INTO operations (
                        operation_id,
                        workflow_id,
                        step_name,
                        service_name,
                        idempotency_key,
                        status,
                        request_data,
                        result_data,
                        error_message,
                        created_at,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        operation_id,
                        workflow_id,
                        step_name,
                        service_name,
                        idempotency_key,
                        "pending",
                        json.dumps(request_data or {}, ensure_ascii=False),
                        None,
                        None,
                        timestamp,
                        timestamp
                    )
                )

                created = cursor.rowcount == 1

                row = connection.execute(
                    "SELECT * FROM operations WHERE idempotency_key = ?",
                    (idempotency_key,)
                ).fetchone()

        return {
            "created": created,
            "operation": dict(row)
        }

    def get_by_key(self, idempotency_key):
        with closing(get_connection()) as connection:
            row = connection.execute(
                "SELECT * FROM operations WHERE idempotency_key = ?",
                (idempotency_key,)
            ).fetchone()

        return dict(row) if row else None

    def update_status(
        self,
        idempotency_key,
        status,
        result_data=None,
        error_message=None
    ):
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid operation status: {status}")

        with closing(get_connection()) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    UPDATE operations
                    SET status = ?,
                        result_data = COALESCE(?, result_data),
                        error_message = ?,
                        updated_at = ?
                    WHERE idempotency_key = ?
                    """,
                    (
                        status,
                        json.dumps(result_data, ensure_ascii=False)
                        if result_data is not None else None,
                        error_message,
                        current_time(),
                        idempotency_key
                    )
                )

                if cursor.rowcount == 0:
                    raise ValueError("Operation not found.")

        return self.get_by_key(idempotency_key)

    def get_unresolved_operations(self, workflow_id=None):
        query = (
            "SELECT * FROM operations "
            "WHERE status IN ('pending', 'unknown')"
        )
        params = ()
        if workflow_id is not None:
            query += " AND workflow_id = ?"
            params = (workflow_id,)
        query += " ORDER BY created_at, rowid"

        with closing(get_connection()) as connection:
            rows = connection.execute(query, params).fetchall()

        return [dict(row) for row in rows]

    def register_operation_auto(
        self,
        workflow_id,
        step_name,
        service_name,
        request_data=None
    ):
        idempotency_key = generate_idempotency_key(
            workflow_id,
            step_name,
            service_name,
            request_data or {}
        )
        result = self.register_operation(
            workflow_id=workflow_id,
            step_name=step_name,
            service_name=service_name,
            idempotency_key=idempotency_key,
            request_data=request_data
        )
        result["idempotency_key"] = idempotency_key
        return result

from agentguard.idempotency import generate_idempotency_key
