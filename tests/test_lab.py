"""Tests that lock the scientific assumptions of the simulator and the
guarantees of the protocol (LIMBO Propositions 1 and 2, adapted)."""
import pytest

from agentguard.coordinator import AgentGuardCoordinator
from agentguard.executor import (STEPS, GuardConfig, Resp, reconcile,
                                 run_guarded)
from lab.boundary import (ALL_STEP_MODES, OBSERVATION_PAIRS, Boundary,
                          Crash)
from lab.grader import grade
from lab.runner import run_episode, task_inputs
from lab.world import World, seed_for

STEP_NAMES = [s.name for s in STEPS]
ORDER = {"customer_id": 1, "product_id": 501, "quantity": 2}


def ep(policy, contract, mode, step, instance=0):
    return run_episode(policy, contract, mode, step, instance)


# ---------------------------------------------------------------- fault model
@pytest.mark.parametrize("pre,post", OBSERVATION_PAIRS)
def test_observation_equivalent_pairs_are_identical(pre, post):
    out = {}
    for mode in (pre, post):
        w = World(1, "native")
        tp = Boundary(w, mode, "create_order")
        r = tp.send("create_order", "order", "create", ORDER, "k")
        out[mode] = (r.status, r.body, w.t, len(w.effects))
    assert out[pre][:3] == out[post][:3]          # agent cannot tell apart
    assert out[pre][3] == 0 and out[post][3] == 1  # hidden outcome differs


def test_late_commit_lands_after_90_virtual_seconds():
    w = World(1, "native")
    tp = Boundary(w, "timeout_late", "create_order")
    r = tp.send("create_order", "order", "create", ORDER, "k")
    assert r.status == "timeout" and w.t == 30.0 and not w.effects
    assert tp.read("order", "k").status == 404     # verify sees nothing yet
    w.advance(61)
    assert len(w.effects) == 1 and w.effects[0]["t"] == pytest.approx(90.0)
    assert tp.read("order", "k").ok


def test_fault_fires_once_and_only_on_target_step():
    w = World(1, "native")
    tp = Boundary(w, "http500_post", "reserve_inventory")
    assert tp.send("create_order", "order", "create", ORDER, None).ok
    assert not tp.fired
    oid = w.effects[0]["id"]
    p = {"order_id": oid, "product_id": 501, "quantity": 2}
    assert tp.send("reserve_inventory", "inventory", "reserve", p, None).status == 500
    assert tp.fired and tp.send("reserve_inventory", "inventory", "reserve", p, None).ok


def test_read_lag_hides_recent_effects():
    w = World(1, "native")
    w.read_lag["order"] = 20.0
    w.execute("create_order", "order", "create", ORDER, "k", 0.0)
    assert w.lookup("order", "k") is None
    w.advance(21)
    assert w.lookup("order", "k") is not None


# --------------------------------------------------------- idempotency semantics
def test_key_replay_and_conflict_when_service_honors_keys():
    w = World(1, "keys")
    a = w.execute("create_order", "order", "create", ORDER, "k", 0)
    b = w.execute("create_order", "order", "create", ORDER, "k", 1)
    c = w.execute("create_order", "order", "create", {**ORDER, "quantity": 9}, "k", 2)
    assert a.body["created"] and not b.body["created"]
    assert a.body["order"]["order_id"] == b.body["order"]["order_id"]
    assert c.status == 409 and len(w.effects) == 1


def test_native_contract_only_payment_deduplicates():
    w = World(1, "native")
    for _ in range(2):
        w.execute("create_order", "order", "create", ORDER, "k", 0)
    assert len(w.effects) == 2                        # order ignores the key
    oid = w.effects[0]["id"]
    for _ in range(2):
        w.execute("create_payment", "payment", "charge",
                  {"order_id": oid, "amount": 5.0}, "kp", 0)
    assert len(w.effects) == 3                        # payment honours it


@pytest.mark.parametrize("contract,expected", [("native", 2), ("keys", 1)])
def test_duplicate_delivery_needs_keys(contract, expected):
    w = World(1, contract)
    tp = Boundary(w, "duplicate_delivery", "create_order")
    assert tp.send("create_order", "order", "create", ORDER, "k").ok
    assert len(w.effects) == expected


