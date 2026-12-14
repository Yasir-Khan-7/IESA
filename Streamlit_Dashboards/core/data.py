"""The data layer.

The original IESA pages read their tables from a MySQL database. A public
deployment has no database, so every table now comes from one of two places:

1. the sample CSV shipped in `sample_data/` (the same rows as the database
   dump in `Database/iesa_db_v2.sql`), or
2. a CSV the visitor uploads for that table, kept for their session only.

Pages never read files themselves. They call `table("name")` and get a clean
DataFrame, and they call `data_panel([...])` to show the "use the sample or
upload your own" controls for the tables they need.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import streamlit as st

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"


@dataclass(frozen=True)
class Dataset:
    key: str        # table name, also the CSV file name
    title: str      # name shown to people
    group: str      # Electricity, Gas or Energy
    about: str      # one line on what the table holds
    year: str | None = "Year"  # the column holding the year, if any


DATASETS: dict[str, Dataset] = {
    d.key: d
    for d in [
        Dataset("annual_electricity_data", "Annual electricity", "Electricity",
                "Installed capacity, generation, imports and consumption per year."),
        Dataset("electricity_consumption_by_sector_gwh", "Electricity use by sector", "Electricity",
                "Electricity consumption in GWh for each sector per year."),
        Dataset("province_wise_electricity_consumption_gwh", "Electricity use by province", "Electricity",
                "Electricity consumption in GWh for each province per year."),
        Dataset("provincial_energy_distribution_and_transmission_losses", "Transmission and distribution losses", "Electricity",
                "Transmission and distribution losses per year."),
        Dataset("natural_gas_production_and_consumption", "Natural gas production and consumption", "Gas",
                "Gas produced and consumed per year, and the gap between them."),
        Dataset("sector_wise_energy_consumption", "Gas use by sector", "Gas",
                "Natural gas consumption for each sector per year."),
        Dataset("province_wise_energy_consumption", "Gas use by province", "Gas",
                "Natural gas consumption and share for each province.", year=None),
        Dataset("total_imports_lng", "LNG imports", "Gas",
                "LNG import volume and value per year."),
        Dataset("total_proved_reserves", "Proved gas reserves", "Gas",
                "Proved natural gas reserves in trillion cubic metres."),
        Dataset("primary_energy_supplies_by_source_toe", "Primary energy supply by source", "Energy",
                "Primary energy supply in TOE for each source per year."),
        Dataset("final_energy_consumption_by_source_toe", "Final energy consumption by source", "Energy",
                "Final energy consumption in TOE for each source per year."),
        Dataset("energy_supply_and_consumption_analysis", "Energy supply and consumption analysis", "Energy",
                "Supply, consumption, losses, savings and a sustainability class per year.", year="YEAR"),
        Dataset("scenario_definitions", "Scenario list", "Energy",
                "The scenarios offered on the Scenario analysis page.", year=None),
    ]
}

GROUPS = ["Electricity", "Gas", "Energy"]


# --- reading -----------------------------------------------------------------

def _clean(df: pd.DataFrame) -> pd.DataFrame:
    """Tidy column names: no stray spaces at the ends or doubled inside."""
    df = df.copy()
    df.columns = [" ".join(str(c).split()) for c in df.columns]
    return df


@st.cache_data(show_spinner=False)
def sample(key: str) -> pd.DataFrame:
    """The sample rows for a table, exactly as shipped."""
    return _clean(pd.read_csv(SAMPLE_DIR / f"{key}.csv"))


def sample_csv(key: str) -> bytes:
    return (SAMPLE_DIR / f"{key}.csv").read_bytes()


def _store() -> dict[str, pd.DataFrame]:
    return st.session_state.setdefault("_tables", {})


def is_custom(key: str) -> bool:
    """True when the visitor replaced this table for their session."""
    return key in _store()


def table(key: str) -> pd.DataFrame:
    """The current rows for a table: the visitor's version if any, else the sample.

    Always returns a copy, so a page can change it freely.
    """
    store = _store()
    return (store[key] if key in store else sample(key)).copy()


def set_table(key: str, df: pd.DataFrame) -> None:
    _store()[key] = _clean(df)


def reset_table(key: str) -> None:
    _store().pop(key, None)


def reset_all() -> None:
    _store().clear()


# --- helpers pages share -----------------------------------------------------

def year_start(value) -> int | None:
    """'2002-03' -> 2002, 2005.0 -> 2005. Returns None when there is no year."""
    text = str(value).strip()
    digits = text[:4]
    if digits.isdigit():
        return int(digits)
    try:
        return int(float(text))
    except ValueError:
        return None


def with_year(df: pd.DataFrame, column: str = "Year") -> pd.DataFrame:
    """Add a numeric `_year` column (the first year of '2002-03') and sort by it."""
    out = df.copy()
    out["_year"] = out[column].map(year_start)
    out = out.dropna(subset=["_year"])
    out["_year"] = out["_year"].astype(int)
    return out.sort_values("_year").reset_index(drop=True)


def numeric(df: pd.DataFrame, skip: tuple[str, ...] = ()) -> pd.DataFrame:
    """Turn every column except `skip` into numbers. Unreadable cells become empty."""
    out = df.copy()
    for col in out.columns:
        if col not in skip:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    return out


def value_columns(df: pd.DataFrame, skip: tuple[str, ...] = ()) -> list[str]:
    """The numeric columns of a table, minus the year and any in `skip`."""
    hidden = {"Year", "YEAR", "_year", "id", *skip}
    return [c for c in df.columns if c not in hidden and pd.api.types.is_numeric_dtype(df[c])]


# --- the "sample or upload" panel -------------------------------------------

def _check_upload(key: str, df: pd.DataFrame) -> str | None:
    """Return a problem with an uploaded table, or None when it can be used."""
    expected = list(sample(key).columns)
    got = list(_clean(df).columns)
    missing = [c for c in expected if c not in got]
    if missing:
        return "These columns are missing: " + ", ".join(missing) + ". Download the sample to see the expected layout."
    if df.empty:
        return "The file has no rows."
    return None


def data_panel(keys: list[str], expanded: bool = False) -> None:
    """Controls for the tables a page uses: see them, download the sample, or upload your own.

    An upload replaces that table for the visitor's session on every page.
    """
    custom = [k for k in keys if is_custom(k)]
    label = "Data for this page"
    label += f" · {len(custom)} of {len(keys)} replaced by your upload" if custom else " · using the sample data"
    with st.expander(label, icon=":material/database:", expanded=expanded):
        st.caption(
            "Each table starts with sample data. Download a sample to see the layout, change it, "
            "and upload it to see the page work with your numbers. Uploads stay in your browser session."
        )
        version = st.session_state.setdefault("_upload_version", 0)
        for key in keys:
            ds = DATASETS[key]
            row = st.container(key=f"card_data_{key}")
            with row:
                top = st.container(horizontal=True, vertical_alignment="center")
                top.markdown(f"**{ds.title}**")
                top.badge("Your upload" if is_custom(key) else "Sample", color="red" if is_custom(key) else "primary")
                st.caption(f"{ds.about} {len(table(key)):,} rows.")
                actions = st.columns([1, 2, 1], vertical_alignment="bottom")
                actions[0].download_button(
                    "Download sample",
                    sample_csv(key),
                    f"{key}.csv",
                    "text/csv",
                    icon=":material/download:",
                    key=f"dl_{key}",
                    on_click="ignore",
                    width="stretch",
                )
                uploaded = actions[1].file_uploader(
                    f"Upload {ds.title}",
                    type=["csv"],
                    key=f"up_{key}_{version}",
                    label_visibility="collapsed",
                )
                if uploaded is not None and st.session_state.get(f"_loaded_{key}") != uploaded.file_id:
                    try:
                        frame = pd.read_csv(uploaded)
                        problem = _check_upload(key, frame)
                    except Exception as error:  # not a CSV, wrong encoding, ...
                        frame, problem = None, f"Could not read that file as CSV: {error}"
                    if problem:
                        st.error(problem, icon=":material/error:")
                    else:
                        set_table(key, frame)
                        st.session_state[f"_loaded_{key}"] = uploaded.file_id
                        st.rerun()
                if is_custom(key):
                    actions[2].button(
                        "Back to sample",
                        icon=":material/restart_alt:",
                        key=f"reset_{key}",
                        on_click=_reset_one,
                        args=(key,),
                        width="stretch",
                    )
                with st.popover("Preview", icon=":material/visibility:"):
                    st.dataframe(table(key), hide_index=True)


def _reset_one(key: str) -> None:
    reset_table(key)
    st.session_state.pop(f"_loaded_{key}", None)
    st.session_state["_upload_version"] = st.session_state.get("_upload_version", 0) + 1
