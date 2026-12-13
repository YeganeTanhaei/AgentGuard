import sys
import uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.workflow import run_workflow
from experiments.fault_injection import ResponseLossTransport
workflow_id = "response-loss-" + str(uuid.uuid4())
print("============================================================")
print("TEST: RESPONSE LOSS AFTER ORDER COMMIT")
print("Workflow ID:", workflow_id)
print("============================================================")
try:
    run_workflow(
        customer_id=101,
        product_id=501,
        quantity=1,
        amount=500000,
        workflow_id=workflow_id,
        transport=ResponseLossTransport("/orders")
    )
except Exception as error:
    print("\nFIRST RUN INTERRUPTED:", type(error).__name__)
    print("Expected: Order was committed, but its response was lost.")
print("\n" + "============================================================")
print("SECOND RUN: AGENTGUARD RECOVERY")
print("============================================================")
result = run_workflow(
    customer_id=101,
    product_id=501,
    quantity=1,
    amount=500000,
    workflow_id=workflow_id
)
print("\nFINAL RESULT:")
print("Workflow ID:", result["workflow_id"])
print("Order:", result["order"])
print("Inventory:", result["inventory"])
print("Payment:", result["payment"])
