"""Chart builders shared by the pages.

Every chart in the app is built here, so they all look the same: one colour
per series in a fixed order, a quiet grid, the legend on top and a hover
tooltip. Pages pass a DataFrame and column names and get a drawn chart.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core import ui

MAX_SERIES = len(ui.SERIES)


def _long(df: pd.DataFrame, x: str, ys: list[str]) -> pd.DataFrame:
    return df.melt(id_vars=[x], value_vars=ys, var_name="Series", value_name="Value").dropna(subset=["Value"])


def lines(df: pd.DataFrame, x: str, ys: list[str], y_title: str = "", height: int = 380, key: str | None = None) -> None:
    """One line per column in `ys`."""
    fig = px.line(_long(df, x, ys), x=x, y="Value", color="Series", markers=True, color_discrete_sequence=ui.SERIES)
    fig.update_traces(line=dict(width=2), marker=dict(size=7))
    fig.update_layout(hovermode="x unified")
    fig.update_yaxes(title_text=y_title)
    fig.update_xaxes(title_text="", type="category")
    ui.show(fig, height, legend=len(ys) > 1, key=key)


def bars(df: pd.DataFrame, x: str, y: str, y_title: str = "", color: str = ui.GREEN, height: int = 320, key: str | None = None) -> None:
    """A single series as bars."""
    fig = go.Figure(go.Bar(x=df[x].astype(str), y=df[y], marker_color=color, name=y,
                           hovertemplate="%{x}<br>%{y:,.2f}<extra></extra>"))
    fig.update_yaxes(title_text=y_title)
    fig.update_xaxes(type="category")
    ui.show(fig, height, legend=False, key=key)


def stacked(df: pd.DataFrame, x: str, ys: list[str], y_title: str = "", height: int = 400, key: str | None = None) -> None:
    """Stacked bars: how the parts in `ys` add up over `x`.

    When there are more parts than colours, the smallest ones are folded into
    "Other" so no colour is used twice.
    """
    data = df[[x] + ys].copy()
    if len(ys) > MAX_SERIES:
        order = data[ys].sum().sort_values(ascending=False).index.tolist()
        keep, fold = order[: MAX_SERIES - 1], order[MAX_SERIES - 1:]
        data["Other"] = data[fold].sum(axis=1)
        data = data[[x] + keep + ["Other"]]
        ys = keep + ["Other"]
    fig = px.bar(_long(data, x, ys), x=x, y="Value", color="Series", color_discrete_sequence=ui.SERIES)
    fig.update_traces(marker_line_color="#ffffff", marker_line_width=1,
                      hovertemplate="%{x}<br>%{y:,.2f}<extra>%{fullData.name}</extra>")
    fig.update_layout(barmode="stack")
    fig.update_yaxes(title_text=y_title)
    fig.update_xaxes(title_text="", type="category")
    ui.show(fig, height, key=key)


def ranked(values: pd.Series, x_title: str = "", as_share: bool = True, height: int | None = None, key: str | None = None) -> None:
    """Horizontal bars, largest first. With `as_share` the bars show each part's share of the total."""
    s = pd.to_numeric(values, errors="coerce").dropna()
    s = s[s > 0].sort_values()
    if s.empty:
        st.info("Nothing to show for this selection.")
        return
    shown = s / s.sum() * 100 if as_share else s
    text = [f"{v:.1f}%" for v in shown] if as_share else [f"{v:,.0f}" for v in shown]
    fig = go.Figure(go.Bar(x=shown.values, y=shown.index.astype(str), orientation="h", marker_color=ui.GREEN,
                           text=text, textposition="outside", cliponaxis=False,
                           customdata=s.values, hovertemplate="%{y}<br>%{customdata:,.2f}<extra></extra>"))
    fig.update_xaxes(title_text=x_title or ("Share (%)" if as_share else ""), showgrid=True, gridcolor=ui.GRID)
    fig.update_yaxes(showgrid=False)
    fig.update_xaxes(range=[0, float(shown.max()) * 1.2])  # room for the value labels
    ui.show(fig, height or max(220, 60 + 38 * len(s)), legend=False, key=key)


def small_multiples(df: pd.DataFrame, x: str, ys: list[str], per_row: int = 3, key: str = "sm") -> None:
    """One small bar chart per column, all in the same colour, laid out in a grid."""
    for start in range(0, len(ys), per_row):
        cols = st.columns(per_row)
        for col, name in zip(cols, ys[start:start + per_row]):
            with col:
                st.markdown(f"**{name}**")
                fig = go.Figure(go.Bar(x=df[x].astype(str), y=df[name], marker_color=ui.GREEN,
                                       hovertemplate="%{x}<br>%{y:,.2f}<extra></extra>"))
                fig.update_xaxes(type="category", nticks=6)
                ui.show(fig, 210, legend=False, key=f"{key}_{name}")


def balance(df: pd.DataFrame, x: str, y: str, y_title: str, good: str = "Surplus", bad: str = "Deficit", key: str | None = None) -> None:
    """Bars above and below zero, coloured by sign, with a legend that says which is which."""
    fig = go.Figure()
    for label, mask, color in [(good, df[y] >= 0, ui.BLUE), (bad, df[y] < 0, ui.RED)]:
        part = df[mask]
        fig.add_bar(x=part[x].astype(str), y=part[y], name=label, marker_color=color,
                    hovertemplate="%{x}<br>%{y:+,.2f}<extra>" + label + "</extra>")
    fig.add_hline(y=0, line_color="#55706c", line_width=1)
    fig.update_yaxes(title_text=y_title)
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=df[x].astype(str).tolist())
    ui.show(fig, 340, key=key)
