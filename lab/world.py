"""Deterministic simulated world: three services, a virtual clock, and an
append-only effect log that is the ground truth for the grader.

Contracts (LIMBO terminology):
  native  - only the payment service deduplicates on the idempotency key;
            order and inventory accept the key as metadata but execute every
            request (like many real tool APIs).
  keys    - all three services deduplicate on the key ("keys-everywhere").
  native_noread - like native, but order and inventory have no read-back
            endpoint at all (LIMBO: "endpoint without read-back"); only the
            payment service can be queried by key.
  native_stale - like native, but read-back of order/inventory is eventually
            consistent: an effect becomes visible only after a lag drawn
            log-uniformly from STALE_RANGE seconds (payment is strongly
            consistent). The lag of the n-th execution of a step depends only
            on (world seed, step, n), so every policy sees the same lags.
"""
import hashlib
import heapq
import math
import random

from agentguard.executor import Resp

FORWARD = ("create", "reserve", "charge")
COMP = ("cancel", "release")
KIND = {"order": ("order", "order_id"),
        "inventory": ("reservation", "reservation_id"),
        "payment": ("payment", "payment_id")}


CONTRACTS = ("native", "keys", "native_noread", "native_stale")
STALE_RANGE = (5.0, 600.0)


def seed_for(*parts):
    """Stable seed (Python's hash() is salted per process)."""
    digest = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
    return int(digest[:8], 16)


class World:
    def __init__(self, seed, contract="native", stock=100):
        assert contract in CONTRACTS, contract
        self.seed = seed
        self.rng = random.Random(seed)
        self.t = 0.0
        self.contract = contract
        self.effects = []            # append-only: one row per real execution
        self.records = {}            # id -> {svc, active, params}
        self.keys = {}               # (svc, key) -> (params, body)
        self.stock = stock
        self.honors = {"order": contract == "keys",
                       "inventory": contract == "keys",
                       "payment": True}
        self.readable = {"order": contract != "native_noread",
                         "inventory": contract != "native_noread",
                         "payment": True}
        self.read_lag = {"order": 0.0, "inventory": 0.0, "payment": 0.0}
        self._heap, self._seq, self._n = [], 0, 0

    # -- virtual clock ----------------------------------------------------
    def schedule(self, delay, fn):
        self._seq += 1
        heapq.heappush(self._heap, (self.t + delay, self._seq, fn))

    def _flush(self, upto):
        while self._heap and self._heap[0][0] <= upto:
            at, _, fn = heapq.heappop(self._heap)
            fn(at)

    def advance(self, dt):
        self.t += dt
        self._flush(self.t)

    def finish(self):
        """Episode over: requests still in flight are delivered."""
        self._flush(math.inf)

    # -- service semantics ------------------------------------------------
    def _stale_lag(self, step, svc):
        if self.contract != "native_stale" or svc == "payment":
            return 0.0
        n = sum(1 for e in self.effects
                if e["step"] == step and e["op"] in FORWARD)
        r = random.Random(seed_for("lag", self.seed, step, n))
        return math.exp(r.uniform(math.log(STALE_RANGE[0]),
                                  math.log(STALE_RANGE[1])))

    def _commit(self, step, svc, op, params, key, at):
        self._n += 1
        rid = f"{svc[0]}{self._n}"
        kind, id_field = KIND[svc]
        rec = {id_field: rid, "idempotency_key": key, **params,
               "status": "active"}
        self.records[rid] = {"svc": svc, "active": True, "params": params}
        body = {"created": True, kind: rec}
        self.effects.append({"t": at, "step": step, "svc": svc, "op": op,
                             "params": params, "key": key, "id": rid,
                             "target": None, "body": body,
                             "visible_at": at + self._stale_lag(step, svc)})
        if key is not None and self.honors[svc]:
            self.keys[(svc, key)] = (params, body)
        return Resp(200, body)

    def execute(self, step, svc, op, params, key, at):
        if op in FORWARD and key is not None and self.honors[svc]:
            hit = self.keys.get((svc, key))
            if hit:
                stored_params, body = hit
                if stored_params != params:
                    return Resp(409, {"error": "idempotency_conflict"})
                return Resp(200, {**body, "created": False})

        if op == "create":
            return self._commit(step, svc, op, params, key, at)

        if op in ("reserve", "charge"):
            order = self.records.get(params["order_id"])
            if not order or order["svc"] != "order" or not order["active"]:
                return Resp(404, {"error": "order_not_found"})
            if op == "reserve":
                if self.stock < params["quantity"]:
                    return Resp(409, {"error": "insufficient_stock"})
                self.stock -= params["quantity"]
            return self._commit(step, svc, op, params, key, at)

        if op in COMP:                # naturally idempotent compensations
            target = params["order_id"] if op == "cancel" \
                else params["reservation_id"]
            rec = self.records.get(target)
            if not rec:
                return Resp(404, {"error": "not_found"})
            if rec["active"]:
                rec["active"] = False
                if op == "release":
                    self.stock += rec["params"]["quantity"]
                self.effects.append({"t": at, "step": step, "svc": svc,
                                     "op": op, "params": params, "key": key,
                                     "id": None, "target": target,
                                     "body": {}})
            return Resp(200, {"compensated": True})
        raise ValueError(op)

    def lookup(self, svc, key):
        """Read-back by idempotency key (what GET .../by-key returns)."""
        visible_until = self.t - self.read_lag[svc]
        for e in self.effects:
            if (e["svc"] == svc and e["op"] in FORWARD and e["key"] == key
                    and e["t"] <= visible_until
                    and e.get("visible_at", e["t"]) <= self.t):
                return {**e["body"], "created": False}
        return None
