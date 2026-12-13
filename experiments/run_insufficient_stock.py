"""Business failure mid-workflow: inventory refuses, AgentGuard compensates.

Replaces run_zero_stock_test.py (needed a manual zero-stock precondition and
used sqlite3 without importing it). Needs the three services running.
"""
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
from agent.workflow import run_workflow
from database.database import get_connection

workflow_id = "insufficient-stock-" + str(uuid.uuid4())
stock = httpx.get("http://127.0.0.1:8002/inventory/501").json()["quantity"]
print("CURRENT STOCK:", stock, "-> requesting", stock + 1)

result = run_workflow(customer_id=101, product_id=501, quantity=stock + 1,
                      amount=500000, workflow_id=workflow_id)
print("\nRESULT STATUS:", result["status"], "| failed step:",
      result["failed_step"])
print("COMPENSATED STEPS:", result["compensated"])

with get_connection() as db:
    print("\n--- LEDGER ---")
    for row in db.execute(
            "SELECT step_name, status FROM operations WHERE workflow_id=? "
            "ORDER BY created_at, rowid", (workflow_id,)):
        print(dict(row))
    key = db.execute(
        "SELECT idempotency_key FROM operations WHERE workflow_id=? "
        "AND step_name='create_order'", (workflow_id,)).fetchone()[0]

order = httpx.get(f"http://127.0.0.1:8001/orders/by-key/{key}").json()
print("\nORDER STATUS AFTER ABORT:", order["status"])
