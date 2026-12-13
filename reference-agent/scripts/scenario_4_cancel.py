"""Scenario 4: Explicit cancellation — cancel event written; agent stops at boundary."""

from durable_agent import DurableAgentLoop
from durable_agent.loop import Step
from durable_agent.cancellation import CancellationReason
from durable_agent.tools import http_tool, database_tool, filesystem_tool


def main():
    print("=" * 60)
    print("SCENARIO 4: Explicit Cancellation")
    print("=" * 60)

    loop = DurableAgentLoop(run_id="scenario-4-cancel")

    loop.register_tool("http", http_tool)
    loop.register_tool("database", database_tool)
    loop.register_tool("filesystem", filesystem_tool)

    # Long workflow that we'll cancel mid-way
    for i in range(1, 6):
        loop.add_step(Step(i, f"Step {i}", "http" if i % 2 == 0 else "database", {
            "operation": f"op-{i}"
        }))

    print("\nExecuting workflow (will cancel after step 2)...")

    # Custom execution with cancellation
    results = []
    for step in loop._steps:
        loop._current_step = step.step

        # Cancel after step 2
        if step.step == 3:
            print(f"\n🚫 CANCELLING at step {step.step}...")
            loop.cancel(reason=CancellationReason.USER_REQUESTED, message="User requested cancellation")
            break

        # Execute step
        loop.add_step(step)

    # Execute remaining
    result = loop.execute()

    print(f"\nRun ID: {result['run_id']}")
    print(f"Cancelled: {result['cancelled']}")

    print("\nCheckpoints:")
    for cp in loop.get_checkpoints():
        print(f"  Step {cp.step}: {cp.intent} → {cp.status}")
        if cp.error:
            print(f"    Error: {cp.error}")

    # Show cancellation event
    event = loop.cancellation_token.get_event()
    if event:
        print(f"\nCancellation event:")
        print(f"  Reason: {event.reason.value}")
        print(f"  Message: {event.message}")
        print(f"  Timestamp: {event.timestamp}")

    loop.close()

    print("\n✅ Scenario 4 complete: cancellation recorded as typed event")
    return result


if __name__ == "__main__":
    main()
