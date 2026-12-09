# HW8: Wildcat Capital Insights (multi-page Streamlit app)

**App (public):** https://wildcat-insights-wn.streamlit.app/

MIS3060 Business Intelligence with AI. The managing director asked for "one app where we can see how the firm,
each advisor and each client is doing, and trust the numbers". This app rebuilds my Assignment 7 Power BI
report in Streamlit and extends it. Shared sidebar filters (Year, Client tier, Region) apply to every page, and
every page shows a caption with the active filters.

## What each page answers

| Page | Question | Assignment 7 page it replaces or extends |
|---|---|---|
| Growth Overview | Did 2024 growth come from markets or new money, and which tiers and regions drove it? | Replaces Page 1 (Growth Drivers) |
| Segment Detail | How is one client tier doing, and which clients matter most in it? | Replaces Page 2 (Segment Detail); a tier selector replaces drill-through |
| Advisor Explorer | How does each advisor compare with the firm? Scorecard, then one advisor in detail | Extends the report (new) |
| Client Explorer | How is one client doing against their benchmark? Filters, CSV download | Extends the report (new) |
| About | What do the numbers mean, and how far can I trust them? Includes the audited AI-assisted summary | New |

Design notes are in `spec.md`, and the Power BI to Streamlit map is in `design/powerbi_to_streamlit_map.md`.

## Run locally and test

From the `hw08` folder, with a virtual environment active:

```
pip install -r requirements.txt
pip install pytest
streamlit run streamlit_app.py
pytest -q
```

Structure: `wildcat/data.py` (load and combine data), `wildcat/metrics.py` (KPI functions, no Streamlit code),
`app_pages/` (one file per page), `tests/test_metrics.py`, `data/wildcat/*.csv`.

## Tests

`pytest -q` from `hw08/` (six tests: firm KPIs, 2024 growth split, one segment, the trap test that Ending AUM is
not the sum of monthly AUM, first year has no prior year, `money()` format):

```
......                                                                   [100%]
6 passed in 1.87s
```

## Number check (2024, Year 2024, no tier or region filter)

Screenshots are in `screenshots/`, and `design/side_by_side_growth_overview.png` puts my Power BI page 1 next to
the Streamlit Growth Overview page.

| Number | On screen (Growth Overview) | Assignment 6 value | Assignment 7 Power BI report |
|---|---|---|---|
| Ending AUM | $12.73B | 12,729,572,078.86 | 12,729,572,079 |
| Net Flows | $77.5M | 77,513,055.26 | 77,513,055.26 |
| Market Change | $2.01B | 2,007,087,286.60 (from A6 Ending AUM, Ending AUM LY and Net Flows) | 2,007,087,286.60 |
| Organic Growth Rate | 0.73% | 0.0072816591 | 0.73% |

On Segment Detail, UHNW also matches Power BI page 2: Ending AUM $9.65B, 244 clients, 36.14 bps fee yield, 1.41%
weighted alpha ("In line"), and the same top 10 clients.

## Claude Code review of `hw08/` (balances vs. flows, caching, empty states, deployment)

| # | Finding | Decision |
|---|---|---|
| 1 | Balances (Ending AUM, clients, alpha) use the last month only; fees and flows are summed; rates are recomputed from sums | Pass, no change |
| 2 | Advisor Explorer headline read "1 of 25 advisors are" and "0 of 1 advisors are" | **Fix:** singular and plural now match |
| 3 | If net flows exceed total growth, the Growth Overview headline can say flows drove over 100% of growth | **Won't fix:** the number is correct and the case is rare |
| 4 | If a segment had zero AUM last year, Market Change would be computed against $0 | **Won't fix:** does not occur in this data (checked every tier and region) |
| 5 | Data is read once with `@st.cache_data`; pages only filter copies | Pass, no change |
| 6 | Every page shows `st.warning` and `st.stop()` for empty filter combinations | Pass, no change |
| 7 | Relative paths, theme at the repo root, complete `requirements.txt` | Pass, no change |

I also found one error myself: the AUM trend charts on Growth Overview and Advisor Explorer ignored the Year
filter. I **fixed** it (details in `claude/ai_use_log.md`).

## Known limitations

- The data is synthetic (made up for coursework); it describes no real firm or client.
- Market Change is a residual, not pure market return. It includes fees, other cash effects, and clients who leave
  without a recorded withdrawal.
- Suspect returns are left out of AUM-weighted alpha. Client Explorer shows them unless "Exclude suspect returns" is checked.
- Fee Yield (43.15 bps in 2024) is lower than the Effective Fee Rate (45.5 bps) because 6% of client-months have no fee row.
- The advisor flag ("Below firm" if more than 2 bps under the firm fee rate) uses a cutoff I chose; it is not a course rule.
- Unlike my Power BI report, the by-region chart follows the Region filter.
- Year-end balances are dated December 1, while flows cover the full year.
- The deployed app sleeps after inactivity and takes a short time to wake up.
