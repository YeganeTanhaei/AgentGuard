"""AgentGuard executor: the single implementation of the recovery protocol.

The same code runs against
  * ``agent.http_transport.HttpTransport``  (real FastAPI services, demo), and
  * ``lab.boundary.Boundary``               (deterministic simulator, experiments).

Protocol per step (proposal capabilities in brackets):
  1. register the operation in the durable ledger and derive a deterministic
     idempotency key                                   [Ledger + Idempotency]
  2. cached result in the ledger        -> skip the step
  3. a previous attempt may have reached the service (op already existed, or
     the last answer was ambiguous)     -> read back first, optionally wait
     ``wait_delta`` seconds and read again               [Verify-before-Retry]
  4. send with the key; business error  -> abort + compensate
     ambiguous answer (timeout / 5xx)   -> mark ``unknown``, back off, goto 3
  5. on (re)start, unresolved ledger operations are reconciled with the
     services before anything is sent              [Workflow Reconciliation]
  6. abort: completed steps are compensated in reverse order  [Compensation]
"""
from dataclasses import dataclass, field
from typing import Callable, Optional, Tuple


TIMEOUT = "timeout"
RETRYABLE_4XX = (408, 425, 429)   # rejected/timed out for transient reasons
UNSUPPORTED = 501                 # read-back endpoint does not exist


class Resp:
    """Transport-independent response."""

    __slots__ = ("status", "body")

    def __init__(self, status, body=None):
        self.status = status          # int HTTP status or "timeout"
        self.body = body or {}

    @property
    def ok(self):
        return self.status == 200

    @property
    def ambiguous(self):              # client cannot know whether it was applied
        return self.status == "timeout" or (
            isinstance(self.status, int)
            and (self.status >= 500 or self.status in RETRYABLE_4XX))

    @property
    def biz(self):                    # definite refusal, nothing was applied
        return (isinstance(self.status, int) and 400 <= self.status < 500
                and self.status not in RETRYABLE_4XX)

    def __repr__(self):
        return f"Resp({self.status!r}, {self.body!r})"




# --------------------------------------------------------------------------
# Workflow definition: order -> reserve(order_id) -> charge(order_id)
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Comp:
    svc: str
    op: str
    build: Callable


@dataclass(frozen=True)
class Step:
    name: str
    svc: str
    op: str
    build: Callable                   # ctx -> request params
    comp: Optional[Comp] = None


def order_id(ctx):
    return ctx["create_order"]["order"]["order_id"]


def reservation_id(ctx):
    return ctx["reserve_inventory"]["reservation"]["reservation_id"]


STEPS: Tuple[Step, ...] = (
    Step("create_order", "order", "create",
         lambda c: {"customer_id": c["customer_id"],
                    "product_id": c["product_id"],
                    "quantity": c["quantity"]},
         Comp("order", "cancel", lambda c: {"order_id": order_id(c)})),
    Step("reserve_inventory", "inventory", "reserve",
         lambda c: {"order_id": order_id(c),
                    "product_id": c["product_id"],
                    "quantity": c["quantity"]},
         Comp("inventory", "release",
              lambda c: {"reservation_id": reservation_id(c)})),
    Step("create_payment", "payment", "charge",
         lambda c: {"order_id": order_id(c), "amount": c["amount"]},
         None),
)

BACKOFF = (2, 4, 8, 16, 30)


@dataclass
class GuardConfig:
    max_attempts: int = 50            # hard cap; the time budget binds first
    time_budget: float = 600.0        # virtual seconds of retrying per step
    on_unverifiable: str = "block"    # read-back unsupported: "block" (escalate
                                      # instead of re-sending) or "retry"
    backoff: tuple = BACKOFF
    wait_delta: float = 0.0           # LIMBO "wait Δ": seconds to wait before
                                      # trusting an empty read-back
    verify: bool = True               # read-back before re-sending
    compensate: bool = True           # undo completed steps on abort
    reconcile: bool = True            # scan unresolved ledger ops on (re)start


def _backoff(cfg, attempt):
    return cfg.backoff[min(attempt - 1, len(cfg.backoff) - 1)]


# --------------------------------------------------------------------------
def reconcile(tp, coord, workflow_id):
    """Resolve pending/unknown ledger entries by asking the services."""
    resolved = []
    for op in coord.ledger.get_unresolved_operations(workflow_id):
        if op["step_name"].startswith("compensate:"):
            continue                  # compensation is re-driven by _abort
        found = tp.read(op["service_name"], op["idempotency_key"])
        if found.ok:
            coord.complete_operation(workflow_id, op["step_name"],
                                     op["idempotency_key"], found.body)
            resolved.append(op["step_name"])
    return resolved


