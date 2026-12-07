"""Wildcat Capital — firm, advisor and client performance (Assignment 8).

Run it from the hw08 folder:  streamlit run streamlit_app.py

This entry point does four things on every rerun:
  1. page config
  2. loads the data ONCE (cached), using wildcat/data.py
  3. draws the shared sidebar filters (stored with key=, so they persist across pages)
  4. runs the selected page via st.navigation
Every number on every page comes from wildcat/metrics.py.
"""

import streamlit as st

from wildcat import data

st.set_page_config(page_title="Wildcat Capital", page_icon="📈", layout="wide")


# --- 2. Load once --------------------------------------------------------------
# Streamlit reruns the script on every click. @st.cache_data runs load_data() once and
# reuses the result, so the ~550,000 raw CSV rows are read and aggregated only once.
# On each rerun it returns a fresh copy of the cached tables (so a page can never
# change the cached data); copying ~36 MB takes about 0.05 s, which is fine here.
@st.cache_data(show_spinner="Loading Wildcat Capital data…")
def load_data():
    """The monthly table and the client-month table, built once and cached."""
    tables = data.load_tables()
    return data.build_monthly(tables), data.client_snapshots(tables)


# Light styling only (no content): card shadows, softer filter chips, tighter headings.
st.html("""
<style>
  .block-container {padding-top: 2.2rem; max-width: 1400px;}
  h1 {font-size: 2.1rem !important; font-weight: 700 !important; letter-spacing: -0.02em;}
  h3 {font-weight: 650 !important;}
  [data-testid="stMetric"] {
      background: #FFFFFF; border-left: 4px solid #118DFF !important;
      box-shadow: 0 1px 3px rgba(16, 24, 40, 0.06); padding: 0.85rem 1rem; min-height: 8.6rem;}
  [data-testid="stMetricLabel"] p {color: #6B7280; font-size: 0.95rem; font-weight: 600;}
  [data-testid="stMetricValue"] {font-weight: 700; font-size: clamp(1.4rem, 2.2vw, 2.1rem);}
  [data-testid="stDataFrame"] {
      border-radius: 0.6rem; box-shadow: 0 1px 3px rgba(16, 24, 40, 0.05);}
  [data-testid="stVerticalBlockBorderWrapper"] {background: #FFFFFF;
      box-shadow: 0 1px 3px rgba(16, 24, 40, 0.05);}
  span[data-baseweb="tag"] {background-color: #E7F3FF !important; color: #0B5CAD !important;}
  span[data-baseweb="tag"] svg {fill: #0B5CAD !important;}
  [data-testid="stCaptionContainer"] {color: #6B7280;}
  hr {margin: 1.6rem 0 !important;}
</style>
""")

monthly, clients = load_data()
# Pages read this rerun's copy of the cached tables from session state.
st.session_state["monthly"] = monthly
st.session_state["clients"] = clients

# --- 3. Shared sidebar (Power BI slicers) ---------------------------------------
TIERS = [t for t in ["Retail", "HNW", "UHNW"] if t in set(monthly["client_tier"])]
REGIONS = sorted(monthly["region"].unique())
YEARS = sorted(monthly["year"].unique())

# Defaults go into session state once; after that the widgets keep the user's choice.
st.session_state.setdefault("year", YEARS[-1])
st.session_state.setdefault("tiers", TIERS)
st.session_state.setdefault("regions", REGIONS)

with st.sidebar:
    st.markdown("### 📈 Wildcat Capital")
    st.header("Filters")
    st.selectbox("Year", YEARS, key="year")
    st.multiselect("Client tier", TIERS, key="tiers")
    st.multiselect("Region", REGIONS, key="regions")
    st.caption("These filters apply to every page.")

# --- 4. Pages --------------------------------------------------------------------
pages = [
    st.Page("app_pages/growth_overview.py", title="Growth Overview", icon="📊", default=True),
    st.Page("app_pages/advisor_explorer.py", title="Advisor Explorer", icon="🧑‍💼"),
    st.Page("app_pages/client_explorer.py", title="Client Explorer", icon="🔎"),
    st.Page("app_pages/about.py", title="About", icon="ℹ️"),
]
st.navigation(pages).run()
