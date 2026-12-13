"""Scenario 1: Normal completion — agent runs to completion, all checkpoints committed."""

from durable_agent import DurableAgentLoop
from durable_agent.loop import Step
from durable_agent.tools import http_tool, database_tool, filesystem_tool


def main():
    print("=" * 60)
    print("SCENARIO 1: Normal Completion")
    print("=" * 60)

    loop = DurableAgentLoop(run_id="scenario-1-normal")

    # Register tools
    loop.register_tool("http", http_tool)
    loop.register_tool("database", database_tool)
    loop.register_tool("filesystem", filesystem_tool)

    # Define a simple 3-step workflow
    loop.add_step(Step(1, "Fetch data from API", "http", {
        "method": "GET",
        "url": "https://api.example.com/data"
    }))

    loop.add_step(Step(2, "Store in database", "database", {
        "operation": "INSERT",
        "table": "records",
        "data": {"source": "api", "value": 42}
    }))

    loop.add_step(Step(3, "Write summary file", "filesystem", {
        "operation": "write",
        "path": "output/summary.txt",
        "content": "Processing complete: 1 record"
    }))

    # Execute
    print("\nExecuting workflow...")
    result = loop.execute()

    print(f"\n✓ Run ID: {result['run_id']}")
    print(f"✓ Total steps: {result['total_steps']}")
    print(f"✓ Executed: {result['executed']}")
    print(f"✓ Cancelled: {result['cancelled']}")

    print("\nStep results:")
    for r in result['results']:
        print(f"  Step {r['step']}: {r['status']}")

    print("\nCheckpoints:")
    for cp in loop.get_checkpoints():
        print(f"  Step {cp.step}: {cp.intent} → {cp.status}")

    loop.close()

    print("\n✅ Scenario 1 complete: all steps succeeded")
    return result


if __name__ == "__main__":
    main()
