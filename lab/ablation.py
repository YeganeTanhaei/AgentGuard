
"""Small, isolated experiments for Verification and Reconciliation.

Does not modify or overwrite E1, E2, or E3 result files.
"""

import argparse
from pathlib import Path

from lab.runner import _setup_db, _write, run_episode


CASES = (
    {
        "ablation": "verification",
        "contract": "native",
        "mode": "timeout_post",
        "step": "create_order",
        "policies": ("C", "C_noverify_recon"),
    },
    {
        "ablation": "reconciliation",
        "contract": "native",
        "mode": "crash_after_commit",
        "step": "create_order",
        "policies": (
            "C_noverify_recon",
            "C_noverify_norecon",
        ),
    },
)


def run_ablations(out_csv, instances=100):
    _setup_db()

    rows = []

    for case in CASES:
        for instance in range(instances):
            for policy in case["policies"]:
                row = run_episode(
                    policy=policy,
                    contract=case["contract"],
                    mode=case["mode"],
                    step=case["step"],
                    instance=instance,
                )
                row["ablation"] = case["ablation"]
                rows.append(row)

    _write(rows, out_csv)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--instances", type=int, default=100)
    parser.add_argument(
        "--out",
        default="results/ablation_recovery.csv",
    )
    args = parser.parse_args()

    rows = run_ablations(args.out, args.instances)

    print(
        f"Ablations: {len(rows)} episodes "
        f"-> {Path(args.out)}"
    )
