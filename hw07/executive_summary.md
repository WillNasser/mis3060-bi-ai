# Executive Summary: Where Did 2024 Growth Come From?

<!-- SUMMARY START -->
Wildcat Capital's AUM grew 19.58% in 2024, from $10.64B to $12.73B, an increase of $2.08B. Almost all of that came from the market, not from new money: market change was $2.01B (96% of growth), while net flows added only $77.5M (4%), an organic growth rate of 0.73%. Growth was also concentrated. UHNW clients delivered $1.58B, or 76% of the firm's growth, and the Northeast and Mid-Atlantic regions together delivered 65%. Retail is the exception: about 52% of its growth was net new money rather than market change, but it is the smallest tier and barely moves the firm total. In no region did net flows make up more than 5% of growth. For the managing director, 2024 was a strong market year for a firm that is not yet winning much new money, so results depend heavily on UHNW clients and two regions. One limit: Market Change is a residual (AUM growth minus net flows), so it includes fees and other cash effects and is not pure investment return.
<!-- SUMMARY END -->

## Audit table

All values come from the Power BI measures in `reports/powerbi_values.csv` and were matched to pandas in `reports/kpi_reconciliation.csv` (43 of 43 rows match). Slice names below are the `slice` column in that file. "Derived" means I calculated it from reconciled rows; the inputs are listed.

| # | Number or claim in the summary | Measure | Reconciliation row(s) | Value checked | Status |
|---|---|---|---|---|---|
| 1 | AUM grew 19.58% | AUM YoY % | AUM YoY %, year=2024 | 0.1958 | correct |
| 2 | from $10.64B | Ending AUM LY | Ending AUM LY, year=2024 | $10,644,971,737.00 | correct |
| 3 | to $12.73B | Ending AUM | Ending AUM, year=2024 | $12,729,572,078.86 | correct |
| 4 | an increase of $2.08B | Ending AUM − Ending AUM LY (derived) | Ending AUM and Ending AUM LY, year=2024 | $2,084,600,341.86 | correct |
| 5 | market change $2.01B | Market Change | Market Change, year=2024 | $2,007,087,286.60 | correct |
| 6 | 96% of growth | Market Change ÷ growth (derived) | Market Change; Ending AUM; Ending AUM LY, year=2024 | 96.3% | correct |
| 7 | net flows $77.5M | Net Flows | Net Flows, year=2024 | $77,513,055.26 | correct |
| 8 | 4% of growth | Net Flows ÷ growth (derived) | Net Flows; Ending AUM; Ending AUM LY, year=2024 | 3.7% | correct (rounds to 4%) |
| 9 | organic growth rate 0.73% | Organic Growth Rate | Organic Growth Rate, year=2024 | 0.0073 | correct |
| 10 | UHNW delivered $1.58B | Market Change + Net Flows, UHNW (derived) | Market Change and Net Flows, tier=UHNW\|2024 | $1,572.47M + $8.10M = $1,580.6M | correct |
| 11 | which is 76% of firm growth | UHNW growth ÷ firm growth (derived) | tier=UHNW\|2024 rows and firm rows | 75.8% | correct |
| 12 | Northeast + Mid-Atlantic = 65% | Market Change + Net Flows by region (derived) | Market Change and Net Flows, region=Northeast\|2024 and region=Mid-Atlantic\|2024 | ($735.3M + $621.0M) ÷ $2,084.6M = 65.1% | correct |
| 13 | Retail ~52% of its growth was net new money | Net Flows ÷ (Net Flows + Market Change), Retail (derived) | Net Flows and Market Change, tier=Retail\|2024 | $44.18M ÷ $85.66M = 51.6% | correct |
| 14 | Retail is the smallest tier and barely moves the firm total | Ending AUM, Retail vs firm | Ending AUM, tier=Retail\|2024 and year=2024 | $533.5M of $12,729.6M (4.2%) | correct |
| 15 | No region had net flows above 5% of growth | Net Flows ÷ (Net Flows + Market Change) by region (derived) | Net Flows and Market Change, all five region=…\|2024 rows | NE 4.4%, Mid-Atl 3.6%, SE 3.4%, West 2.7%, Midwest 3.0% | correct |
| 16 | "a strong market year ... not yet winning much new money" | Interpretation of rows 5–9 | same as rows 5–9 | Flows are under 4% of growth | judgment, supported by rows 5–9 |
| 17 | Market Change is a residual and includes fees and other cash effects | Market Change definition (DAX) | Market Change, year=2024 | = (Ending AUM − Ending AUM LY) − Net Flows | correct: this is how the measure is built |

### Limitation (stated in the summary)

Market Change is not a measured market return. It is whatever is left after subtracting Net Flows from the change in AUM, so it also contains fees and other cash effects. Related caveats: a timing gap between the last snapshot (Dec 1) and the calendar-year flows (Dec 31) of about $4.55M in 2024, and in 2023 some clients left without a withdrawal record, which also lands in the residual.

### What was corrected

No numbers needed correcting after reconciliation. *(Edit this line if you change any wording or numbers in your own pass.)*
