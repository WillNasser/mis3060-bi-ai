# HW6: DAX Measure Library — Part A Documentation

All measures live in the `_Measures` table of `powerbi/hw06.pbix`. Additivity patterns used:

- **SUM**: a flow that adds across any slice (fees, net flows).
- **Last balance**: a point-in-time balance; take the last snapshot in the filter, never add snapshots together.
- **Recompute-and-weight**: a ratio, average or share; recompute from its numerator and denominator at the current filter, never add or average the ratios.

Data note: `dim_date` is daily and continuous (2020-01-01 to 2024-12-31). Snapshots fall on the 1st of each month (60 dates), one row per client per date.

## Base measures

### Total Fees
```DAX
Total Fees = SUM ( fact_fees[amount] )
```
- **Pattern:** SUM
- **Meaning:** Total fee revenue Wildcat earned in whatever period, client group or advisor is selected.

### Net Flows
```DAX
Net Flows =
    CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Deposit" )
  - CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Withdrawal" )
```
- **Pattern:** SUM (deposits minus withdrawals; other transaction types such as Buy, Sell and Dividend are ignored)
- **Meaning:** Net new money clients put in or took out, which shows whether Wildcat is gaining or losing assets apart from market movement.

## Part A measures

### 0. AUM (naive SUM) — WRONG, for comparison only
```DAX
AUM (naive SUM) = SUM ( fact_portfolio_snapshot[aum] )
```
- **Pattern:** SUM applied to a balance, which is incorrect. It adds every monthly snapshot together, so a year's figure is roughly 12 times too large and grows with the number of months in the filter.
- **Meaning:** A manager who reads this number would think Wildcat manages many times more than it does. It is kept only to show the trap and is not on any report.

### 1. Ending AUM
```DAX
Ending AUM =
VAR LastSnapshot =
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNT ( fact_portfolio_snapshot[aum] ) ) )
RETURN
    CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), LastSnapshot )
```
- **Pattern:** Last balance
- **Meaning:** How much Wildcat manages as of the last snapshot in the period being looked at.

### 2. Ending Clients
```DAX
Ending Clients =
VAR LastSnapshot =
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNT ( fact_portfolio_snapshot[aum] ) ) )
RETURN
    CALCULATE ( DISTINCTCOUNT ( fact_portfolio_snapshot[client_id] ), LastSnapshot )
```
- **Pattern:** Last balance (distinct count at the last snapshot)
- **Meaning:** How many clients Wildcat serves at the end of the period, counted once each.

### 3. Avg AUM per Client
```DAX
Avg AUM per Client = DIVIDE ( [Ending AUM], [Ending Clients] )
```
- **Pattern:** Recompute-and-weight (ratio of two last-balance measures)
- **Meaning:** The typical size of a client relationship, which helps judge whether the firm is moving toward larger or smaller clients.

### 4. Ending AUM LY and AUM YoY %
```DAX
Ending AUM LY =
CALCULATE ( [Ending AUM], SAMEPERIODLASTYEAR ( dim_date[date] ) )

AUM YoY % =
DIVIDE ( [Ending AUM] - [Ending AUM LY], [Ending AUM LY] )
```
- **Pattern:** Last balance shifted back one year; YoY % is recomputed from the two balances.
- **Meaning:** How much larger or smaller the firm is than a year ago, as a dollar balance and as a growth rate. It is blank for 2020 because there is no 2019 data.

### 5. Ending AUM PM and AUM MoM %
```DAX
Ending AUM PM =
CALCULATE ( [Ending AUM], DATEADD ( dim_date[date], -1, MONTH ) )

AUM MoM % =
DIVIDE ( [Ending AUM] - [Ending AUM PM], [Ending AUM PM] )
```
- **Pattern:** Last balance shifted back one month; MoM % is recomputed from the two balances.
- **Meaning:** Short-term momentum in assets under management, useful for spotting a sudden drop or surge before the year-end figures.

