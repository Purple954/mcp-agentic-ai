"""
MCP Insurance Claims AI Agent — Streamlit Dashboard
Main entry point. Run: streamlit run dashboard/app.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st

st.set_page_config(
    page_title="Insurance Claims AI Agent",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Sidebar navigation
st.sidebar.title("Insurance Claims AI")
st.sidebar.caption("MCP Agentic AI System")

page = st.sidebar.radio(
    "Navigate",
    ["Dashboard", "Chat with Agent", "Claims Explorer"],
    index=0,
)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "**Tech Stack**\n"
    "- MCP Servers (3)\n"
    "- Claude API (Sonnet)\n"
    "- SQLite Database\n"
    "- Streamlit + Plotly"
)

# Route to pages
if page == "Dashboard":
    from dashboard.views import dashboard_page
    dashboard_page.render()
elif page == "Chat with Agent":
    from dashboard.views import chat_page
    chat_page.render()
elif page == "Claims Explorer":
    from dashboard.views import explorer_page
    explorer_page.render()
