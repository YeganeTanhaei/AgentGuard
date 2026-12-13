import sqlite3

workflow_id = "response-loss-0d92aa9b-e952-459d-ad7e-d43cf20769fb"

db = sqlite3.connect("database/agentguard.db")
db.row_factory = sqlite3.Row

print("\n--- OPERATION LEDGER ---")
for row in db.execute(
    "SELECT step_name, status, idempotency_key FROM operations WHERE workflow_id=? ORDER BY created_at",
    (workflow_id,)
):
    print(dict(row))

print("\n--- CHECKPOINTS ---")
for row in db.execute(
    "SELECT step_name, status FROM checkpoints WHERE workflow_id=? ORDER BY checkpoint_id",
    (workflow_id,)
):
    print(dict(row))

db.close()