def _execute(tp, coord, workflow_id, step, params, key, cfg, first_attempt):
    """Returns (outcome, body); outcome in ok | biz | unresolved | unverifiable."""
    deadline = tp.now() + cfg.time_budget
    need_verify = cfg.verify and not first_attempt
    attempt = 0
    while attempt < cfg.max_attempts:
        if need_verify:
            found = tp.read(step.svc, key)
            if found.status == UNSUPPORTED:
                if cfg.on_unverifiable == "block":
                    return "unverifiable", None
                # "retry": accept the duplicate risk and re-send blindly
            else:
                if not found.ok and cfg.wait_delta:
                    tp.sleep(cfg.wait_delta)
                    found = tp.read(step.svc, key)
                if found.ok:
                    coord.complete_operation(workflow_id, step.name, key,
                                             found.body)
                    return "ok", found.body
            need_verify = False
        resp = tp.send(step.name, step.svc, step.op, params, key)
        attempt += 1
        if resp.ok:
            coord.complete_operation(workflow_id, step.name, key, resp.body)
            return "ok", resp.body
        if resp.biz:
            coord.fail_operation(workflow_id, step.name, key,
                                 f"{resp.status}: {resp.body}")
            return "biz", resp.body
        coord.mark_operation_unknown(workflow_id, step.name, key,
                                     f"ambiguous: {resp.status}")
        if attempt >= cfg.max_attempts or tp.now() >= deadline:
            break
        tp.sleep(_backoff(cfg, attempt))
        need_verify = cfg.verify
    return "unresolved", None


def _compensate(tp, coord, workflow_id, ctx, done, cfg):
    undone, pending = [], []
    for step in reversed(done):
        if step.comp is None:
            continue
        name = "compensate:" + step.name
        params = step.comp.build(ctx)
        reg = coord.begin_operation(workflow_id, name, step.comp.svc, params)
        key = reg["idempotency_key"]
        if coord.get_cached_result(key) is not None:
            undone.append(step.name)
            continue
        ok = False
        deadline = tp.now() + cfg.time_budget
        for attempt in range(1, cfg.max_attempts + 1):
            resp = tp.send(name, step.comp.svc, step.comp.op, params, key)
            if resp.ok:
                coord.complete_operation(workflow_id, name, key, resp.body)
                ok = True
                break
            if resp.biz:
                break
            coord.mark_operation_unknown(workflow_id, name, key,
                                         f"ambiguous: {resp.status}")
            if tp.now() >= deadline:
                break
            tp.sleep(_backoff(cfg, attempt))
        (undone if ok else pending).append(step.name)
    return undone, pending


def run_guarded(tp, coord, workflow_id, inputs, cfg=None, steps=STEPS):
    """Run (or resume) one workflow. Safe to call again after a crash."""
    cfg = cfg or GuardConfig()
    ctx = dict(inputs)
    done = []
    if cfg.reconcile:
        reconcile(tp, coord, workflow_id)

    for step in steps:
        params = step.build(ctx)
        reg = coord.begin_operation(workflow_id, step.name, step.svc, params)
        key = reg["idempotency_key"]

        cached = coord.get_cached_result(key)
        if cached is not None:
            ctx[step.name] = cached
            done.append(step)
            continue

        if reg["operation"]["status"] == "failed":      # known business failure
            outcome, body = "biz", None
        else:
            outcome, body = _execute(tp, coord, workflow_id, step, params,
                                     key, cfg, first_attempt=reg["created"])

        if outcome == "ok":
            ctx[step.name] = body
            done.append(step)
            tp.step_done(step.name)
            continue

        if outcome == "biz":
            undone, pending = ([], [])
            if cfg.compensate:
                undone, pending = _compensate(tp, coord, workflow_id, ctx,
                                              done, cfg)
            return {"status": "aborted", "failed_step": step.name,
                    "ctx": ctx, "compensated": undone,
                    "compensation_pending": pending}

        # The step may or may not have been applied: compensating the earlier
        # steps now could leave an inconsistent state, so the workflow is
        # escalated (needs manual action) and nothing is undone.
        return {"status": "unresolved", "failed_step": step.name, "ctx": ctx,
                "reason": outcome}

    return {"status": "completed", "ctx": ctx}
