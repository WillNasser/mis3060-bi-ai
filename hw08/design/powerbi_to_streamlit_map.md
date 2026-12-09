# Power BI to Streamlit map

Screenshots: `page1.png`, `page2.png` (Assignment 7). Side by side: `side_by_side_growth_overview.png`.



## Page 1 (Growth Drivers) becomes Growth Overview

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

## Page 2 (Segment Detail) becomes Segment Detail

| Power BI visual | Streamlit element | Add or change |
|---|---|---|
| Drill-through on client tier and back button | `st.selectbox` for tier and sidebar navigation | Change: Streamlit app picks the tier on the page instead of drilling through |
| Subtitle "[tier] clients, [year]" | `st.title` | Same |
| Cards: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield, Alpha and Signal | `st.metric` | Same |
| AUM trend line | Plotly line | Same |
| Top 10 clients table | `st.dataframe` with `st.column_config` | Add: client names beside IDs |

## Beyond Power BI
- Advisor Explorer: scorecard for all advisors and a drill-down into one advisor
- Client Explorer: filters, client list, CSV download, one-client return vs. benchmark
- About page: definitions, limitations, audited AI-assisted summary
- Automated `pytest` tests of the KPI functions
