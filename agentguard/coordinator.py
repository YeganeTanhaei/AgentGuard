from agentguard.ledger import OperationLedger
from agentguard.checkpoint import CheckpointManager
import json
class AgentGuardCoordinator:
    """Coordinates operation tracking and workflow checkpoints."""
    def __init__(self):
        self.ledger = OperationLedger()
        self.checkpoints = CheckpointManager()
    def begin_operation(
        self,
        workflow_id,
        step_name,
        service_name,
        request_data=None
    ):
        registration = self.ledger.register_operation_auto(
            workflow_id=workflow_id,
            step_name=step_name,
            service_name=service_name,
            request_data=request_data
        )
        operation = registration["operation"]
        idempotency_key = registration["idempotency_key"]
        if registration["created"]:
            self.checkpoints.record_checkpoint(
                workflow_id,
                step_name,
                "pending"
            )
        return {
            "created": registration["created"],
            "idempotency_key": idempotency_key,
            "operation": operation
        }
    def complete_operation(
        self,
        workflow_id,
        step_name,
        idempotency_key,
        result_data=None
    ):
        operation = self.ledger.update_status(
            idempotency_key=idempotency_key,
            status="completed",
            result_data=result_data
        )
        self.checkpoints.record_checkpoint(
            workflow_id,
            step_name,
            "completed"
        )
        return operation
    def fail_operation(
        self,
        workflow_id,
        step_name,
        idempotency_key,
        error_message
    ):
        operation = self.ledger.update_status(
            idempotency_key=idempotency_key,
            status="failed",
            error_message=error_message
        )
        self.checkpoints.record_checkpoint(
            workflow_id,
            step_name,
            "failed"
        )
        return operation
    def mark_operation_unknown(
        self,
        workflow_id,
        step_name,
        idempotency_key,
        error_message=None
    ):
        operation = self.ledger.update_status(
            idempotency_key=idempotency_key,
            status="unknown",
            error_message=error_message
        )
        self.checkpoints.record_checkpoint(
            workflow_id,
            step_name,
            "unknown"
        )
        return operation
    def get_cached_result(self, idempotency_key):
            operation = self.ledger.get_by_key(idempotency_key)
            if not operation:
                return None
            if operation["status"] != "completed":
                return None
            result_data = operation["result_data"]
            if not result_data:
                return None
            return json.loads(result_data)
