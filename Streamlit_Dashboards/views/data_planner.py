"""Data planner: build your own board of charts and numbers from any table.

Replaces iesa_data_planner.py. Pick a table, add charts and number tiles,
and download the board as a PDF.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core import charts, data, report, ui

METRICS = ["Sum", "Average", "Count", "Unique values"]


def _state() -> dict:
    return st.session_state.setdefault("planner", {"charts": [], "metrics": []})


def _table_title(key: str) -> str:
    return data.DATASETS[key].title


def _metric_value(key: str, column: str, kind: str) -> str:
    series = data.table(key)[column]
    numbers = pd.to_numeric(series, errors="coerce")
    if kind == "Count":
        return f"{series.count():,}"
    if kind == "Unique values":
        return f"{series.nunique():,}"
    if numbers.notna().sum() == 0:
        return "not a number"
    value = numbers.sum() if kind == "Sum" else numbers.mean()
    return ui.fmt_number(value, 0 if abs(value) >= 100 else 2)


def _add_chart(key: str, kind: str, x: str, y: str) -> None:
    _state()["charts"].append({"table": key, "kind": kind, "x": x, "y": y})
    st.toast(f"Added a {kind.lower()} chart of {y}", icon=":material/add_chart:")


def _add_metric(key: str, column: str, kind: str) -> None:
    _state()["metrics"].append({"table": key, "column": column, "kind": kind})
    st.toast(f"Added {kind.lower()} of {column}", icon=":material/add:")


def _remove(kind: str, index: int) -> None:
    _state()[kind].pop(index)


def _reset() -> None:
    st.session_state["planner"] = {"charts": [], "metrics": []}


def _starter() -> None:
    """A ready-made board, so the page is not empty on first visit."""
    _reset()
    state = _state()
    key = "annual_electricity_data"
    state["metrics"] = [
        {"table": key, "column": "Generation (GWh)", "kind": "Sum"},
        {"table": key, "column": "Consumption (GWh)", "kind": "Average"},
        {"table": key, "column": "Year", "kind": "Count"},
    ]
    state["charts"] = [
        {"table": key, "kind": "Bar", "x": "Year", "y": "Installed Capacity (MW)"},
        {"table": key, "kind": "Line", "x": "Year", "y": "Generation (GWh)"},
    ]


def _pdf(state: dict) -> bytes:
    doc = report.Report("Data planner report", "A board built in the IESA data planner.")
    if state["metrics"]:
        doc.heading("Numbers")
        for m in state["metrics"]:
            doc.text(f"{m['kind']} of {m['column']} ({_table_title(m['table'])}): {_metric_value(m['table'], m['column'], m['kind'])}")
    if state["charts"]:
        doc.heading("Charts")
        for i, c in enumerate(state["charts"]):
            df = data.table(c["table"])
            df[c["y"]] = pd.to_numeric(df[c["y"]], errors="coerce")
            png = report.chart_png(df.dropna(subset=[c["y"]]), c["kind"], c["x"], c["y"], f"{c['y']} by {c['x']}")
            doc.image(png, column=i % 2)
        if len(state["charts"]) % 2:
            doc.y -= 166
    return doc.finish()


def render() -> None:
    ui.hero("Data planner", "Pick a table, add the charts and numbers you care about, and save the board as a PDF.")
    tables = [k for k in data.DATASETS if k != "scenario_definitions"]
    data.data_panel(tables)
    state = _state()

    left, right = st.columns([1, 2], gap="large")
    with left, st.container(key="card_tint_planner"):
        st.markdown("#### :material/tune: Build")
        key = st.selectbox("Table", tables, format_func=_table_title)
        columns = list(data.table(key).columns)
        number_columns = [c for c in columns if pd.to_numeric(data.table(key)[c], errors="coerce").notna().any()]
        st.caption(data.DATASETS[key].about)

        st.markdown("**Add a chart**")
        kind = st.segmented_control("Chart type", ["Bar", "Line"], default="Bar", required=True)
        x = st.selectbox("Across (x axis)", columns)
        y = st.selectbox("Value (y axis)", [c for c in number_columns if c != x] or number_columns)
        st.button("Add chart", icon=":material/add_chart:", type="primary", on_click=_add_chart, args=(key, kind, x, y), width="stretch", disabled=y is None)

        st.markdown("**Add a number**")
        column = st.selectbox("Column", columns, key="planner_metric_col")
        metric = st.selectbox("What to work out", METRICS)
        st.button("Add number", icon=":material/add:", on_click=_add_metric, args=(key, column, metric), width="stretch")

    with right:
        head = st.container(horizontal=True, vertical_alignment="center")
        head.subheader("Your board", anchor=False)
        if state["charts"] or state["metrics"]:
            head.download_button(
                "Download PDF", _pdf(state), "IESA_data_planner_report.pdf", "application/pdf",
                icon=":material/picture_as_pdf:", on_click="ignore",
            )
            head.button("Clear", icon=":material/delete_sweep:", on_click=_reset)

        if not state["charts"] and not state["metrics"]:
            with st.container(key="card_planner_empty"):
                st.markdown("#### Nothing on the board yet")
                st.write("Add a chart or a number from the panel on the left, or start from a ready-made example.")
                st.button("Load an example board", icon=":material/auto_awesome:", type="primary", on_click=_starter)
            return

        if state["metrics"]:
            tones = ["green", "blue", "amber", "red"]
            ui.stat_cards(
                [
                    (f"{m['kind']} of {m['column']}", _metric_value(m["table"], m["column"], m["kind"]),
                     "functions", tones[i % 4], _table_title(m["table"]))
                    for i, m in enumerate(state["metrics"])
                ]
            )
            with st.popover("Remove a number", icon=":material/remove:"):
                for i, m in enumerate(state["metrics"]):
                    st.button(f"{m['kind']} of {m['column']}", key=f"rm_metric_{i}", on_click=_remove, args=("metrics", i), icon=":material/close:")

        for start in range(0, len(state["charts"]), 2):
            for col, (i, c) in zip(st.columns(2), list(enumerate(state["charts"]))[start:start + 2]):
                with col, st.container(key=f"card_planner_chart_{i}"):
                    top = st.container(horizontal=True, vertical_alignment="center")
                    top.markdown(f"**{c['y']} by {c['x']}**")
                    top.button("", icon=":material/close:", key=f"rm_chart_{i}", on_click=_remove, args=("charts", i), help="Remove this chart", type="tertiary")
                    st.caption(_table_title(c["table"]))
                    df = data.table(c["table"])
                    if c["x"] not in df.columns or c["y"] not in df.columns:
                        st.warning("This chart's columns are no longer in the table.")
                        continue
                    df[c["y"]] = pd.to_numeric(df[c["y"]], errors="coerce")
                    df = df.dropna(subset=[c["y"]])
                    if c["kind"] == "Line":
                        charts.lines(df, c["x"], [c["y"]], c["y"], 300, key=f"planner_chart_{i}")
                    else:
                        charts.bars(df, c["x"], c["y"], c["y"], height=300, key=f"planner_chart_{i}")


render()
