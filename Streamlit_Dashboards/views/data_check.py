"""Data check: look over a spreadsheet before using it.

Replaces iesa_input_entry_operator.py. Upload a CSV or Excel file, see a
quality report, clean it, chart it and download the cleaned version.
"""

from __future__ import annotations

from io import BytesIO

import pandas as pd
import streamlit as st

from core import charts, data, ui


def _quality(df: pd.DataFrame) -> pd.DataFrame:
    total = max(len(df), 1)
    return pd.DataFrame(
        {
            "Column": df.columns,
            "Filled": [100 * df[c].notna().sum() / total for c in df.columns],
            "Empty cells": [int(df[c].isna().sum()) for c in df.columns],
            "Repeated values": [int(df[c].duplicated(keep=False).sum()) for c in df.columns],
            "Type": ["Number" if pd.api.types.is_numeric_dtype(df[c]) else "Text" for c in df.columns],
        }
    )


def _clean(df: pd.DataFrame) -> tuple[pd.DataFrame, int, int]:
    """Tidy names, drop repeated rows, fill empty cells. Returns the result and what changed."""
    out = df.copy()
    out.columns = [str(c).strip().lower().replace(" ", "_") for c in out.columns]
    before = len(out)
    out = out.drop_duplicates().reset_index(drop=True)
    empty = int(out.isna().sum().sum())
    for col in out.columns:
        if pd.api.types.is_numeric_dtype(out[col]):
            out[col] = out[col].fillna(0)
        else:
            out[col] = out[col].fillna("null")
    return out, before - len(out), empty


def _use_sample() -> None:
    st.session_state["check_df"] = data.table("annual_electricity_data")
    st.session_state["check_name"] = "Sample: annual electricity"
    st.session_state.pop("check_clean", None)


def render() -> None:
    ui.hero("Data check", "Upload a spreadsheet, see what is missing or repeated, clean it and download the result.")

    with st.container(key="card_check_upload"):
        st.markdown("#### :material/upload_file: Your file")
        uploaded = st.file_uploader("Upload a CSV or Excel file", type=["csv", "xlsx"], key="check_upload")
        if uploaded is not None and st.session_state.get("check_file_id") != uploaded.file_id:
            try:
                frame = pd.read_excel(uploaded) if uploaded.name.lower().endswith(".xlsx") else pd.read_csv(uploaded)
                st.session_state["check_df"] = frame
                st.session_state["check_name"] = uploaded.name
                st.session_state["check_file_id"] = uploaded.file_id
                st.session_state.pop("check_clean", None)
            except Exception as error:
                st.error(f"Could not read that file: {error}", icon=":material/error:")
        st.button("Use a sample file instead", icon=":material/science:", on_click=_use_sample)

    df = st.session_state.get("check_df")
    if df is None:
        ui.feature_cards(
            [
                ("Quality report", "Empty cells and repeated values, column by column.", "fact_check", "green"),
                ("Clean up", "Tidy column names, drop repeated rows and fill the gaps.", "cleaning_services", "amber"),
                ("Chart it", "Plot any two columns to spot odd values.", "show_chart", "red"),
            ]
        )
        return

    clean = st.session_state.get("check_clean")
    current = clean["df"] if clean else df
    st.subheader(st.session_state.get("check_name", "Your file"), anchor=False)
    ui.stat_cards(
        [
            ("Rows", f"{len(current):,}", "table_rows", "green"),
            ("Columns", current.shape[1], "view_column", "blue"),
            ("Repeated rows", f"{int(current.duplicated().sum()):,}", "content_copy", "amber"),
            ("Empty cells", f"{int(current.isna().sum().sum()):,}", "check_box_outline_blank", "red"),
        ]
    )

    report_tab, clean_tab, chart_tab = st.tabs([":material/fact_check: Quality report", ":material/cleaning_services: Clean", ":material/show_chart: Chart"])

    with report_tab:
        st.dataframe(
            _quality(current), hide_index=True,
            column_config={"Filled": st.column_config.ProgressColumn("Filled", format="%.0f%%", min_value=0, max_value=100)},
        )
        st.caption("Repeated values are normal for categories. They matter for columns that should be unique, such as a year or an ID.")
        with st.expander("See the rows", icon=":material/table_rows:"):
            st.dataframe(current, hide_index=True)

    with clean_tab:
        st.write("Cleaning makes column names lower case with underscores, removes repeated rows, and fills empty cells (0 for numbers, 'null' for text).")
        if st.button("Clean this file", type="primary", icon=":material/cleaning_services:"):
            cleaned, removed, filled = _clean(df)
            st.session_state["check_clean"] = {"df": cleaned, "removed": removed, "filled": filled}
            st.rerun()
        if clean:
            st.success(f"Done. {clean['removed']:,} repeated rows removed and {clean['filled']:,} empty cells filled.", icon=":material/check_circle:")
            st.dataframe(clean["df"].head(20), hide_index=True)
            buffer = BytesIO()
            clean["df"].to_excel(buffer, index=False)
            downloads = st.container(horizontal=True)
            downloads.download_button("Download as Excel", buffer.getvalue(), "processed_data.xlsx",
                                      "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                      icon=":material/download:", type="primary", on_click="ignore")
            downloads.download_button("Download as CSV", clean["df"].to_csv(index=False), "processed_data.csv", "text/csv",
                                      icon=":material/download:", on_click="ignore")

    with chart_tab:
        numbers = [c for c in current.columns if pd.api.types.is_numeric_dtype(current[c])]
        if current.shape[1] < 2 or not numbers:
            st.info("The file needs at least two columns, one of them numeric, to draw a chart.")
        else:
            pick = st.columns(3)
            x = pick[0].selectbox("Across (x axis)", list(current.columns))
            y = pick[1].selectbox("Value (y axis)", [c for c in numbers if c != x] or numbers)
            kind = pick[2].segmented_control("Chart", ["Line", "Bar"], default="Line", required=True)
            with st.container(key="card_check_chart"):
                if kind == "Line":
                    charts.lines(current, x, [y], y, key="check_line")
                else:
                    charts.bars(current, x, y, y, height=380, key="check_bar")


render()
