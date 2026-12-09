"""Client Explorer: how is one client doing against their benchmark?"""

import math

import plotly.graph_objects as go
import streamlit as st

from wildcat.metrics import money

ACCENT = "#118DFF"
GREY = "#B3B3B3"
PCT_COLUMNS = ["return_ytd", "benchmark_return_ytd", "active_alpha_ytd"]

snapshots = st.session_state["snapshots"]
year = st.session_state["year"]

in_year = snapshots[snapshots["year"] == year]
if in_year.empty:
    st.warning("No data for these filters. Change the filters in the sidebar.")
    st.stop()
current = in_year[in_year["month"] == in_year["month"].max()]

# Page-only filters
f1, f2, f3 = st.columns([2, 2, 1])
risk = f1.multiselect("Risk profile", sorted(current["risk_profile"].unique()),
                      placeholder="All risk profiles")
top_m = max(1, math.ceil(current["aum"].max() / 1e6))
low, high = f2.slider("Ending AUM range ($ millions)", 0, top_m, (0, top_m))
exclude = f3.checkbox("Exclude suspect returns")

listed = current[(current["aum"] >= low * 1e6) & (current["aum"] <= high * 1e6)]
if risk:
    listed = listed[listed["risk_profile"].isin(risk)]
if exclude:
    listed = listed[listed["is_return_suspect"] == 0]

if listed.empty:
    st.warning("No clients match these filters. Widen the AUM range or risk profile.")
    st.stop()

listed = listed.sort_values("aum", ascending=False)
st.title(f"{len(listed):,} clients holding {money(listed['aum'].sum())} at the end of {year}")

table = listed[[
    "client_id", "client", "client_tier", "risk_profile", "advisor", "region",
    "benchmark", "aum", *PCT_COLUMNS, "is_return_suspect",
]].copy()
table[PCT_COLUMNS] = table[PCT_COLUMNS] * 100  # fractions to percent
st.dataframe(
    table, hide_index=True, width="stretch",
    column_config={
        "client_id": st.column_config.NumberColumn("ID", format="%d"),
        "client": "Client",
        "client_tier": "Tier",
        "risk_profile": "Risk profile",
        "advisor": "Advisor",
        "region": "Region",
        "benchmark": "Benchmark",
        "aum": st.column_config.NumberColumn("Ending AUM", format="dollar"),
        "return_ytd": st.column_config.NumberColumn("Return", format="%.2f%%"),
        "benchmark_return_ytd": st.column_config.NumberColumn("Benchmark return", format="%.2f%%"),
        "active_alpha_ytd": st.column_config.NumberColumn("Alpha", format="%.2f%%"),
        "is_return_suspect": st.column_config.CheckboxColumn("Suspect return"),
    },
)
st.download_button(
    "Download client list (CSV)",
    table.rename(columns={c: f"{c}_pct" for c in PCT_COLUMNS}).to_csv(index=False),
    file_name=f"wildcat_clients_{year}.csv",
    mime="text/csv",
)

# One client
labels = {row.client_id: f"{row.client} (ID {row.client_id})" for row in listed.itertuples()}
client_id = st.selectbox("Client to view", list(labels), format_func=labels.get)
history = in_year[in_year["client_id"] == client_id].sort_values("month")
latest = history.iloc[-1]
if exclude:
    history = history[history["is_return_suspect"] == 0]

st.subheader(labels[client_id])
st.caption(
    f"{latest['client_tier']} · {latest['risk_profile']} · Advisor: {latest['advisor']} "
    f"({latest['region']}) · Benchmark: {latest['benchmark']}"
)
if (history["is_return_suspect"] == 1).any():
    st.warning("Some of this client's returns are flagged as suspect. Treat them with caution.")

gap = (latest["return_ytd"] - latest["benchmark_return_ytd"]) * 100
if latest["is_return_suspect"] == 1:
    title = "Latest return is flagged as suspect"
else:
    side = "ahead of" if gap >= 0 else "behind"
    title = f"{abs(gap):.2f} points {side} {latest['benchmark']} year to date"

fig = go.Figure()
for column, name, color in [("return_ytd", "Client", ACCENT),
                            ("benchmark_return_ytd", "Benchmark", GREY)]:
    fig.add_scatter(x=history["month"], y=history[column], name=name, line_color=color,
                    mode="lines+markers")
fig.update_layout(title=title, margin=dict(l=10, r=10, t=50, b=10), height=380)
fig.update_yaxes(tickformat=".1%")
st.plotly_chart(fig, width="stretch")
