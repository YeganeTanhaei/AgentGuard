import sqlite3

databases = [
    "database/agentguard.db",
    "services/services.db",
    "services/inventory.db",
    "services/payment.db"
]

for path in databases:
    print("\n===== " + path + " =====")
    conn = sqlite3.connect(path)
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()

    for (table,) in tables:
        print("\nTABLE:", table)
        columns = conn.execute(
            f"PRAGMA table_info({table})"
        ).fetchall()
        print([column[1] for column in columns])

    conn.close()
