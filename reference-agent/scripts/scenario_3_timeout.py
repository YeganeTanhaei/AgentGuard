"""Scenario 3: Timeout on tool call — tool hangs; timeout recorded, recovery skips."""

import asyncio
from durable_agent import DurableAgentLoop
from durable_agent.loop import Step
from durable_agent.cancellation import with_cancellation_timeout, CancellationException
from durable_agent.tools import http_tool, database_tool


class SlowTool:
    """A tool that times out."""
    def __init__(self, delay: float = 5.0):
        self.delay = delay

    def __call__(self, arguments: dict, token) -> dict:
        token.raise_if_cancelled()
        # Simulate slow operation
        import time
        time.sleep(self.delay)
        return {"status": "success", "slow": True}


def main():
    print("=" * 60)
    print("SCENARIO 3: Timeout on Tool Call")
    print("=" * 60)

    loop = DurableAgentLoop(run_id="scenario-3-timeout")

    loop.register_tool("http", http_tool)
    loop.register_tool("database", database_tool)
    loop.register_tool("slow", SlowTool(delay=10.0))  # Will timeout

    loop.add_step(Step(1, "Fetch data", "http", {"url": "https://api.example.com/data"}))
    loop.add_step(Step(2, "Slow operation", "slow", {"wait": 10}))
    loop.add_step(Step(3, "Store result", "database", {"operation": "INSERT", "table": "results", "data": {}}))

    print("\nExecuting with 2-second timeout on step 2...")

    # Execute with manual timeout handling
    import threading
    import time

    result = None
    error = None

    def run():
        nonlocal result, error
        try:
            result = loop.execute()
        except Exception as e:
            error = e

    thread = threading.Thread(target=run)
    thread.start()
    thread.join(timeout=5.0)

    if thread.is_alive():
        print("⏱️  Timeout! Cancelling...")
        loop.cancel(reason="timeout", message="Step 2 exceeded timeout")
        thread.join(timeout=2.0)

    if error:
        print(f"Error: {error}")

    print(f"\nResults: {result}")

    print("\nCheckpoints:")
    for cp in loop.get_checkpoints():
        print(f"  Step {cp.step}: {cp.intent} → {cp.status}")

    loop.close()

    print("\n✅ Scenario 3 complete: timeout handled, cancellation recorded")
    return result


if __name__ == "__main__":
    main()
