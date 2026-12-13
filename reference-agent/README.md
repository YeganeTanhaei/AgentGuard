# Durable Agent Execution — Reference Build

A reference implementation of durable agent execution with checkpoints, idempotent tool effects, explicit cancellation, and replayable failure evidence.

## The Problem

Most agent execution is a long-running script with no notion of "mid-flight." If the process dies, the network blips, or a tool hangs, the run either restarts from the beginning — repeating side effects — or resumes from an ad hoc checkpoint that may not reflect what actually happened.

## The Pattern

Four decisions, each a rejection of a fragile default:

1. **Checkpoints are intent, not state** — The log records what the agent decided to do, not its internal memory
2. **Tool effects are idempotent** — Every tool call carries an idempotency key derived from run ID + step sequence
3. **Cancellation is explicit** — A typed event, not a SIGINT; propagates to tools that support it
4. **Recovery is replay** — Reload from last checkpoint, replay the log, skip via idempotency keys

## What You Can Run

```bash
git clone https://github.com/Dhristhi/agent-durable-execution
cd agent-durable-execution
uv sync --extra dev
uv run pytest -q
uv run python -m durable_agent.demo
for s in scripts/scenario_*.py; do uv run python "$s"; done
```

## Scenarios

The build includes five self-checking scenarios:

1. **Normal completion** — Agent runs to completion, checkpoints committed
2. **Crash mid-run** — Process killed; recovery replays from last checkpoint
3. **Timeout on tool call** — Tool hangs; timeout recorded, recovery skips via idempotency
4. **Explicit cancellation** — Cancel event written; agent stops at boundary
5. **Replay after recovery** — Full replay from log, idempotency keys prevent duplicates

## Structure

```
agent-durable-execution/
├── durable_agent/
│   ├── __init__.py
│   ├── loop.py          # Durable agent loop
│   ├── checkpoint.py    # Checkpoint log (JSONL/DuckDB)
│   ├── idempotency.py   # Idempotency key generation & enforcement
│   ├── cancellation.py  # Cancellation event handling
│   └── tools/           # Idempotent tool wrappers
│       ├── http.py
│       ├── database.py
│       └── filesystem.py
├── scripts/
│   ├── scenario_1_normal.py
│   ├── scenario_2_crash.py
│   ├── scenario_3_timeout.py
│   ├── scenario_4_cancel.py
│   └── scenario_5_recovery.py
├── tests/
│   ├── test_loop.py
│   ├── test_checkpoint.py
│   ├── test_idempotency.py
│   └── test_cancellation.py
├── README.md
├── DEMO.md              # Verbose CLI walkthrough
├── ARCHITECTURE.md      # Design decisions, trade-offs
└── pyproject.toml
```

## Case Study

Read the full case study at [madhavrao.in](https://madhavrao.in/case-study-durable-execution.html).

## License

Apache 2.0
