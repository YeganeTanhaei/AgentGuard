import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agentguard.ledger import OperationLedger
ledger = OperationLedger()
print("TEST 1: Automatic key generation")
first = ledger.register_operation_auto(
    workflow_id="auto-test-001",
    step_name="payment",
    service_name="payment_service",
    request_data={
        "amount": 500000,
        "currency": "IRR"
    }
)
print("Created:", first["created"])
print("Generated key:", first["idempotency_key"])
print("Status:", first["operation"]["status"])
print("\nTEST 2: Duplicate automatic registration")
second = ledger.register_operation_auto(
    workflow_id="auto-test-001",
    step_name="payment",
    service_name="payment_service",
    request_data={
        "amount": 500000,
        "currency": "IRR"
    }
)
print("Created again:", second["created"])
print("Same key:", first["idempotency_key"] == second["idempotency_key"])
print(
    "Same operation ID:",
    first["operation"]["operation_id"]
    == second["operation"]["operation_id"]
)
print("\nALL INTEGRATION TESTS FINISHED")
