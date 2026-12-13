import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agentguard.ledger import OperationLedger

ledger = OperationLedger()
key = "test-payment-001"

print("TEST 1: Register operation")
first = ledger.register_operation(
    workflow_id="workflow-test-001",
    step_name="payment",
    service_name="payment_service",
    idempotency_key=key,
    request_data={"amount": 500000, "currency": "IRR"}
)
print("Created:", first["created"])
print("Status:", first["operation"]["status"])

print("\nTEST 2: Prevent duplicate registration")
second = ledger.register_operation(
    workflow_id="workflow-test-001",
    step_name="payment",
    service_name="payment_service",
    idempotency_key=key,
    request_data={"amount": 500000, "currency": "IRR"}
)
print("Created again:", second["created"])
print("Same operation ID:",
      first["operation"]["operation_id"] ==
      second["operation"]["operation_id"])

print("\nTEST 3: Complete operation")
updated = ledger.update_status(
    idempotency_key=key,
    status="completed",
    result_data={"transaction_id": "TX-1001"}
)
print("Updated status:", updated["status"])

print("\nTEST 4: Retrieve saved operation")
saved = ledger.get_by_key(key)
print("Saved status:", saved["status"])
print("Saved result:", saved["result_data"])

print("\nALL LEDGER TESTS FINISHED")
