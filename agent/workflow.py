"""Demo entry point: runs the AgentGuard protocol against the HTTP services.

The recovery logic itself lives in ``agentguard.executor`` and is shared with
the experiment simulator in ``lab/``.
"""
import uuid

import httpx

from agent.http_transport import HttpTransport
from agentguard.coordinator import AgentGuardCoordinator
from agentguard.executor import GuardConfig, run_guarded


def run_workflow(customer_id, product_id, quantity, amount,
                 workflow_id=None, transport=None, crash_after_step=None,
                 max_attempts=1, wait_delta=0.0):
    """Run or resume a workflow.

    max_attempts=1 keeps the demo behaviour of the original script: an
    ambiguous answer interrupts the run, and a second call with the same
    ``workflow_id`` reconciles and resumes. Use a larger value to let the
    agent retry (with verify-before-retry) inside one run.
    """
    workflow_id = workflow_id or str(uuid.uuid4())
    coordinator = AgentGuardCoordinator()
    inputs = {"customer_id": customer_id, "product_id": product_id,
              "quantity": quantity, "amount": amount}
    cfg = GuardConfig(max_attempts=max_attempts, wait_delta=wait_delta)

    print(f"Starting workflow: {workflow_id}")
    with httpx.Client(timeout=10.0, transport=transport) as client:
        tp = HttpTransport(client, crash_after_step=crash_after_step)
        result = run_guarded(tp, coordinator, workflow_id, inputs, cfg)

    if result["status"] == "unresolved":
        raise RuntimeError(
            f"Workflow interrupted at '{result['failed_step']}': outcome "
            f"unknown. Re-run with workflow_id={workflow_id} to reconcile.")

    ctx = result["ctx"]
    summary = {
        "workflow_id": workflow_id,
        "status": result["status"],
        "order": ctx.get("create_order"),
        "inventory": ctx.get("reserve_inventory"),
        "payment": ctx.get("create_payment"),
    }
    if result["status"] == "aborted":
        summary["failed_step"] = result["failed_step"]
        summary["compensated"] = result["compensated"]
        summary["compensation_pending"] = result["compensation_pending"]
        print(f"\nWorkflow aborted at {result['failed_step']}; "
              f"compensated: {result['compensated']}; "
              f"pending: {result['compensation_pending']}")
    else:
        print("\nWorkflow completed successfully!")
    return summary
