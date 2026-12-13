"""Tables and figures for the report (summary.md, fig_*.png).

E1: deterministic matrix  -> plain fractions, no CIs (no sampling variance).
E2: stochastic mix        -> Wilson CIs, paired exact sign tests, time-to-TS
                             on the subset where all compared policies succeed.
E3: wait-Δ sweep          -> dup/completion/time trade-off.
"""
import argparse
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BOOLS = ("fired", "dup_flag", "ts", "eos", "clean_abort", "orphan",
         "consistent", "correct", "recovered", "escalated", "expect_abort")
MAIN = ["A", "A6", "A_sdk", "B_ref", "B", "C"]
ABLATION = ["C", "C_retry", "C_nowait", "C_noverify", "C_nocomp", "C_norecon"]
CONTRACTS = ["native", "native_stale", "native_noread", "keys"]
MODE_ORDER = ["timeout_pre", "timeout_post", "http500_pre", "http500_post",
              "timeout_late", "timeout_late_tail", "duplicate_delivery",
              "outage", "crash_after_commit", "crash_between", "biz_fail"]


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - h) / d), min(1.0, (c + h) / d))


def pct(k, n):
    if n == 0:
        return "-"
    lo, hi = wilson(k, n)
    return f"{100*k/n:.0f}% [{100*lo:.0f}–{100*hi:.0f}]"


def frac(k, n):
    return "-" if n == 0 else f"{100*k/n:.0f}%"


def sign_test_p(x, y):
    n = x + y
    if n == 0:
        return 1.0
    k = min(x, y)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def load(path):
    df = pd.read_csv(path)
    for c in BOOLS:
        df[c] = df[c].astype(bool)
    df["recovery_time"] = pd.to_numeric(df["recovery_time"], errors="coerce")
    return df


def md(df):
    return df.to_markdown(index=False)


# ------------------------------------------------------------------ E1
def e1_table(df, contract, metric, policies):
    f = df[(df.fired) & (df.contract == contract) & (df.mode != "none")]
    rows = []
    for mode in MODE_ORDER:
        row = {"fault": mode}
        for p in policies:
            g = f[(f["mode"] == mode) & (f.policy == p)]
            row[p] = frac(int(g[metric].sum()), len(g))
        row["n"] = len(f[(f["mode"] == mode) & (f.policy == policies[0])])
        rows.append(row)
    return pd.DataFrame(rows)


def e1_section(df):
    out = ["# E1 — deterministic fault matrix\n",
           "One fault per episode on one of 3 steps (2 for biz_fail), 20 "
           "instances. Outcomes depend on (fault, step), not on the instance "
           "(only `timeout_late_tail` varies), so values are shares of "
           "(step × instance) cells and **no confidence intervals are given**.\n"]
    for c in CONTRACTS:
        out += [f"\n## E1 · contract `{c}` — duplicate-effect rate\n",
                md(e1_table(df, c, "dup_flag", MAIN)),
                f"\n## E1 · contract `{c}` — final state correct "
                "(EOS; clean abort for biz_fail)\n",
                md(e1_table(df, c, "correct", MAIN))]
    none = df[df["mode"] == "none"]
    g = none.groupby(["contract", "policy"]).agg(
        requests=("n_send", "mean"), reads=("n_read", "mean"),
        ledger_connections=("ledger_conns", "mean")).round(1).reset_index()
    out += ["\n## E1 · fault-free overhead (counts, not wall time)\n", md(g)]
    return "\n".join(out)


# ------------------------------------------------------------------ E2
def metrics_row(g):
    n = len(g)
    ok = g[~g.expect_abort]
    ab = g[g.expect_abort]
    fa = g[g.fired]
    rec = fa[fa.recovered]
    return {
        "n": n,
        "duplicate rate": pct(int(g.dup_flag.sum()), n),
        "completion (TS)": pct(int(ok.ts.sum()), len(ok)),
        "EOS": pct(int(ok.eos.sum()), len(ok)),
        "consistent final state": pct(int(g.consistent.sum()), n),
        "recovery rate": pct(int(fa.recovered.sum()), len(fa)),
        "clean abort (refusals)": pct(int(ab.clean_abort.sum()), len(ab)),
        "escalated": pct(int(g.escalated.sum()), n),
        "requests/ep": round((g.n_send + g.n_read).mean(), 1),
    }


def e2_overall(df, contract, policies):
    rows = []
    for p in policies:
        g = df[(df.contract == contract) & (df.policy == p)]
        rows.append({"policy": p, **metrics_row(g)})
    return pd.DataFrame(rows)


