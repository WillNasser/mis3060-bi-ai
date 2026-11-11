# Verification: AUM-Weighted Alpha (Claude-assisted measure)

**Measure:** #9 `AUM-Weighted Alpha`. The prompt and Claude's full reply are in `claude/dax_session.md`. The metadata I gave Claude is in `claude/model_metadata.md`.

## Did Claude's measure run as written, and what did its test query return?

Yes. I pasted Claude's test query into DAX query view without changing it. It returned **Success** with 7 columns and 9 rows. The query defines the measure with `DEFINE MEASURE` under the same name as the measure already in my model, so it tested Claude's version on its own. I did not click "Update model with changes", so my model's own measure was not touched.

The result grid rounds the alpha column to 2 decimals on screen, so I used **Copy** to get the full-precision values:

| Scope | Last snapshot | Valid rows | Suspect excluded | Valid AUM | AUM-Weighted Alpha |
|---|---|---:|---:|---:|---:|
| Grand total | 2024-12-01 | 2,177 | 148 | 12,714,028,572.76 | 0.0144799468 |
| 2020 | 2020-12-01 | 1,756 | 91 | 8,120,077,423.96 | -0.0068017028 |
| 2021 | 2021-12-01 | 2,073 | 84 | 10,003,159,502.72 | -0.0015743692 |
| 2022 | 2022-12-01 | 2,421 | 79 | 9,302,568,019.09 | 0.0284940699 |
| 2023 | 2023-12-01 | 2,168 | 157 | 10,627,010,218.78 | 0.0176890471 |
| 2024 | 2024-12-01 | 2,177 | 148 | 12,714,028,572.76 | 0.0144799468 |
| HNW, 2024 | 2024-12-01 | 687 | (blank) | 2,548,521,154.33 | 0.0139880428 |
| Retail, 2024 | 2024-12-01 | 1,246 | 148 | 517,908,991.79 | 0.0240410089 |
| UHNW, 2024 | 2024-12-01 | 244 | (blank) | 9,647,598,426.64 | 0.0140966253 |

## Which rows of `measure_reconciliation.csv` prove it?

The nine `AUM-Weighted Alpha` rows: `grand_total`, `year=2020` through `year=2024`, and `tier=HNW|2024`, `tier=Retail|2024` and `tier=UHNW|2024`. All nine are marked `match = True` against the independent pandas calculation. Claude's values differ from the pandas values by at most about 9e-17, which is floating-point noise and far below the 0.0001 tolerance. They also equal the values from my own `AUM-Weighted Alpha` measure to 10 decimals. The valid-rows, suspect and Valid AUM columns also match pandas (the AUM values to within a few millionths of a dollar).

## Edge cases checked

1. **Grand total (no filters).** The last snapshot is 2024-12-01 and the value equals the 2024 row (1.4480%), as it should, because the last date is the same. Valid rows plus suspect rows (2,177 + 148) equals 2,325, which is the `Ending Clients` figure.
2. **2022.** It has the fewest suspect rows (79) and the highest alpha (2.85%), the only year above the +2% "Outperforming" threshold. The last snapshot is correctly December 1, 2022.
3. **Retail in 2024.** All 148 of the 2024 suspect rows are in this tier, and HNW and UHNW have none. Retail's valid AUM is therefore lower than its total AUM, which is what the exclusion is supposed to do. HNW and UHNW show a blank "Suspect excluded" because `COUNTROWS` over an empty set returns blank, not 0.

## What I changed, and why

Nothing needed changing. Claude's measure finds the last date with `MAX ( fact_portfolio_snapshot[snapshot_date] )` over the filtered fact rows, while mine uses `LASTNONBLANK` over `dim_date[date]`. The two are equivalent on this data, and the results agree on all nine slices. Claude's version also drops rows with a blank `aum` or `active_alpha_ytd`. The data has none, so that does not affect any result here.

## One claim of Claude's that I checked

Claude said the Valid AUM across the three tiers should add up to the 2024 row's Valid AUM, while the alphas should not add up. **Confirmed.** 2,548,521,154.33 + 517,908,991.79 + 9,647,598,426.64 = 12,714,028,572.76, which is exactly the 2024 row. The three tier alphas (1.40%, 2.40%, 1.41%) do not sum to 1.45%, as expected for weighted averages.

## Limits

Claude chose the last date before excluding suspect rows. If every row on the last date were suspect, the measure would return blank rather than fall back to an earlier month. That does not happen in this data, but it is a limit of the definition.