def test_reserve_requires_existing_order_dependency():
    w = World(1, "keys")
    r = w.execute("reserve_inventory", "inventory", "reserve",
                  {"order_id": "o404", "product_id": 501, "quantity": 1}, "k", 0)
    assert r.status == 404


# ------------------------------------------------------------------- grader
def _eff(step, op, i, target=None):
    svc = {
        "create_order": "order",
        "reserve_inventory": "inventory",
        "create_payment": "payment",
    }[step]
    return {"step": step, "svc": svc, "op": op, "id": i, "target": target}


def test_grader_counts_duplicates_even_when_compensated():
    effects = [_eff("create_order", "create", "o1"),
               _eff("create_order", "create", "o2"),
               _eff("create_order", "cancel", None, target="o2"),
               _eff("reserve_inventory", "reserve", "i1"),
               _eff("create_payment", "charge", "p1")]
    g = grade(effects)
    assert g["duplicates"] == 1 and g["residual_dup"] == 0
    assert g["ts"] and not g["eos"]


def test_grader_detects_residual_duplicate():
    effects = [_eff("create_order", "create", "o1"),
               _eff("create_order", "create", "o2"),
               _eff("reserve_inventory", "reserve", "i1"),
               _eff("create_payment", "charge", "p1")]
    assert grade(effects)["residual_dup"] == 1


def test_grader_abort_outcomes():
    clean = [_eff("create_order", "create", "o1"),
             _eff("create_order", "cancel", None, target="o1")]
    orphan = [_eff("create_order", "create", "o1")]
    assert grade(clean, expect_abort=True)["correct"]
    g = grade(orphan, expect_abort=True)
    assert not g["correct"] and g["orphan"]


# ----------------------------------------------------------------- determinism
def test_episodes_are_deterministic_and_paired():
    for policy in ("A", "B", "C"):
        a, b = ep(policy, "native", "timeout_late_tail", "create_order", 3), \
               ep(policy, "native", "timeout_late_tail", "create_order", 3)
        for k in a:
            if k != "wall_ms":
                assert a[k] == b[k], k
    seeds = {ep(p, "native", "timeout_post", "create_payment", 4)["seed"]
             for p in ("A", "B", "C")}
    assert len(seeds) == 1                       # same world for every policy
    assert seed_for("x", 1) == seed_for("x", 1) != seed_for("x", 2)
    assert task_inputs(5) == task_inputs(5)


# ------------------------------------------------- Propositions 1 and 2 (adapted)
def test_prop1_verify_only_fails_under_late_commit_without_keys():
    nowait = ep("C_nowait", "native", "timeout_late", "create_order")
    assert nowait["duplicates"] >= 1                 # read-back cannot see in-flight
    assert ep("C", "native", "timeout_late", "create_order")["eos"]   # wait Δ>delay
    assert ep("C_nowait", "keys", "timeout_late", "create_order")["eos"]
    # heavy tail: a fixed wait Δ=120 s cannot cover delays up to 2 h (Prop. 1)
    tails = [ep("C", "native", "timeout_late_tail", "create_order", i)
             for i in range(20)]
    assert any(t["duplicates"] >= 1 for t in tails)
    assert all(t["eos"] for t in tails if t["t_end"] and t["duplicates"] == 0)
    assert all(ep("C", "keys", "timeout_late_tail", "create_order", i)["eos"]
               for i in range(20))


@pytest.mark.parametrize("mode", ALL_STEP_MODES)
@pytest.mark.parametrize("step", STEP_NAMES)
def test_prop2_same_key_exactly_once_when_all_services_honor_keys(mode, step):
    for policy in ("B", "C", "C_nowait", "C_noverify"):
        r = ep(policy, "keys", mode, step)
        assert r["duplicates"] == 0 and r["eos"], (policy, mode, step, r)


# ------------------------------------------------- recovery, ledger, compensation
@pytest.mark.parametrize("contract", ["native", "keys"])
@pytest.mark.parametrize("mode", ["crash_after_commit", "crash_between"])
@pytest.mark.parametrize("step", STEP_NAMES)
def test_agentguard_recovers_from_crash_at_every_step(contract, mode, step):
    r = ep("C", contract, mode, step)
    assert r["fired"] and r["restarts"] == 1 and r["eos"], r


