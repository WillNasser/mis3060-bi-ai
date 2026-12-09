"""Advisor Explorer: how does each advisor compare with the firm?"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat.metrics import (
    effective_fee_rate_bps, ending_aum, ending_clients, growth_split, money, net_flows,
)

ACCENT = "#118DFF"
FLAG_GAP_BPS = -2  # flag advisors more than 2 bps below the firm fee rate

monthly = st.session_state["monthly"]
firm = st.session_state["monthly_firm"]
snapshots = st.session_state["snapshots"]
year = st.session_state["year"]

in_year = monthly[monthly["year"] == year]
if in_year.empty:
    st.warning("No data for these filters. Change the filters in the sidebar.")
    st.stop()

firm_rate = effective_fee_rate_bps(firm[firm["year"] == year])

rows = []
for name, group in in_year.groupby("advisor"):
    rate = effective_fee_rate_bps(group)
    gap = rate - firm_rate
    flag = "n/a" if pd.isna(gap) else ("Below firm" if gap < FLAG_GAP_BPS else "OK")
    rows.append({
        "Advisor": name,
        "Region": group["region"].iloc[0],
        "aum_m": ending_aum(group) / 1e6,
        "Clients": ending_clients(group),
        "rate": rate,
        "gap": gap,
        "Flag": flag,
    })
scorecard = pd.DataFrame(rows).sort_values("aum_m", ascending=False)

below = int((scorecard["Flag"] == "Below firm").sum())
total = len(scorecard)
noun = "advisor" if total == 1 else "advisors"
verb = "is" if below == 1 or total == 1 else "are"
st.title(f"{below} of {total} {noun} {verb} more than 2 bps below the firm fee rate")
st.caption(
    f"Firm effective fee rate in {year}: {firm_rate:.1f} bps (all regions, same tier filter). "
    "Gap = advisor rate minus firm rate."
)
st.dataframe(
    scorecard, hide_index=True, width="stretch",
    column_config={
        "aum_m": st.column_config.NumberColumn("Ending AUM", format="$%.1fM"),
        "Clients": st.column_config.NumberColumn(format="%d"),
        "rate": st.column_config.NumberColumn("Fee rate", format="%.1f bps"),
        "gap": st.column_config.NumberColumn("Gap vs. firm", format="%+.1f bps"),
    },
)

advisor = st.selectbox("Advisor to inspect", sorted(scorecard["Advisor"]))
history = monthly[monthly["advisor"] == advisor]
current = history[history["year"] == year]
split = growth_split(history, year)
yoy = split["aum_yoy_pct"]

st.subheader(f"{advisor}, {year}")
cards = st.columns(4)
cards[0].metric("Ending AUM", money(ending_aum(current)),
                None if pd.isna(yoy) else f"{yoy:+.1%} vs. last year", border=True)
cards[1].metric("Ending Clients", f"{ending_clients(current):,}", border=True)
cards[2].metric("Net Flows", money(net_flows(current)), border=True)
cards[3].metric("Effective Fee Rate", f"{effective_fee_rate_bps(current):.1f} bps", border=True)

left, right = st.columns([3, 2])

# Selected year only; history keeps all years for the growth calculation above.
trend = current.groupby("month", as_index=False)["ending_aum"].sum()
fig = go.Figure(go.Scatter(
    x=trend["month"], y=trend["ending_aum"] / 1e6, mode="lines", line_color=ACCENT,
    hovertemplate="%{x|%b %Y}: $%{y:.1f}M<extra></extra>",
))
fig.update_layout(title=f"{advisor} AUM at the end of {year}: {money(trend['ending_aum'].iloc[-1])}",
                  margin=dict(l=10, r=10, t=50, b=10), height=420)
fig.update_yaxes(rangemode="tozero", tickprefix="$", ticksuffix="M")
left.plotly_chart(fig, width="stretch")

clients = snapshots[(snapshots["year"] == year) & (snapshots["advisor"] == advisor)]
clients = clients[clients["month"] == clients["month"].max()]
right.subheader("Top 10 clients")
right.dataframe(
    clients.nlargest(10, "aum")[["client", "client_tier", "aum"]],
    hide_index=True, width="stretch",
    column_config={
        "client": "Client",
        "client_tier": "Tier",
        "aum": st.column_config.NumberColumn("Ending AUM", format="dollar"),
    },
)
