"""Scenario 5: Replay after recovery — full replay from log, idempotency prevents duplicates."""

import json
from durable_agent import DurableAgentLoop
from durable_agent.loop import Step
from durable_agent.tools import http_tool, database_tool, filesystem_tool


def main():
    print("=" * 60)
    print("SCENARIO 5: Replay After Recovery")
    print("=" * 60)

    # First run - partial execution
    print("\n--- Run 1: Partial execution ---")
    loop1 = DurableAgentLoop(run_id="scenario-5-replay", checkpoint_path="checkpoints.db")

    loop1.register_tool("http", http_tool)
    loop1.register_tool("database", database_tool)

    loop1.add_step(Step(1, "Fetch A", "http", {"url": "https://api.example.com/a"}))
    loop1.add_step(Step(2, "Fetch B", "http", {"url": "https://api.example.com/b"}))
    loop1.add_step(Step(3, "Store combined", "database", {"operation": "INSERT", "table": "combined", "data": {}}))

    result1 = loop1.execute()
    print(f"Run 1: {result1['executed']} steps executed")

    # Simulate incomplete run
    print("💥 Simulating incomplete execution...")
    loop1.close()

    # Second run - full replay
    print("\n--- Run 2: Full replay ---")
    loop2 = DurableAgentLoop(run_id="scenario-5-replay", checkpoint_path="checkpoints.db")

    loop2.register_tool("http", http_tool)
    loop2.register_tool("database", database_tool)

    # Same steps
    loop2.add_step(Step(1, "Fetch A", "http", {"url": "https://api.example.com/a"}))
    loop2.add_step(Step(2, "Fetch B", "http", {"url": "https://api.example.com/b"}))
    loop2.add_step(Step(3, "Store combined", "database", {"operation": "INSERT", "table": "combined", "data": {}}))

    result2 = loop2.execute()
    print(f"Run 2: {result2['executed']} steps processed")

    print("\nReplay results:")
    for r in result2['results']:
        print(f"  Step {r['step']}: {r['status']}")

    # Verify idempotency
    print("\nIdempotency check:")
    skipped = [r for r in result2['results'] if r['status'] == 'skipped']
    print(f"  Steps skipped (idempotent): {len(skipped)}")

    # Show full trajectory
    print("\nFull trajectory (checkpoints):")
    checkpoints = loop2.get_checkpoints()
    for cp in checkpoints:
        print(f"  [{cp.timestamp[:19]}] Step {cp.step}: {cp.intent}")
        print(f"    Tool: {cp.tool}, Status: {cp.status}")

    loop2.close()

    print("\n✅ Scenario 5 complete: replay from log with idempotency")
    return result2


if __name__ == "__main__":
    main()
