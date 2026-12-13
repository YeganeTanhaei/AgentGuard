import sys
import uuid
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))

from agent.workflow import run_workflow

worker = str(root / "experiments" / "crash_worker.py")
workflow_id = "crash-recovery-" + str(uuid.uuid4())

print("WORKFLOW ID:", workflow_id)
print("\n--- FIRST PROCESS: INJECTED CRASH ---", flush=True)
process = subprocess.run([sys.executable, worker, workflow_id], cwd=root)
print("FIRST PROCESS EXIT CODE:", process.returncode)
if process.returncode != 91:
    raise RuntimeError("Expected process exit code 91. Recovery test stopped.")

print("\n--- SECOND PROCESS: RECOVERY ---", flush=True)
result = run_workflow(
    customer_id=101, product_id=501, quantity=1, amount=500000,
    workflow_id=workflow_id,
)
print("\nRECOVERY RESULT:")
print("Workflow ID:", result["workflow_id"])
print("Order:", result["order"])
print("Inventory:", result["inventory"])
print("Payment:", result["payment"])
