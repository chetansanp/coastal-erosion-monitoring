from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Live Satellite", page_icon="🌊", layout="wide")
st.title("Live Satellite")
st.caption("Explore date-selected NASA imagery and manually map apparent coastal changes.")
dashboard = Path(__file__).resolve().parents[1] / "assets" / "satellite.html"
components.html(dashboard.read_text(encoding="utf-8"), height=1050, scrolling=True)
