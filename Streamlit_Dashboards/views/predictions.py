"""Prediction engine: fit forecasting models to a yearly series and project five years ahead.

Replaces iesa_prediction_engine.py. The four models and their settings are the
same; what is new is an honest accuracy check, so the models can be compared.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from sklearn.svm import SVR

from core import data, report, ui

HORIZON = 5

ABOUT = {
    "Linear": "A straight line through the history. Simple and steady.",
    "Polynomial": "A curve (degree 3) that can bend with the data. Can swing sharply outside the history.",
    "Random Forest": "Many decision trees averaged together. It cannot go beyond values it has seen, so its forecast is flat.",
    "SVR": "Support vector regression with an RBF kernel. Fits smooth curves, and drifts back to the average far from the history.",
}


class _ScaledSVR:
    """SVR on standardised x and y, with predictions turned back into real units."""

    def fit(self, x: np.ndarray, y: np.ndarray) -> "_ScaledSVR":
        self.sx, self.sy = StandardScaler(), StandardScaler()
        self.model = SVR(kernel="rbf", C=100, gamma=0.1, epsilon=0.1)
        self.model.fit(self.sx.fit_transform(x), self.sy.fit_transform(y.reshape(-1, 1)).ravel())
        return self

    def predict(self, x: np.ndarray) -> np.ndarray:
        return self.sy.inverse_transform(self.model.predict(self.sx.transform(x)).reshape(-1, 1)).ravel()


def _make(name: str):
    if name == "Linear":
        return LinearRegression()
    if name == "Polynomial":
        # Centre the years first so the cubic terms stay numerically stable.
        return make_pipeline(StandardScaler(), PolynomialFeatures(degree=3), LinearRegression())
    if name == "Random Forest":
        return RandomForestRegressor(n_estimators=100, random_state=42)
    return _ScaledSVR()


def _run(years: np.ndarray, values: np.ndarray, models: list[str]) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """Fit each model. Returns (forecasts, accuracy, years held back).

    Accuracy is measured by hiding the most recent years, fitting on the rest
    and comparing the forecast with what really happened.
    """
    x = years.reshape(-1, 1).astype(float)
    future = np.arange(years.max() + 1, years.max() + 1 + HORIZON)
    hold = 3 if len(years) >= 10 else (2 if len(years) >= 6 else 0)
    forecasts, scores = {"Year": future}, []
    for name in models:
        forecasts[name] = _make(name).fit(x, values).predict(future.reshape(-1, 1).astype(float))
        if hold:
            guess = _make(name).fit(x[:-hold], values[:-hold]).predict(x[-hold:])
            mae = mean_absolute_error(values[-hold:], guess)
            mape = float(np.mean(np.abs((values[-hold:] - guess) / values[-hold:])) * 100) if np.all(values[-hold:] != 0) else np.nan
            scores.append({"Model": name, "Average error": mae, "Average error (%)": mape})
    return pd.DataFrame(forecasts), pd.DataFrame(scores), hold


def _pdf(title: str, history: pd.DataFrame, forecasts: pd.DataFrame, scores: pd.DataFrame, y: str) -> bytes:
    import matplotlib.pyplot as plt
    from io import BytesIO

    doc = report.Report("Prediction engine report", f"{title}: {y}, forecast {HORIZON} years ahead.")
    fig, ax = plt.subplots(figsize=(7, 3.4), dpi=150)
    ax.plot(history["_year"], history[y], color="#12201f", linewidth=2, marker="o", markersize=3, label="Actual")
    for i, name in enumerate([c for c in forecasts.columns if c != "Year"]):
        ax.plot(forecasts["Year"], forecasts[name], color=ui.SERIES[i], linewidth=2, linestyle="--", marker="o", markersize=3, label=name)
    ax.legend(fontsize=7, frameon=False)
    ax.grid(axis="y", color="#e6eeec")
    ax.tick_params(labelsize=7)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    png = BytesIO()
    fig.savefig(png, format="png")
    plt.close(fig)
    png.seek(0)
    doc.heading("Forecast")
    doc.image(png, width=500, height=243)
    doc.heading("Forecast values")
    for _, row in forecasts.iterrows():
        doc.text(f"{int(row['Year'])}: " + ", ".join(f"{c} {row[c]:,.1f}" for c in forecasts.columns if c != "Year"), size=9)
    if not scores.empty:
        doc.heading("Accuracy on the most recent years")
        for _, row in scores.iterrows():
            doc.text(f"{row['Model']}: average error {row['Average error']:,.1f} ({row['Average error (%)']:.1f}%)", size=9)
    doc.heading("About the models")
    for name in [c for c in forecasts.columns if c != "Year"]:
        doc.text(f"{name}: {ABOUT[name]}", size=9)
    return doc.finish()


def render() -> None:
    ui.hero("Prediction engine", f"Fit four forecasting models to any yearly series and project the next {HORIZON} years.")
    tables = [k for k, d in data.DATASETS.items() if d.year]

    with st.container(key="card_tint_predict"):
        pick = st.columns([2, 2, 3], vertical_alignment="bottom")
        key = pick[0].selectbox("Table", tables, format_func=lambda k: data.DATASETS[k].title, key="pred_table")
        ds = data.DATASETS[key]
        df = data.with_year(data.numeric(data.table(key), skip=(ds.year, "Class")), ds.year)
        columns = data.value_columns(df)
        y = pick[1].selectbox("What to forecast", columns, key=f"pred_y_{key}")
        models = pick[2].pills("Models", list(ABOUT), selection_mode="multi", default=list(ABOUT), key="pred_models")
    data.data_panel([key])

    history = df.dropna(subset=[y])
    if len(history) < 4:
        st.warning("This series has fewer than four years of data, which is too little to forecast.", icon=":material/warning:")
        return
    if not models:
        st.info("Pick at least one model.", icon=":material/touch_app:")
        return

    forecasts, scores, hold = _run(history["_year"].to_numpy(), history[y].to_numpy(dtype=float), models)

    best = scores.sort_values("Average error").iloc[0] if not scores.empty else None
    last_year, last_value = int(history["_year"].iloc[-1]), history[y].iloc[-1]
    cards = [
        ("Years of history", len(history), "calendar_month", "green", f"{int(history['_year'].iloc[0])} to {last_year}"),
        ("Latest actual value", ui.fmt_number(last_value, 0 if abs(last_value) >= 100 else 2), "flag", "blue", str(last_year)),
    ]
    if best is not None:
        end = forecasts[best["Model"]].iloc[-1]
        cards += [
            ("Closest model on recent years", best["Model"], "emoji_events", "amber", f"off by {best['Average error (%)']:.1f}% on average"),
            (f"Its forecast for {int(forecasts['Year'].iloc[-1])}", ui.fmt_number(end, 0 if abs(end) >= 100 else 2), "online_prediction", "red",
             f"{(end - last_value) / last_value * 100:+.1f}% against {last_year}" if last_value else ""),
        ]
    ui.stat_cards(cards)

    with st.container(key="card_pred_chart"):
        st.markdown(f"#### {y}: history and forecast")
        fig = go.Figure()
        fig.add_scatter(x=history["_year"], y=history[y], name="Actual", mode="lines+markers",
                        line=dict(color="#12201f", width=2.5), marker=dict(size=7))
        for i, name in enumerate(models):
            fig.add_scatter(x=forecasts["Year"], y=forecasts[name], name=name, mode="lines+markers",
                            line=dict(color=ui.SERIES[i], width=2, dash="dash"), marker=dict(size=7))
        fig.add_vline(x=last_year + 0.5, line_color="#9fb3af", line_dash="dot")
        fig.update_layout(hovermode="x unified")
        fig.update_xaxes(dtick=2)
        fig.update_yaxes(title_text=y)
        ui.show(fig, 440, key="pred_chart")
        st.caption("Solid line: what happened. Dashed lines: each model's forecast.")

    left, right = st.columns(2)
    with left, st.container(key="card_pred_table"):
        st.markdown("#### Forecast values")
        st.dataframe(forecasts, hide_index=True,
                     column_config={"Year": st.column_config.NumberColumn("Year", format="%d"),
                                    **{m: st.column_config.NumberColumn(m, format="%.1f") for m in models}})
    with right, st.container(key="card_pred_scores"):
        st.markdown("#### How close each model gets")
        if scores.empty:
            st.info("Too few years to hold some back for an accuracy check.")
        else:
            st.dataframe(scores.sort_values("Average error"), hide_index=True,
                         column_config={"Average error": st.column_config.NumberColumn("Average error", format="%.1f"),
                                        "Average error (%)": st.column_config.NumberColumn("Average error (%)", format="%.1f%%")})
            st.caption(f"Each model was fitted without the last {hold} years, then asked to predict them. Lower is better.")

    with st.expander("About the models", icon=":material/info:"):
        for name in models:
            st.markdown(f"**{name}.** {ABOUT[name]}")
    st.download_button("Download the report as PDF", _pdf(ds.title, history, forecasts, scores, y), "IESA_prediction_report.pdf",
                       "application/pdf", icon=":material/picture_as_pdf:", on_click="ignore")


render()
