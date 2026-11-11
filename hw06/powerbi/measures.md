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

*(To be completed with pandas evidence.)*
