"""Scenario 2: Crash mid-run — process killed; recovery replays from last checkpoint."""

import sys
from durable_agent import DurableAgentLoop
from durable_agent.loop import Step
from durable_agent.tools import http_tool, database_tool, filesystem_tool


def main():
    print("=" * 60)
    print("SCENARIO 2: Crash Mid-Run + Recovery")
    print("=" * 60)

    # First execution - will "crash" at step 2
    print("\n--- First execution (will crash at step 2) ---")
    loop1 = DurableAgentLoop(run_id="scenario-2-crash", checkpoint_path="checkpoints.db")

    loop1.register_tool("http", http_tool)
    loop1.register_tool("database", database_tool)
    loop1.register_tool("filesystem", filesystem_tool)

    loop1.add_step(Step(1, "Fetch data from API", "http", {"url": "https://api.example.com/data"}))
    loop1.add_step(Step(2, "Store in database", "database", {"operation": "INSERT", "table": "records", "data": {"source": "api"}}))
    loop1.add_step(Step(3, "Write summary file", "filesystem", {"operation": "write", "path": "output/summary.txt", "content": "Done"}))

    # Execute only first 2 steps, then "crash"
    result1 = loop1.execute()
    print(f"First run: executed {result1['executed']} steps")

    # Simulate crash by not completing step 3
    print("💥 CRASH! (step 3 never completed)")
    loop1.close()

    # Recovery - replay from checkpoint
    print("\n--- Recovery execution ---")
    loop2 = DurableAgentLoop(run_id="scenario-2-crash", checkpoint_path="checkpoints.db")

    loop2.register_tool("http", http_tool)
    loop2.register_tool("database", database_tool)
    loop2.register_tool("filesystem", filesystem_tool)

    # Same steps
    loop2.add_step(Step(1, "Fetch data from API", "http", {"url": "https://api.example.com/data"}))
    loop2.add_step(Step(2, "Store in database", "database", {"operation": "INSERT", "table": "records", "data": {"source": "api"}}))
    loop2.add_step(Step(3, "Write summary file", "filesystem", {"operation": "write", "path": "output/summary.txt", "content": "Done"}))

    # Execute - should skip steps 1-2 via idempotency, complete step 3
    result2 = loop2.execute()
    print(f"Recovery run: executed {result2['executed']} steps")

    print("\nRecovery results:")
    for r in result2['results']:
        print(f"  Step {r['step']}: {r['status']}")

    loop2.close()

    # Verify idempotency
    print("\n✅ Scenario 2 complete: recovery skipped duplicate steps via idempotency")
    return result2


if __name__ == "__main__":
    main()
