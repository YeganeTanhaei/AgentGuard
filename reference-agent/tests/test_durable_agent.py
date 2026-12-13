"""Tests for durable agent execution."""

import pytest
from pathlib import Path
import tempfile
import os

from durable_agent import (
    DurableAgentLoop,
    CheckpointLog,
    IdempotencyRegistry,
    CancellationToken,
    CancellationReason,
)
from durable_agent.loop import Step
from durable_agent.cancellation import CancellationException


class TestCheckpointLog:
    """Test checkpoint logging."""

    def test_append_and_retrieve(self, tmp_path):
        log = CheckpointLog("test-run", tmp_path / "checkpoints.duckdb")

        from durable_agent.checkpoint import Checkpoint
        from datetime import datetime, timezone

        cp = Checkpoint(
            run_id="test-run",
            step=1,
            timestamp=datetime.now(timezone.utc).isoformat(),
            intent="test intent",
            tool="test_tool",
            arguments={"key": "value"},
            idempotency_key="test-key-123",
            status="success",
            outcome={"result": "ok"}
        )

        log.append(cp)
        retrieved = log.get_all()

        assert len(retrieved) == 1
        assert retrieved[0].step == 1
        assert retrieved[0].intent == "test intent"
        assert retrieved[0].status == "success"

        log.close()

    def test_get_last_committed(self, tmp_path):
        log = CheckpointLog("test-run", tmp_path / "checkpoints.duckdb")

        from durable_agent.checkpoint import Checkpoint
        from datetime import datetime, timezone

        # Add mixed status checkpoints
        for i, status in enumerate(["success", "failure", "success"]):
            cp = Checkpoint(
                run_id="test-run",
                step=i+1,
                timestamp=datetime.now(timezone.utc).isoformat(),
                intent=f"step {i+1}",
                tool="test",
                arguments={},
                idempotency_key=f"key-{i}",
                status=status
            )
            log.append(cp)

        last = log.get_last_committed()
        assert last is not None
        assert last.step == 3
        assert last.status == "success"

        log.close()


class TestIdempotencyRegistry:
    """Test idempotency enforcement."""

    def test_generate_key(self):
        reg = IdempotencyRegistry()

        key = reg.generate_key(
            "run-123",
            1,
            "http",
            {"url": "https://example.com"}
        )

        assert len(key) == 32
        assert isinstance(key, str)

    def test_check_duplicate(self):
        reg = IdempotencyRegistry()

        key = reg.generate_key("run-123", 1, "http", {"url": "https://example.com"})

        # First check: not duplicate
        is_dup, result = reg.check(key)
        assert not is_dup

        # Register and complete
        reg.register_pending(key, "run-123", 1, "http")
        reg.mark_completed(key, {"status": "ok"})

        # Second check: duplicate
        is_dup, result = reg.check(key)
        assert is_dup
        assert result == {"status": "ok"}

    def test_persistence(self, tmp_path):
        reg = IdempotencyRegistry(tmp_path / "idempotency.jsonl")

        key = reg.generate_key("run-123", 1, "http", {"url": "https://example.com"})
        reg.register_pending(key, "run-123", 1, "http")
        reg.mark_completed(key, {"status": "ok"})

        # New registry instance
        reg2 = IdempotencyRegistry(tmp_path / "idempotency.jsonl")
        is_dup, result = reg2.check(key)

        assert is_dup
        assert result == {"status": "ok"}


class TestCancellationToken:
    """Test cancellation tokens."""

    def test_cancel_and_check(self):
        token = CancellationToken("test-run")

        assert not token.is_cancelled()

        token.cancel(reason=CancellationReason.USER_REQUESTED, message="test")

        assert token.is_cancelled()
        event = token.get_event()
        assert event is not None
        assert event.reason == CancellationReason.USER_REQUESTED
        assert event.message == "test"

    def test_callback(self):
        token = CancellationToken("test-run")
        called = []

        def callback(event):
            called.append(event)

        token.on_cancel(callback)
        token.cancel(reason=CancellationReason.TIMEOUT)

        assert len(called) == 1
        assert called[0].reason == CancellationReason.TIMEOUT

    def test_raise_if_cancelled(self):
        token = CancellationToken("test-run")

        # Should not raise
        token.raise_if_cancelled()

        # Cancel and raise
        token.cancel(reason=CancellationReason.ERROR)

        with pytest.raises(CancellationException):
            token.raise_if_cancelled()


class TestDurableAgentLoop:
    """Test the durable agent loop."""

    def test_normal_execution(self):
        loop = DurableAgentLoop(run_id="test-normal")

        # Simple tool
        def simple_tool(args, token):
            return {"result": "ok"}

        loop.register_tool("simple", simple_tool)
        loop.add_step(Step(1, "test step", "simple", {}))

        result = loop.execute()

        assert result["run_id"] == "test-normal"
        assert result["total_steps"] == 1
        assert result["executed"] == 1
        assert not result["cancelled"]

        loop.close()

    def test_idempotent_skip(self, tmp_path):
        loop = DurableAgentLoop(
            run_id="test-idem",
            checkpoint_path=tmp_path / "checkpoints.duckdb",
            idempotency_path=tmp_path / "idem.jsonl"
        )

        call_count = [0]

        def counting_tool(args, token):
            call_count[0] += 1
            return {"count": call_count[0]}

        loop.register_tool("counting", counting_tool)
        loop.add_step(Step(1, "count", "counting", {}))

        # First execution
        result1 = loop.execute()
        assert call_count[0] == 1

        # Second execution with same run_id
        loop2 = DurableAgentLoop(
            run_id="test-idem",
            checkpoint_path=tmp_path / "checkpoints.duckdb",
            idempotency_path=tmp_path / "idem.jsonl"
        )
        loop2.register_tool("counting", counting_tool)
        loop2.add_step(Step(1, "count", "counting", {}))

        result2 = loop2.execute()

        # Should skip via idempotency
        assert call_count[0] == 1  # Not called again

        loop.close()
        loop2.close()

    def test_cancellation(self):
        loop = DurableAgentLoop(run_id="test-cancel")

        # Tool that checks cancellation
        def check_cancel_tool(args, token):
            token.raise_if_cancelled()
            return {"result": "ok"}

        loop.register_tool("check_cancel", check_cancel_tool)
        loop.add_step(Step(1, "check cancel", "check_cancel", {}))

        # Cancel before execution
        loop.cancel(reason=CancellationReason.USER_REQUESTED, message="test cancel")

        # Should raise CancellationException
        import pytest
        from durable_agent.cancellation import CancellationException

        with pytest.raises(CancellationException):
            loop.execute()

        assert loop.cancellation_token.is_cancelled()

        loop.close()
