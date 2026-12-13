import sqlite3

workflow_id = "crash-recovery-a9978772-0699-490d-bc33-fab81dc60ed2"

db = sqlite3.connect("database/agentguard.db")
db.row_factory = sqlite3.Row

operations = db.execute(
    "SELECT step_name, status, idempotency_key FROM operations WHERE workflow_id=? ORDER BY created_at",
    (workflow_id,)
).fetchall()

print("\n--- AGENTGUARD LEDGER ---")
for op in operations:
    print(dict(op))

print("\n--- CHECKPOINTS ---")
for row in db.execute(
    "SELECT step_name, status FROM checkpoints WHERE workflow_id=? ORDER BY checkpoint_id",
    (workflow_id,)
):
    print(dict(row))

services = {
    "create_order": ("services/services.db", "orders"),
    "reserve_inventory": ("services/inventory.db", "reservations"),
    "create_payment": ("services/payment.db", "payments"),
}

print("\n--- DESTINATION SERVICE RECORDS ---")
for op in operations:
    service = services[op["step_name"]]
    conn = sqlite3.connect(service[0])
    count = conn.execute(
        f"SELECT COUNT(*) FROM {service[1]} WHERE idempotency_key=?",
        (op["idempotency_key"],)
    ).fetchone()[0]
    print(f'{op["step_name"]}: {count} record(s)')
    conn.close()

db.close()
