"""Dashboard: the energy picture in five tabs.

Replaces iesa_dashboard.py and the four modules it imported
(energy_by_souce.py, total_energy.py, electricty.py, gas.py).
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core import charts, data, ui

TABLES = [
    "energy_supply_and_consumption_analysis",
    "primary_energy_supplies_by_source_toe",
    "final_energy_consumption_by_source_toe",
    "annual_electricity_data",
    "electricity_consumption_by_sector_gwh",
    "province_wise_electricity_consumption_gwh",
    "natural_gas_production_and_consumption",
    "sector_wise_energy_consumption",
    "province_wise_energy_consumption",
    "total_imports_lng",
    "total_proved_reserves",
]

SECTIONS = {
    "overview": ":material/dashboard: Overview",
    "sources": ":material/pie_chart: Energy by source",
    "total": ":material/bolt: Total energy",
    "electricity": ":material/electrical_services: Electricity",
    "gas": ":material/local_fire_department: Natural gas",
}


def _yearly(key: str, year: str = "Year") -> pd.DataFrame:
    """A table with numeric values, sorted by year."""
    df = data.numeric(data.table(key), skip=(year, "Class"))
    return data.with_year(df, year)


def _latest(df: pd.DataFrame, column: str):
    """The most recent non-empty value in a column and the year it belongs to."""
    filled = df.dropna(subset=[column])
    if filled.empty:
        return None, "no data"
    row = filled.iloc[-1]
    return row[column], str(row.get("Year", row.get("YEAR", "")))


def _change(df: pd.DataFrame, column: str) -> str:
    """Change of the latest value against the year before, as text."""
    filled = df.dropna(subset=[column])
    if len(filled) < 2 or not filled[column].iloc[-2]:
        return ""
    pct = (filled[column].iloc[-1] - filled[column].iloc[-2]) / filled[column].iloc[-2] * 100
    return f"{pct:+.1f}% on the year before"


# --- Overview ----------------------------------------------------------------

def overview() -> None:
    analysis = _yearly("energy_supply_and_consumption_analysis", "YEAR")
    analysis["YEAR"] = analysis["_year"].astype(str)
    elec = _yearly("annual_electricity_data")
    gas = _yearly("natural_gas_production_and_consumption")
    supply = _yearly("primary_energy_supplies_by_source_toe")

    tpes, tpes_year = _latest(analysis, "Total Primary Energy Supply (MTOE)")
    tfc, tfc_year = _latest(analysis, "Total Final Consumption of Energy (MTOE)")
    gen, gen_year = _latest(elec, "Generation (GWh)")
    gas_prod, gas_year = _latest(gas, "Production in billion")
    ui.stat_cards(
        [
            (f"Primary energy supply, {tpes_year}", f"{ui.fmt_number(tpes, 1)} MTOE", "", "", _change(analysis, "Total Primary Energy Supply (MTOE)")),
            (f"Final energy consumption, {tfc_year}", f"{ui.fmt_number(tfc, 1)} MTOE", "", "", _change(analysis, "Total Final Consumption of Energy (MTOE)")),
            (f"Electricity generation, {gen_year}", f"{ui.fmt_number(gen)} GWh", "", "", _change(elec, "Generation (GWh)")),
            (f"Natural gas production, {gas_year}", f"{ui.fmt_number(gas_prod, 0)} Bcf", "", "", _change(gas, "Production in billion")),
        ]
    )

    left, right = st.columns(2)
    with left, st.container(key="card_ov_trend"):
        st.markdown("#### Energy supply and consumption")
        charts.lines(
            analysis, "YEAR",
            ["Total Primary Energy Supply (MTOE)", "Total Final Consumption of Energy (MTOE)"],
            "MTOE", key="ov_trend",
        )
    with right, st.container(key="card_ov_mix"):
        latest = supply.iloc[-1]
        st.markdown(f"#### Where the energy came from in {latest['Year']}")
        sources = [c for c in data.value_columns(supply, skip=("Total", "Imports", "Percent"))]
        charts.ranked(latest[sources], key="ov_mix")

    st.markdown("#### Explore the rest of the platform")
    ui.feature_cards(
        [
            ("Scenario analysis", "Pick an energy scenario and see how the years group into clusters.", "hub", "green"),
            ("Prediction engine", "Train forecasting models on any table and compare their accuracy.", "online_prediction", "amber"),
            ("Wisdom mining", "Find rules and unusual patterns hidden in the yearly data.", "psychology", "blue"),
            ("IESA assistant", "Ask for recommendations written from the data.", "smart_toy", "red"),
        ]
    )


# --- Energy by source ----------------------------------------------------------

def sources() -> None:
    supply = _yearly("primary_energy_supplies_by_source_toe")
    use = _yearly("final_energy_consumption_by_source_toe")
    supply_cols = data.value_columns(supply, skip=("Total", "Imports", "Percent"))
    use_cols = data.value_columns(use, skip=("Total",))

    st.subheader("Primary energy supply by source", anchor=False)
    st.caption("Tonnes of oil equivalent (TOE) per year.")
    with st.container(key="card_src_supply"):
        charts.stacked(supply, "Year", supply_cols, "TOE", key="src_supply_stack")
    with st.expander("Each source on its own", icon=":material/grid_view:"):
        charts.small_multiples(supply, "Year", supply_cols, key="src_supply")

    st.subheader("Final energy consumption by source", anchor=False)
    st.caption("Tonnes of oil equivalent (TOE) per year.")
    left, right = st.columns([3, 2])
    with left, st.container(key="card_src_use"):
        charts.stacked(use, "Year", use_cols, "TOE", key="src_use_stack")
    with right, st.container(key="card_src_use_share"):
        st.markdown(f"**Share by source in {use['Year'].iloc[-1]}**")
        charts.ranked(use.iloc[-1][use_cols], key="src_use_rank")
    with st.expander("Each source on its own", icon=":material/grid_view:"):
        charts.small_multiples(use, "Year", use_cols, key="src_use")


# --- Total energy ------------------------------------------------------------

def total() -> None:
    df = _yearly("energy_supply_and_consumption_analysis", "YEAR")
    df["YEAR"] = df["_year"].astype(str)
    supply_col = "Total Primary Energy Supply (MTOE)"
    use_col = "Total Final Consumption of Energy (MTOE)"
    gap_col = "Supply & Consumption Gap (MTOE)"

    cards = []
    for label, column, icon, tone in [
        ("Total energy supply", supply_col, "bolt", "green"),
        ("Total consumption", use_col, "factory", "blue"),
        ("Supply and consumption gap", gap_col, "compare_arrows", "amber"),
        ("Total system losses", "Total Losses", "trending_down", "red"),
    ]:
        value, year = _latest(df, column)
        cards.append((label, f"{ui.fmt_number(value, 2)} MTOE", icon, tone, year))
    ui.stat_cards(cards)

    with st.container(key="card_tot_trend"):
        st.markdown("#### Supply, consumption and the gap between them")
        charts.lines(df, "YEAR", [supply_col, use_col, gap_col], "MTOE", key="tot_trend")

    left, right = st.columns(2)
    with left, st.container(key="card_tot_loss"):
        st.markdown("#### Where energy is lost")
        losses = df.rename(columns={"Transformation losses (TTOE)": "Transformation losses", "T&D losses (TTOE)": "Transmission and distribution losses"})
        charts.stacked(losses, "YEAR", ["Transformation losses", "Transmission and distribution losses"], "Thousand TOE", 360, key="tot_loss")
    with right, st.container(key="card_tot_ratio"):
        st.markdown("#### Share of supply that reaches final use")
        df["Utilisation ratio (%)"] = (df[use_col] / df[supply_col] * 100).round(2)
        charts.lines(df, "YEAR", ["Utilisation ratio (%)"], "% of supply", 360, key="tot_ratio")
        st.caption("Final consumption divided by primary supply. Higher is better.")

    if "Class" in df.columns and df["Class"].notna().any():
        with st.container(key="card_tot_class"):
            st.markdown("#### Sustainability class by year")
            st.dataframe(
                df[["YEAR", "Savings", "% Savings", "Class"]].rename(columns={"YEAR": "Year"}),
                hide_index=True,
                column_config={
                    "Savings": st.column_config.NumberColumn("Savings (MTOE)", format="%.2f"),
                    "% Savings": st.column_config.NumberColumn("Savings (%)", format="%.2f"),
                },
            )

    with st.expander("See the full table", icon=":material/table_rows:"):
        st.dataframe(df.drop(columns=["_year"]), hide_index=True)


# --- Electricity -------------------------------------------------------------

def electricity() -> None:
    e = _yearly("annual_electricity_data")
    sector = _yearly("electricity_consumption_by_sector_gwh")
    province = _yearly("province_wise_electricity_consumption_gwh")

    last = e.dropna(subset=["Generation (GWh)"]).iloc[-1]
    imports = 0 if pd.isna(last["Imports (GWh)"]) else last["Imports (GWh)"]
    # What the installed capacity could produce running all year, in GWh.
    possible = last["Installed Capacity (MW)"] * 8760 / 1000
    available = last["Generation (GWh)"] + imports
    ui.stat_cards(
        [
            ("Capacity factor", f"{last['Generation (GWh)'] / possible * 100:.1f}%" if possible else "–", "speed", "green", "generation against full-year capacity"),
            ("Import dependency", f"{imports / available * 100:.1f}%" if available else "–", "south_west", "red", "of available electricity"),
            ("Consumption rate", f"{last['Consumption (GWh)'] / available * 100:.1f}%" if available else "–", "bolt", "amber", "of available electricity"),
            ("Latest year", str(last["Year"]), "calendar_month", "blue"),
        ]
    )

    left, right = st.columns(2)
    with left, st.container(key="card_el_supply"):
        st.markdown("#### Generation, imports and consumption")
        charts.lines(e, "Year", ["Generation (GWh)", "Imports (GWh)", "Consumption (GWh)"], "GWh", key="el_supply")
    with right, st.container(key="card_el_cap"):
        st.markdown("#### Installed capacity")
        charts.bars(e, "Year", "Installed Capacity (MW)", "MW", height=380, key="el_cap")

    st.subheader("By sector", anchor=False)
    sector_cols = data.value_columns(sector, skip=("Total",))
    left, right = st.columns([3, 2])
    with left, st.container(key="card_el_sector"):
        st.markdown("#### How consumption is split between sectors")
        charts.stacked(sector, "Year", sector_cols, "GWh", key="el_sector")
    with right, st.container(key="card_el_sector_share"):
        st.markdown(f"#### Share by sector in {sector['Year'].iloc[-1]}")
        charts.ranked(sector.iloc[-1][sector_cols], key="el_sector_rank")
    with st.container(key="card_el_sector_pick"):
        picked = st.pills("Compare sectors over time", sector_cols, selection_mode="multi", default=sector_cols[:3], key="el_sector_pick")
        if picked:
            charts.lines(sector, "Year", picked[: charts.MAX_SERIES], "GWh", key="el_sector_lines")
        else:
            st.info("Pick at least one sector.")

    st.subheader("By province", anchor=False)
    province_cols = data.value_columns(province, skip=("T&D Losses",))
    left, right = st.columns([3, 2])
    with left, st.container(key="card_el_prov"):
        st.markdown("#### Consumption by province")
        charts.lines(province, "Year", province_cols, "GWh", key="el_prov")
    with right, st.container(key="card_el_prov_share"):
        st.markdown(f"#### Share by province in {province['Year'].iloc[-1]}")
        charts.ranked(province.iloc[-1][province_cols], key="el_prov_rank")
    if "T&D Losses" in province.columns:
        with st.container(key="card_el_losses"):
            st.markdown("#### Transmission and distribution losses")
            charts.bars(province, "Year", "T&D Losses", "GWh", color=ui.RED, key="el_losses")


# --- Natural gas -------------------------------------------------------------

def gas() -> None:
    g = _yearly("natural_gas_production_and_consumption")
    prod, use = "Production in billion", "consumption in billion"
    g = g.rename(columns={prod: "Production", use: "Consumption"})
    # Positive when more gas was produced than used.
    g["Balance"] = g["Production"] - g["Consumption"]

    last = g.iloc[-1]
    surplus = last["Balance"]
    ui.stat_cards(
        [
            ("Gas production", f"{ui.fmt_number(last['Production'], 1)} Bcf", "oil_barrel", "green", _change(g, "Production")),
            ("Gas consumption", f"{ui.fmt_number(last['Consumption'], 1)} Bcf", "local_fire_department", "red", _change(g, "Consumption")),
            ("Surplus" if surplus >= 0 else "Deficit", f"{ui.fmt_number(abs(surplus), 1)} Bcf", "balance", "amber", f"in {last['Year']}"),
            ("Consumption against production", f"{g['Consumption'].sum() / g['Production'].sum() * 100:.1f}%", "percent", "blue", "all years together"),
        ]
    )
    st.caption("Volumes in billion cubic feet (Bcf).")

    left, right = st.columns(2)
    with left, st.container(key="card_gas_trend"):
        st.markdown("#### Production and consumption")
        charts.lines(g, "Year", ["Production", "Consumption"], "Bcf", key="gas_trend")
    with right, st.container(key="card_gas_balance"):
        st.markdown("#### Surplus or deficit each year")
        charts.balance(g, "Year", "Balance", "Bcf", key="gas_balance")

    sector = _yearly("sector_wise_energy_consumption")
    sector_cols = data.value_columns(sector, skip=("Total",))
    province = data.numeric(data.table("province_wise_energy_consumption"), skip=("Province",))
    province = province[~province["Province"].astype(str).str.lower().eq("total")]
    left, right = st.columns([3, 2])
    with left, st.container(key="card_gas_sector"):
        st.markdown("#### Gas use by sector")
        charts.stacked(sector, "Year", sector_cols, "As reported", key="gas_sector")
    with right, st.container(key="card_gas_prov"):
        st.markdown("#### Gas use by province")
        charts.ranked(province.set_index("Province")["Consumption"], key="gas_prov")

    lng = _yearly("total_imports_lng")
    reserves = _yearly("total_proved_reserves")
    left, right = st.columns(2)
    with left, st.container(key="card_gas_lng"):
        st.markdown("#### LNG import bill")
        charts.bars(lng, "Year", "Imports value (Million US $)", "Million US $", color=ui.AMBER, key="gas_lng")
    with right, st.container(key="card_gas_res"):
        st.markdown("#### Proved reserves")
        reserves["Year"] = reserves["_year"].astype(str)
        charts.bars(reserves, "Year", "Proved Reserves (TCM)", "Trillion cubic metres", color=ui.BLUE, key="gas_res")


RENDER = {"overview": overview, "sources": sources, "total": total, "electricity": electricity, "gas": gas}


def render() -> None:
    ui.hero("Energy dashboard", "Pakistan's energy supply, consumption, electricity and gas, year by year.")
    data.data_panel(TABLES)
    section = st.segmented_control(
        "Section", list(SECTIONS), format_func=SECTIONS.get, default="overview", required=True,
        key="dash_section", label_visibility="collapsed", width="stretch",
    )
    try:
        RENDER[section]()
    except KeyError as missing:
        st.error(
            f"A column this section needs is missing: {missing}. If you uploaded your own file, "
            "compare it with the sample, or switch back to the sample under 'Data for this page'.",
            icon=":material/error:",
        )


render()
