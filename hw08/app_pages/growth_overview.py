"""Growth Overview: did growth come from markets or new money?"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat.metrics import ending_aum, growth_split, money

ACCENT = "#118DFF"   # market change
GREY = "#B3B3B3"     # net flows

monthly = st.session_state["monthly"]
year = st.session_state["year"]

if monthly[monthly["year"] == year].empty:
    st.warning("No data for these filters. Change the filters in the sidebar.")
    st.stop()


def show_title(text):
    """Page title. Dollar signs are escaped so they are not read as math."""
    st.title(text.replace("$", "\\$"))


split = growth_split(monthly, year)
growth = split["ending_aum"] - split["ending_aum_ly"]
flows = split["net_flows"]
market = split["market_change"]

# Headline
if pd.isna(growth):
    show_title(f"{year} is the first year of data, so there is no growth comparison")
elif growth <= 0:
    show_title(f"AUM did not grow in {year}")
elif market >= flows:
    show_title(
        f"Market change drove {market / growth:.0%} of {year} AUM growth; "
        f"net flows added {money(flows)}"
    )
else:
    show_title(
        f"Net flows drove {flows / growth:.0%} of {year} AUM growth; "
        f"market change was {money(market)}"
    )

# KPI cards
yoy = split["aum_yoy_pct"]
organic = split["organic_growth_rate"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Ending AUM", money(split["ending_aum"]),
          None if pd.isna(yoy) else f"{yoy:+.1%} vs. last year", border=True)
c2.metric("Net Flows", money(flows), border=True)
c3.metric("Market Change", money(market), border=True)
c4.metric("Organic Growth", "n/a" if pd.isna(organic) else f"{organic:.2%}", border=True)


def segment_table(column):
    """Growth split for each client tier or region."""
    rows = []
    for name, group in monthly.groupby(column):
        part = growth_split(group, year)
        rows.append({"name": name, "market": part["market_change"], "flows": part["net_flows"]})
    table = pd.DataFrame(rows)
    table["growth"] = table["market"] + table["flows"]
    # Plotly draws the first row at the bottom, so ascending puts the largest on top.
    return table.dropna().sort_values("growth")


def segment_chart(column, label):
    """Stacked bars of market change and net flows, with an insight title."""
    table = segment_table(column)
    total = table["growth"].sum()
    top = table.iloc[-1]
    if total > 0 and top["growth"] > 0:
        title = f"{top['name']} added {money(top['growth'])}, {top['growth'] / total:.0%} of growth"
    else:
        title = f"Growth by {label}"
    fig = go.Figure()
    for field, series, color in [("market", "Market change", ACCENT), ("flows", "Net flows", GREY)]:
        fig.add_bar(
            y=table["name"], x=table[field], name=series, orientation="h",
            marker_color=color,
            customdata=[money(v) for v in table[field]],
            hovertemplate="%{y}: %{customdata}<extra>" + series + "</extra>",
        )
    # Total growth written at the end of each bar.
    for _, row in table.iterrows():
        end = max(row["market"], 0) + max(row["flows"], 0)
        fig.add_annotation(x=end, y=row["name"], text=money(row["growth"]),
                           showarrow=False, xanchor="left", xshift=4)
    fig.update_layout(title=title, barmode="relative", legend=dict(orientation="h"),
                      margin=dict(l=10, r=60, t=50, b=10), height=380)
    fig.update_xaxes(tickprefix="$", showgrid=False)
    return fig


def firm_chart():
    """Two sorted bars: market change and net flows."""
    bars = sorted(
        [("Market change", market, ACCENT), ("Net flows", flows, GREY)],
        key=lambda bar: bar[1],
    )
    fig = go.Figure(go.Bar(
        y=[b[0] for b in bars], x=[b[1] for b in bars], orientation="h",
        marker_color=[b[2] for b in bars],
        text=[money(b[1]) for b in bars], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: %{text}<extra></extra>",
    ))
    fig.update_layout(title="Where did growth come from?",
                      margin=dict(l=10, r=60, t=50, b=10), height=380)
    fig.update_xaxes(tickprefix="$", showgrid=False)
    return fig


if pd.isna(market):
    st.info("Growth charts need a prior year. Choose 2021 or later.")
else:
    left, middle, right = st.columns(3)
    left.plotly_chart(segment_chart("client_tier", "client tier"), width="stretch")
    middle.plotly_chart(segment_chart("region", "region"), width="stretch")
    right.plotly_chart(firm_chart(), width="stretch")

st.caption(
    "Market Change = change in AUM not explained by net flows. It includes investment "
    "performance, plus fees and other cash effects, so it is not pure market return."
)

# AUM trend for the selected year only. AUM is added within each month only,
# never across months. (monthly keeps all years for the growth calculations above.)
trend = monthly[monthly["year"] == year].groupby("month", as_index=False)["ending_aum"].sum()
first, last = trend.iloc[0], trend.iloc[-1]
fig = go.Figure(go.Scatter(
    x=trend["month"], y=trend["ending_aum"] / 1e9, mode="lines", line_color=ACCENT,
    hovertemplate="%{x|%b %Y}: $%{y:.2f}B<extra></extra>",
))
fig.update_layout(
    title=(f"AUM went from {money(first['ending_aum'])} ({first['month']:%b %Y}) to "
           f"{money(last['ending_aum'])} ({last['month']:%b %Y})"),
    margin=dict(l=10, r=10, t=50, b=10), height=350,
)
fig.update_yaxes(rangemode="tozero", tickprefix="$", ticksuffix="B")
st.plotly_chart(fig, width="stretch")