def test_ledger_survives_crash_and_reconcile_resolves_it():
    w = World(1, "native")
    tp = Boundary(w, "crash_after_commit", "create_order")
    wf = "wf-ledger"
    with pytest.raises(Crash):
        run_guarded(tp, AgentGuardCoordinator(), wf, task_inputs(0))
    coord = AgentGuardCoordinator()                    # "new process"
    pending = coord.ledger.get_unresolved_operations(wf)
    assert [p["step_name"] for p in pending] == ["create_order"]
    assert reconcile(tp, coord, wf) == ["create_order"]
    assert coord.ledger.get_unresolved_operations(wf) == []
    assert len(w.effects) == 1


@pytest.mark.parametrize("step,n_comp", [("reserve_inventory", 1),
                                         ("create_payment", 2)])
def test_compensation_gives_clean_abort(step, n_comp):
    r = ep("C", "native", "biz_fail", step)
    assert r["final_status"] == "aborted" and r["clean_abort"]
    assert r["n_comp"] == n_comp
    for policy in ("A", "B", "C_nocomp"):
        o = ep(policy, "native", "biz_fail", step)
        assert o["orphan"] and not o["correct"], policy


def test_compensation_is_idempotent_after_crash_during_abort():
    w = World(1, "native")
    tp = Boundary(w, "biz_fail", "create_payment")
    coord = AgentGuardCoordinator()
    first = run_guarded(tp, coord, "wf-abort", task_inputs(0))
    again = run_guarded(tp, AgentGuardCoordinator(), "wf-abort", task_inputs(0))
    assert first["status"] == again["status"] == "aborted"
    assert grade(w.effects, expect_abort=True)["n_comp"] == 2


# -------------------------------------------------------------------- overhead
@pytest.mark.parametrize("policy", ["A", "A6", "A_sdk", "B_ref", "B", "C", "C_retry",
                                    "C_nowait", "C_nocomp", "C_noverify",
                                    "C_norecon"])
@pytest.mark.parametrize("contract", ["native", "keys"])
def test_fault_free_run_is_correct_for_every_policy(policy, contract):
    r = ep(policy, contract, "none", None)
    assert r["eos"] and r["n_send"] == 3 and r["n_read"] == 0


def test_no_state_leakage_between_episodes():
    a = ep("C", "native", "crash_after_commit", "create_order", 1)
    b = ep("C", "native", "none", None, 1)
    assert b["eos"] and b["restarts"] == 0 and a["restarts"] == 1


def test_longer_retry_budget_fixes_outage_for_A_but_not_duplicates():
    short = ep("A", "keys", "outage", "reserve_inventory")
    long_ = ep("A6", "keys", "outage", "reserve_inventory")
    assert not short["ts"] and long_["ts"]            # budget, not design
    assert ep("A6", "keys", "timeout_post", "create_order")["duplicates"] >= 1


# ===================== additions: budgets, noread, random mode, sweep =========
import random as _random

import lab.boundary as _boundary
from agentguard.executor import Resp as _Resp
from lab.policies import c_config
from lab.world import seed_for as _seed_for


def test_retryable_4xx_is_ambiguous_not_a_refusal():
    for code in (408, 425, 429):
        assert _Resp(code).ambiguous and not _Resp(code).biz
    for code in (400, 404, 409, 422):
        assert _Resp(code).biz and not _Resp(code).ambiguous


@pytest.mark.parametrize("outage,expect_ts", [(400.0, True), (900.0, False)])
def test_equal_time_budget_for_a6_b_and_c(monkeypatch, outage, expect_ts):
    monkeypatch.setattr(_boundary, "OUTAGE_SECONDS", outage)
    for policy in ("A6", "B", "C"):
        r = ep(policy, "keys", "outage", "reserve_inventory")
        assert r["ts"] is expect_ts or r["ts"] == expect_ts, (policy, outage)


def test_noread_contract_guard_blocks_instead_of_duplicating():
    guard = ep("C", "native_noread", "timeout_post", "create_order")
    blind = ep("C_retry", "native_noread", "timeout_post", "create_order")
    assert guard["escalated"] and guard["duplicates"] == 0 and not guard["ts"]
    assert blind["ts"] and blind["duplicates"] >= 1
    # payment still has a read-back endpoint, so the guard can finish there
    assert ep("C", "native_noread", "timeout_post", "create_payment")["eos"]


