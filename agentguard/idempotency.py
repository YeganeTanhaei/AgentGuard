import hashlib
import json


def generate_idempotency_key(
    workflow_id,
    step_name,
    service_name,
    request_data
):
    operation_data = {
        "workflow_id": workflow_id,
        "step_name": step_name,
        "service_name": service_name,
        "request_data": request_data or {}
    }

    canonical_data = json.dumps(
        operation_data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False
    )

    return hashlib.sha256(
        canonical_data.encode("utf-8")
    ).hexdigest()
