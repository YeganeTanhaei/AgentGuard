"""M-06 (grader trust), M-07 (overhead), M-01/M-02 (severity sweeps)."""
import pandas as pd
import pytest

from lab.boundary import UNIFORM_MIX, RANDOM_MIX, Boundary
from lab.grader import grade
from lab.runner import E5_SCENARIOS, run_e5, run_episode
from lab.world import World

P = {"customer_id": 1, "product_id": 501, "quantity": 1}


# ------------------------------------------------------------------ M-06
def test_grader_derives_the_step_from_the_service_not_from_the_policy_label():
    honest, mislabelled = World(1, "keys"), World(1, "keys")
    for w, label in ((honest, "create_order"), (mislabelled, "reserve_inventory")):
        w.execute("create_order", "order", "create", P, None, 0.0)
        w.execute(label, "order", "create", P, None, 1.0)   # 2nd label may lie
    assert grade(honest.effects)["duplicates"] == 1
    assert grade(mislabelled.effects)["duplicates"] == 1     # label is ignored


# ------------------------------------------------------------------ M-01
def test_sweep_parameters_override_module_defaults():
    def share(p):
        tp = Boundary(World(1), "random", None, seed_key=3, p_fault=p)
        hits = [tp._draw("create_order")[0] is not None for _ in range(400)]
        return sum(hits) / 400
    assert share(0.0) == 0.0 and share(1.0) == 1.0
    assert 0.04 < share(0.1) < 0.18
    assert 0.40 < share(0.5) < 0.60
    # and the episode runner passes the value through
    assert run_episode("B", "keys", "random", None, 0, p_fault=0.0)["p_fault"] == 0.0


def test_faults_at_a_lower_p_are_a_subset_of_those_at_a_higher_p():
    def faulty_requests(p, instance):
        tp = Boundary(World(1), "random", None, seed_key=instance, p_fault=p)
        return {(s, k) for s in ("create_order", "reserve_inventory")
                for k in range(1, 9)
                if (tp.__setattr__("_req", {s: k - 1}) or tp._draw(s))[0]}
    for instance in range(10):
        assert faulty_requests(0.1, instance) <= faulty_requests(0.5, instance)


def test_uniform_mix_is_a_proper_distribution_over_the_same_fault_types():
    assert [n for n, _ in UNIFORM_MIX] == [n for n, _ in RANDOM_MIX]
    assert sum(w for _, w in UNIFORM_MIX) == pytest.approx(1.0)


def test_outage_window_is_configurable_per_episode():
    short = run_episode("B", "keys", "random", None, 0, outage_seconds=60.0)
    assert short["outage_s"] == 60.0
    long_ = run_episode("B", "keys", "random", None, 0, outage_seconds=900.0)
    assert long_["outage_s"] == 900.0 and long_["p_fault"] == 0.25


def test_e5_is_deterministic_and_tags_each_row_with_its_scenario(tmp_path):
    scen = E5_SCENARIOS[:2] + E5_SCENARIOS[-1:]
    a = run_e5(tmp_path / "a.csv", instances=3, contracts=("native", "keys"),
               scenarios=scen)
    b = run_e5(tmp_path / "b.csv", instances=3, contracts=("native", "keys"),
               scenarios=scen)
    ra = pd.read_csv(tmp_path / "a.csv").drop(columns=["wall_ms"])
    rb = pd.read_csv(tmp_path / "b.csv").drop(columns=["wall_ms"])
    assert ra.equals(rb)
    assert set(ra.scenario) == {s[0] for s in scen}
    assert len(a) == 3 * 2 * 3 * 4


# ------------------------------------------------------------------ M-07
def test_overhead_table_reports_ledger_cost_and_latency_scaling():
    from lab.analyze import overhead_table
    rows = [run_episode(p, "native", "random", None, i)
            for p in ("A6", "B", "C") for i in range(10)]
    t = overhead_table(pd.DataFrame(rows), "native", ["A6", "B", "C"]).set_index("policy")
    assert t.loc["C", "ledger connections"] > 10 > t.loc["B", "ledger connections"] == 0
    assert t.loc["C", "+ledger @20ms (s)"] == pytest.approx(
        t.loc["C", "ledger connections"] * 0.020, abs=1e-3)