def test_unresolved_is_escalated_without_compensation():
    w = World(1, "native_noread")
    tp = Boundary(w, "timeout_post", "create_order")
    r = run_guarded(tp, AgentGuardCoordinator(), "wf-esc", task_inputs(0))
    assert r["status"] == "unresolved" and r["reason"] == "unverifiable"
    assert grade(w.effects)["n_comp"] == 0


def test_random_fault_schedule_is_independent_of_the_policy():
    def schedule(seed_key):
        tp = Boundary(World(1, "native"), "random", None, seed_key=seed_key)
        return [tp._draw("create_order")[0] for _ in range(8)] + \
               [tp._draw("reserve_inventory")[0] for _ in range(8)]
    assert schedule(7) == schedule(7)
    assert schedule(7) != schedule(8)


def test_random_mode_has_real_variance_and_is_deterministic():
    rows = [ep("B", "native", "random", None, i) for i in range(40)]
    assert 0 < sum(r["eos"] for r in rows) < 40           # not constant
    again = ep("B", "native", "random", None, 5)
    for k, v in rows[5].items():
        if k != "wall_ms":
            assert again[k] == v, k


def test_random_business_refusal_is_persistent_and_compensated():
    inst = next(i for i in range(200)
                if Boundary(World(1, "keys"), "random", None, seed_key=i).biz_step)
    r = ep("C", "keys", "random", None, inst)
    assert r["expect_abort"] and r["clean_abort"] and r["correct"]
    assert not ep("B", "keys", "random", None, inst)["correct"]


def test_delta_sweep_policy_names_and_monotone_cost():
    assert c_config("C_d300").wait_delta == 300.0
    fast = ep("C_d0", "native", "timeout_pre", "create_order")
    slow = ep("C_d300", "native", "timeout_pre", "create_order")
    assert slow["recovery_time"] > fast["recovery_time"] + 250


def test_consistent_metric_separates_orphans_from_residual_dups():
    clean = [_eff("create_order", "create", "o1"),
             _eff("create_order", "cancel", None, target="o1")]
    orphan = [_eff("create_order", "create", "o1")]
    dup = [_eff("create_order", "create", "o1"), _eff("create_order", "create", "o2"),
           _eff("reserve_inventory", "reserve", "i1"),
           _eff("create_payment", "charge", "p1")]
    assert grade(clean)["consistent"]
    assert not grade(orphan)["consistent"]
    assert not grade(dup)["consistent"] and grade(dup)["ts"]


# ===================== stale (eventually consistent) read-back =================
from lab.world import STALE_RANGE


def test_stale_read_hides_effect_until_it_becomes_visible():
    w = World(3, "native_stale")
    w.execute("create_order", "order", "create", ORDER, "k", 0.0)
    visible_at = w.effects[0]["visible_at"]
    assert STALE_RANGE[0] <= visible_at <= STALE_RANGE[1]
    assert w.lookup("order", "k") is None
    w.advance(visible_at + 1)
    assert w.lookup("order", "k") is not None
    # payment stays strongly consistent
    oid = w.effects[0]["id"]
    w.execute("create_payment", "payment", "charge",
              {"order_id": oid, "amount": 5.0}, "kp", w.t)
    assert w.lookup("payment", "kp") is not None


def test_stale_lag_of_first_execution_is_policy_independent():
    lags = []
    for _ in range(2):
        w = World(11, "native_stale")
        w.execute("create_order", "order", "create", ORDER, None, 0.0)
        lags.append(w.effects[0]["visible_at"])
    assert lags[0] == lags[1]


def test_short_wait_is_fooled_by_stale_reads_longer_wait_helps_keys_fix_it():
    def dups(policy, contract):
        return sum(ep(policy, contract, "timeout_post", "create_order", i)
                   ["duplicates"] for i in range(40))
    nowait, mid, long_ = (dups("C_nowait", "native_stale"),
                          dups("C", "native_stale"),
                          dups("C_d3600", "native_stale"))
    assert nowait > mid >= long_ and nowait >= 10
    assert dups("C_nowait", "keys") == 0              # keys make re-send safe
