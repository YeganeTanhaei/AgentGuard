import uuid
from agentguard.coordinator import AgentGuardCoordinator
def test_begin_operation():
    coordinator = AgentGuardCoordinator()
    workflow_id = f"test-{uuid.uuid4()}"
    result = coordinator.begin_operation(
        workflow_id,
        "order",
        "order_service",
        {"customer_id": 101}
    )
    assert result["created"] is True
    assert result["operation"]["status"] == "pending"
    checkpoint = coordinator.checkpoints.get_latest_checkpoint(
        workflow_id
    )
    assert checkpoint["status"] == "pending"
def test_prevent_duplicate_operation():
    coordinator = AgentGuardCoordinator()
    workflow_id = f"test-{uuid.uuid4()}"
    request = {"customer_id": 202}
    first = coordinator.begin_operation(
        workflow_id, "order", "order_service", request
    )
    second = coordinator.begin_operation(
        workflow_id, "order", "order_service", request
    )
    assert first["created"] is True
    assert second["created"] is False
    assert first["idempotency_key"] == second["idempotency_key"]
    assert first["operation"]["operation_id"] == second["operation"]["operation_id"]
def test_complete_operation():
    coordinator = AgentGuardCoordinator()
    workflow_id = f"test-{uuid.uuid4()}"
    result = coordinator.begin_operation(
        workflow_id, "payment", "payment_service", {"amount": 500}
    )
    key = result["idempotency_key"]
    operation = coordinator.complete_operation(
        workflow_id,
        "payment",
        key,
        {"transaction_id": "TX-2001"}
    )
    checkpoint = coordinator.checkpoints.get_latest_checkpoint(
        workflow_id
    )
    assert operation["status"] == "completed"
    assert checkpoint["status"] == "completed"
def test_mark_operation_unknown():
    coordinator = AgentGuardCoordinator()
    workflow_id = f"test-{uuid.uuid4()}"
    result = coordinator.begin_operation(
        workflow_id, "inventory", "inventory_service", {"product_id": 10}
    )
    key = result["idempotency_key"]
    operation = coordinator.mark_operation_unknown(
        workflow_id,
        "inventory",
        key,
        "Response timeout"
    )
    checkpoint = coordinator.checkpoints.get_latest_checkpoint(
        workflow_id
    )
    assert operation["status"] == "unknown"
    assert checkpoint["status"] == "unknown"
