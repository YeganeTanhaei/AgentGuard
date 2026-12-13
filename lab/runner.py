"""Episode runner and the three experiments.

E1  deterministic fault matrix: one fault, fired once, on a chosen step.
    Outcomes are (almost) deterministic, so no confidence intervals.
E2  stochastic mix: every request may fail (random type, random delay),
    persistent business refusals, random crashes. 500 independent instances,
    paired across policies (same fault schedule per (instance, step, k)).
E3  wait-Δ sweep for AgentGuard on the E2 workload.
"""
import argparse
import csv
import os
import random
import tempfile
import time
from pathlib import Path

from agentguard.coordinator import AgentGuardCoordinator
from agentguard.executor import STEPS
from database import database
import lab.boundary as boundary_module
from lab.boundary import (ALL_STEP_MODES, STEP2_3_MODES, Boundary, Crash)
from lab.grader import grade
from lab.policies import POLICIES, SWEEP_DELTAS, is_c, run_policy
from lab.world import CONTRACTS, World, seed_for

MAX_RESTARTS = {"random": 6}
DEFAULT_RESTARTS = 2
STEP_NAMES = tuple(s.name for s in STEPS)


def task_inputs(instance):
    r = random.Random(seed_for("task", instance))
    return {"customer_id": 1000 + instance, "product_id": 501,
            "quantity": r.randint(1, 5),
            "amount": float(r.choice([100, 250, 500, 1000]))}


def _reset_ledger():
    with database.get_connection() as db:
        db.execute("DELETE FROM operations")
        db.execute("DELETE FROM checkpoints")


def run_episode(policy, contract, mode, step, instance, policy_runner=None,
                p_fault=None, mix="default", outage_seconds=None):
    """Returns one result row (dict). Needs AGENTGUARD_DB set for C-policies.

    ``policy_runner(tp, workflow_id, inputs, store, make_coordinator)`` replaces
    the registered implementation (used to drive the real reference agent).
    """
    seed = seed_for(mode, step, instance)
    world = World(seed, contract)
    tp = Boundary(world, mode, step, seed_key=instance, p_fault=p_fault,
                  mix=mix, outage_seconds=outage_seconds)
    inputs = task_inputs(instance)
    workflow_id = f"wf-{instance}-{mode}-{step}"
    store = {}                                   # B's durable checkpoints
    uses_ledger = is_c(policy)
    if uses_ledger:
        _reset_ledger()
    conns_before = database.STATS["connections"]
    wall = time.perf_counter()
    limit = MAX_RESTARTS.get(mode, DEFAULT_RESTARTS)

    restarts, result = 0, None
    while True:
        try:
            result = (policy_runner or
                      (lambda *a: run_policy(policy, *a)))(
                tp, workflow_id, inputs, store, AgentGuardCoordinator)
            break
        except Crash:
            restarts += 1
            tp.restart()
            if restarts > limit:
                result = {"status": "unresolved", "failed_step": "restart_limit",
                          "reason": "restart_limit"}
                break

    t_end = world.t                       # what the agent experienced
    world.finish()                        # in-flight requests land afterwards
    g = grade(world.effects, expect_abort=tp.expects_abort)
    wall_ms = (time.perf_counter() - wall) * 1000
    fired = tp.fired
    return {
        "policy": policy, "contract": contract, "mode": mode,
        "step": step or "-", "instance": instance, "seed": seed,
        "p_fault": boundary_module.P_FAULT if p_fault is None else p_fault,
        "mix": mix,
        "outage_s": (boundary_module.OUTAGE_SECONDS if outage_seconds is None
                     else outage_seconds),
        "fired": fired, "n_faults": tp.n_faults, "restarts": restarts,
        "expect_abort": tp.expects_abort,
        "final_status": result["status"],
        "escalated": result["status"] == "unresolved",
        **g,
        "recovered": bool(fired and g["correct"]),
        "recovery_time": round(t_end - tp.t_fault, 2) if fired else "",
        "t_end": round(t_end, 2),
        "n_send": tp.stats["send"], "n_read": tp.stats["read"],
        "sleep_s": round(tp.stats["sleep"], 1),
        "ledger_conns": (database.STATS["connections"] - conns_before)
        if uses_ledger else 0,
        "wall_ms": round(wall_ms, 2),
    }


