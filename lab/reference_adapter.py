"""Drives the REAL reference agent (reference-agent/durable_agent) through the
simulated service boundary. Used only to verify that ``policies.run_Bref``
behaves like the shipped DurableAgentLoop (tests/test_reference_equivalence.py).
"""
import sys
from pathlib import Path

from agentguard.executor import STEPS
from lab.boundary import Crash
from lab.policies import REF_PASSES, REF_PASS_DELAY

REF_ROOT = Path(__file__).resolve().parents[1] / "reference-agent"
if str(REF_ROOT) not in sys.path:
    sys.path.insert(0, str(REF_ROOT))


class _Kill(BaseException):
    """Process death: must not be swallowed by the loop's `except Exception`."""


def make_runner(state_dir):
    """Returns a policy_runner for lab.runner.run_episode."""
    from durable_agent.loop import DurableAgentLoop, Step

    state_dir = Path(state_dir)

    def runner(tp, workflow_id, inputs, store, make_coordinator):
        ckpt = state_dir / f"{workflow_id}.ckpt.jsonl"
        idem = state_dir / f"{workflow_id}.idem.jsonl"
        loop = DurableAgentLoop(run_id=workflow_id, checkpoint_path=ckpt,
                                idempotency_path=idem)
        # a restarted process rebuilds its data-flow from the checkpoint log
        ctx = dict(inputs)
        for cp in loop.get_checkpoints():
            if cp.status == "success":
                ctx[STEPS[cp.step].name] = cp.outcome

        def make_tool(index):
            step = STEPS[index]

            def tool(arguments, token):
                try:
                    params = step.build(ctx)
                except KeyError as error:
                    raise RuntimeError("missing input of earlier step") from error
                try:
                    resp = tp.send(step.name, step.svc, step.op, params, None)
                except Crash:
                    raise _Kill()
                if not resp.ok:
                    raise RuntimeError(f"tool failed: {resp.status}")
                ctx[step.name] = resp.body
                return resp.body
            return tool

        original_append = loop.checkpoint_log.append

        def append(checkpoint):
            original_append(checkpoint)
            if checkpoint.status == "success":
                try:
                    tp.step_done(STEPS[checkpoint.step].name)
                except Crash:
                    raise _Kill()
        loop.checkpoint_log.append = append

        for index, step in enumerate(STEPS):
            loop.register_tool(step.name, make_tool(index))
            loop.add_step(Step(index, step.name, step.name,
                               {"workflow": workflow_id, "step": step.name,
                                **inputs}))
        try:
            for p in range(REF_PASSES):
                loop.execute()
                done = {cp.step for cp in loop.get_checkpoints()
                        if cp.status == "success"}
                if len(done) == len(STEPS):
                    return {"status": "completed"}
                if p < REF_PASSES - 1:
                    tp.sleep(REF_PASS_DELAY[p])
        except _Kill:
            raise Crash("process died")
        finally:
            loop.close()
        return {"status": "unresolved", "failed_step": "reference_loop"}

    return runner