### 6. Avg Monthly AUM
```DAX
Avg Monthly AUM =
VAR SnapshotDates =
    COUNTROWS (
        FILTER (
            VALUES ( dim_date[date] ),
            CALCULATE ( COUNT ( fact_portfolio_snapshot[aum] ) ) > 0
        )
    )
RETURN
    DIVIDE ( SUM ( fact_portfolio_snapshot[aum] ), SnapshotDates )
```
- **Pattern:** Recompute-and-weight (sum of balances divided by the number of snapshot dates)
- **Meaning:** The average amount managed over the period, which is closer to what fees are actually earned on than the ending balance.

### 7. Fee Yield (bps)
```DAX
Fee Yield (bps) =
DIVIDE ( [Total Fees] * 12 * 10000, SUM ( fact_portfolio_snapshot[aum] ) )
```
- **Pattern:** Recompute-and-weight. It pulls from two fact tables (fees and snapshots) and recomputes the ratio at every filter; yields are never averaged.
- **Meaning:** Annualized fee revenue per dollar managed, in basis points. It shows how much Wildcat earns on its assets and how that differs between client tiers.

### 8. Organic Growth Rate
```DAX
Organic Growth Rate =
DIVIDE ( [Net Flows], [Ending AUM LY] )
```
- **Pattern:** Recompute-and-weight (a summed flow over a last-balance measure)
- **Meaning:** Growth that comes from new money rather than market movement, as a share of last year's ending balance. It is blank for 2020.

### 9. AUM-Weighted Alpha
```DAX
AUM-Weighted Alpha =
VAR LastSnapshot =
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNT ( fact_portfolio_snapshot[aum] ) ) )
VAR ValidRows =
    CALCULATETABLE (
        FILTER ( fact_portfolio_snapshot, fact_portfolio_snapshot[is_return_suspect] <> 1 ),
        LastSnapshot
    )
VAR WeightedSum =
    SUMX ( ValidRows, fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd] )
VAR TotalWeight =
    SUMX ( ValidRows, fact_portfolio_snapshot[aum] )
RETURN
    DIVIDE ( WeightedSum, TotalWeight )
```
- **Pattern:** Recompute-and-weight, evaluated at the last snapshot only, excluding rows flagged `is_return_suspect = 1`.
- **Meaning:** How much Wildcat's client portfolios beat or trail their benchmarks, counting larger accounts for more, so a few small odd accounts cannot distort it.

### 10. Alpha Signal
```DAX
Alpha Signal =
VAR AlphaValue = [AUM-Weighted Alpha]
RETURN
    IF (
        ISBLANK ( AlphaValue ),
        BLANK (),
        SWITCH (
            TRUE (),
            AlphaValue >= 0.02, "Outperforming",
            AlphaValue <= -0.02, "Lagging",
            "In line"
        )
    )
```
- **Pattern:** Text label computed from the weighted alpha, so it follows the same recompute logic. Thresholds are 0.02 and -0.02 because alpha is stored as a fraction.
- **Meaning:** A quick read on whether a year or client tier is beating its benchmarks by a meaningful margin (2 percentage points either way) or is essentially in line.

### 11. Top 10 Client Share
```DAX
Top 10 Client Share =
VAR TopClients =
    TOPN ( 10, VALUES ( dim_client[client_id] ), [Ending AUM], DESC )
VAR TopAUM =
    SUMX ( TopClients, [Ending AUM] )
RETURN
    DIVIDE ( TopAUM, [Ending AUM] )
```
- **Pattern:** Recompute-and-weight. The top 10 are chosen inside the current filter, so each tier or year gets its own top 10.
- **Meaning:** How concentrated Wildcat's assets are in a few clients. A high share means losing one or two big clients would hurt the firm.

## Part C: Design questions

All numbers below are reproduced by `scripts/02_part_c_evidence.py` (pandas, from the Wildcat Capital Clean CSVs).

### (a) Ending AUM vs SUMX over clients

- `Ending AUM` with no filters: **$12,729,572,078.86**.
- `SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] )`: **$13,149,297,713.80**.
- Difference: **$419,725,634.94**.

**Why they differ.** `Ending AUM` finds one last snapshot date for the whole firm (2024-12-01) and adds the balances on that date. The `SUMX` version evaluates `[Ending AUM]` once per client, and each client's "last snapshot" is that client's own last date. 175 of the 2,500 clients with snapshots stopped appearing before December 2024 (13 last appeared in 2022 and 162 in 2023). `SUMX` still adds their final balance, and the sum of those 175 last balances is exactly $419,725,634.94, which is the gap.

