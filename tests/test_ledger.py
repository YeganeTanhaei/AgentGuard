import json
import uuid

import pytest

from agentguard.ledger import OperationLedger


@pytest.fixture
def ledger():
    return OperationLedger()


def unique_key():
    return f"test-{uuid.uuid4()}"


def test_register_operation(ledger):
    result = ledger.register_operation(
        workflow_id="workflow-test",
        step_name="payment",
        service_name="payment_service",
        idempotency_key=unique_key(),
        request_data={"amount": 500000}
    )

    assert result["created"] is True
    assert result["operation"]["status"] == "pending"


def test_prevent_duplicate_registration(ledger):
    key = unique_key()

    first = ledger.register_operation(
        "workflow-test", "payment", "payment_service", key
    )

    second = ledger.register_operation(
        "workflow-test", "payment", "payment_service", key
    )

    assert first["created"] is True
    assert second["created"] is False
    assert (
        first["operation"]["operation_id"]
        == second["operation"]["operation_id"]
    )


def test_update_operation_status(ledger):
    key = unique_key()

    ledger.register_operation(
        "workflow-test", "payment", "payment_service", key
    )

    updated = ledger.update_status(
        key,
        "completed",
        result_data={"transaction_id": "TX-1001"}
    )

    assert updated["status"] == "completed"


def test_retrieve_saved_operation(ledger):
    key = unique_key()

    ledger.register_operation(
        "workflow-test", "payment", "payment_service", key
    )

    ledger.update_status(
        key,
        "completed",
        result_data={"transaction_id": "TX-1001"}
    )

    saved = ledger.get_by_key(key)

    assert saved is not None
    assert saved["status"] == "completed"
    assert json.loads(saved["result_data"])["transaction_id"] == "TX-1001"
