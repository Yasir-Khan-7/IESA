"""Contact: who built IESA and how to reach the team."""

from urllib.parse import quote

import pandas as pd
import streamlit as st

from core import ui

EMAIL = "nexzonsolutions@gmail.com"
PHONE = "051-5151437-38"
PLACE = "Foundation University Rawalpindi Campus"
LOCATION = (33.56118645224043, 73.07151744232765)

ui.hero("Contact", "Questions, feedback or ideas for IESA? We would love to hear from you.")

left, right = st.columns([2, 3], gap="large")
with left:
    with st.container(key="card_contact_form"):
        st.markdown("#### :material/edit: Write to us")
        name = st.text_input("Your name")
        message = st.text_area("Your message", height=140)
        ready = bool(name.strip() and message.strip())
        link = f"mailto:{EMAIL}?subject={quote('Message from ' + name.strip())}&body={quote(message.strip())}"
        st.link_button("Open in your email app", link if ready else f"mailto:{EMAIL}", icon=":material/send:", type="primary", disabled=not ready)
        st.caption("This opens a draft in your own email app. Nothing is sent from this page.")
    with st.container(key="card_contact_details"):
        st.markdown(f":material/mail: [{EMAIL}](mailto:{EMAIL})")
        st.markdown(f":material/call: {PHONE}")

with right, st.container(key="card_contact_map"):
    st.markdown(f"#### :material/location_on: {PLACE}")
    st.map(pd.DataFrame({"lat": [LOCATION[0]], "lon": [LOCATION[1]]}), zoom=15, height=380, color="#dc3f34", size=40)

st.subheader("The team", anchor=False)
TEAM = [
    ("M. Suffian Tafoor", "green", "https://www.linkedin.com/in/muhammadsuffian/", "https://muhammadsuffian.github.io/Portfolio-Website/"),
    ("M. Yasir Khan", "blue", "https://www.linkedin.com/in/yasir-khan7134", "https://developwithyasir.com/"),
    ("M. Farzam Baig", "red", "https://www.linkedin.com/in/farzam2025/", "https://m-farzam.netlify.app/"),
]
for col, (name, tone, linkedin, portfolio) in zip(st.columns(3), TEAM):
    with col, st.container(key=f"card_team_{tone}"):
        st.html(
            f'<div class="ie-feature ie-{tone}"><div class="ie-chip">{ui.ms("person")}</div>'
            f"<h4>{name}</h4><p>Developer</p></div>"
        )
        links = st.container(horizontal=True)
        links.link_button("LinkedIn", linkedin, icon=":material/business_center:", type="primary")
        links.link_button("Portfolio", portfolio, icon=":material/language:")
st.caption(
    "Intelligent Energy Scenario Analysis (IESA) is an AI-based business intelligence project "
    "that uses AI and machine learning for energy scenario analysis."
)
