"""policy B_ref (lab.policies.run_Bref) must behave like the REAL reference
agent (reference-agent/durable_agent.loop.DurableAgentLoop) on the same
faults. Skipped when duckdb (a dependency of the reference agent) is missing."""
import tempfile

import pytest

pytest.importorskip("duckdb")

from lab.boundary import ALL_STEP_MODES                     # noqa: E402
from lab.reference_adapter import make_runner               # noqa: E402
from lab.runner import STEP_NAMES, run_episode              # noqa: E402

FIELDS = ["n_send", "duplicates", "ts", "eos", "clean_abort", "orphan",
          "n_fwd", "t_end", "restarts", "final_status"]
CASES = ([("none", None)]
         + [(m, s) for m in ALL_STEP_MODES for s in STEP_NAMES]
         + [("biz_fail", s) for s in STEP_NAMES[1:]])


def both(contract, mode, step, instance):
    emu = run_episode("B_ref", contract, mode, step, instance)
    real = run_episode("B_ref", contract, mode, step, instance,
                       policy_runner=make_runner(tempfile.mkdtemp()))
    return emu, real


@pytest.mark.parametrize("contract", ["native", "keys", "native_stale"])
@pytest.mark.parametrize("mode,step", CASES)
def test_emulation_matches_real_reference_loop(contract, mode, step):
    emu, real = both(contract, mode, step, 0)
    assert {f: emu[f] for f in FIELDS} == {f: real[f] for f in FIELDS}


def test_emulation_matches_real_loop_under_random_faults():
    for contract in ("native", "keys"):
        for instance in range(25):
            emu, real = both(contract, "random", None, instance)
            assert {f: emu[f] for f in FIELDS} == {f: real[f] for f in FIELDS}, \
                (contract, instance)


def test_reference_quirks_documented():
    """Facts about the shipped reference agent that the report must state."""
    # (1) the idempotency key never reaches the service -> keys contract
    #     does not protect it from a lost acknowledgement
    emu, _ = both("keys", "timeout_post", "create_order", 0)
    assert emu["duplicates"] >= 1
    # (2) a failed step is not retried once a later step has succeeded
    emu, real = both("native", "timeout_pre", "reserve_inventory", 0)
    assert not emu["ts"] and emu["orphan"] and not real["ts"]
    ours = run_episode("B", "native", "timeout_pre", "reserve_inventory", 0)
    assert ours["ts"]
