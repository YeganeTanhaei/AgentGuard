"""Durable agent loop — checkpoint-aware execution with idempotency and cancellation."""

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Optional, Protocol
from pathlib import Path

from .checkpoint import Checkpoint, CheckpointLog
from .idempotency import IdempotencyRegistry
from .cancellation import CancellationToken, CancellationReason, CancellationException


class ToolCallable(Protocol):
    """Protocol for tool functions."""
    def __call__(self, arguments: dict[str, Any], token: CancellationToken) -> Any: ...


@dataclass
class Step:
    """A single step in the agent's plan."""
    step: int
    intent: str
    tool: str
    arguments: dict[str, Any]


class DurableAgentLoop:
    """
    Durable agent loop with checkpoints, idempotency, and cancellation.

    Usage:
        loop = DurableAgentLoop(run_id="my-run")
        loop.register_tool("http", http_tool)
        loop.register_tool("database", db_tool)

        # Add steps to the plan
        loop.add_step(Step(1, "fetch data", "http", {"url": "..."}))
        loop.add_step(Step(2, "transform", "transform_tool", {...}))

        # Execute with checkpointing
        result = loop.execute()

        # On crash, resume from last checkpoint
        loop2 = DurableAgentLoop(run_id="my-run")  # Same run_id
        result = loop2.execute()  # Replays from checkpoint
    """

    def __init__(
        self,
        run_id: Optional[str] = None,
        checkpoint_path: str | Path = ":memory:",
        idempotency_path: str | Path = ":memory:"
    ):
        self.run_id = run_id or str(uuid.uuid4())
        self.checkpoint_log = CheckpointLog(self.run_id, checkpoint_path)
        self.idempotency = IdempotencyRegistry(idempotency_path)
        self.cancellation_token = CancellationToken(self.run_id)

        self._tools: dict[str, ToolCallable] = {}
        self._steps: list[Step] = []
        self._current_step: int = 0

    def register_tool(self, name: str, tool: ToolCallable):
        """Register a tool."""
        self._tools[name] = tool

    def add_step(self, step: Step):
        """Add a step to the plan."""
        self._steps.append(step)

    def cancel(self, reason: CancellationReason = CancellationReason.USER_REQUESTED,
               message: Optional[str] = None):
        """Request cancellation of the running loop."""
        self.cancellation_token.cancel(reason=reason, message=message)

    def execute(self) -> dict[str, Any]:
        """
        Execute the plan with checkpointing and idempotency.

        Returns a summary of the execution.
        """
        # Resume from last committed checkpoint
        last = self.checkpoint_log.get_last_committed()
        start_step = last.step + 1 if last else 0
        self._current_step = start_step

        results = []

        for step in self._steps[start_step:]:
            self._current_step = step.step

            # Check cancellation before each step
            self.cancellation_token.raise_if_cancelled()

            # Generate idempotency key
            idem_key = self.idempotency.generate_key(
                self.run_id, step.step, step.tool, step.arguments
            )

            # Check if already processed
            is_duplicate, cached_result = self.idempotency.check(idem_key)
            if is_duplicate and cached_result is not None:
                # Skip already-completed step
                results.append({"step": step.step, "status": "skipped", "result": cached_result})
                continue

            # Create checkpoint for intent
            checkpoint = Checkpoint(
                run_id=self.run_id,
                step=step.step,
                timestamp=datetime.now(timezone.utc).isoformat(),
                intent=step.intent,
                tool=step.tool,
                arguments=step.arguments,
                idempotency_key=idem_key,
                status="pending"
            )

            # Log intent
            self.checkpoint_log.append(checkpoint)
            self.idempotency.register_pending(idem_key, self.run_id, step.step, step.tool)

            # Execute tool
            try:
                tool = self._tools.get(step.tool)
                if not tool:
                    raise ValueError(f"Unknown tool: {step.tool}")

                result = tool(step.arguments, self.cancellation_token)

                # Log success
                checkpoint.status = "success"
                checkpoint.outcome = result
                self.checkpoint_log.append(checkpoint)
                self.idempotency.mark_completed(idem_key, result)

                results.append({"step": step.step, "status": "success", "result": result})

            except CancellationException as e:
                # Log cancellation
                checkpoint.status = "cancelled"
                checkpoint.error = str(e)
                self.checkpoint_log.append(checkpoint)
                self.idempotency.mark_failed(idem_key, str(e))

                results.append({"step": step.step, "status": "cancelled", "error": str(e)})
                break

            except Exception as e:
                # Log failure
                checkpoint.status = "failure"
                checkpoint.error = str(e)
                self.checkpoint_log.append(checkpoint)
                self.idempotency.mark_failed(idem_key, str(e))

                results.append({"step": step.step, "status": "failure", "error": str(e)})
                # Continue to next step (or handle based on policy)

        return {
            "run_id": self.run_id,
            "total_steps": len(self._steps),
            "executed": len(results),
            "results": results,
            "cancelled": self.cancellation_token.is_cancelled()
        }

    def get_checkpoints(self) -> list[Checkpoint]:
        """Get all checkpoints for this run."""
        return self.checkpoint_log.get_all()

    def replay(self) -> list[Checkpoint]:
        """Replay the checkpoint log and return the trajectory."""
        return self.checkpoint_log.get_all()

    def close(self):
        """Close resources."""
        self.checkpoint_log.close()
