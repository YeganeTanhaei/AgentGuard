"""
Independent protocol-level reconstruction of:
"Verified Tool Calls Improve LLM Agent Reliability Under Non-Atomic Failures"
(arXiv:2608.02645).

IMPORTANT:
- This is NOT the authors' original implementation (no official code/data release
  was identified during preparation).
- It reconstructs the paper's simulator protocol and policies from the paper.
- It does not call Gemini/LangGraph. It isolates the tool-execution layer so
  policies can be compared with matched fault seeds.
- Partial-success retries are modeled as resumable/idempotent operations.
  This explicit simulator assumption must be disclosed in any report.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

FAULTS = ("timeout", "delayed_visibility", "partial_success", "conflict")
LEVELS = {
    "low":    {"timeout": 0.05, "delayed_visibility": 0.05, "partial_success": 0.03, "conflict": 0.02},
    "medium": {"timeout": 0.20, "delayed_visibility": 0.15, "partial_success": 0.10, "conflict": 0.05},
    "high":   {"timeout": 0.35, "delayed_visibility": 0.25, "partial_success": 0.15, "conflict": 0.10},
}
BASE_SEED = 42
EPISODES = 25
MAX_RETRIES = 1

TASKS = {
    "activate_customer": [
        ("create_customer", ("customer_exists",)),
        ("activate_customer", ("customer_active", "activated_at")),
        ("send_welcome", ("welcome_message",)),
    ],
    "record_invoice": [
        ("update_invoice", ("invoice_row", "invoice_amount")),
        ("create_invoice_record", ("invoice_record",)),
        ("record_invoice_status", ("record_status",)),
    ],
}

@dataclass
class World:
    state: set = field(default_factory=set)
    welcome_messages: int = 0
    duplicate_actions: int = 0
    action_effects: Dict[str, int] = field(default_factory=dict)
    delayed_reads: Dict[str, int] = field(default_factory=dict)

    def complete(self, task: str) -> bool:
        if task == "activate_customer":
            return {"customer_exists", "customer_active", "activated_at", "welcome_message"} <= self.state and self.welcome_messages == 1
        return {"invoice_row", "invoice_amount", "invoice_record", "record_status"} <= self.state

    def action_complete(self, effects) -> bool:
        return set(effects) <= self.state

    def apply(self, action: str, effects, fault: Optional[str], key: str, dedupe: bool):
        # Idempotency is enforced at the simulated tool boundary for wrapped policies.
        if dedupe and key in self.action_effects:
            return "success"
        if fault == "conflict":
            return "definitive_failure"

        if fault == "partial_success":
            # Explicit reconstruction assumption: one sub-effect commits, and a
            # same-key replay resumes the missing sub-effects rather than duplicating.
            if effects:
                self.state.add(effects[0])
            self.action_effects[key] = 1
            return "ambiguous"

        # Full effect is committed before the response is produced. Count a
        # repeated side effect for every task action, not only welcome messages.
        repeated = any(effect in self.state for effect in effects)
        for effect in effects:
            self.state.add(effect)
        if action == "send_welcome":
            self.welcome_messages += 1
            repeated = repeated or self.welcome_messages > 1
        if repeated:
            self.duplicate_actions += 1
        self.action_effects[key] = self.action_effects.get(key, 0) + 1

        if fault == "timeout":
            return "ambiguous"
        if fault == "delayed_visibility":
            self.delayed_reads[key] = 1
            return "ambiguous"
        return "success"

    def resume_partial(self, effects, key):
        # Complete missing pieces on idempotent replay. Does not repeat existing effects.
        for effect in effects:
            self.state.add(effect)
        self.action_effects[key] = 2
        return "success"

    def verify(self, effects, key):
        if self.delayed_reads.get(key, 0) > 0:
            self.delayed_reads[key] -= 1
            return "unknown"
        return "true" if self.action_complete(effects) else "false"


def draw_fault(rng: random.Random, probs):
    x = rng.random()
    cumulative = 0.0
    for name in FAULTS:
        cumulative += probs[name]
        if x < cumulative:
            return name
    return None


def run_action(world: World, action: str, effects, fault, policy: str, key: str):
    dedupe = policy != "retry_only"
    first = world.apply(action, effects, fault, key, dedupe=dedupe)
    attempts = 1
    verifies = 0
    status = first

    if first == "success":
        return status, attempts, verifies
    if first == "definitive_failure":
        return status, attempts, verifies

    if policy == "retry_only":
        attempts += 1
        # A retry-only caller does not verify and does not use idempotency keys.
        # If first attempt committed, this creates a repeated side effect.
        if fault == "partial_success":
            world.resume_partial(effects, key + ":retry")
            status = "success"
        else:
            retry_fault = None
            status = world.apply(action, effects, retry_fault, key + ":retry", dedupe=False)
        return status, attempts, verifies

    # Verification-only and verify-before-retry both check the postcondition.
    verifies += 1
    result = world.verify(effects, key)

    if result == "unknown":
        # Bounded polling: check the postcondition once more.
        verifies += 1
        result = world.verify(effects, key)

    if result == "true":
        return "success", attempts, verifies

    if result == "unknown":
        return "unresolved", attempts, verifies

    if policy == "verification_only":
        return "failure", attempts, verifies

    # Verify-before-retry: retry only when the verifier says False.
    if attempts <= MAX_RETRIES:
        attempts += 1
        if fault == "partial_success":
            status = world.resume_partial(effects, key)
        else:
            status = world.apply(action, effects, None, key, dedupe=True)
    return status, attempts, verifies


def run_episode(task: str, level: str, policy: str, seed: int, ablation=False):
    rng = random.Random(seed)
    world = World()
    probs = LEVELS[level]
    total_attempts = total_verifications = 0
    fault_counts = {f: 0 for f in FAULTS}
    unresolved = 0

    for idx, (action, effects) in enumerate(TASKS[task]):
        fault = draw_fault(rng, probs)
        if fault:
            fault_counts[fault] += 1
        key = f"{seed}:{task}:{idx}:{action}"
        status, attempts, verifies = run_action(world, action, effects, fault, policy, key)
        total_attempts += attempts
        total_verifications += verifies
        if status == "unresolved":
            unresolved += 1
            break
        if status != "success":
            break

    return {
        "task": task, "fault_level": level, "policy": policy, "seed": seed,
        "success": int(world.complete(task)),
        "duplicate": int(world.duplicate_actions > 0),
        "duplicate_actions": world.duplicate_actions,
        "tool_attempts": total_attempts,
        "verifications": total_verifications,
        "unresolved": unresolved,
        **{f"fault_{k}": v for k, v in fault_counts.items()},
    }


def wilson(successes: int, n: int, z: float = 1.96):
    if n == 0:
        return (0.0, 0.0)
    p = successes / n
    den = 1 + z*z/n
    center = (p + z*z/(2*n)) / den
    margin = z * ((p*(1-p)/n + z*z/(4*n*n)) ** 0.5) / den
    return max(0.0, center-margin), min(1.0, center+margin)


def summarize(rows):
    groups = {}
    for r in rows:
        k = (r["task"], r["fault_level"], r["policy"])
        groups.setdefault(k, []).append(r)
    out = []
    for (task, level, policy), items in sorted(groups.items()):
        n = len(items)
        succ = sum(x["success"] for x in items)
        dup = sum(x["duplicate"] for x in items)
        lo, hi = wilson(succ, n)
        dlo, dhi = wilson(dup, n)
        out.append({
            "task": task, "fault_level": level, "policy": policy, "n": n,
            "success_rate": succ/n, "success_wilson_low": lo, "success_wilson_high": hi,
            "duplicate_rate": dup/n, "duplicate_wilson_low": dlo, "duplicate_wilson_high": dhi,
            "mean_tool_attempts": statistics.mean(x["tool_attempts"] for x in items),
            "mean_verifications": statistics.mean(x["verifications"] for x in items),
            "unresolved_rate": sum(x["unresolved"] > 0 for x in items)/n,
        })
    return out


def write_csv(path: Path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description="Protocol-level reconstruction of arXiv:2608.02645")
    parser.add_argument("--out", default="results/verified_tool_calls")
    parser.add_argument("--episodes", type=int, default=EPISODES)
    parser.add_argument("--seed", type=int, default=BASE_SEED)
    parser.add_argument("--ablation-only", action="store_true")
    args = parser.parse_args()
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    main_rows = []
    if not args.ablation_only:
        for task in TASKS:
            for level in LEVELS:
                for policy in ("retry_only", "verify_before_retry"):
                    for i in range(args.episodes):
                        seed = args.seed + i
                        main_rows.append(run_episode(task, level, policy, seed))
        write_csv(outdir / "main_episodes.csv", main_rows)
        write_csv(outdir / "main_summary.csv", summarize(main_rows))

    # Paper's ablation is separate: activate_customer, medium fault, 3 methods.
    ablation_rows = []
    for policy in ("retry_only", "verification_only", "verify_before_retry"):
        for i in range(args.episodes):
            ablation_rows.append(run_episode("activate_customer", "medium", policy, args.seed + i))
    write_csv(outdir / "ablation_episodes.csv", ablation_rows)
    write_csv(outdir / "ablation_summary.csv", summarize(ablation_rows))

    metadata = {
        "paper": "Verified Tool Calls Improve LLM Agent Reliability Under Non-Atomic Failures",
        "arxiv": "2608.02645v1",
        "episodes_per_cell": args.episodes,
        "base_seed": args.seed,
        "fault_probabilities": LEVELS,
        "tasks": list(TASKS),
        "main_comparison_runs": len(main_rows),
        "ablation_runs": len(ablation_rows),
        "max_retries_per_logical_operation": MAX_RETRIES,
        "implementation_note": "Independent protocol-level reconstruction; not authors' code. No Gemini/LangGraph agent is run.",
        "partial_success_assumption": "Same-key replay resumes missing sub-effects in the simulator; validate this assumption against the paper's intended tool semantics.",
        "delayed_visibility_assumption": "First verification read returns Unknown; no retry is issued on Unknown.",
    }
    (outdir / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"Main episodes: {len(main_rows)}")
    print(f"Ablation episodes: {len(ablation_rows)}")
    print(f"Outputs: {outdir.resolve()}")


if __name__ == "__main__":
    main()
