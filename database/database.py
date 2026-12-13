import os
import sqlite3
from pathlib import Path


DATABASE_PATH = Path(__file__).resolve().parent / "agentguard.db"

# Counts opened connections (used by the lab to report ledger overhead).
STATS = {"connections": 0}


def current_path():
    """Database file in use. AGENTGUARD_DB overrides the default (tests, lab)."""
    override = os.environ.get("AGENTGUARD_DB")
    return Path(override) if override else DATABASE_PATH


def get_connection():
    STATS["connections"] += 1
    connection = sqlite3.connect(current_path())
    connection.row_factory = sqlite3.Row
    return connection




def migrate_operations_table(connection):
    """Add AgentGuard recovery metadata to an existing operations table."""
    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(operations)")
    }
    migrations = {
        "ref": "ALTER TABLE operations ADD COLUMN ref TEXT",
        "attempts": "ALTER TABLE operations ADD COLUMN attempts INTEGER NOT NULL DEFAULT 0",
        "first_sent_at": "ALTER TABLE operations ADD COLUMN first_sent_at TEXT",
        "compensation_status": "ALTER TABLE operations ADD COLUMN compensation_status TEXT NOT NULL DEFAULT 'none'",
        "comp_info": "ALTER TABLE operations ADD COLUMN comp_info TEXT",
    }
    for column, statement in migrations.items():
        if column not in columns:
            connection.execute(statement)


def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS operations (
                operation_id TEXT PRIMARY KEY,
                workflow_id TEXT NOT NULL,
                step_name TEXT NOT NULL,
                service_name TEXT NOT NULL,
                idempotency_key TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL,
                request_data TEXT,
                result_data TEXT,
                error_message TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        migrate_operations_table(connection)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS checkpoints (
                checkpoint_id INTEGER PRIMARY KEY AUTOINCREMENT,
                workflow_id TEXT NOT NULL,
                step_name TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        connection.commit()


if __name__ == "__main__":
    initialize_database()
    print("AgentGuard database initialized successfully.")
    print(f"Database location: {current_path()}")
