"""IESA: Intelligent Energy Scenario Analysis.

The single entry point. Run it with:

    streamlit run app.py

Every page lives in `views/` and is registered below, so the whole platform
is one Streamlit app behind one address. (The pages used to be separate
scripts that started each other with `os.system("streamlit run ...")`, which
cannot work on a hosted deployment.)

  core/ui.py      shared styling: page header, cards, chart look
  core/charts.py  chart builders
  core/data.py    the data layer: sample CSVs or the visitor's uploads
  core/llm.py     calls to the language model (Groq)
  views/*.py      one file per page
"""

from pathlib import Path

import streamlit as st

from core import ui

HERE = Path(__file__).resolve().parent

st.set_page_config(page_title="IESA · Intelligent Energy Scenario Analysis", page_icon="⚡", layout="wide")
ui.apply_theme()
st.logo(str(HERE / "images" / "iesa_white.svg"), size="large", icon_image=str(HERE / "images" / "iesa_green.svg"))

pages = {
    "": [
        st.Page("views/home.py", title="Home", icon=":material/home:", default=True),
        st.Page("views/dashboard.py", title="Dashboard", icon=":material/dashboard:", url_path="dashboard"),
        st.Page("views/data_planner.py", title="Data planner", icon=":material/dashboard_customize:", url_path="data-planner"),
    ],
    "Analysis": [
        st.Page("views/scenarios.py", title="Scenario analysis", icon=":material/hub:", url_path="scenarios"),
        st.Page("views/predictions.py", title="Prediction engine", icon=":material/online_prediction:", url_path="predictions"),
        st.Page("views/wisdom.py", title="Wisdom mining", icon=":material/psychology:", url_path="wisdom-mining"),
    ],
    "Tools": [
        st.Page("views/assistant.py", title="IESA assistant", icon=":material/smart_toy:", url_path="assistant"),
        st.Page("views/data_check.py", title="Data check", icon=":material/fact_check:", url_path="data-check"),
    ],
    "About": [
        st.Page("views/contact.py", title="Contact", icon=":material/mail:", url_path="contact"),
    ],
}

page = st.navigation(pages, position="sidebar")
st.sidebar.html(
    '<div class="ie-side"><b>Running on sample data</b>'
    "Every page lets you download a sample file and upload your own in its place.</div>"
)
page.run()
