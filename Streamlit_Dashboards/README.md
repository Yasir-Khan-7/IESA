# IESA: Intelligent Energy Scenario Analysis

One Streamlit app for exploring Pakistan's energy data: a dashboard, a board
builder, scenario analysis with k-means, a prediction engine, WisRule wisdom
mining, an AI assistant and a data checker.

The app needs no database. Every page runs on the sample CSV files in
`sample_data/`, and every page lets a visitor download a sample file and
upload their own version in its place. Uploads live in the visitor's browser
session only.

## Run it locally

```bash
cd Streamlit_Dashboards
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The AI features (scenario analysis text and the assistant) need a Groq API
key. Put it in a `.env` file next to `app.py`:

```
GROQ_API_KEY=your_key_here
# optional, defaults to openai/gpt-oss-120b
# GROQ_MODEL=openai/gpt-oss-120b
```

Without a key the rest of the app still works, and the AI buttons explain
what is missing.

## Deploy on Streamlit Community Cloud

1. New app, repository `Yasir-Khan-7/IESA`, branch `main`.
2. Main file path: `Streamlit_Dashboards/app.py`.
3. Under Advanced settings, Secrets, add `GROQ_API_KEY = "your_key_here"`.

All pages are served from that one address.

## How the code is organised

| Path | What it holds |
| --- | --- |
| `app.py` | The single entry point. Registers every page with `st.navigation`. |
| `views/` | One file per page. |
| `core/ui.py` | Shared styling: page header, cards, chart look. |
| `core/charts.py` | Chart builders. |
| `core/data.py` | The data layer: sample CSVs or the visitor's uploads. |
| `core/llm.py` | Calls to the language model (Groq). |
| `core/report.py` | PDF reports. |
| `core/wisrule.py` | The WisRule rule mining algorithm. |
| `sample_data/` | The sample tables as CSV. |
| `.streamlit/config.toml` | Colours and fonts. A copy sits at the repository root for Streamlit Cloud. |

The `iesa_*.py` files and the other scripts in this folder are the original
standalone pages. They needed a local MySQL database and started each other
with `streamlit run`, so they are kept for reference only and are not used by
`app.py`.
