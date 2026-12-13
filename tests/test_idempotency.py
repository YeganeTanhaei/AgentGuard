from agentguard.idempotency import generate_idempotency_key


def test_same_input_generates_same_key():
    first = generate_idempotency_key(
        "workflow-001",
        "payment",
        "payment_service",
        {"amount": 500000, "currency": "IRR"}
    )

    second = generate_idempotency_key(
        "workflow-001",
        "payment",
        "payment_service",
        {"amount": 500000, "currency": "IRR"}
    )

    assert first == second


def test_different_input_generates_different_key():
    first = generate_idempotency_key(
        "workflow-001",
        "payment",
        "payment_service",
        {"amount": 500000}
    )

    second = generate_idempotency_key(
        "workflow-001",
        "payment",
        "payment_service",
        {"amount": 700000}
    )

    assert first != second


def test_key_is_sha256():
    key = generate_idempotency_key(
        "workflow-001",
        "payment",
        "payment_service",
        {"amount": 500000}
    )

    assert len(key) == 64
    assert all(c in "0123456789abcdef" for c in key)