def time_to_ts(df, contract, policies):
    """Recovery time on the subset where ALL listed policies reached TS."""
    f = df[(df.contract == contract) & df.fired & ~df.expect_abort]
    ts = f.pivot_table(index="instance", columns="policy", values="ts",
                       aggfunc="first").reindex(columns=policies).astype(bool)
    rt = f.pivot_table(index="instance", columns="policy",
                       values="recovery_time", aggfunc="first")
    common = ts.all(axis=1)
    rows = []
    for p in policies:
        reached = ts[p]
        rows.append({"policy": p,
                     "not completed (censored)": frac(int((~reached).sum()),
                                                      len(reached)),
                     "common n": int(common.sum()),
                     "mean time-to-TS (s), common": round(rt.loc[common, p].mean(), 1)
                     if common.any() else "-",
                     "median (s), common": round(rt.loc[common, p].median(), 1)
                     if common.any() else "-"})
    return pd.DataFrame(rows)


def paired(df, contract, a, b):
    f = df[df.contract == contract]
    w = f.pivot_table(index="instance", columns="policy", values="correct",
                      aggfunc="first").astype(bool)
    x, y = int((w[a] & ~w[b]).sum()), int((~w[a] & w[b]).sum())
    return {"comparison": f"{a} vs {b}", "contract": contract,
            "only first correct": x, "only second correct": y,
            "both": int((w[a] & w[b]).sum()),
            "neither": int((~w[a] & ~w[b]).sum()),
            "exact sign-test p": f"{sign_test_p(x, y):.2g}"}


def e2_section(df):
    n_inst = df.instance.nunique()
    fa = df[(df.policy == "C") & (df.contract == "native")]
    out = ["# E2 — stochastic fault mix\n",
           f"{n_inst} independent instances per (policy, contract). Every "
           "request can fail (p=0.25; timeout/500 pre or post, late commit "
           "incl. heavy tail, duplicate delivery, outage, crash after "
           "commit); 15% of episodes contain a persistent business refusal; "
           "crashes between steps p=0.05. The fault schedule is identical for "
           "all policies (paired). "
           f"Episodes with ≥1 fault: {frac(int(fa.fired.sum()), len(fa))}. "
           "Intervals: 95% Wilson (instances independent). Retry budget of "
           "A6/B/C: 600 virtual seconds per step.\n"]
    for c in CONTRACTS:
        out += [f"\n## E2 · contract `{c}` — main comparison\n",
                md(e2_overall(df, c, MAIN)),
                f"\n### Time to task success after the first fault (`{c}`)\n",
                "Mean/median over instances where A6, B_ref, B and C all reached "
                "TS (like-for-like); share not completed is per policy.\n",
                md(time_to_ts(df, c, ["A6", "B_ref", "B", "C"])),
                f"\n### Ablations / variants of C (`{c}`)\n",
                md(e2_overall(df, c, ABLATION)),
                f"\n### Overhead per episode (`{c}`)\n",
                md(overhead_table(df, c, MAIN)),
                f"\n### Paired comparison, final state correct (`{c}`)\n",
                md(pd.DataFrame([paired(df, c, a, b) for a, b in
                                 (("C", "B"), ("C", "B_ref"), ("C", "A6"),
                                  ("C", "A_sdk"), ("C", "C_retry"))]))]
    return "\n".join(out)


# ------------------------------------------------------------ overhead (M-07)
LEDGER_LATENCIES_MS = (1, 5, 20)


def overhead_table(df, contract, policies):
    """Per-episode cost. Ledger operations are not part of the virtual clock, so
    their latency is added analytically for several per-operation latencies."""
    rows = []
    for p in policies:
        g = df[(df.contract == contract) & (df.policy == p)]
        row = {"policy": p,
               "requests": round(g.n_send.mean(), 1),
               "read-backs": round(g.n_read.mean(), 1),
               "ledger connections": round(g.ledger_conns.mean(), 1),
               "episode time (s)": round(g.t_end.mean(), 1)}
        for ms in LEDGER_LATENCIES_MS:
            row[f"+ledger @{ms}ms (s)"] = round(
                g.ledger_conns.mean() * ms / 1000, 3)
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ E5
E5_POLICIES = ["A6", "B_ref", "B", "C"]
E5_ORDER = ["p=0.02", "p=0.05", "p=0.10", "p=0.25", "p=0.50", "mix=uniform",
            "outage=300s", "outage=900s"]


