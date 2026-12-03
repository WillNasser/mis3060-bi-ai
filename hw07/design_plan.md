# HW7 Design Plan: Where Did 2024 Growth Come From?

*Figures are from `data/growth_extract.csv` (pandas) and were confirmed against Power BI in Part D (see `reports/kpi_reconciliation.csv`). Items marked **TODO** still need my own input.*

## 1. Audience and question

- **Audience:** Wildcat Capital's managing director, who reads the report quickly and decides where to focus growth effort.
- **Question:** Where did 2024 AUM growth come from, markets or new money, and which client tiers and regions drove it?
- **10-second conclusion:** Firm AUM grew about $2.08B (+19.6%) in 2024, and almost all of it (about 96%) is market change, not new money. Net flows were only $77.5M (about 4%). UHNW drives the dollars; Retail is the only tier where new money is about half of its growth, but it is small.

## 2. Wireframes

Wireframe images: `design/page1_wireframe.png` and `design/page2_wireframe.png` (each visual is labeled with its fields or measures and the question it answers). The tables below give the same layout in text.

### Page 1: Growth Drivers (1280 x 720)

| Zone | Visual | Fields / measures | Question it answers |
|---|---|---|---|
| Top-left, title | Insight title (dynamic text) | year, Net Flows, Market Change | What is the one-line answer? |
| Top-right | Slicers: `dim_date[year]` (saved on 2024), second slicer (see section 4) | | Which year and slice am I looking at? |
| Row 1 | 4 KPI cards | Ending AUM (comparison: AUM YoY %), Net Flows, Market Change, Organic Growth Rate | How big is the firm, and how much growth was new money vs. markets? |
| Row 2, left | Firm split: two sorted bars, Net Flows vs. Market Change (disconnected `Driver` helper table) | `Driver[Name]`, `Driver Value` measure | How much of 2024 growth was new money vs. markets? |
| Row 2, middle | Net flows vs. market change **by client tier** | `dim_client[client_tier]`, Net Flows, Market Change | Which tier drove the growth, and from which source? |
| Row 2, right | Net flows vs. market change **by region** | `dim_advisor[region]`, Net Flows, Market Change | Which region drove it? |
| Bottom | Text box: Market Change caveat | | What does "market change" really mean? |

Caveat text (visible on the page): *Market Change = change in AUM not explained by net flows. It includes investment performance, but also fees and other cash effects, so it is not pure market return.*

### Page 2: Segment Detail (drill-through on client tier)

| Zone | Visual | Fields / measures | Question it answers |
|---|---|---|---|
| Top-left | Back button | | Return to Page 1 |
| Title / subtitle | Dynamic subtitle: "[tier] clients, [year]" | `SELECTEDVALUE(dim_client[client_tier])`, `SELECTEDVALUE(dim_date[year])` | Which segment am I in? |
| Row 1 | 5 cards | Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha with Alpha Signal | What does this segment look like? |
| Row 2, left | AUM trend line | `dim_date` month, Ending AUM | How has this segment's AUM moved? |
| Row 2, right | Top 10 clients table | `dim_client[client_id]` or name, Ending AUM (top N filter, conditional formatting) | Which clients matter most? |

## 3. Visual choices (Week 11 reasoning)

Each visual follows the Week 11 framework from ICE 11: understand the data (dimension and its type: nominal, ordinal or interval/time), encode it (number of measures), anticipate usage (analysis type: comparison, composition, relationship or distribution), then choose the visual.

| Visual | Dimension and type | Measures | Analysis type | Why this visual |
|---|---|---|---|---|
| KPI cards | None (single values) | 1 each | Comparison (Ending AUM against last year through AUM YoY %) | One number the reader must see first; the comparison on Ending AUM comes from AUM YoY % |
| Two sorted bars, firm split (Option 1c) | Driver (nominal, 2) | 1 (a SWITCH measure over the helper table) | Comparison of two components | The reader must compare two dollar amounts. A bar from zero with the exact value at the bar end shows $2,007M vs. $77.5M honestly. A waterfall from last year's $10.6B AUM would make both drivers tiny, and a growth-only waterfall gives both drivers the same "increase" color, so the accent cannot separate them |
| Stacked bar by client tier (Option 2a) | Client tier (nominal, 3) | 2 (Market Change, Net Flows) | Composition plus comparison | Tiers are sorted by growth and each bar shows the source of that growth. Absolute dollars keep scale honest: UHNW is 76% of firm growth. Weakness: UHNW's $8M of flows is invisible, so labels and tooltips carry it |
| Stacked bar by region (Option 3a) | Region (nominal, 5) | 2 | Composition plus comparison | Same structure as tier, sorted by growth; finding: Northeast and Mid-Atlantic produced 65% of growth and new money was under 5% in every region. Midwest and West flow segments are slivers, so labels and tooltips carry them |
| Line chart (Page 2) | Month (interval/time) | 1 | Comparison across time (trend) | Time on the x-axis, one measure |
| Table (Page 2) | Client (nominal), top 10 | 2 to 3 | Comparison (ranking) | Top 10 needs exact values and conditional formatting |

