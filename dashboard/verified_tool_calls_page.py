"""Dashboard page for the three independent Verified Tool Calls reproductions."""


def render(st, pd, px, ROOT):
    st.subheader("Verified Tool Calls — Paper Reproduction")
    st.caption(
        "Independent protocol-level reconstructions; separate from AgentGuard E1–E5."
    )

    variants = {
        "Original": {
            "folder": "verified_tool_calls",
            "label": "Original reproduction",
        },
        "Polling": {
            "folder": "verified_tool_calls_polling",
            "label": "Bounded polling reproduction",
        },
        "Paper-aligned": {
            "folder": "verified_tool_calls_paper_aligned",
            "label": "Configurable polling with virtual backoff",
        },
    }

    tabs = st.tabs(list(variants.keys()))

    for tab, (variant_name, config) in zip(tabs, variants.items()):
        chart_key = config["folder"]
        with tab:
            base = ROOT / "results" / config["folder"]
            files = {
                "Main summary": base / "main_summary.csv",
                "Ablation summary": base / "ablation_summary.csv",
                "Main episodes": base / "main_episodes.csv",
                "Ablation episodes": base / "ablation_episodes.csv",
            }

            missing = [
                name for name, path in files.items() if not path.exists()
            ]

            st.markdown("### " + config["label"])

            if missing:
                st.warning("Missing result files: " + ", ".join(missing))
                st.info("Run this reproduction script to generate its results.")
                continue

            main = pd.read_csv(files["Main summary"])
            ablation = pd.read_csv(files["Ablation summary"])
            main_episodes = pd.read_csv(files["Main episodes"])
            ablation_episodes = pd.read_csv(files["Ablation episodes"])

            col1, col2 = st.columns(2)
            col1.metric("Main episodes", len(main_episodes))
            col2.metric("Ablation episodes", len(ablation_episodes))

            st.markdown("### Main comparison")
            st.dataframe(main, use_container_width=True, hide_index=True)

            fig = px.bar(
                main,
                x="fault_level",
                y="success_rate",
                color="policy",
                barmode="group",
                facet_col="task",
                range_y=[0, 1],
                title="Task Success Rate",
            )
            st.plotly_chart(fig, use_container_width=True, key=chart_key + "_" + str(fig.layout.title.text).lower().replace(" ", "_"))

            fig = px.bar(
                main,
                x="fault_level",
                y="duplicate_rate",
                color="policy",
                barmode="group",
                facet_col="task",
                range_y=[0, 1],
                title="Duplicate Action Rate",
            )
            st.plotly_chart(fig, use_container_width=True, key=chart_key + "_" + str(fig.layout.title.text).lower().replace(" ", "_"))

            if "mean_poll_wait_units" in main.columns:
                fig = px.bar(
                    main,
                    x="fault_level",
                    y="mean_poll_wait_units",
                    color="policy",
                    barmode="group",
                    facet_col="task",
                    title="Mean Virtual Poll Wait Units",
                )
                st.plotly_chart(fig, use_container_width=True, key=chart_key + "_" + str(fig.layout.title.text).lower().replace(" ", "_"))

            st.markdown("### Ablation study")
            st.dataframe(ablation, use_container_width=True, hide_index=True)

            fig = px.bar(
                ablation,
                x="policy",
                y="success_rate",
                color="policy",
                range_y=[0, 1],
                title="Ablation — Task Success Rate",
            )
            st.plotly_chart(fig, use_container_width=True, key=chart_key + "_" + str(fig.layout.title.text).lower().replace(" ", "_"))

            fig = px.bar(
                ablation,
                x="policy",
                y="duplicate_rate",
                color="policy",
                range_y=[0, 1],
                title="Ablation — Duplicate Action Rate",
            )
            st.plotly_chart(fig, use_container_width=True, key=chart_key + "_" + str(fig.layout.title.text).lower().replace(" ", "_"))

            with st.expander("Raw episode data"):
                st.markdown("#### Main episodes")
                st.dataframe(
                    main_episodes, use_container_width=True, hide_index=True
                )
                st.markdown("#### Ablation episodes")
                st.dataframe(
                    ablation_episodes, use_container_width=True, hide_index=True
                )

            st.markdown("### Download CSV files")
            for label, path in files.items():
                st.download_button(
                    "Download " + label,
                    data=path.read_bytes(),
                    file_name=(
                        variant_name.lower().replace(" ", "_")
                        + "_"
                        + path.name
                    ),
                    mime="text/csv",
                    key="vtc_" + config["folder"] + "_" + path.stem,
                )
