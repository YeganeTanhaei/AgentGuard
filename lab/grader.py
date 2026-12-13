"""Grader: reads ONLY the append-only effect log (ground truth)."""
from agentguard.executor import STEPS
from lab.world import FORWARD, COMP


# The step an effect belongs to is derived from what the SERVICE executed
# (service, operation), never from the label the policy attached to the call.
STEP_OF = {(s.svc, s.op): s.name for s in STEPS}


def grade(effects, expect_abort=False, steps=STEPS):
    names = [s.name for s in steps]
    fwd = {n: [e for e in effects
               if e["op"] in FORWARD
               and STEP_OF.get((e["svc"], e["op"])) == n] for n in names}
    undone = {e["target"] for e in effects if e["op"] in COMP}
    active = {n: [e for e in rows if e["id"] not in undone]
              for n, rows in fwd.items()}

    executions = {n: len(r) for n, r in fwd.items()}
    dup = sum(max(0, c - 1) for c in executions.values())        # incl. undone
    residual = sum(max(0, len(a) - 1) for a in active.values())  # still live
    ts = all(len(a) >= 1 for a in active.values())               # task success
    eos = ts and dup == 0                                        # exactly-once
    clean_abort = all(len(a) == 0 for a in active.values())
    orphan = (not ts) and (not clean_abort)    # half-done, nothing undone
    consistent = clean_abort or (ts and residual == 0)   # no orphan, no live dup
    correct = clean_abort if expect_abort else eos
    return {
        "duplicates": dup, "dup_flag": dup > 0, "residual_dup": residual,
        "ts": ts, "eos": eos, "clean_abort": clean_abort, "orphan": orphan,
        "consistent": consistent, "correct": correct,
        "n_fwd": sum(executions.values()),
        "n_comp": sum(1 for e in effects if e["op"] in COMP),
    }
