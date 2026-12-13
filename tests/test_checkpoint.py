import uuid
import pytest
from agentguard.checkpoint import CheckpointManager
@pytest.fixture
def manager():
    return CheckpointManager()
def test_record_checkpoint(manager):
    workflow_id = f"workflow-{uuid.uuid4()}"
    result = manager.record_checkpoint(
        workflow_id,
        "order",
        "completed"
    )
    assert result["workflow_id"] == workflow_id
    assert result["step_name"] == "order"
    assert result["status"] == "completed"
def test_get_latest_checkpoint(manager):
    workflow_id = f"workflow-{uuid.uuid4()}"
    manager.record_checkpoint(workflow_id, "order", "completed")
    manager.record_checkpoint(workflow_id, "inventory", "completed")
    manager.record_checkpoint(workflow_id, "payment", "pending")
    latest = manager.get_latest_checkpoint(workflow_id)
    assert latest["step_name"] == "payment"
    assert latest["status"] == "pending"
def test_get_workflow_checkpoints(manager):
    workflow_id = f"workflow-{uuid.uuid4()}"
    manager.record_checkpoint(workflow_id, "order", "completed")
    manager.record_checkpoint(workflow_id, "inventory", "completed")
    manager.record_checkpoint(workflow_id, "payment", "pending")
    history = manager.get_workflow_checkpoints(workflow_id)
    assert len(history) == 3
    assert [item["step_name"] for item in history] == [
        "order", "inventory", "payment"
    ]
def test_invalid_checkpoint_status(manager):
    workflow_id = f"workflow-{uuid.uuid4()}"
    with pytest.raises(ValueError):
        manager.record_checkpoint(
            workflow_id,
            "payment",
            "invalid"
        )