Principles applied on every visual: bars start at zero, sorted by value (not alphabetically), one accent color (blue for Market Change, because the headline is that markets drove most of the growth) with neutral grey for Net Flows, colors that differ in lightness as well as hue so they work for color-blind readers, value labels so color is never the only cue, insight titles that state the conclusion, no gridline clutter.

**Why not 100% stacked bars on the dashboard:** Claude Desktop also prototyped them (Options 2b and 3b). They hide scale (Retail looks as important as UHNW), and market change is negative in some tier/region cells in 2022 (13 cells) and 2023 (4 cells), where a 100% stacked bar misrenders. Absolute stacked bars handle negatives and stay valid if the reader changes the year slicer. Option 2b can still be a Page 2 or tooltip companion to make the "Retail is about half new money" point.

## 4. Interaction plan

- **Slicer 1:** `dim_date[year]`, single select, saved with 2024.
- **Slicer 2:** `dim_advisor[region]`, multi-select, nothing selected. Edited interaction (confirmed in the saved file): the region slicer is set to None for the "by region" bar so all regions stay visible for comparison, but it still filters the KPI strip, the firm split and the "by tier" bar. It is listed in the filter audit in `README.md`.
- **Drill-through:** Page 1 to Page 2 on `dim_client[client_tier]`, **Keep all filters on**, so year and region selections carry over. Optional: also `dim_advisor[region]`.
- **Tooltip:** none required. Optional: a report-page tooltip on the tier bar showing Ending AUM and YoY %.
- **Back button:** on Page 2, returning to Page 1.
- **Headline:** the Page 1 headline is a button whose text comes from the Insight Title measure, so it updates with the slicers. The firm chart is titled "Firm total: Where did growth come from?" and the tier and region chart titles are also measures.
- **Alt text:** every visual gets alt text through an `fx` measure that builds the sentence from the measures with `FORMAT()`, so the numbers always match the visual.

## 5. Prototype with Claude (before Power BI)

- **Script:** `scripts/00_make_extract.py` builds `data/growth_extract.csv` (75 rows). Claude Code's review findings and my changes are in `README.md`. Column definitions (balance vs. flow) are in `data/README.md`.
- **Options Claude produced (Claude Desktop, nine images; save them in `design/prototypes/`):**
  - Firm: 1a waterfall of the two drivers (`1a_firm_waterfall.png`), 1b single 100% bar (`1b_firm_100pct_bar.png`), 1c two sorted bars (`1c_firm_driver_bars.png`)
  - Client tier: 2a stacked bars, 2b 100% stacked, 2c clustered bars
  - Region: 3a stacked bars, 3b 100% stacked, 3c clustered bars
- **Comparison in Week 11 terms:** all options use categorical x currency data and two measures (net flows, market change) for a composition/comparison question. 100% stacked (1b, 2b, 3b) answers "what share" fastest but throws away scale, so it fails the "honest scale" test for tier and region; clustered (2c, 3c) is the most precise but needs the most space and makes small bars hard to compare to UHNW's $1,572M; stacked (2a, 3a) shows ranking and source together. The waterfall (1a) reads as a bridge, but both drivers share one color and the $77.5M bar is tiny next to $2,007M.
- **My choice and why:** firm = 1c (easiest to read, exact dollars at bar ends); tier = 2a; region = 3a. All three are in absolute dollars, so they stay valid for other years. Option 2b stays a possible companion for the Retail point.
- **What Claude got wrong or left out** (I checked every number against the extract: all match, so none of the errors are numeric): (1) the prototype measures are `SUM(market_change)` etc. on the CSV; in Power BI they must be the model measures (`Market Change = ([Ending AUM] - [Ending AUM LY]) - [Net Flows]`), because `ending_aum` and `ending_aum_ly` are balances and summing them across years or filter contexts would be wrong; (2) it did not warn that market change is negative in some cells in 2022 and 2023, which breaks its 100% stacked options for other years; (3) its accent choice (blue for market change) was not argued from the audience question; I adopted it deliberately in the principles above.

## 6. Claude-assisted formatting measure

I used a dynamic insight title as the formatting measure. It drives the Page 1 headline, so the sentence and its numbers change with the year and region slicers instead of being typed text.

**Claude's draft DAX** (measure `Insight Title`, in `_Measures`):

```DAX
Insight Title =
VAR Growth = [Ending AUM] - [Ending AUM LY]
VAR Yr = SELECTEDVALUE ( dim_date[year], "the selected period" )
RETURN
IF ( ISBLANK ( Growth ) || Growth <= 0,
    "AUM did not grow in " & Yr,
    "Market change drove " & FORMAT ( DIVIDE ( [Market Change], Growth ), "0%" )
        & " of " & Yr & " AUM growth; net flows added "
        & FORMAT ( [Net Flows] / 1000000, "$#,##0.0" ) & "M" )
```

**My final DAX:** identical to Claude's draft. I did not change it.

**What I changed and why:** nothing. I checked the draft instead of editing it. It handles a year with no growth (it returns "AUM did not grow in ..." instead of claiming market change drove a decline), it uses `SELECTEDVALUE` so the year follows the slicer, and it uses my model's measures and columns. With 2024 selected it returns "Market change drove 96% of 2024 AUM growth; net flows added $77.5M", which matches the reconciled Market Change ($2,007.1M), Net Flows ($77.5M) and growth ($2,084.6M).