def e1_cells():
    yield ("none", None)
    for mode in ALL_STEP_MODES:
        for step in STEP_NAMES:
            yield (mode, step)
    for mode in STEP2_3_MODES:
        for step in STEP_NAMES[1:]:
            yield (mode, step)


def _setup_db():
    tmp = tempfile.mkdtemp(prefix="agentguard_lab_",
                           dir="/dev/shm" if os.path.isdir("/dev/shm") else None)
    os.environ["AGENTGUARD_DB"] = os.path.join(tmp, "ledger.db")
    database.initialize_database()


def _write(rows, out_csv):
    out_csv = Path(out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run_e1(out_csv, instances=20, policies=POLICIES, contracts=CONTRACTS):
    _setup_db()
    rows = [run_episode(p, c, mode, step, i)
            for c in contracts for mode, step in e1_cells()
            for i in range(instances) for p in policies]
    _write(rows, out_csv)
    return rows


def run_e2(out_csv, instances=500, policies=POLICIES, contracts=CONTRACTS):
    _setup_db()
    rows = [run_episode(p, c, "random", None, i)
            for c in contracts for i in range(instances) for p in policies]
    _write(rows, out_csv)
    return rows


def run_e3(out_csv, instances=500):
    _setup_db()
    policies = [f"C_d{d}" for d in SWEEP_DELTAS]
    rows = [run_episode(p, c, "random", None, i)
            for c in ("native", "native_stale", "keys")
            for i in range(instances)
            for p in policies]
    _write(rows, out_csv)
    return rows


E5_POLICIES = ("A6", "B_ref", "B", "C")
E5_CONTRACTS = ("native", "native_stale", "keys")
E5_SCENARIOS = (                 # (label, p_fault, mix, outage_seconds)
    ("p=0.02", 0.02, "default", None), ("p=0.05", 0.05, "default", None),
    ("p=0.10", 0.10, "default", None), ("p=0.25", 0.25, "default", None),
    ("p=0.50", 0.50, "default", None),
    ("mix=uniform", 0.25, "uniform", None),
    ("outage=300s", 0.25, "default", 300.0),
    ("outage=900s", 0.25, "default", 900.0),
)


def run_e5(out_csv, instances=300, policies=E5_POLICIES,
           contracts=E5_CONTRACTS, scenarios=E5_SCENARIOS):
    """Severity / robustness sweep of the E2 workload (M-01, M-02).

    The uniform draw behind every request fault does not depend on p, so the
    faults of a lower p are a subset of those of a higher p (common random
    numbers across the sweep).
    """
    _setup_db()
    rows = []
    for label, p, mix, outage in scenarios:
        for c in contracts:
            for i in range(instances):
                for pol in policies:
                    row = run_episode(pol, c, "random", None, i, p_fault=p,
                                      mix=mix, outage_seconds=outage)
                    row["scenario"] = label
                    rows.append(row)
    _write(rows, out_csv)
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--experiment", default="all",
                    choices=["e1", "e2", "e3", "e5", "all"])
    ap.add_argument("--e1-instances", type=int, default=20)
    ap.add_argument("--instances", type=int, default=500,
                    help="instances for E2/E3")
    ap.add_argument("--out-dir", default="results")
    a = ap.parse_args()
    out = Path(a.out_dir)
    for name, fn, kw in (
            ("e1", run_e1, {"instances": a.e1_instances}),
            ("e2", run_e2, {"instances": a.instances}),
            ("e3", run_e3, {"instances": a.instances}),
            ("e5", run_e5, {"instances": min(a.instances, 300)})):
        if a.experiment in (name, "all"):
            t0 = time.time()
            path = out / {"e1": "e1_matrix.csv", "e2": "e2_random.csv",
                          "e3": "e3_delta_sweep.csv",
                          "e5": "e5_sweep.csv"}[name]
            rows = fn(path, **kw)
            print(f"{name}: {len(rows)} episodes in {time.time()-t0:.1f}s -> {path}")