def e5_table(df, contract, metric):
    rows = []
    for sc in E5_ORDER:
        row = {"scenario": sc}
        for p in E5_POLICIES:
            g = df[(df.contract == contract) & (df.policy == p)
                   & (df.scenario == sc)]
            row[p] = pct(int(g[metric].sum()), len(g)) if len(g) else "-"
        rows.append(row)
    return pd.DataFrame(rows)


def e5_section(df):
    n = df.instance.nunique()
    out = ["# E5 — severity and robustness sweep (E2 workload)\n",
           f"{n} instances per cell. p = per-request fault probability "
           "(E2 uses 0.25); `mix=uniform` gives all nine fault types equal "
           "weight; `outage=…` lengthens the outage window (default 60 s) at "
           "p=0.25. Faults at a lower p are a subset of those at a higher p "
           "(common random numbers). Retry budget: 600 virtual seconds per "
           "step for A6/B/C.\n"]
    for c in ("native", "native_stale", "keys"):
        if (df.contract == c).any():
            out += [f"\n## E5 · `{c}` — duplicate rate\n",
                    md(e5_table(df, c, "dup_flag")),
                    f"\n## E5 · `{c}` — consistent final state\n",
                    md(e5_table(df, c, "consistent")),
                    f"\n## E5 · `{c}` — escalated (gave up)\n",
                    md(e5_table(df, c, "escalated"))]
    return "\n".join(out)


