"""Segment Detail: how is one client tier doing, and who matters most in it?"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat.metrics import (
    alpha_signal, ending_aum, ending_clients, fee_yield_bps, money, weighted_alpha,
)

ACCENT = "#118DFF"

monthly = st.session_state["monthly"]
snapshots = st.session_state["snapshots"]
year = st.session_state["year"]

in_year = monthly[monthly["year"] == year]
if in_year.empty:
    st.warning("No data for these filters. Change the filters in the sidebar.")
    st.stop()

options = sorted(in_year["client_tier"].unique(), reverse=True)  # UHNW first
tier = st.selectbox("Client tier to inspect", options)
segment = in_year[in_year["client_tier"] == tier]

st.title(f"{tier} clients, {year}")

aum = ending_aum(segment)
clients = ending_clients(segment)
alpha = weighted_alpha(segment)
cards = st.columns(5)
cards[0].metric("Ending AUM", money(aum), border=True)
cards[1].metric("Ending Clients", f"{clients:,}", border=True)
cards[2].metric("Avg AUM per Client", money(aum / clients if clients else float("nan")), border=True)
cards[3].metric("Fee Yield", f"{fee_yield_bps(segment):.2f} bps", border=True)
cards[4].metric("AUM-Weighted Alpha", "n/a" if pd.isna(alpha) else f"{alpha:.2%}", border=True)
st.caption(f"Alpha signal: {alpha_signal(alpha)} (Outperforming at +2% or more, Lagging at -2% or less).")

left, right = st.columns([3, 2])

trend = segment.groupby("month", as_index=False)["ending_aum"].sum()
fig = go.Figure(go.Scatter(
    x=trend["month"], y=trend["ending_aum"] / 1e9, mode="lines+markers", line_color=ACCENT,
    hovertemplate="%{x|%b %Y}: $%{y:.2f}B<extra></extra>",
))
change = trend["ending_aum"].iloc[-1] - trend["ending_aum"].iloc[0]
direction = "rose" if change >= 0 else "fell"
fig.update_layout(title=f"{tier} AUM {direction} {money(abs(change))} from January to December",
                  margin=dict(l=10, r=10, t=50, b=10), height=420)
fig.update_yaxes(rangemode="tozero", tickprefix="$", ticksuffix="B")
left.plotly_chart(fig, width="stretch")

rows = snapshots[(snapshots["year"] == year) & (snapshots["client_tier"] == tier)]
rows = rows[rows["month"] == rows["month"].max()]
top = rows.nlargest(10, "aum")[["client_id", "client", "aum"]]
right.subheader("Top 10 clients by Ending AUM")
right.dataframe(
    top, hide_index=True, width="stretch",
    column_config={
        "client_id": st.column_config.NumberColumn("Client ID", format="%d"),
        "client": "Client",
        "aum": st.column_config.NumberColumn("Ending AUM", format="dollar"),
    },
)
