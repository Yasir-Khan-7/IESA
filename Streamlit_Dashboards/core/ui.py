"""Shared look and feel: the page backdrop, page header, cards and chart styling.

Colours, fonts and rounded corners come from `.streamlit/config.toml`. This
module adds the few things the theme file cannot express. Containers are
styled through their `key` (Streamlit turns key="card_x" into the CSS class
"st-key-card_x"); the static cards are plain HTML with "ie-" classes.
"""

from __future__ import annotations

import html

import plotly.graph_objects as go
import streamlit as st

# Chart colours, in a fixed order so a series keeps its colour on every chart.
# IESA teal first, then blue and red; the order is checked for colour-blind safety.
SERIES = ["#17a398", "#2563d9", "#dc3f34", "#7a4fd6", "#c98500", "#d9488b", "#4c9a2a"]
GREEN, BLUE, RED, AMBER = SERIES[0], SERIES[1], SERIES[2], SERIES[4]
GRID = "#eceeed"
PLOT_CONFIG = {"displayModeBar": False}
TONES = ["green", "blue", "red", "amber"]

# The design is deliberately quiet: white panels on a light grey page, hairline
# borders, one brand colour (the green of the IESA logo). Blue and red appear
# only inside charts and where a number is a gain or a loss.
_CSS = """
<style>
  :root { --ie-brand: #0a7a86; --ie-ink: #101814; --ie-body: #3c4842; --ie-mute: #5a6660;
          --ie-line: #e2e6e3; --ie-soft: #f1f4f2; }
  [data-testid="stHeader"] { background: transparent; }
  .block-container { max-width: 1240px; padding-top: 2.75rem; padding-bottom: 4rem; }

  /* Sidebar: the original IESA mint-to-teal gradient */
  [data-testid="stSidebar"] { background: linear-gradient(170deg, #45a892 0%, #17908f 36%, #0a7480 100%); border-right: 0; }
  [data-testid="stSidebarNav"] a { border-radius: 8px; }
  [data-testid="stSidebarNav"] a span { color: #ffffff; font-weight: 500; text-shadow: 0 1px 1px rgba(4,60,66,0.35); }
  [data-testid="stSidebarNav"] header, [data-testid="stNavSectionHeader"] { color: #ffffff !important; opacity: 1 !important; font-weight: 600; letter-spacing: 0.04em; }
  [data-testid="stSidebarNav"] a:hover { background: rgba(255,255,255,0.14); }
  [data-testid="stSidebarNav"] a[aria-current="page"] { background: rgba(255,255,255,0.26); }
  [data-testid="stSidebarNav"] a[aria-current="page"] span { color: #ffffff; font-weight: 600; }
  .ie-side { padding: 0.75rem 0.85rem; border: 1px solid rgba(255,255,255,0.3); border-radius: 10px;
             color: #ffffff; font-size: 0.8rem; line-height: 1.5; background: rgba(4,70,78,0.28); }
  .ie-side b { color: #ffffff; display: block; margin-bottom: 0.15rem; font-weight: 600; }

  /* Page header: a soft green-to-blue band */
  [class*="st-key-hero"] {
    position: relative; overflow: hidden; padding: 1.35rem 1.6rem 1.4rem; border-radius: 12px;
    background: linear-gradient(100deg, #e2f4ec 0%, #e0f0f1 100%); border: 1px solid #cfe6de;
  }
  [class*="st-key-hero"]::before {
    content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 5px; background: linear-gradient(180deg, #73c8a9, #0b8793);
  }
  [class*="st-key-hero"] h1 { padding: 0; letter-spacing: -0.02em; color: #0c5557; font-size: 1.75rem; font-weight: 600; line-height: 1.25; }
  [class*="st-key-hero"] p { margin: 0; color: #33443d; font-size: 0.98rem; max-width: 46rem; }
  .ie-eyebrow { font-size: 0.74rem; font-weight: 600; letter-spacing: 0.1em; text-transform: uppercase; color: #0b6f78; margin: 0; }

  /* Home: the one strong colour moment */
  .st-key-hero_home {
    padding: 2.5rem 2.7rem 2.6rem; border: 0; border-radius: 14px;
    background: linear-gradient(110deg, #0a7480 0%, #108c8f 42%, #3fae9b 78%, #73c8a9 100%);
    box-shadow: 0 18px 36px -24px rgba(11,135,147,0.7);
  }
  .st-key-hero_home::before { display: none; }
  .st-key-hero_home h1 { color: #ffffff; font-size: 2.45rem; letter-spacing: -0.03em; max-width: 36rem; line-height: 1.14; }
  .st-key-hero_home p { font-size: 1.06rem; color: #ffffff; line-height: 1.6; max-width: 40rem; }
  .st-key-hero_home .ie-eyebrow { color: #d5f5ea; }

  /* Panels that hold Streamlit widgets */
  [class*="st-key-card_"] {
    background: #ffffff; border: 1px solid var(--ie-line); border-radius: 10px; padding: 1.2rem 1.3rem 1.25rem;
  }
  [class*="st-key-card_"] h4 { font-size: 1rem; font-weight: 600; letter-spacing: -0.005em; padding-top: 0; }
  [class*="st-key-card_tint"] { background: #f2f9f7; border-color: #cfe6de; }
  [class*="st-key-card_nav"] { transition: border-color 0.15s ease; height: 100%; }
  [class*="st-key-card_nav"]:hover { border-color: #4ac29a; }

  /* Headline numbers: one panel, split by hairlines */
  .ie-kpis { display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: 1px;
             background: var(--ie-line); border: 1px solid var(--ie-line); border-radius: 10px; overflow: hidden; }
  .ie-kpi { background: #ffffff; padding: 1.05rem 1.3rem 1.1rem; min-width: 0; }
  .ie-kpi .ie-label { font-size: 0.82rem; color: var(--ie-mute); margin: 0; display: flex; align-items: center; gap: 0.5rem; }
  .ie-kpi .ie-label::before { content: ""; width: 9px; height: 9px; border-radius: 3px; background: var(--edge); flex: none; }
  .ie-kpi { box-shadow: inset 0 3px 0 var(--edge); }
  .ie-kpi .ie-value { font-size: 1.6rem; font-weight: 600; line-height: 1.25; color: var(--ie-ink); margin: 0.3rem 0 0;
                      letter-spacing: -0.02em; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
  .ie-kpi .ie-note { font-size: 0.8rem; color: var(--ie-mute); margin: 0.2rem 0 0; }
  .ie-kpi .ie-up { color: #0b7a3e; font-weight: 500; } .ie-kpi .ie-down { color: #c2362c; font-weight: 500; }
  /* Chips wrap onto a second line instead of scrolling sideways */
  .stButtonGroup > div { flex-wrap: wrap !important; row-gap: 0.4rem; }
  @media (max-width: 900px) {
    .block-container { padding-top: 3.9rem; padding-left: 1rem; padding-right: 1rem; }
    [class*="st-key-hero"] h1 { font-size: 1.5rem; }
    .st-key-hero_home { padding: 1.6rem 1.4rem 1.7rem; }
    .st-key-hero_home h1 { font-size: 1.8rem; }
    .st-key-hero_home p { font-size: 1rem; margin-top: 0.4rem; }
    .ie-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .ie-kpi:last-child:nth-child(odd) { grid-column: span 2; }
    .ie-kpi .ie-value { font-size: 1.35rem; }
  }

  /* Static cards */
  .ie-grid { display: grid; gap: 0.9rem; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); }
  .ie-card { background: #ffffff; border: 1px solid var(--ie-line); border-radius: 10px; padding: 1.1rem 1.2rem 1.15rem; }
  .ie-ms {
    font-family: "Material Symbols Rounded"; font-size: 1.35rem; line-height: 1; font-weight: 400;
    letter-spacing: normal; text-transform: none; white-space: nowrap; direction: ltr;
    font-feature-settings: "liga"; -webkit-font-smoothing: antialiased; user-select: none; color: var(--ink, var(--ie-brand));
  }
  .ie-chip { width: 2.35rem; height: 2.35rem; border-radius: 9px; display: grid; place-items: center; background: var(--tint); }
  .ie-feature h4 { font-size: 1rem; font-weight: 600; line-height: 1.3; color: var(--ie-ink); margin: 0.6rem 0 0.25rem; padding: 0; }
  .ie-feature p { margin: 0; color: var(--ie-mute); font-size: 0.92rem; line-height: 1.55; }

  .ie-steps { list-style: none; margin: 0 !important; padding: 0 !important; display: grid; gap: 1.4rem; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); }
  .ie-steps li { margin: 0 !important; padding: 0.85rem 0 0; border-top: 3px solid var(--edge); }
  .ie-steps .ie-num { font-size: 0.78rem; font-weight: 600; letter-spacing: 0.08em; color: var(--ink); }
  .ie-steps b { display: block; color: var(--ie-ink); font-size: 0.98rem; font-weight: 600; margin: 0.25rem 0 0.2rem; }
  .ie-steps span { color: var(--ie-mute); font-size: 0.92rem; line-height: 1.55; }

  .ie-rule { border-left: 3px solid var(--edge, var(--ie-brand)); border-radius: 6px; padding: 0.8rem 1rem; }
  .ie-rule p { margin: 0; color: var(--ie-ink); font-size: 0.95rem; line-height: 1.5; }
  .ie-rule small { color: var(--ie-mute); }
  .ie-green { --tint: #ddf3ec; --ink: #0b6f78; --edge: #17a398; }
  .ie-blue  { --tint: #e3ecfc; --ink: #1d4fb8; --edge: #2563d9; }
  .ie-red   { --tint: #fce7e4; --ink: #b52d24; --edge: #dc3f34; }
  .ie-amber { --tint: #faedd0; --ink: #855700; --edge: #c98500; }
</style>
"""


