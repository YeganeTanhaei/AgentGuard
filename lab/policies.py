"""The compared approaches.

A        plain agent, simple retry (1 try + 3 retries, 1/2/4 s), no key, no
         ledger, no read-back, no memory: a crash restarts from scratch.
A6       like A, but with the same retry budget (virtual seconds) as B and C.
A_sdk    like A (short budget) but the SDK attaches one deterministic key per
         step and re-uses it on retry (LIMBO "sdk-retry"). Still no read-back
         and no memory.
B_ref    behaviour of reference-agent/ (agent-durable-execution) as shipped:
         durable checkpoint log + client-side idempotency registry, but the
         key is never sent to the service (the loop calls
         ``tool(step.arguments, token)``), there is no in-loop retry (a failed
         step is logged and the loop moves on; a later execute() re-runs it),
         no read-back, no compensation. Verified against the real
         DurableAgentLoop by tests/test_reference_equivalence.py.
B        stronger baseline of the proposal: checkpoint + SERVER-SIDE
         idempotency (deterministic key attached to every write, same-key
         retries inside a 600 s budget). No read-back, no reconciliation,
         no compensation.
C        AgentGuard (agentguard.executor, the code the HTTP demo runs).

Ablations/variants of C are configuration flags of the same executor.
Retry budget of A6, B and C: RETRY_BUDGET_S virtual seconds per step.
"""
import re

from agentguard.executor import STEPS, BACKOFF, GuardConfig, run_guarded
from agentguard.idempotency import generate_idempotency_key

RETRY_BUDGET_S = 600.0
A_ATTEMPTS = 4                       # 1 try + 3 retries, backoff 1, 2, 4 s

C_CONFIGS = {
    "C": GuardConfig(wait_delta=120.0),
    "C_retry": GuardConfig(wait_delta=120.0, on_unverifiable="retry"),
    "C_nowait": GuardConfig(wait_delta=0.0),
    "C_nocomp": GuardConfig(wait_delta=120.0, compensate=False),
    "C_noverify": GuardConfig(verify=False, reconcile=False, wait_delta=0.0),
    "C_norecon": GuardConfig(wait_delta=120.0, reconcile=False),
}
POLICIES = ("A", "A6", "A_sdk", "B_ref", "B") + tuple(C_CONFIGS)
SWEEP_DELTAS = (0, 30, 60, 120, 300, 900, 3600)


def c_config(policy):
    """Return the configuration for a C policy or an isolated ablation."""
    m = re.fullmatch(r"C_d(\d+)", policy)
    if m:
        return GuardConfig(wait_delta=float(m.group(1)))

    if policy in C_CONFIGS:
        return C_CONFIGS[policy]

    if policy in ABLATION_CONFIGS:
        return ABLATION_CONFIGS[policy]

    raise KeyError(f"Unknown C policy: {policy}")

# Isolated ablations: intentionally excluded from POLICIES,
# so the original E1/E2/E3 matrices remain unchanged.
ABLATION_CONFIGS = {
    "C_noverify_recon": GuardConfig(
        verify=False,
        reconcile=True,
        wait_delta=120.0,
    ),
    "C_noverify_norecon": GuardConfig(
        verify=False,
        reconcile=False,
        wait_delta=120.0,
    ),
}

def is_c(policy):
    return policy.startswith("C")


def _retry(tp, step, params, key, attempts, backoff, budget):
    """Send until ok / refused / budget spent. Returns ('ok'|'biz'|'fail', body)."""
    deadline = tp.now() + budget if budget else None
    for attempt in range(1, attempts + 1):
        resp = tp.send(step.name, step.svc, step.op, params, key)
        if resp.ok:
            return "ok", resp.body
        if resp.biz:
            return "biz", None
        if attempt == attempts or (deadline is not None
                                   and tp.now() >= deadline):
            break
        tp.sleep(backoff[min(attempt - 1, len(backoff) - 1)])
    return "fail", None


def run_A(tp, workflow_id, inputs, attempts=A_ATTEMPTS, backoff=(1, 2, 4),
          budget=None, use_key=False):
    ctx = dict(inputs)
    for step in STEPS:
        params = step.build(ctx)
        key = (generate_idempotency_key(workflow_id, step.name, step.svc,
                                        params) if use_key else None)
        outcome, body = _retry(tp, step, params, key, attempts, backoff,
                               budget)
        if outcome == "biz":
            return {"status": "aborted", "failed_step": step.name}
        if outcome == "fail":
            return {"status": "unresolved", "failed_step": step.name}
        ctx[step.name] = body
        tp.step_done(step.name)
    return {"status": "completed"}


REF_PASSES = 4                        # execute() calls: 1 try + 3 re-runs
REF_PASS_DELAY = (1, 2, 4)            # seconds between passes


def run_Bref(tp, workflow_id, inputs, store):
    """Emulation of DurableAgentLoop (see its loop.py), including two quirks:

    * after a failed step the loop continues with the next step;
    * a resumed execute() starts at ``last successful checkpoint + 1`` (last in
      log order), so an earlier failed step is NOT retried once a later step
      has succeeded.
    ``store`` = durable checkpoint log: outcomes by step name and
    ``__last__`` = index of the chronologically last successful step.
    """
    ctx = dict(inputs)
    ctx.update({k: v for k, v in store.items() if not k.startswith("__")})
    for p in range(REF_PASSES):
        start = store.get("__last__", -1) + 1
        for index in range(start, len(STEPS)):
            step = STEPS[index]
            if step.name in store:        # registry: completed -> skipped
                continue
            try:
                params = step.build(ctx)
            except KeyError:              # tool of a dependent step: no input
                continue
            resp = tp.send(step.name, step.svc, step.op, params, None)
            if resp.ok:
                store[step.name] = resp.body          # checkpoint "success"
                store["__last__"] = index
                ctx[step.name] = resp.body
                tp.step_done(step.name)
        if all(s.name in store for s in STEPS):
            return {"status": "completed"}
        if p < REF_PASSES - 1:
            tp.sleep(REF_PASS_DELAY[p])
    return {"status": "unresolved", "failed_step": "reference_loop"}


def run_B(tp, workflow_id, inputs, store):
    """``store`` is the durable checkpoint dict (survives Crash)."""
    ctx = dict(inputs)
    for step in STEPS:
        params = step.build(ctx)
        if step.name in store:
            ctx[step.name] = store[step.name]
            continue
        key = generate_idempotency_key(workflow_id, step.name, step.svc,
                                       params)
        outcome, body = _retry(tp, step, params, key, 50, BACKOFF,
                               RETRY_BUDGET_S)
        if outcome == "biz":
            return {"status": "aborted", "failed_step": step.name}
        if outcome == "fail":
            return {"status": "unresolved", "failed_step": step.name}
        store[step.name] = body                      # checkpoint
        ctx[step.name] = body
        tp.step_done(step.name)
    return {"status": "completed"}


def run_policy(policy, tp, workflow_id, inputs, store, make_coordinator):
    if policy == "A":
        return run_A(tp, workflow_id, inputs)
    if policy == "A6":
        return run_A(tp, workflow_id, inputs, attempts=50, backoff=BACKOFF,
                     budget=RETRY_BUDGET_S)
    if policy == "A_sdk":
        return run_A(tp, workflow_id, inputs, use_key=True)
    if policy == "B_ref":
        return run_Bref(tp, workflow_id, inputs, store)
    if policy == "B":
        return run_B(tp, workflow_id, inputs, store)
    return run_guarded(tp, make_coordinator(), workflow_id, inputs,
                       c_config(policy))
