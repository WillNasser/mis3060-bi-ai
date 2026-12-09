"""Entry point: page setup, load data once, shared sidebar and navigation.

Run from the hw08 folder:  streamlit run streamlit_app.py
"""

import streamlit as st

from wildcat.data import build_monthly, client_snapshots, load_tables

st.set_page_config(page_title="Wildcat Capital Insights", layout="wide")


@st.cache_data
def load_data():
    """Read the CSV files once and reuse the result on every click."""
    tables = load_tables()
    return build_monthly(tables), client_snapshots(tables)


monthly, snapshots = load_data()

# Shared filters. The key= stores each choice, so it stays when you change pages.
years = sorted(monthly["year"].unique().tolist(), reverse=True)
year = st.sidebar.selectbox("Year", years, key="year")
tiers = st.sidebar.multiselect(
    "Client tier", sorted(monthly["client_tier"].unique()), key="tiers",
    placeholder="All tiers",
)
regions = st.sidebar.multiselect(
    "Region", sorted(monthly["region"].unique()), key="regions",
    placeholder="All regions",
)


def apply_filters(df):
    """Keep the chosen tiers and regions. Nothing chosen means everything."""
    if tiers:
        df = df[df["client_tier"].isin(tiers)]
    if regions:
        df = df[df["region"].isin(regions)]
    return df


# Pages read these. All years are kept because growth needs the prior year.
st.session_state["monthly"] = apply_filters(monthly)
st.session_state["snapshots"] = apply_filters(snapshots)
# The firm comparison follows the tier filter but not the region filter.
st.session_state["monthly_firm"] = monthly[monthly["client_tier"].isin(tiers)] if tiers else monthly

page = st.navigation([
    st.Page("app_pages/growth_overview.py", title="Growth Overview", default=True),
    st.Page("app_pages/segment_detail.py", title="Segment Detail"),
    st.Page("app_pages/advisor_explorer.py", title="Advisor Explorer"),
    st.Page("app_pages/client_explorer.py", title="Client Explorer"),
    st.Page("app_pages/about.py", title="About"),
])

st.caption(
    f"Active filters: Year {year} · "
    f"Client tier: {', '.join(tiers) or 'All'} · "
    f"Region: {', '.join(regions) or 'All'}"
)

page.run()