def apply_theme() -> None:
    """Inject the shared CSS. Call once per run, from app.py."""
    st.html(_CSS)


def hero(title: str, subtitle: str, key: str = "hero", eyebrow: str = "") -> None:
    """The title block at the top of a page."""
    with st.container(key=key):
        if eyebrow:
            st.html(f'<p class="ie-eyebrow">{html.escape(eyebrow)}</p>')
        st.title(title, anchor=False)
        st.write(subtitle)


def ms(name: str) -> str:
    """A Material Symbols icon as HTML. Uses the icon font Streamlit already loads."""
    return f'<span class="ie-ms" aria-hidden="true">{html.escape(name)}</span>'


def _note(text: str) -> str:
    """Notes that start with + or - are changes: green for up, red for down."""
    text = str(text)
    if text[1:5] == "0.0%":
        return f'<p class="ie-note">{html.escape(text)}</p>'
    tone = " ie-up" if text.startswith("+") else " ie-down" if text[:1] in "-−" and text[1:2].isdigit() else ""
    return f'<p class="ie-note{tone}">{html.escape(text)}</p>'


def stat_cards(items: list[tuple]) -> None:
    """A strip of headline numbers.

    Each item is (label, value, icon, tone) or (label, value, icon, tone, note).
    Icon and tone are accepted for compatibility; the strip is kept plain on purpose.
    """
    cells = []
    for i, item in enumerate(items):
        label, value = item[0], item[1]
        tone = (item[3] if len(item) > 3 and item[3] else TONES[i % len(TONES)])
        note = _note(item[4]) if len(item) > 4 and item[4] else ""
        cells.append(
            f'<div class="ie-kpi ie-{tone}"><p class="ie-label">{html.escape(str(label))}</p>'
            f'<p class="ie-value">{html.escape(str(value))}</p>{note}</div>'
        )
    st.html(f'<div class="ie-kpis" style="--n:{len(cells)}">{"".join(cells)}</div>')


