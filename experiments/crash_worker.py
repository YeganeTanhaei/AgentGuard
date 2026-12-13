import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.workflow import run_workflow
run_workflow(
    customer_id=101,
    product_id=501,
    quantity=1,
    amount=500000,
    workflow_id=sys.argv[1],
    crash_after_step="create_order"
)
