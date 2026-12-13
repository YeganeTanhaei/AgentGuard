import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import plotly.express as px
import streamlit as st
from dashboard.services import data_reader as d
from dashboard import verified_tool_calls_page


st.set_page_config(
    page_title="AgentGuard | Enterprise Console",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------- DESIGN SYSTEM -----------------------------
st.markdown(
    """
    <style>
    :root {
        color-scheme: dark;
    }
    .stApp {
        background:
            radial-gradient(circle at 85% 0%, rgba(32, 105, 166, .18), transparent 28%),
            linear-gradient(135deg, #071225 0%, #0c1930 55%, #101d35 100%);
        color: #e8eef9;
    }
    [data-testid="stSidebar"] {
        background: #09172b;
        border-right: 1px solid #203653;
    }
    .block-container {
        max-width: 1500px;
        padding-top: 1.8rem;
        padding-bottom: 3rem;
    }
    h1, h2, h3 {
        color: #f3f7ff !important;
        letter-spacing: -.02em;
    }
    p, label, .stCaption {
        color: #b8c8dd;
    }
    [data-testid="stMetric"] {
        background: linear-gradient(145deg, #142945, #10213a);
        border: 1px solid #294666;
        border-radius: 14px;
        padding: 16px 18px;
        box-shadow: 0 8px 24px rgba(0,0,0,.12);
    }
    [data-testid="stMetricLabel"] {
        color: #aebfd5;
    }
    [data-testid="stMetricValue"] {
        color: #78bdff;
    }
    .stButton > button, .stDownloadButton > button {
        border: 1px solid #347bb2;
        border-radius: 9px;
        background: #155b91;
        color: #ffffff;
        min-height: 2.5rem;
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        background: #2079b7;
        border-color: #69baff;
        color: #ffffff;
    }
    div[data-testid="stDataFrame"] {
        border: 1px solid #29415f;
        border-radius: 10px;
        overflow: hidden;
    }
    div[data-testid="stExpander"] {
        border: 1px solid #29415f;
        border-radius: 10px;
        background: rgba(15, 33, 56, .55);
    }
    hr {
        border-color: #263d5a;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ----------------------------- DATA ACCESS -----------------------------
@st.cache_data(ttl=5, show_spinner=False)
def load_data():
    """Read the local SQLite databases through the project's data reader."""
    return {
        "services": d.services(),
        "operations": d.operations(),
        "checkpoints": d.checkpoints(),
        "workflows": d.workflows(),
        "orders": d.orders(),
        "inventory": d.inventory(),
        "reservations": d.reservations(),
        "payments": d.payments(),
    }


data = load_data()
services = data["services"]
ops = data["operations"]
checkpoints = data["checkpoints"]
workflows = data["workflows"]
orders = data["orders"]
inventory = data["inventory"]
reservations = data["reservations"]
payments = data["payments"]


def count_status(frame, status):
    if not isinstance(frame, pd.DataFrame) or frame.empty:
        return 0
    if "status" not in frame.columns:
        return 0
    return int(frame["status"].astype(str).str.lower().eq(status).sum())


def show_table(frame, height=360):
    if not isinstance(frame, pd.DataFrame) or frame.empty:
        st.info("No records available yet.")
        return
    st.dataframe(
        frame,
        use_container_width=True,
        hide_index=True,
        height=height,
    )


def themed_chart(fig):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#dce7f8"),
        margin=dict(l=12, r=12, t=55, b=12),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    return fig


def workflow_column(frame):
    for candidate in ("workflow_id", "workflow", "id"):
        if candidate in frame.columns:
            return candidate
    return None


# ----------------------------- SIDEBAR -----------------------------
with st.sidebar:
    st.markdown("## 🛡️ AgentGuard")
    st.caption("ENTERPRISE WORKFLOW CONSOLE")
    st.divider()

    page = st.radio(
        "WORKSPACE",
        [
            "Overview",
            "Workflow Monitor",
            "Ledger & Checkpoints",
            "Service Data",
            "Analytics",
            "Experiments",
            "Verified Tool Calls",
            "Reports",
        ],
    )

    st.divider()
    st.markdown("### SYSTEM HEALTH")
    for service_name, online in services.items():
        state_icon = "🟢" if online else "🔴"
        state_text = "ONLINE" if online else "OFFLINE"
        st.markdown(f"{state_icon} **{service_name}** · {state_text}")

    st.divider()
    st.caption("AgentGuard MVP · Local Environment")
    if st.button("↻ Refresh dashboard", use_container_width=True):
        st.cache_data.clear()
        st.rerun()


# ----------------------------- HEADER -----------------------------
st.title("🛡️ AgentGuard")
st.caption("Failure-Aware Recovery for Multi-Step AI Agent Workflows")
st.divider()


# ----------------------------- OVERVIEW -----------------------------
if page == "Overview":
    st.subheader("System overview")
    st.caption("A live operational snapshot of the distributed workflow environment.")

    service_cols = st.columns(3)
    for col, (service_name, online) in zip(service_cols, services.items()):
        col.metric(service_name, "ONLINE" if online else "OFFLINE")

    completed = count_status(ops, "completed")
    failed = count_status(ops, "failed")
    unknown = count_status(ops, "unknown")
    pending = count_status(ops, "pending")

    st.divider()
    metric_cols = st.columns(5)
    metric_cols[0].metric("Workflows", len(workflows))
    metric_cols[1].metric("Operations", len(ops))
    metric_cols[2].metric("Completed", completed)
    metric_cols[3].metric("Failed", failed)
    metric_cols[4].metric("Unknown", unknown)

    left, right = st.columns([1.25, 1])
    with left:
        st.markdown("#### Recent workflows")
        show_table(workflows.head(8), height=320)
    with right:
        st.markdown("#### Operation status")
        status_frame = pd.DataFrame(
            {
                "Status": ["Completed", "Failed", "Unknown", "Pending"],
                "Count": [completed, failed, unknown, pending],
            }
        )
        if int(status_frame["Count"].sum()) > 0:
            fig = px.pie(
                status_frame,
                names="Status",
                values="Count",
                hole=0.58,
                title="Recorded operation states",
            )
            st.plotly_chart(themed_chart(fig), use_container_width=True)
        else:
            st.info("No operation status data is available yet.")


# ----------------------------- WORKFLOW MONITOR -----------------------------
elif page == "Workflow Monitor":
    st.subheader("Workflow monitor")
    st.caption("Inspect workflow-level operations and their checkpoints.")

    show_table(workflows, height=300)
    wf_col = workflow_column(workflows) if isinstance(workflows, pd.DataFrame) else None

    if wf_col and not workflows.empty:
        workflow_ids = workflows[wf_col].dropna().astype(str).unique().tolist()
        if workflow_ids:
            chosen_id = st.selectbox("Choose a workflow", workflow_ids)
            ops_col = workflow_column(ops) if isinstance(ops, pd.DataFrame) else None
            cp_col = workflow_column(checkpoints) if isinstance(checkpoints, pd.DataFrame) else None

            st.markdown("#### Operations")
            if ops_col:
                selected_ops = ops[ops[ops_col].astype(str) == chosen_id]
                show_table(selected_ops)
            else:
                st.info("The operations table does not expose a workflow identifier.")

            st.markdown("#### Checkpoints")
            if cp_col:
                selected_checkpoints = checkpoints[
                    checkpoints[cp_col].astype(str) == chosen_id
                ]
                show_table(selected_checkpoints)
            else:
                st.info("The checkpoints table does not expose a workflow identifier.")


# ----------------------------- LEDGER -----------------------------
elif page == "Ledger & Checkpoints":
    st.subheader("Durable operation ledger")
    st.caption("Persistent operation records and workflow checkpoints.")

    filtered_ops = ops
    if isinstance(ops, pd.DataFrame) and not ops.empty and "status" in ops.columns:
        statuses = ["All"] + sorted(ops["status"].dropna().astype(str).unique().tolist())
        selected_status = st.selectbox("Filter operations by status", statuses)
        if selected_status != "All":
            filtered_ops = ops[ops["status"].astype(str) == selected_status]

    st.markdown("#### Operations")
    show_table(filtered_ops, height=420)
    st.markdown("#### Checkpoints")
    show_table(checkpoints, height=420)


# ----------------------------- SERVICE DATA -----------------------------
elif page == "Service Data":
    st.subheader("Enterprise service data")
    st.caption("Business records stored by the individual services.")

    with st.expander("Orders", expanded=True):
        show_table(orders)
    with st.expander("Inventory"):
        show_table(inventory)
    with st.expander("Reservations"):
        show_table(reservations)
    with st.expander("Payments"):
        show_table(payments)


# ----------------------------- ANALYTICS -----------------------------
elif page == "Analytics":
    st.subheader("Workflow analytics")
    st.caption("Charts are calculated from the records currently stored in the project databases.")

    if isinstance(ops, pd.DataFrame) and not ops.empty and "status" in ops.columns:
        status_counts = (
            ops["status"].fillna("unknown").astype(str)
            .value_counts()
            .rename_axis("Status")
            .reset_index(name="Count")
        )
        fig = px.bar(
            status_counts,
            x="Status",
            y="Count",
            title="Operations by status",
            text="Count",
        )
        st.plotly_chart(themed_chart(fig), use_container_width=True)
    else:
        st.info("There is not enough operation data to draw the status chart.")

    if isinstance(workflows, pd.DataFrame) and not workflows.empty:
        st.markdown("#### Workflow records")
        show_table(workflows, height=360)


# ----------------------------- EXPERIMENTS -----------------------------
elif page == "Experiments":
    st.subheader("Experiment results (A vs B vs AgentGuard)")
    st.caption("Produced by `python -m lab.runner` + `python -m lab.analyze` "
               "(deterministic simulator). E1: fault matrix, E2: stochastic "
               "mix, E3: wait-delta sweep.")
    files = {"E2 stochastic mix": "e2_random.csv",
             "E1 fault matrix": "e1_matrix.csv",
             "E3 wait-delta sweep": "e3_delta_sweep.csv"}
    available = {k: ROOT / "results" / v for k, v in files.items()
                 if (ROOT / "results" / v).exists()}
    if not available:
        st.info("No results yet. Run `python -m lab.runner` then "
                "`python -m lab.analyze`.")
    else:
        choice = st.selectbox("Experiment", list(available))
        ep = pd.read_csv(available[choice])
        for column in ("fired", "dup_flag", "ts", "eos", "correct",
                       "recovered", "clean_abort", "orphan", "consistent",
                       "escalated", "expect_abort"):
            ep[column] = ep[column].astype(bool)
        c1, c2 = st.columns(2)
        contract = c1.selectbox("Tool contract", sorted(ep.contract.unique()))
        policies = c2.multiselect(
            "Policies", sorted(ep.policy.unique()),
            default=[p for p in ("A", "A6", "A_sdk", "B", "C")
                     if p in set(ep.policy)] or sorted(ep.policy.unique())[:5])
        view = ep[(ep.contract == contract) & ep.policy.isin(policies)]
        if choice.startswith("E1"):
            view = view[view.fired]

        st.markdown("#### Proposal metrics")
        ok = view[~view.expect_abort]
        summary = view.groupby("policy").agg(
            episodes=("eos", "size"), duplicate_rate=("dup_flag", "mean"),
            consistent_final_state=("consistent", "mean"),
            escalated=("escalated", "mean"),
            requests_per_episode=("n_send", "mean")).round(3)
        summary["completion_TS"] = ok.groupby("policy").ts.mean().round(3)
        summary["exactly_once"] = ok.groupby("policy").eos.mean().round(3)
        fa = view[view.fired]
        summary["recovery_rate"] = fa.groupby("policy").recovered.mean().round(3)
        rec = fa[fa.recovered].groupby("policy").recovery_time.mean().round(1)
        summary["mean_recovery_time_s"] = rec
        show_table(summary.reset_index(), height=260)

        group_col = "mode" if choice.startswith("E1") else "policy"
        for metric, title in (("dup_flag", "Duplicate-effect rate"),
                              ("correct", "Final state correct")):
            keys = ["mode", "policy"] if group_col == "mode" else ["policy"]
            grouped = (view.groupby(keys)[metric].mean().mul(100).round(1)
                       .reset_index(name="percent"))
            fig = px.bar(grouped, x=group_col, y="percent", color="policy",
                         barmode="group", title=f"{title} ({contract})")
            st.plotly_chart(themed_chart(fig), use_container_width=True)
        with st.expander("Raw episodes"):
            show_table(view, height=420)

# ----------------------------- Verified Tool Calls -----------------------------
elif page == "Verified Tool Calls":
    verified_tool_calls_page.render(st, pd, px, ROOT)

# ----------------------------- REPORTS -----------------------------
elif page == "Reports":
    st.subheader("Reports and exports")
    st.caption("Download the current project records as CSV files.")

    exports = {
        "Operations": ops,
        "Checkpoints": checkpoints,
        "Workflows": workflows,
        "Orders": orders,
        "Inventory": inventory,
        "Reservations": reservations,
        "Payments": payments,
    }

    for title, frame in exports.items():
        with st.expander(title):
            if not isinstance(frame, pd.DataFrame) or frame.empty:
                st.info("No data available for export.")
            else:
                st.caption(f"{len(frame)} records")
                st.download_button(
                    label=f"Download {title} CSV",
                    data=frame.to_csv(index=False).encode("utf-8-sig"),
                    file_name=f"agentguard_{title.lower()}.csv",
                    mime="text/csv",
                    key=f"download_{title.lower()}",
                )


st.divider()
st.caption("AgentGuard · Distributed Systems Research Project · Read-only dashboard")
