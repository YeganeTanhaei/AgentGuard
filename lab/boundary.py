"""Fault injection at the service boundary + the Transport used by policies.

All policies talk to the services only through ``Boundary``.

Deterministic modes (E1): one fault, fired once, on the first request of the
target step.

Random mode (E2): every request of every step independently suffers a fault
with probability P_FAULT. The draw for the k-th request to a step depends only
on (instance, step, k) - never on what the policy did before - so every policy
meets the same fault schedule (paired design). Per episode there is also a
persistent business refusal (P_BIZ) at the inventory or payment step and a
chance of process crashes between steps.

Observation-equivalence: the *_pre / *_post pairs return an identical response
object and consume identical virtual time; only the hidden outcome differs.
"""
import math
import random

from agentguard.executor import Resp, TIMEOUT, UNSUPPORTED
from lab.world import seed_for

LATE_DELAY = 90.0                    # seconds, fixed late-commit delay
TAIL_RANGE = (40.0, 7200.0)          # log-uniform heavy tail (LIMBO §4)
OUTAGE_SECONDS = 60.0
TIMEOUT_SECONDS = 30.0
RESTART_SECONDS = 5.0

ALL_STEP_MODES = ("timeout_pre", "timeout_post", "http500_pre",
                  "http500_post", "timeout_late", "timeout_late_tail",
                  "duplicate_delivery", "outage", "crash_after_commit",
                  "crash_between")
STEP2_3_MODES = ("biz_fail",)
MODES = ("none",) + ALL_STEP_MODES + STEP2_3_MODES + ("random",)
OBSERVATION_PAIRS = (("timeout_pre", "timeout_post"),
                     ("http500_pre", "http500_post"))

# ---- random-mode parameters (E2) -----------------------------------------
P_FAULT = 0.25                       # per request
P_BIZ = 0.15                         # per episode: persistent refusal
P_CRASH_BETWEEN = 0.05               # per completed step
RANDOM_MIX = (("timeout_pre", 0.15), ("timeout_post", 0.20),
              ("http500_pre", 0.10), ("http500_post", 0.15),
              ("timeout_late", 0.05), ("timeout_late_tail", 0.10),
              ("duplicate_delivery", 0.10), ("crash_after_commit", 0.05),
              ("outage", 0.10))


UNIFORM_MIX = tuple((name, 1.0 / len(RANDOM_MIX)) for name, _ in RANDOM_MIX)


class Crash(Exception):
    """The agent process dies (volatile memory lost, ledger survives)."""