def fig_e5(df, outdir):
    contracts = [c for c in ("native", "native_stale", "keys")
                 if (df.contract == c).any()]
    sweep = [s for s in E5_ORDER if s.startswith("p=")]
    xs = [float(s[2:]) for s in sweep]
    fig, axes = plt.subplots(2, len(contracts), figsize=(5 * len(contracts), 7),
                             sharex=True, squeeze=False)
    for j, c in enumerate(contracts):
        for i, (metric, label) in enumerate((("dup_flag", "duplicate rate (%)"),
                                             ("consistent", "consistent final state (%)"))):
            ax = axes[i][j]
            for p in E5_POLICIES:
                ys, lo, hi = [], [], []
                for sc in sweep:
                    g = df[(df.contract == c) & (df.policy == p)
                           & (df.scenario == sc)]
                    k, m = int(g[metric].sum()), len(g)
                    l, h = wilson(k, m)
                    ys.append(100 * k / m)
                    lo.append(max(0.0, 100 * k / m - 100 * l))
                    hi.append(max(0.0, 100 * h - 100 * k / m))
                ax.errorbar(xs, ys, yerr=[lo, hi], marker="o", capsize=2,
                            label=p)
            ax.set_xscale("log")
            ax.set_ylim(-3, 103)
            ax.set_title(f"{c}")
            ax.set_ylabel(label)
            if i == 1:
                ax.set_xlabel("per-request fault probability p")
    axes[0][0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(outdir / "fig_e5.png", dpi=140)
    plt.close(fig)




# ------------------------------------------------------------------ E3
def e3_section(df):
    out = ["# E3 — wait-Δ sweep (AgentGuard, E2 workload)\n"]
    for c in CONTRACTS:
        f = df[df.contract == c]
        if f.empty:
            continue
        pols = sorted(f.policy.unique(), key=lambda s: int(s[3:]))
        ts = f[f.fired & ~f.expect_abort].pivot_table(
            index="instance", columns="policy", values="ts",
            aggfunc="first").astype(bool)
        rt = f[f.fired & ~f.expect_abort].pivot_table(
            index="instance", columns="policy", values="recovery_time",
            aggfunc="first")
        common = ts[pols].all(axis=1)
        rows = []
        for p in pols:
            g = f[f.policy == p]
            ok = g[~g.expect_abort]
            rows.append({"Δ (s)": int(p[3:]),
                         "duplicate rate": pct(int(g.dup_flag.sum()), len(g)),
                         "completion (TS)": pct(int(ok.ts.sum()), len(ok)),
                         "escalated": pct(int(g.escalated.sum()), len(g)),
                         "mean time-to-TS (s), common": round(rt.loc[common, p].mean(), 1)})
        out += [f"\n## E3 · contract `{c}` (common n = {int(common.sum())})\n",
                md(pd.DataFrame(rows))]
    return "\n".join(out)


# ------------------------------------------------------------------ figures
def fig_e1(df, outdir):
    for c in CONTRACTS:
        f = df[(df.fired) & (df.contract == c) & (df.mode != "none")]
        fig, axes = plt.subplots(1, 2, figsize=(13, 4.2))
        for ax, metric, title in ((axes[0], "dup_flag", "Duplicate-effect rate"),
                                  (axes[1], "correct", "Correct final state")):
            width = 0.14
            for i, p in enumerate(MAIN):
                vals = [100 * f[(f["mode"] == m) & (f.policy == p)][metric].mean()
                        for m in MODE_ORDER]
                ax.bar([x + (i - 2.5) * width for x in range(len(MODE_ORDER))],
                       vals, width, label=p)
            ax.set_xticks(range(len(MODE_ORDER)))
            ax.set_xticklabels(MODE_ORDER, rotation=55, ha="right", fontsize=8)
            ax.set_ylim(0, 125)
            ax.set_ylabel("% of (step × instance)")
            ax.set_title(f"E1 {title} — {c}")
            ax.legend(ncol=6, loc="upper center", fontsize=7)
        fig.tight_layout()
        fig.savefig(outdir / f"fig_e1_{c}.png", dpi=140)
        plt.close(fig)


def fig_e2(df, outdir):
    fig, axes = plt.subplots(1, len(CONTRACTS), figsize=(5 * len(CONTRACTS), 4.2),
                             sharey=True)
    for ax, c in zip(axes, CONTRACTS):
        for j, (metric, label, col) in enumerate(
                (("dup_flag", "duplicate rate", "#c44"),
                 ("correct", "final state correct", "#47a"))):
            xs, ys, lo, hi = [], [], [], []
            for i, p in enumerate(MAIN):
                g = df[(df.contract == c) & (df.policy == p)]
                k, n = int(g[metric].sum()), len(g)
                l, h = wilson(k, n)
                xs.append(i + (j - 0.5) * 0.35)
                ys.append(100 * k / n)
                lo.append(max(0.0, 100 * k / n - 100 * l))
                hi.append(max(0.0, 100 * h - 100 * k / n))
            ax.bar(xs, ys, 0.33, yerr=[lo, hi], label=label, color=col,
                   capsize=2)
        ax.set_xticks(range(len(MAIN)))
        ax.set_xticklabels(MAIN)
        ax.set_title(f"E2 — {c}")
        ax.set_ylim(0, 105)
    axes[0].set_ylabel("% of episodes (95% Wilson)")
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(outdir / "fig_e2.png", dpi=140)
    plt.close(fig)


def fig_e3(df, outdir):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for c, style in (("native", "-o"), ("native_stale", "-^"), ("keys", "--s")):
        f = df[df.contract == c]
        pols = sorted(f.policy.unique(), key=lambda s: int(s[3:]))
        deltas = [int(p[3:]) for p in pols]
        axes[0].plot(deltas, [100 * f[f.policy == p].dup_flag.mean() for p in pols],
                     style, label=c)
        sel = f[f.fired & ~f.expect_abort]
        ts = sel.pivot_table(index="instance", columns="policy", values="ts",
                             aggfunc="first").astype(bool)
        rt = sel.pivot_table(index="instance", columns="policy",
                             values="recovery_time", aggfunc="first")
        common = ts[pols].all(axis=1)
        axes[1].plot(deltas, [rt.loc[common, p].mean() for p in pols], style,
                     label=c)
    for ax, yl in zip(axes, ("duplicate rate (%)", "mean time-to-TS (s)")):
        ax.set_xscale("symlog", linthresh=30)
        ax.set_xlabel("wait Δ (s)")
        ax.set_ylabel(yl)
        ax.legend()
    fig.tight_layout()
    fig.savefig(outdir / "fig_e3.png", dpi=140)
    plt.close(fig)



def ablation_section(df):
    cases = [
        ("Verification", "verification", "timeout_post",
         "create_order", "C", "C_noverify_recon"),
        ("Reconciliation", "reconciliation", "crash_after_commit",
         "create_order", "C_noverify_recon", "C_noverify_norecon"),
    ]
    rows, paired_rows = [], []

    for label, key, mode, step, first, second in cases:
        sub = df[df.ablation == key]
        correct = sub.pivot(
            index="instance", columns="policy", values="correct"
        ).astype(bool)
        seeds = sub.pivot(
            index="instance", columns="policy", values="seed"
        )

        if first not in correct.columns or second not in correct.columns:
            raise ValueError(f"Missing policy in {key} ablation")
        if not (seeds[first] == seeds[second]).all():
            raise ValueError(f"Unpaired seeds in {key} ablation")

        for policy in (first, second):
            g = sub[sub.policy == policy]
            n = len(g)
            rows.append({
                "ablation": label,
                "fault": mode,
                "step": step,
                "policy": policy,
                "n": n,
                "correct": pct(int(g.correct.sum()), n),
                "duplicate": pct(int(g.dup_flag.sum()), n),
                "mean sends": round(g.n_send.mean(), 2),
                "mean reads": round(g.n_read.mean(), 2),
                "mean restarts": round(g.restarts.mean(), 2),
            })

        x = int((correct[first] & ~correct[second]).sum())
        y = int((~correct[first] & correct[second]).sum())
        paired_rows.append({
            "comparison": f"{first} vs {second}",
            "paired n": len(correct),
            "same seeds": "yes",
            "only first correct": x,
            "only second correct": y,
            "exact sign-test p": f"{sign_test_p(x, y):.2g}",
        })

    out = [
        "# E4 — controlled ablations\n",
        "Each comparison uses paired identical instance seeds; the sample "
        "size is shown in the paired-results table. Both experiments use "
        "the `native` contract and target `create_order`.",
        "- Verification: `timeout_post`; compare `C` with "
        "`C_noverify_recon`. Only verification is disabled in the second policy.",
        "- Reconciliation: `crash_after_commit`; compare "
        "`C_noverify_recon` with `C_noverify_norecon`. Only reconciliation "
        "is disabled in the second policy.",
        "\n### Episode-level results\n",
        md(pd.DataFrame(rows)),
        "\n### Paired comparisons\n",
        md(pd.DataFrame(paired_rows)),
        "\nThese results support conclusions only for the tested operation, "
        "contract, and fault scenarios; they do not establish universal "
        "performance across all services or failure modes.\n",
    ]
    return "\n".join(out)


def metric_notes_section():
    return """
# Metric definitions and interpretation

- **Task success (TS):** every workflow step has at least one active
  forward effect at the end of the episode.
- **Duplicate effect:** at least one forward operation was executed more
  than once. The duplicate count includes executions later compensated.
- **Exactly-once success (EOS):** TS is achieved and no duplicate forward
  execution occurred at any point in the episode.
- **Consistent final state:** either the workflow cleanly aborted with no
  active effects, or it reached TS with no residual active duplicates.
  This is not equivalent to EOS.
- **Clean abort:** no forward effects remain active after compensation.
- **Orphan:** the workflow did not reach TS and at least one effect remains
  active. Partial compensation can still leave an orphan.
- **Correct:** EOS for ordinary workflows; clean abort for episodes
  expected to end in business refusal.
- **Recovery rate:** the fraction of fault-fired episodes that are correct.
  The `recovered` field is derived as `fired AND correct`, not an
  independent outcome.
- **Recovery time:** virtual time from the first fault to the agent recorded
  end time. It is measured before the simulator drains all in-flight
  requests, so it is not the time until every pending request has settled.
- **Requests per episode:** mean number of sends plus read-back requests.
- **Confidence intervals:** E2, E3, and E4 episode-level rates use 95%
  Wilson intervals. Paired comparisons use the exact sign test on
  discordant instance pairs.

## Scope and limitations

The experiments use a simulated environment with explicitly defined
service contracts and fault schedules. E1 is a deterministic fault matrix;
E2 and E3 use the specified stochastic workload and paired schedules.
The controlled ablations isolate Verification and Reconciliation only
for their stated `create_order` scenarios under the `native` contract.
These results should not be interpreted as production guarantees or as
proof that the same effect sizes hold for every service and failure mode.
"""
def main(outdir):
    outdir = Path(outdir)
    parts = ["# AgentGuard lab results\n"]
    e1, e2, e3 = (outdir / n for n in
                  ("e1_matrix.csv", "e2_random.csv", "e3_delta_sweep.csv"))
    if e1.exists():
        d = load(e1)
        parts.append(e1_section(d))
        fig_e1(d, outdir)
    if e2.exists():
        d = load(e2)
        parts.append(e2_section(d))
        fig_e2(d, outdir)
    if e3.exists():
        d = load(e3)
        parts.append(e3_section(d))
        fig_e3(d, outdir)
    e5 = outdir / "e5_sweep.csv"
    if e5.exists():
        d = load(e5)
        parts.append(e5_section(d))
        fig_e5(d, outdir)
    ablation = outdir / "ablation_recovery.csv"
    if ablation.exists():
        parts.append(ablation_section(load(ablation)))
    parts.append(metric_notes_section())
    (outdir / "summary.md").write_text("\n\n".join(parts), encoding="utf-8")
    print("wrote", outdir / "summary.md")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results")
    main(ap.parse_args().out)
