# Durable Agent Execution — DEMO

A verbose, self-guided walkthrough of the durable agent execution reference build.

## What This Demonstrates

Five scenarios showing how durable execution handles production failures:

1. **Normal completion** — baseline execution with checkpoints
2. **Crash mid-run** — recovery replays from last checkpoint
3. **Timeout on tool call** — timeout triggers cancellation
4. **Explicit cancellation** — typed cancel event, not SIGINT
5. **Replay after recovery** — idempotency prevents duplicate effects

## Setup

```bash
cd ~/Code/agent-durable-execution
uv sync --extra dev
```

## Scenario 1: Normal Completion

Run a simple 3-step workflow that completes successfully:

```bash
uv run python scripts/scenario_1_normal.py
```

**Expected output:**

```
============================================================
SCENARIO 1: Normal Completion
============================================================

Executing workflow...

✓ Run ID: scenario-1-normal
✓ Total steps: 3
✓ Executed: 3
✓ Cancelled: False

Step results:
  Step 1: success
  Step 2: success
  Step 3: success

Checkpoints:
  Step 1: Fetch data from API → success
  Step 2: Store in database → success
  Step 3: Write summary file → success

✅ Scenario 1 complete: all steps succeeded
```

**What to observe:**

- Each step writes a checkpoint before execution
- Checkpoints record intent, tool, arguments, and outcome
- All three steps succeed
- The checkpoint log is the complete trajectory

## Scenario 2: Crash Mid-Run + Recovery

Execute a workflow that "crashes" before completing, then recover:

```bash
uv run python scripts/scenario_2_crash.py
```

**Expected output:**

```
============================================================
SCENARIO 2: Crash Mid-Run + Recovery
============================================================

--- First execution (will crash at step 2) ---
First run: executed 2 steps
💥 CRASH! (step 3 never completed)

--- Recovery execution ---
Recovery run: executed 3 steps

Recovery results:
  Step 1: skipped
  Step 2: skipped
  Step 3: success

✅ Scenario 2 complete: recovery skipped duplicate steps via idempotency
```

**What to observe:**

- First run executes steps 1-2, then "crashes" before step 3
- Recovery run reloads the same `run_id`
- Steps 1-2 are **skipped** (idempotency keys match)
- Step 3 executes (first time)
- No duplicate side effects

## Scenario 3: Timeout on Tool Call

A tool hangs; timeout triggers cancellation:

```bash
uv run python scripts/scenario_3_timeout.py
```

**Expected output:**

```
============================================================
SCENARIO 3: Timeout on Tool Call
============================================================

Executing with 2-second timeout on step 2...
⏱️  Timeout! Cancelling...

Checkpoints:
  Step 1: Fetch data → success
  Step 2: Slow operation → cancelled

✅ Scenario 3 complete: timeout handled, cancellation recorded
```

**What to observe:**

- Step 1 succeeds
- Step 2 hangs (simulated slow tool)
- Timeout triggers cancellation
- Cancellation recorded as a typed event
- Step 3 never executes (stopped at boundary)

## Scenario 4: Explicit Cancellation

Cancel a workflow mid-execution:

```bash
uv run python scripts/scenario_4_cancel.py
```

**Expected output:**

```
============================================================
SCENARIO 4: Explicit Cancellation
============================================================

Executing workflow (will cancel after step 2)...

🚫 CANCELLING at step 3...

Run ID: scenario-4-cancel
Cancelled: True

Checkpoints:
  Step 1: Step 1 → success
  Step 2: Step 2 → success

Cancellation event:
  Reason: user_requested
  Message: User requested cancellation
  Timestamp: 2026-08-26T10:30:00.000000+00:00

✅ Scenario 4 complete: cancellation recorded as typed event
```

**What to observe:**

- Cancellation is **explicit**, not a crash
- The cancellation event is typed (reason, message, timestamp)
- Agent stops at the next checkpoint boundary
- In-flight work is recorded as "interrupted"

## Scenario 5: Replay After Recovery

Full replay from checkpoint log with idempotency:

```bash
uv run python scripts/scenario_5_recovery.py
```

**Expected output:**

```
============================================================
SCENARIO 5: Replay After Recovery
============================================================

--- Run 1: Partial execution ---
Run 1: 3 steps executed
💥 Simulating incomplete execution...

--- Run 2: Full replay ---
Run 2: 3 steps processed

Replay results:
  Step 1: skipped
  Step 2: skipped
  Step 3: skipped

Idempotency check:
  Steps skipped (idempotent): 3

Full trajectory (checkpoints):
  [2026-08-26T10:30:00] Step 1: Fetch A
    Tool: http, Status: success
  [2026-08-26T10:30:01] Step 2: Fetch B
    Tool: http, Status: success
  [2026-08-26T10:30:02] Step 3: Store combined
    Tool: database, Status: success

✅ Scenario 5 complete: replay from log with idempotency
```

**What to observe:**

- Run 1 executes all steps
- Run 2 replays the **same checkpoint log**
- All steps are skipped (idempotency keys match)
- The full trajectory is reconstructible from the log

## Run All Scenarios

```bash
for s in scripts/scenario_*.py; do uv run python "$s"; done
```

## Run Tests

```bash
uv run pytest -v
```

**Expected:** 10+ passing tests covering:

- Checkpoint append/retrieve
- Idempotency key generation
- Duplicate detection
- Cancellation tokens
- Callbacks on cancel
- Loop execution
- Recovery via idempotency

## Inspect the Checkpoint Log

After running scenarios, inspect the DuckDB checkpoint log:

```bash
duckdb checkpoints.db -c "SELECT step, intent, tool, status FROM checkpoints ORDER BY step;"
```

Or query by run_id:

```bash
duckdb checkpoints.db -c "SELECT * FROM checkpoints WHERE run_id = 'scenario-2-crash' ORDER BY step;"
```

## Key Takeaways

1. **Checkpoints are intent, not state** — they record what the agent decided to do, not its internal memory
2. **Idempotency keys prevent duplicates** — derived from run_id + step + tool + arguments
3. **Cancellation is explicit** — a typed event, not a SIGINT
4. **Recovery is replay** — reload the log, skip via idempotency, resume at failure point
5. **The log is the evidence** — an auditor can reconstruct the entire trajectory

## Next Steps

- Replace mock tools with real HTTP/database/filesystem implementations
- Add a CLI for manual cancellation (`durable-agent cancel <run_id>`)
- Integrate with your agent framework's loop
- Add distributed checkpoint storage (S3, GCS)