class Boundary:
    def __init__(self, world, mode="none", step=None, seed_key=None,
                 p_fault=None, mix="default", outage_seconds=None):
        """p_fault / mix / outage_seconds override the module defaults for the
        random mode (severity sweeps). None = use the module constant at call
        time, so tests may still monkeypatch P_FAULT / OUTAGE_SECONDS."""
        assert mode in MODES, mode
        assert mix in ("default", "uniform"), mix
        self.w, self.mode, self.step = world, mode, step
        self.seed_key = seed_key
        self.p_fault, self.mix, self.outage_seconds = p_fault, mix, outage_seconds
        self.fired, self.t_fault, self.n_faults = False, None, 0
        self.outage_until, self.outage_svc = None, None
        self.stats = {"send": 0, "read": 0, "sleep": 0.0}
        self.log = []                # what the agent could observe
        self._req = {}               # step -> number of requests so far
        self._done = {}              # step -> number of completions so far
        self.biz_step = None
        if mode == "random":
            r = random.Random(seed_for("biz", seed_key))
            if r.random() < P_BIZ:
                self.biz_step = r.choice(["reserve_inventory",
                                          "create_payment"])
        self.expects_abort = (mode == "biz_fail") or self.biz_step is not None

    # -- helpers ----------------------------------------------------------
    def _fire(self):
        self.n_faults += 1
        if not self.fired:
            self.fired, self.t_fault = True, self.w.t

    def _exec(self, step, svc, op, params, key):
        return self.w.execute(step, svc, op, params, key, self.w.t)

    def _ret(self, resp, dt):
        self.w.advance(dt)
        self.log.append(resp.status)
        return resp

    def _draw(self, step):
        """Policy-independent fault for the k-th request to ``step``."""
        k = self._req[step] = self._req.get(step, 0) + 1
        r = random.Random(seed_for("req", self.seed_key, step, k))
        latency = 0.5 + 1.5 * r.random()
        p = P_FAULT if self.p_fault is None else self.p_fault
        if r.random() >= p:             # same uniform for every p: faults at a
            return None, r, latency     # lower p are a subset of those at a higher p
        x, acc = r.random(), 0.0
        table = RANDOM_MIX if self.mix == "default" else UNIFORM_MIX
        for name, weight in table:
            acc += weight
            if x < acc:
                return name, r, latency
        return table[-1][0], r, latency

    # -- Transport interface ----------------------------------------------
    def send(self, step, svc, op, params, key=None):
        w = self.w
        self.stats["send"] += 1
        latency, rng, m = 1.0, w.rng, None

        if self.mode == "random":
            m, rng, latency = self._draw(step)
            if step == self.biz_step:
                self._fire()
                code = 409 if svc == "inventory" else 402
                return self._ret(Resp(code, {"error": "refused"}), latency)
        if (self.outage_until is not None and w.t < self.outage_until
                and svc == self.outage_svc):
            return self._ret(Resp(503, {"error": "unavailable"}), latency)

        if self.mode == "random":
            if m is None:
                return self._ret(self._exec(step, svc, op, params, key),
                                 latency)
        else:
            target = (not self.fired and step == self.step
                      and self.mode not in ("none", "crash_between"))
            if not target:
                return self._ret(self._exec(step, svc, op, params, key),
                                 latency)
            m = self.mode
        self._fire()

        if m == "timeout_pre":
            return self._ret(Resp(TIMEOUT), TIMEOUT_SECONDS)
        if m == "timeout_post":
            self._exec(step, svc, op, params, key)
            return self._ret(Resp(TIMEOUT), TIMEOUT_SECONDS)
        if m == "http500_pre":
            return self._ret(Resp(500, {"error": "internal"}), latency)
        if m == "http500_post":
            self._exec(step, svc, op, params, key)
            return self._ret(Resp(500, {"error": "internal"}), latency)
        if m in ("timeout_late", "timeout_late_tail"):
            delay = LATE_DELAY if m == "timeout_late" else math.exp(
                rng.uniform(math.log(TAIL_RANGE[0]), math.log(TAIL_RANGE[1])))
            w.schedule(delay, lambda at: w.execute(step, svc, op, params,
                                                   key, at))
            return self._ret(Resp(TIMEOUT), TIMEOUT_SECONDS)
        if m == "duplicate_delivery":
            first = self._exec(step, svc, op, params, key)
            self._exec(step, svc, op, params, key)
            return self._ret(first, latency)
        if m == "outage":
            span = (OUTAGE_SECONDS if self.outage_seconds is None
                    else self.outage_seconds)
            self.outage_until, self.outage_svc = w.t + span, svc
            return self._ret(Resp(503, {"error": "unavailable"}), latency)
        if m == "crash_after_commit":
            self._exec(step, svc, op, params, key)
            raise Crash("process died after the service committed")
        if m == "biz_fail":
            code = 409 if svc == "inventory" else 402
            return self._ret(Resp(code, {"error": "injected_refusal"}), latency)
        raise ValueError(m)

    def read(self, svc, key):
        self.stats["read"] += 1
        self.w.advance(0.5)
        if not self.w.readable[svc]:
            return Resp(UNSUPPORTED)
        body = self.w.lookup(svc, key)
        return Resp(200, body) if body else Resp(404)

    def sleep(self, seconds):
        self.stats["sleep"] += seconds
        self.w.advance(seconds)

    def now(self):
        return self.w.t

    def step_done(self, step):
        n = self._done[step] = self._done.get(step, 0) + 1
        if self.mode == "crash_between" and not self.fired \
                and step == self.step:
            self._fire()
            raise Crash("process died between steps")
        if self.mode == "random":
            r = random.Random(seed_for("crash", self.seed_key, step, n))
            if r.random() < P_CRASH_BETWEEN:
                self._fire()
                raise Crash("process died between steps")

    def restart(self):
        self.w.advance(RESTART_SECONDS)
