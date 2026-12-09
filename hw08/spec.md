# HW8 App Spec: Wildcat Capital Insights

Request: "Give us one app where we can see how the firm, each advisor and each client is doing, and trust the numbers."

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| Growth Overview | Managing director | Did growth come from markets or new money, and which tiers and regions drove it? |
| Segment Detail | Managing director, segment leads | How is one client tier doing, and which clients matter most in it? |
| Advisor Explorer | Managing director, advisors | How does each advisor compare with the firm? |
| Client Explorer | Advisors | How is one client doing against their benchmark? |
| About | Anyone | What do the numbers mean, and how far can I trust them? |

## 2. Design from Power BI

Screenshots: `design/page1.png`, `design/page2.png`.

### Page 1 (Growth Drivers) becomes Growth Overview

| Power BI visual | Streamlit element | Add or change |
|---|---|---|
| Dynamic headline | `st.title` built from the filtered numbers | Same |
| Year and region slicers | Sidebar widgets | Add: client tier filter. Change: year, tier and region apply to every page |
| KPI strip | Four `st.metric` cards: Ending AUM (with YoY delta), Net Flows, Market Change, Organic Growth | Change: YoY % becomes the delta on Ending AUM; values shown as $B / $M so they are easier to read |
| Growth by client tier (stacked bar) | Plotly stacked bar | Same |
| Growth by region (stacked bar) | Plotly stacked bar | Change: follows the region filter (Power BI kept all regions), so every visual matches the filter caption |
| Firm total split (two bars) | Plotly sorted bars | Same |
| Market Change caveat | `st.caption` | Same |
| (none) | Plotly AUM trend line | Add: required trend |

### Page 2 (Segment Detail) becomes Segment Detail

| Power BI visual | Streamlit element | Add or change |
|---|---|---|
| Drill-through on client tier and back button | `st.selectbox` for tier and sidebar navigation | Change: Streamlit app picks the tier on the page instead of drilling through |
| Subtitle "[tier] clients, [year]" | `st.title` | Same |
| Cards: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield, Alpha and Signal | `st.metric` | Same |
| AUM trend line | Plotly line | Same |
| Top 10 clients table | `st.dataframe` with `st.column_config` | Add: client names beside IDs |

### Beyond Power BI
- Advisor Explorer: scorecard for all advisors and a drill-down into one advisor
- Client Explorer: filters, client list, CSV download, one-client return vs. benchmark
- About page: definitions, limitations, audited AI-assisted summary
- Automated `pytest` tests of the KPI functions

## 3. Data plan

| Page | Tables | Grain |
|---|---|---|
| Growth Overview | Monthly table (snapshots, fees, transactions, client and advisor dimensions) | Month x client tier x advisor |
| Segment Detail | Monthly table; client snapshots for the top 10 | Month x tier x advisor; client x month |
| Advisor Explorer | Monthly table; client snapshots for top 10 clients | Month x tier x advisor; client x month |
| Client Explorer | Client snapshots, client, advisor and benchmark dimensions | Client x month |
| About | None (static text) | |

**Balances** (use the last month, never add across months): Ending AUM, Ending Clients, AUM-weighted alpha, a client's AUM.

**Flows** (add across months): Net Flows (Deposits minus Withdrawals only), Total Fees.

**Rates** (recompute from sums, never average): Effective Fee Rate, Fee Yield, AUM YoY %, Organic Growth Rate.

**Derived:** Market Change = (Ending AUM - Ending AUM last year) - Net Flows. 2020 has no prior year and shows n/a.

## 4. Shared state

**Sidebar, all pages** (stored in `st.session_state` with `key=`): Year (default 2024), Client tier, Region. Every page shows a caption with the active filters. A combination with no data shows a warning and stops.

**Page-specific:**
- Segment Detail: tier to inspect (limited to the tiers allowed by the sidebar)
- Advisor Explorer: advisor to drill into
- Client Explorer: risk profile, AUM range, exclude suspect returns, client to view
