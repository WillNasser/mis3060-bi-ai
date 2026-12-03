# HW7: Where Did 2024 Growth Come From? A Two-Page Wildcat Dashboard

MIS3060 Business Intelligence with AI. Question: **where did 2024 AUM growth come from, markets or new money, and which client tiers and regions drove it?**

## Structure

```
hw07/
  README.md                      this file
  HW07_Dashboard_Growth_Drivers.md   the assignment
  ICE12.pbix                     starting model
  design_plan.md                 Part A
  design/  design/prototypes/    wireframes and Claude prototypes
  scripts/00_make_extract.py     builds data/growth_extract.csv
  scripts/01_reconcile_kpis.py   Part D reconciliation
  data/growth_extract.csv        75 rows: year x client tier x region
  data/README.md                 balance vs flow labels for each column
  dashboard/hw07.pbix  page1.png  page2.png
  reports/powerbi_values.csv  kpi_reconciliation.csv
  claude/design_critique.md  before.png  after.png
  executive_summary.md
```

## How to run

From the `hw07` folder, with the repo virtual environment active (needs `pandas` and `numpy`):

1. `python scripts/00_make_extract.py` writes `data/growth_extract.csv` (reads `../hw05/data`; pass `--data-dir` to use another folder; a wrong path exits with an error).
2. `python scripts/01_reconcile_kpis.py --write-dax` writes `powerbi/export_values_query.dax`.
3. In Power BI Desktop, open DAX query view, paste that query, run it, and save the result grid as `reports/powerbi_values.csv` (columns `measure, slice, value`).
4. `python scripts/01_reconcile_kpis.py` writes `reports/kpi_reconciliation.csv`, runs the extract check, and exits with an error code if any row fails. `--page2-tier` picks the tier used for the Page 2 cards (default UHNW).

## Claude Code review of `scripts/00_make_extract.py`

Claude Desktop drafted the script; Claude Code reviewed it before I ran it for the final output. Findings and what I did:

| # | Finding | Severity | What I did |
|---|---|---|---|
| 1 | `market_change` is a residual: clients who left (175 clients, $400.4M, all in 2023) sit inside it | High | Kept the formula (the brief and the Power BI `Market Change` measure define it this way). Documented in `data/README.md`; 2024 has no leavers or joiners, so 2024 is unaffected. Claude Code counted 162 clients and $339.4M; I re-checked and got 175 and $400.4M, so I use mine |
| 2 | Balances are dated Dec 1, flows run Jan 1 to Dec 31 (about $4.55M of 2024 flows fall after Dec 1) | Medium | Kept; same in Power BI. Documented |
| 3 | Post-departure transactions are counted, matching the DAX | Low | Kept; documented |
| 4 | Last snapshot date was firm-wide per year; DAX finds it per filter context | Low | Fixed: last date is now per year x tier x region cell, with a warning if a cell differs from the firm's date |
| 5 | Empty cells filled with 0, Power BI shows blank | Low | Kept; documented (no empty cell exists today) |
| 6 | Merges and `map()` do not drop or duplicate rows | Pass | None |
| 7 | Balances are never summed across months; one-year shift is correct | Pass | None |
| 8 | `market_change` rounded after computing; column order differed from docstring; CSV floats | Low | Fixed: computed from rounded columns, columns reordered, CSV written with 2 decimals |
| 9 | A wrong `--data-dir` silently fell back to another folder | Medium | Fixed: exits with an error; the default is `hw05/data` only |
| 10 | `assert` checks disabled under `-O`; 2024 hardcoded in the summary print; firm-total check shares the build's logic | Low | Fixed the first two (`sys.exit` checks, year taken from the data). The third is a known limit: that check proves the tier x region sums equal the firm total, not that the last-date logic is right |

After the fixes the script still writes 75 rows. 2024 firm totals: ending AUM $12.73B, net flows $77.5M, market change $2.007B. Firm Ending AUM and net flows match the HW06 reconciliation.

## Reconciliation (Part D)

Power BI values were read from DAX query view (`powerbi/export_values_query.dax`) and saved in `reports/powerbi_values.csv`. `scripts/01_reconcile_kpis.py` recomputes every value independently in pandas from the Wildcat CSVs. Tolerances are the same as Assignment 6: 0.01 for currency and counts, 0.0001 for ratios and bps.

**Result: 43 of 43 rows match** (`reports/kpi_reconciliation.csv`), all for 2024:
- Firm level: the five Page 1 cards (Ending AUM, AUM YoY %, Net Flows, Market Change, Organic Growth Rate) plus Ending AUM LY.
- Flows vs. market split (Ending AUM, Ending AUM LY, Net Flows, Market Change) for each of 3 tiers and each of 5 regions.
- Page 2 cards for the UHNW tier: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha and Alpha Signal.

I tested the script before using real values: feeding it its own pandas numbers gave 43 of 43 matches, and changing one value by $1 failed exactly that row.

### Claude Code review of `scripts/01_reconcile_kpis.py`

Claude Desktop drafted the script (extending the Assignment 6 reconciliation); Claude Code reviewed it. What it flagged and what I did:

| # | Finding | Severity | What I did |
|---|---|---|---|
| 1 | A blank on both the Power BI and pandas side counted as a match, which can hide a slice that matched nothing (for example a renamed region) | Medium | Fixed: both-blank is a failure unless the measure is on an allowed list (empty for 2024); a slice with no snapshot rows stops the run with a message |
| 2 | Duplicate or unexpected rows in `powerbi_values.csv` only printed a warning and the run still passed | Medium | Fixed: both now print an ERROR and the script exits with code 1 |
| 3 | `TIERS` and `REGIONS` were hardcoded and never checked against the dimension tables | Medium | Fixed: `load()` exits if they differ from `dim_client` / `dim_advisor` |
| 4 | The extract check compared the extract to the pandas values only, so two pandas scripts with the same assumptions could agree and both be wrong; it also ignored the Power BI match | Medium | Fixed: the check now compares to both the pandas and the Power BI values and a row passes only if both agree; I also added the firm-level `year=2024` slice (36 sums instead of 32) |
| 5 | Extract Ending AUM sums each cell's own last-date balance, while DAX at tier level uses the tier's single last date; they would differ if a cell's last snapshot were earlier | Low | Not changed; does not occur in this data (`00_make_extract.py` also warns if it ever does) |
| 6 | Blank vs. zero edge cases (no rows, 2020 with no prior year) would give false failures | Low | Not changed; none apply to the 2024 slices |
| 7 | A missing column in a CSV, or a wrong header in `powerbi_values.csv`, ended in a raw `KeyError` | Low | Fixed: clear messages naming the file and the missing columns |
| 8 | The ratio tolerance (0.0001) is loose next to the 1e-11 differences actually seen | Low | Kept: the assignment says to use the same tolerance as Assignment 6. The currency tolerance of 0.01 and the text comparison for Alpha Signal were judged fine |

Claude Code confirmed that every pandas measure matches its DAX definition for the 2024 slices, and that slice names and the DAX filters are generated from one function (`build_slices`), so the two sides cannot drift apart.

After the fixes I tested the failure cases with scratch copies of the Power BI file: a duplicate row, a conflicting duplicate, an extra row, a blank value, a renamed region, a wrong header and a value off by one dollar. Each one fails with exit code 1, and the unchanged file still gives **43 of 43** rows matching and an exit code of 0.

### Extract check

The 2024 rows of `data/growth_extract.csv`, summed to firm, to client tier and to region, match the corresponding rows of `reports/kpi_reconciliation.csv` on `ending_aum`, `ending_aum_ly`, `net_flows` and `market_change`: **36 of 36 sums match** (the firm total, 3 tiers and 5 regions, 4 columns each, tolerance 0.01). Each sum is compared with both the pandas value and the Power BI value, and a row only passes if both agree. The script prints this result each time it runs.

### Filter audit

*Checked against the saved `dashboard/hw07.pbix` (report, page and visual filter settings and page interactions) and the Filters pane.*

**Page 1: Growth Drivers**
- Report-level filters: none.
- Page-level filters: none.
- Visual-level filters: none that remove data. The firm split bar lists `Driver[Name]` and `Driver Value` in its Filters pane with no condition set (all values), and the KPI table, tier bar and region bar have none.
- Slicers: `dim_date[year]` (single select, saved on 2024) and `dim_advisor[region]` (nothing selected). Both are visible in the screenshot.
- Edited interactions: the region slicer is set to **None** for the by-region bar, so all five regions stay visible. It still filters the KPI table, the firm split and the tier bar.
- Silent number changes: none. The year filter is visible in the slicer, and the region slicer's effect is the only intentional exception, described above.

**Page 2: Segment Detail (drill-through)**
- Page-level filters added by me: none (the Filters pane shows "Add data fields here" for this page and for all pages). The only page filter is the drill-through filter on `dim_client[client_tier]`, saved with UHNW as its value, so opening Page 2 directly shows UHNW. The page has a drill-through field on `dim_client[client_tier]` with **Keep all filters** on, so the tier clicked on Page 1 and the Page 1 year and region slicer selections are carried in as drill-through filters. They are not listed in the Filters pane; the dynamic subtitle ("UHNW clients, 2024") shows them. This is why the trend shows the 12 months of 2024 only.
- Visual-level filters: **Top N filter on the top 10 clients table** (top 10 `client_id` by `Ending AUM`). No other visual-level filters.
- Report-level filters: none.
- Edited interactions: none on this page.
- Silent number changes: none. The top 10 table's Total row is the sum of those 10 clients only, not the segment total.

## Limitations
- Market Change is a residual, not pure market return. It includes fees and other cash effects, plus clients who leave without a recorded Withdrawal (175 clients, $400.4M, all in 2023; none in 2024).
- Balances are dated December 1 while Net Flows cover January 1 to December 31, so about $4.55M of 2024 flows fall after the December snapshot. Power BI has the same gap, so the two sides reconcile.
- Card and KPI visuals did not render in the Apporto Power BI Desktop session, so the KPI values are shown in single-row tables styled as KPI strips.
