"""IESA assistant: ask questions about the data and get recommendations.

Replaces iesa_personalized_recommendations.py. The model sees the table you
pick (not every table at once, which used to overflow its limits).
"""

from __future__ import annotations

import streamlit as st

from core import data, llm, report, ui

SYSTEM = (
    "You are the IESA assistant, an energy analyst for Pakistan's energy system. "
    "Answer from the data table you are given and say so when the data does not cover a question. "
    "Give energy-saving recommendations based on the user's query and suggest cost-effective strategies "
    "even if no cost data is available. Consider solar panels, battery storage and demand-side management as options. "
    "Quote specific years and figures from the table. Be concise: short paragraphs or up to five bullet points. "
    "Never use em dashes."
)


def _context(key: str) -> str:
    df = data.table(key).round(2)
    return f"Table: {data.DATASETS[key].title}\n{data.DATASETS[key].about}\n\n{df.to_csv(index=False)}"


def _ask(question: str) -> None:
    st.session_state["assistant_pending"] = question


def _clear() -> None:
    st.session_state["assistant_messages"] = []


def _pdf(messages: list[dict]) -> bytes:
    doc = report.Report("IESA recommendation report", "The conversation with the IESA assistant.")
    for m in messages:
        doc.heading("You" if m["role"] == "user" else "IESA assistant")
        doc.text(m["content"])
    return doc.finish()


def render() -> None:
    ui.hero("IESA assistant", "Ask about the energy data, explore a scenario, or get recommendations written from the numbers.")
    messages = st.session_state.setdefault("assistant_messages", [])
    tables = [k for k in data.DATASETS if k != "scenario_definitions"]

    side, chat = st.columns([1, 2], gap="large")
    with side:
        with st.container(key="card_tint_assistant"):
            st.markdown("#### :material/database: What to talk about")
            key = st.selectbox("Data table", tables, format_func=lambda k: data.DATASETS[k].title, key="assistant_table")
            st.caption(data.DATASETS[key].about)
            title = data.DATASETS[key].title
            st.button("Summarise this table", icon=":material/summarize:", on_click=_ask, args=(f"Summarise the main facts in the {title} data.",), width="stretch")
            st.button("Analyse the trends", icon=":material/trending_up:", on_click=_ask, args=(f"Analyse the trends in the {title} data.",), width="stretch")
            st.button("Give recommendations", icon=":material/lightbulb:", on_click=_ask, args=(f"Give recommendations based on the {title} data.",), width="stretch")

        with st.container(key="card_assistant_scenario"):
            st.markdown("#### :material/hub: Or pick a scenario")
            listing = data.table("scenario_definitions")
            category = st.selectbox("Category", sorted(listing["category"].astype(str).unique()), key="assistant_category")
            scenario = st.selectbox("Scenario", listing[listing["category"].astype(str) == category]["scenario"].tolist(), key="assistant_scenario")
            st.button("Recommend for this scenario", icon=":material/auto_awesome:", on_click=_ask,
                      args=(f"Generate recommendations for the scenario: {scenario}.",), width="stretch")
        data.data_panel([key])

    with chat:
        if not llm.available():
            st.warning("The assistant needs a Groq API key. Add GROQ_API_KEY to the app's secrets to switch it on.", icon=":material/key_off:")
        with st.container(key="card_assistant_chat"):
            if not messages:
                st.markdown("#### :material/smart_toy: Hello")
                st.write("Pick a table on the left and press a button, or type your own question below.")
            for m in messages:
                with st.chat_message(m["role"], avatar=":material/person:" if m["role"] == "user" else ":material/bolt:"):
                    st.markdown(m["content"])

            question = st.session_state.pop("assistant_pending", None) or st.chat_input("Ask about the energy data")
            if question:
                with st.chat_message("user", avatar=":material/person:"):
                    st.markdown(question)
                with st.chat_message("assistant", avatar=":material/bolt:"):
                    with st.spinner("Thinking"):
                        answer, problem = llm.ask(
                            question,
                            system=SYSTEM + "\n\n" + _context(key),
                            history=messages[-6:],
                        )
                    st.markdown(answer or problem)
                messages.append({"role": "user", "content": question})
                messages.append({"role": "assistant", "content": answer or problem})
                st.rerun()

        if messages:
            actions = st.container(horizontal=True)
            actions.download_button("Download as PDF", _pdf(messages), "IESA_recommendation_report.pdf", "application/pdf",
                                    icon=":material/picture_as_pdf:", on_click="ignore")
            actions.button("Clear the chat", icon=":material/delete_sweep:", on_click=_clear)
        st.caption("Answers are written by an AI model from the selected table and can be wrong. Check figures against the dashboard.")


render()