def feature_cards(items: list[tuple[str, str, str, str]]) -> None:
    """A row of explainer cards. Each item is (title, text, icon, tone)."""
    cards = "".join(
        f'<div class="ie-card ie-feature ie-{tone or "green"}"><div class="ie-chip">{ms(icon)}</div>'
        f"<h4>{html.escape(title)}</h4><p>{html.escape(text)}</p></div>"
        for title, text, icon, tone in items
    )
    st.html(f'<div class="ie-grid">{cards}</div>')


def nav_card(page: str, title: str, text: str, icon: str, key: str, tone: str = "green") -> None:
    """A card that opens another page of the app."""
    with st.container(key=f"card_nav_{key}"):
        st.html(f'<div class="ie-feature ie-{tone}"><div class="ie-chip">{ms(icon)}</div><h4>{html.escape(title)}</h4><p>{html.escape(text)}</p></div>')
        st.page_link(page, label="Open", icon=":material/arrow_forward:")


def steps(items: list[tuple[str, str]]) -> None:
    """Numbered (title, text) steps, side by side."""
    rows = "".join(
        f'<li class="ie-{TONES[i % len(TONES)]}"><div class="ie-num">STEP {i + 1}</div>'
        f"<b>{html.escape(title)}</b><span>{html.escape(text)}</span></li>"
        for i, (title, text) in enumerate(items)
    )
    st.html(f'<ol class="ie-steps">{rows}</ol>')


def note_card(text: str, small: str = "", tone: str = "green") -> None:
    """A card with a coloured left edge, for a single finding or rule."""
    extra = f"<small>{html.escape(small)}</small>" if small else ""
    st.html(f'<div class="ie-card ie-rule ie-{tone}"><p>{html.escape(text)}</p>{extra}</div>')


def tidy(fig: go.Figure, height: int = 380, legend: bool = True) -> go.Figure:
    """Shared chart styling: quiet grid, legend on top, no clutter."""
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=28, t=36 if legend else 16, b=10),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title_text=""),
        hoverlabel=dict(font_size=13),
        font=dict(family="IBM Plex Sans, sans-serif", size=13, color="#3c4842"),
        colorway=SERIES,
        bargap=0.2,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_xaxes(showgrid=False, automargin=True, tickangle=0, nticks=7, linecolor="#d5dad7")
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def show(fig: go.Figure, height: int = 380, legend: bool = True, key: str | None = None) -> None:
    """Style a Plotly figure and draw it."""
    st.plotly_chart(tidy(fig, height, legend), config=PLOT_CONFIG, key=key)


def fmt_number(value, digits: int = 0) -> str:
    """1234567 -> '1,234,567'. Empty values become a dash."""
    try:
        if value is None or value != value:  # NaN
            return "–"
        return f"{float(value):,.{digits}f}"
    except (TypeError, ValueError):
        return str(value)