**Which answers "How much do we manage today?"** `Ending AUM`. It counts only the 2,325 clients still in the latest snapshot. The `SUMX` number includes balances of clients who have already left, so it overstates what Wildcat manages today.

### (b) Why Fee Yield (bps) is lower than the ICE 9 Effective Fee Rate, 2024

- `Fee Yield (bps)` for 2024 = fees x 12 x 10,000 / sum of snapshot `aum` = $48,714,005.93 x 12 x 10,000 / $135,459,843,783.73 = **43.15 bps**.
- The same fees over the sum of `fact_fees[aum_basis]` ($128,385,303,527.10) = **45.53 bps**.

**Cause.** Where a fee row exists, `aum_basis` equals the snapshot `aum` exactly (ratio 1.000000), so the two denominators only differ in coverage. Of 27,900 client-months in the 2024 snapshots, **1,684 (6.0%) have no fee row**. They hold **$7.07B, or 5.2% of 2024 AUM**. `Fee Yield` divides by all snapshot AUM, including that unbilled 5.2%, so it comes out lower. 43.15 / 45.53 = 0.948, matching the 5.2% gap. No fee row exists without a matching snapshot.

**Data limitation.** The fee table does not cover every client-month in the snapshot table. The data cannot say whether the missing months are AUM that is legitimately not fee-bearing or fee records that are missing, so `Fee Yield` is a conservative measure of what Wildcat earns on all assets, and an `aum_basis`-based rate is a measure of what it earns on assets that were billed.

### (c) Why AUM-Weighted Alpha uses the last snapshot only and excludes suspects

**Last snapshot only.** `active_alpha_ytd` is a year-to-date figure that restarts each January. Adding or averaging it across months would count the same performance several times and mix different year-to-date windows. At the last snapshot (2024-12-01) each client's value is a single, comparable reading. For comparison, a simple average of the valid rows over all 60 months is 0.17%, which does not describe any real period.

**Excluding `is_return_suspect = 1`.** At the last snapshot 148 of 2,325 rows are flagged. Their alpha ranges from -120.9% to +7,133.8%, which are not credible returns, yet they are only 0.12% of AUM.

| Version (last snapshot, 2024-12-01) | Value |
|---|---:|
| AUM-weighted, suspects excluded (the measure) | 1.448% |
| Simple mean, same 2,177 rows | 0.879% |
| AUM-weighted, suspects included | 1.668% |
| Simple mean, suspects included | 15.562% |

The weighting matters because larger accounts should count for more, and a simple mean treats a small account the same as a large one (0.879% vs 1.448%). Leaving the suspects in raises the weighted value by about 0.22 percentage points even though they hold 0.12% of AUM, and it would push a simple mean to 15.6%.

### (d) Organic Growth Rate by client tier, 2024

| Tier | AUM YoY % | Organic Growth Rate | Net flows | Net flows as share of $ growth |
|---|---:|---:|---:|---:|
| HNW | 19.64% | 1.18% | $25.2M | 6.0% |
| Retail | 19.13% | 9.87% | $44.2M | 51.6% |
| UHNW | 19.59% | 0.10% | $8.1M | 0.5% |
| All | 19.58% | 0.73% | $77.5M | 3.7% |

**What it says.** All three tiers grew by about 19% in 2024, but the share of that growth from new money differs sharply. For the firm as a whole, net flows of $77.5M explain only 3.7% of the $2.08B increase in AUM. For HNW and UHNW, which hold most of the assets, almost none of the growth comes from net deposits. Retail is the only tier where new money matters (about half of its growth), but it is only about 4% of AUM, so it adds little in dollars.

**What it does not say.** Organic growth measures only Deposit minus Withdrawal transactions. It does not say what produced the other 96% of growth. Market returns are one candidate, and the near-identical YoY rates across tiers fit a common driver, but that is an inference, since the data here cannot separate market performance from dividends, transfers, or fees. It also does not show how many clients were added or lost, and it covers only one year.
