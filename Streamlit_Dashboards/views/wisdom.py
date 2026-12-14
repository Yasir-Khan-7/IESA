"""Wisdom mining: find rules in how the yearly numbers move together.

Replaces iesa_wisdom_mining.py. The mining itself lives in core/wisrule.py.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from core import data, ui, wisrule


def _summary(found: pd.DataFrame) -> str:
    """A plain-language reading of the mined rules, worked out from the numbers."""
    positive = int((found["Rule type"] == "Positive").sum())
    negative = len(found) - positive
    conf, wis = found["Confidence"].mean(), found["WisVal"].mean()
    spread = found["WisVal"].std() if len(found) > 1 else 0.0
    best = found.iloc[0]
    lines = [
        f"**Overview.** {len(found):,} rules passed the thresholds: {positive:,} positive and {negative:,} negative. "
        f"Average confidence is {conf:.2f} and average WisVal is {wis:.2f}.",
        f"**Pattern.** Rule quality is {'widely spread' if spread > 0.2 else 'fairly even'} (WisVal varies by {spread:.2f}), "
        f"and the mix of rule types is {'balanced' if abs(positive - negative) < 5 else 'tilted towards ' + ('positive' if positive > negative else 'negative') + ' rules'}.",
        f"**Strongest rule.** If {best['If']}, then {best['Then']} (WisVal {best['WisVal']:.2f}, lift {best['Lift']:.2f}).",
        "**What to do with it.** "
        + ("Confidence is moderate, so treat the rules as leads to check, or raise the minimum support to keep only the firmest ones."
           if conf < 0.7 else "Confidence is high, so the top rules are good candidates for planning assumptions."),
    ]
    return "\n\n".join(lines)


def render() -> None:
    ui.hero("Wisdom mining", "The WisRule algorithm looks at how the yearly numbers rise and fall together and turns that into rules.")
    tables = [k for k, d in data.DATASETS.items() if d.year]

    with st.container(key="card_tint_wisdom"):
        top = st.columns([2, 3])
        key = top[0].selectbox("Table", tables, format_func=lambda k: data.DATASETS[k].title, key="wis_table")
        ds = data.DATASETS[key]
        df = data.with_year(data.numeric(data.table(key), skip=(ds.year, "Class")), ds.year)
        numbers = data.value_columns(df)
        columns = top[1].multiselect("Columns to mine (3 to 6 work best)", numbers, default=numbers[:4], max_selections=6, key=f"wis_cols_{key}")
        sliders = st.columns(3)
        min_support = sliders[0].slider("Minimum support", 0.0, 1.0, 0.30, 0.01, help="How often the items must appear together, as a share of the years.")
        min_confidence = sliders[1].slider("Minimum confidence", 0.0, 1.0, 0.50, 0.01, help="How reliable a rule must be to be kept.")
        min_utility = sliders[2].slider("Minimum utility", 0.0, 1.0, 0.10, 0.01, help="How useful a rule must be to be kept.")
    data.data_panel([key])

    if len(columns) < 2:
        st.info("Pick at least two columns to mine.", icon=":material/touch_app:")
        return
    if len(df) < 4:
        st.warning("This table has too few years to mine.", icon=":material/warning:")
        return

    rows = wisrule.transactions(df, columns)
    found = wisrule.rules(rows, min_support, min_confidence, min_utility)

    with st.expander("How each year was read", icon=":material/swap_vert:"):
        st.caption("Every value is compared with the year before: did it go up, down or stay the same?")
        moves = pd.DataFrame(
            [{"Year": str(df[ds.year].iloc[i]) if ds.year == "Year" else str(df["_year"].iloc[i]),
              **{c: next((item.replace(c + " ", "") for item in row if item.startswith(c + " ")), "") for c in columns}}
             for i, row in enumerate(rows)]
        )
        st.dataframe(moves, hide_index=True)

    if found.empty:
        st.warning("No rules meet these thresholds. Lower the minimum support or confidence.", icon=":material/search_off:")
        return

    positive = int((found["Rule type"] == "Positive").sum())
    ui.stat_cards(
        [
            ("Rules found", f"{len(found):,}", "rule", "green"),
            ("Positive rules", f"{positive:,}", "add_circle", "blue", "A goes with C"),
            ("Negative rules", f"{len(found) - positive:,}", "do_not_disturb_on", "red", "A goes with not C"),
            ("Average WisVal", f"{found['WisVal'].mean():.2f}", "psychology", "amber", "overall rule quality"),
        ]
    )

    rules_tab, metrics_tab, summary_tab = st.tabs([":material/rule: Rules", ":material/bar_chart: Metrics", ":material/lightbulb: Summary"])

    with rules_tab:
        st.markdown("#### Strongest rules")
        for i, (_, r) in enumerate(found.head(6).iterrows()):
            ui.note_card(
                f"If {r['If']}, then {r['Then']}.",
                f"{r['Rule type']} rule · confidence {r['Confidence']:.2f} · lift {r['Lift']:.2f} · WisVal {r['WisVal']:.2f}",
                tone="green" if r["Rule type"] == "Positive" else "red",
            )
        st.markdown("#### All rules")
        st.dataframe(
            found, hide_index=True, height=380,
            column_config={c: st.column_config.NumberColumn(c, format="%.2f") for c in ["Confidence", "Utility", "Lift", "UPII", "WisVal"]},
        )
        st.download_button("Download rules as CSV", found.to_csv(index=False), "wisrule_results.csv", "text/csv",
                           icon=":material/download:", on_click="ignore")

    with metrics_tab:
        by_type = found.groupby("Rule type")[["Confidence", "Utility", "Lift", "UPII", "WisVal"]].mean().reset_index()
        long = by_type.melt(id_vars="Rule type", var_name="Metric", value_name="Average")
        left, right = st.columns(2)
        with left, st.container(key="card_wis_metrics"):
            st.markdown("#### Average score by rule type")
            fig = px.bar(long, x="Metric", y="Average", color="Rule type", barmode="group",
                         color_discrete_map={"Positive": ui.BLUE, "Negative": ui.RED})
            fig.update_traces(hovertemplate="%{x}<br>%{y:.2f}<extra>%{fullData.name}</extra>")
            fig.update_xaxes(title_text="")
            ui.show(fig, 360, key="wis_metrics")
        with right, st.container(key="card_wis_top"):
            st.markdown("#### Top rules by WisVal")
            best = found.head(10).iloc[::-1]
            labels = [f"{a} → {b}"[:60] for a, b in zip(best["If"], best["Then"])]
            fig = px.bar(x=best["WisVal"], y=labels, orientation="h", color=best["Rule type"],
                         color_discrete_map={"Positive": ui.BLUE, "Negative": ui.RED})
            fig.update_xaxes(title_text="WisVal", showgrid=True, gridcolor=ui.GRID)
            fig.update_yaxes(title_text="", showgrid=False, categoryorder="array", categoryarray=labels)
            ui.show(fig, 360, key="wis_top")
        with st.expander("What the scores mean", icon=":material/info:"):
            st.markdown(
                """
                - **Support**: the share of years in which the items appear together.
                - **Confidence**: how reliable the rule is.
                - **Lift**: how much more often the two sides appear together than chance would give. Above 1 means they go together.
                - **UPII**: how far the rule is from what chance would give, between -1 and 1.
                - **WisVal**: the overall score, 0.4 × confidence + 0.3 × lift + 0.3 × UPII.
                """
            )

    with summary_tab:
        text = _summary(found)
        with st.container(key="card_wis_summary"):
            st.markdown(text)
        st.download_button("Download the summary", text.replace("**", ""), "wisrule_summary.txt", "text/plain",
                           icon=":material/download:", on_click="ignore")


render()
