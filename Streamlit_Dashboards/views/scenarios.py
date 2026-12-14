"""Scenario analysis: pick energy scenarios, read the trend, group the years with k-means.

Replaces iesa_scenerio_analysis_with_k_means.py (and the older
iesa_scenerio_analysis.py, whose PDF report is kept here).
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from core import charts, data, llm, report, ui


def _growth(series: pd.Series) -> pd.Series:
    """Change against the year before, in percent."""
    return series.pct_change(fill_method=None) * 100


def _yearly(key: str, year: str = "Year") -> pd.DataFrame:
    df = data.with_year(data.numeric(data.table(key), skip=(year, "Class")), year)
    df["Year"] = df[year].astype(str) if year == "Year" else df["_year"].astype(str)
    return df


# Each scenario: the tables it reads and how its columns are worked out.
# These are the queries the MySQL version ran, written with pandas.
def _electricity_demand():
    df = _yearly("annual_electricity_data")
    return df.assign(**{"Growth rate (%)": _growth(df["Consumption (GWh)"])})[["Year", "Consumption (GWh)", "Growth rate (%)"]]


def _renewables():
    df = _yearly("primary_energy_supplies_by_source_toe")
    share = df["Renewable Electricity"] / df["Total"] * 100
    return df.assign(**{"Renewable share (%)": share})[["Year", "Renewable Electricity", "Total", "Renewable share (%)"]]


def _power_shortage():
    df = _yearly("annual_electricity_data")
    gap = df["Generation (GWh)"] - df["Consumption (GWh)"]
    return df.assign(**{"Surplus or deficit": gap})[["Year", "Generation (GWh)", "Consumption (GWh)", "Surplus or deficit"]]


def _industrial():
    df = _yearly("electricity_consumption_by_sector_gwh")
    return df.assign(**{"Industrial growth rate (%)": _growth(df["Industrial"])})[["Year", "Industrial", "Industrial growth rate (%)"]]


def _gas_demand():
    df = _yearly("natural_gas_production_and_consumption")
    return df.assign(**{"Growth rate (%)": _growth(df["Natural Gas Consumption"])})[["Year", "Natural Gas Consumption", "Growth rate (%)"]]


def _gas_balance():
    df = _yearly("natural_gas_production_and_consumption")
    gap = df["Natural Gas Production"] - df["Natural Gas Consumption"]
    return df.assign(**{"Surplus or deficit": gap})[["Year", "Natural Gas Production", "Natural Gas Consumption", "Surplus or deficit"]]


def _lng():
    return _yearly("total_imports_lng")[["Year", "Imports"]]


def _energy_balance():
    df = _yearly("energy_supply_and_consumption_analysis", "YEAR")
    supply, use = "Total Primary Energy Supply (MTOE)", "Total Final Consumption of Energy (MTOE)"
    return df.assign(**{"Surplus or deficit": df[supply] - df[use]})[["Year", supply, use, "Surplus or deficit"]]


def _sector_changes():
    return _yearly("sector_wise_energy_consumption")[["Year", "Total"]]


SCENARIOS = {
    "Future Electricity Demand Growth": (_electricity_demand, ["annual_electricity_data"]),
    "Renewable Energy Contribution": (_renewables, ["primary_energy_supplies_by_source_toe"]),
    "Power Shortage Risk": (_power_shortage, ["annual_electricity_data"]),
    "Impact of Industrial Expansion on Electricity Demand": (_industrial, ["electricity_consumption_by_sector_gwh"]),
    "Future Gas Demand Forecast": (_gas_demand, ["natural_gas_production_and_consumption"]),
    "Gas Production vs. Consumption Balance": (_gas_balance, ["natural_gas_production_and_consumption"]),
    "Supply Chain Disruptions in Gas Imports": (_lng, ["total_imports_lng"]),
    "Total Energy Demand vs. Supply Balance": (_energy_balance, ["energy_supply_and_consumption_analysis"]),
    "Sector-Wise Energy Consumption Changes": (_sector_changes, ["sector_wise_energy_consumption"]),
}

PROMPT = (
    "Analyze the following dataset based on actual trends:\n\n{table}\n\nScenario: {scenario}\n\n"
    "Provide a concise yet informative analysis with 2-3 main sections. Each section should have a clear heading "
    "and 2-3 bullet points with specific insights. Focus exclusively on the data provided.\n\n"
    "Format your response as follows:\n\n"
    "## Key Trend Analysis\n- Include specific numbers and percentages from the data\n- Highlight the most significant pattern observed\n\n"
    "## Impact Assessment\n- Describe direct implications based on the data\n- Use comparative analysis when relevant\n\n"
    "Keep each bullet point concise but informative with data-backed observations."
)


def _catalogue() -> dict[str, list[str]]:
    """Scenarios grouped by category, from the scenario list table."""
    listing = data.table("scenario_definitions")
    groups: dict[str, list[str]] = {}
    for _, row in listing.iterrows():
        if row["scenario"] in SCENARIOS:
            groups.setdefault(str(row["category"]), []).append(row["scenario"])
    return groups or {"All": list(SCENARIOS)}


def _analyse(scenario: str, df: pd.DataFrame) -> None:
    with st.spinner(f"Writing the analysis for {scenario}"):
        text, problem = llm.ask_once(PROMPT.format(table=df.round(2).to_string(index=False), scenario=scenario))
    if problem:
        st.session_state["scenario_problem"] = problem
    else:
        st.session_state.setdefault("scenario_analyses", {})[scenario] = text


def _cluster(df: pd.DataFrame, features: list[str], k: int) -> dict:
    """K-means on standardised features. Rows with gaps are left out."""
    rows = df.dropna(subset=features)
    scaled = StandardScaler().fit_transform(rows[features])
    model = KMeans(n_clusters=k, random_state=42, n_init=10)
    out = rows.copy()
    out["Cluster"] = [f"Cluster {i + 1}" for i in model.fit_predict(scaled)]
    result = {"data": out, "inertia": float(model.inertia_), "features": features, "k": k, "variance": None}
    if len(features) > 2:
        pca = PCA(n_components=2)
        points = pca.fit_transform(scaled)
        out["Component 1"], out["Component 2"] = points[:, 0], points[:, 1]
        result["variance"] = pca.explained_variance_ratio_
    return result


def _cluster_section(selected: list[str], frames: dict[str, pd.DataFrame]) -> None:
    st.subheader(":material/hub: Group the years with k-means", anchor=False)
    st.caption("K-means puts years with similar values in the same cluster, which makes distinct periods easy to see.")
    with st.container(key="card_tint_cluster"):
        pick = st.columns([2, 3, 2], vertical_alignment="bottom")
        scenario = pick[0].selectbox("Scenario", selected, key="cluster_scenario")
        df = frames[scenario]
        numbers = [c for c in df.columns if c != "Year"]
        features = pick[1].multiselect("Columns to compare", numbers, default=numbers[:2], key=f"cluster_features_{scenario}")
        usable = len(df.dropna(subset=features)) if features else 0
        top = max(2, min(10, usable - 1))
        k = pick[2].slider("Number of clusters", 2, top, min(3, top), key=f"cluster_k_{scenario}", disabled=usable < 3)
        run = st.button("Run clustering", type="primary", icon=":material/play_arrow:", disabled=not features or usable < 3)
        if usable < 3 and features:
            st.caption("This scenario has too few complete rows to cluster.")
    if run:
        st.session_state["cluster_result"] = {"scenario": scenario, **_cluster(df, features, k)}

    result = st.session_state.get("cluster_result")
    if not result or result["scenario"] not in selected:
        return
    out, features = result["data"], result["features"]
    ui.stat_cards(
        [
            ("Scenario", result["scenario"], "hub", "green"),
            ("Clusters", result["k"], "bubble_chart", "blue"),
            ("Columns used", len(features), "view_column", "amber"),
            ("Inertia", ui.fmt_number(result["inertia"], 2), "compress", "red", "lower means tighter clusters"),
        ]
    )
    left, right = st.columns([3, 2])
    with left, st.container(key="card_cluster_chart"):
        if result["variance"] is not None:
            x, y = "Component 1", "Component 2"
            st.caption(f"More than two columns, so the chart shows two combined axes that keep {result['variance'][:2].sum():.0%} of the variation.")
        else:
            x, y = features[0], features[-1]
        fig = px.scatter(out, x=x, y=y, color="Cluster", hover_data=["Year"], color_discrete_sequence=ui.SERIES,
                         category_orders={"Cluster": sorted(out["Cluster"].unique())})
        fig.update_traces(marker=dict(size=12, line=dict(width=2, color="#ffffff")))
        ui.show(fig, 400, key="cluster_scatter")
    with right, st.container(key="card_cluster_years"):
        st.markdown("#### Which years fall where")
        for name, group in out.groupby("Cluster"):
            st.markdown(f"**{name}** ({len(group)} years)")
            st.caption(", ".join(group["Year"].astype(str)))
    with st.expander("Cluster statistics", icon=":material/table_chart:"):
        stats = out.groupby("Cluster")[features].agg(["mean", "min", "max", "std"]).round(2)
        stats.columns = [f"{column} · {measure}" for column, measure in stats.columns]
        st.dataframe(stats)


def _pdf(analyses: dict[str, str]) -> bytes:
    doc = report.Report("Scenario analysis report", "Analysis of energy scenarios, written from the data by an AI model.")
    for scenario, text in analyses.items():
        doc.heading(f"Scenario: {scenario}")
        for line in text.split("\n"):
            line = line.strip()
            if line.startswith("#"):
                doc.text(line.lstrip("# "), size=11, color=report.TEAL)
            elif line:
                doc.text(("- " + line[2:]) if line.startswith(("- ", "* ")) else line)
    return doc.finish()


def render() -> None:
    ui.hero("Scenario analysis", "Choose energy scenarios, read the trend in each one, and group similar years together.")
    groups = _catalogue()

    with st.container(key="card_scenario_pick"):
        category = st.segmented_control("Category", list(groups), default=list(groups)[0], required=True, key="scenario_category")
        selected = st.pills("Scenarios", groups[category], selection_mode="multi", default=groups[category][:1], key=f"scenario_pick_{category}")
    data.data_panel(sorted({t for s in (selected or []) for t in SCENARIOS[s][1]} | {"scenario_definitions"}))

    if not selected:
        st.info("Pick at least one scenario above.", icon=":material/touch_app:")
        return

    analyses = st.session_state.setdefault("scenario_analyses", {})
    problem = st.session_state.pop("scenario_problem", None)
    if problem:
        st.warning(problem, icon=":material/warning:")

    frames: dict[str, pd.DataFrame] = {}
    for scenario in selected:
        try:
            frames[scenario] = SCENARIOS[scenario][0]()
        except KeyError as missing:
            st.error(f"{scenario}: the column {missing} is missing from the data. Compare your upload with the sample.", icon=":material/error:")
            continue
        df = frames[scenario]
        head = st.container(horizontal=True, vertical_alignment="center")
        head.subheader(scenario, anchor=False)
        head.button("Analyse with AI", icon=":material/auto_awesome:", key=f"analyse_{scenario}", on_click=_analyse, args=(scenario, df))
        value_cols = [c for c in df.columns if c != "Year"]
        for start in range(0, len(value_cols), 2):
            for col, name in zip(st.columns(2), value_cols[start:start + 2]):
                with col, st.container(key=f"card_sc_{scenario}_{name}"):
                    st.markdown(f"**{name}**")
                    if name == "Surplus or deficit":
                        charts.balance(df.dropna(subset=[name]), "Year", name, "", key=f"sc_{scenario}_{name}")
                    else:
                        charts.lines(df, "Year", [name], "", 320, key=f"sc_{scenario}_{name}")
        if scenario in analyses:
            with st.container(key=f"card_tint_analysis_{scenario}"):
                st.markdown(analyses[scenario])
                st.caption("Written by an AI model from the table above. Check figures against the charts.")
        with st.expander("See the numbers", icon=":material/table_rows:"):
            st.dataframe(df, hide_index=True)

    shown = {s: t for s, t in analyses.items() if s in frames}
    if shown:
        st.download_button("Download the analyses as PDF", _pdf(shown), "IESA_scenario_analysis_report.pdf", "application/pdf",
                           icon=":material/picture_as_pdf:", on_click="ignore")
    if frames:
        st.divider()
        _cluster_section(list(frames), frames)


render()
