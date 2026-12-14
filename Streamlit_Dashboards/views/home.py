"""Home: what IESA is and where to start."""

import streamlit as st

from core import data, ui

ui.hero(
    "Pakistan's energy data, ready to explore and question",
    "See supply, consumption, electricity and gas year by year, test scenarios, forecast the next five years "
    "and mine the numbers for patterns. Everything runs on sample data you can replace with your own.",
    key="hero_home",
    eyebrow="Intelligent Energy Scenario Analysis",
)
actions = st.container(horizontal=True)
if actions.button("Open the dashboard", type="primary", icon=":material/dashboard:"):
    st.switch_page("views/dashboard.py")
if actions.button("Try a scenario", icon=":material/hub:"):
    st.switch_page("views/scenarios.py")

rows = sum(len(data.table(k)) for k in data.DATASETS)
ui.stat_cards(
    [
        ("Data tables", len(data.DATASETS), "", "", "ready to explore"),
        ("Rows of sample data", f"{rows:,}", "", "", "from the IESA database"),
        ("Analysis tools", 3, "", "", "scenarios, predictions, rules"),
        ("Your own data", "CSV upload", "", "", "on every page"),
    ]
)

st.subheader("What you can do", anchor=False)
PAGES = [
    ("views/dashboard.py", "Dashboard", "Energy supply, consumption, electricity and gas in charts.", "dashboard"),
    ("views/data_planner.py", "Data planner", "Build your own board of charts and numbers, then save it as a PDF.", "dashboard_customize"),
    ("views/scenarios.py", "Scenario analysis", "Choose a scenario and see the years grouped into clusters.", "hub"),
    ("views/predictions.py", "Prediction engine", "Compare forecasting models and project the next years.", "online_prediction"),
    ("views/wisdom.py", "Wisdom mining", "Rules and unusual patterns found in the yearly data.", "psychology"),
    ("views/assistant.py", "IESA assistant", "Ask questions and get recommendations written from the data.", "smart_toy"),
]
for start in (0, 3):
    for offset, col in enumerate(st.columns(3)):
        page, title, text, icon = PAGES[start + offset]
        with col:
            ui.nav_card(page, title, text, icon, key=str(start + offset), tone=ui.TONES[(start + offset) % 3])

st.subheader("Using your own data", anchor=False)
with st.container(key="card_home_steps"):
    ui.steps(
        [
            ("Open any page", "Each page lists the tables it uses under 'Data for this page'."),
            ("Download a sample", "The sample CSV shows the exact columns the page expects."),
            ("Change the numbers", "Edit the file in Excel or any spreadsheet and save it as CSV."),
            ("Upload it", "The page redraws with your data. It stays in your browser session only."),
        ]
    )

st.caption(
    "IESA is a final year project from Foundation University Rawalpindi Campus by "
    "M. Suffian Tafoor, M. Yasir Khan and M. Farzam Baig."
)
