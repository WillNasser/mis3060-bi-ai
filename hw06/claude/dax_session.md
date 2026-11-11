Above is the metadata export (INFO.VIEW.TABLES, COLUMNS and RELATIONSHIPS) for my Power BI semantic model. Please write one DAX measure for me.

Measure name: AUM-Weighted Alpha
Home table: _Measures (the measures table in the model)

Business definition: the active_alpha_ytd of fact_portfolio_snapshot, weighted by aum, evaluated at the last snapshot date in the current filter, excluding rows where is_return_suspect = 1. It should return a blank when there are no valid rows.

What the metadata does not tell you:
- fact_portfolio_snapshot has one row per client per month, dated the 1st of each month. There are 60 snapshot dates (January 2020 to December 2024) and one row per client per date.
- aum is a balance (a point-in-time amount), so it must never be added across snapshot dates. The measure must pick the last snapshot date in the current filter.
- active_alpha_ytd is a fraction (0.02 means 2%) and is year-to-date, so it restarts each January. It must not be summed or averaged across months.
- is_return_suspect is 0 or 1. Suspect rows contain extreme values.
- dim_date is marked as the date table and is related to fact_portfolio_snapshot through snapshot_date. dim_client is related through client_id.
- The measure will be used in visuals filtered by dim_date[year] and by dim_client[client_tier], and as a grand total with no filters.

Please give me:
1. The measure's DAX.
2. An explanation of its filter context: what is filtered at each step, and what happens in a table by year, in a table by client tier, and at the grand total.
3. A DAX query for DAX query view that tests it. It should return the measure at the grand total, for each year 2020 to 2024, and for each client tier in 2024.
4. Anything about the model or my definition that you were unsure about or had to assume.

1. The measure
dax
AUM-Weighted Alpha =
VAR LastSnapshotDate =
    MAX ( fact_portfolio_snapshot[snapshot_date] )
VAR ValidRows =
    FILTER (
        fact_portfolio_snapshot,
        fact_portfolio_snapshot[snapshot_date] = LastSnapshotDate
            && fact_portfolio_snapshot[is_return_suspect] <> 1
            && NOT ISBLANK ( fact_portfolio_snapshot[aum] )
            && NOT ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] )
    )
VAR TotalAUM =
    SUMX ( ValidRows, fact_portfolio_snapshot[aum] )
VAR WeightedAlpha =
    SUMX (
        ValidRows,
        fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd]
    )
RETURN
    DIVIDE ( WeightedAlpha, TotalAUM )
Create it in _Measures and set the format to percentage (for example 0.00%), because the value is a fraction.

2. Filter context
There is no CALCULATE, so there is no context transition and nothing is overridden. The measure reads whatever filters the visual already applies.

LastSnapshotDate is MAX of snapshot_date over the fact rows that survive the current filters. dim_date and dim_client both filter the fact table (one-to-many, one direction), so the date is the latest one for the selected years and tiers.
ValidRows: FILTER iterates the fact table as it is already filtered by year and tier. It keeps only rows on that last date that are not suspect and have non-blank aum and active_alpha_ytd.
TotalAUM and WeightedAlpha are the sum of aum and the sum of aum × active_alpha_ytd over those rows only. Dividing them gives the AUM-weighted average. DIVIDE returns blank when there are no valid rows or total AUM is 0.
What this does in each layout:

Table by year: each row filters dim_date to one year, so the last date is December 1 of that year. The value is that year’s year-end YTD alpha. No months are added or averaged.
Table by client tier (no year filter): each row filters to one tier across all 60 dates, so the last date is 2024-12-01 for that tier. It is the tier’s December 2024 alpha, not a five-year figure.
Year × tier: each cell uses that tier’s last date within that year.
Grand total: no filters, so the last date is 2024-12-01 across all clients. This is a true AUM-weighted average across clients on that date, not a sum or average of the rows above it.
3. Test query (DAX query view)
The DEFINE MEASURE copy lets you test before or after adding the measure to the model.

dax
DEFINE
    MEASURE _Measures[AUM-Weighted Alpha] =
        VAR LastSnapshotDate =
            MAX ( fact_portfolio_snapshot[snapshot_date] )
        VAR ValidRows =
            FILTER (
                fact_portfolio_snapshot,
                fact_portfolio_snapshot[snapshot_date] = LastSnapshotDate
                    && fact_portfolio_snapshot[is_return_suspect] <> 1
                    && NOT ISBLANK ( fact_portfolio_snapshot[aum] )
                    && NOT ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] )
            )
        VAR TotalAUM =
            SUMX ( ValidRows, fact_portfolio_snapshot[aum] )
        VAR WeightedAlpha =
            SUMX (
                ValidRows,
                fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd]
            )
        RETURN
            DIVIDE ( WeightedAlpha, TotalAUM )

    -- Check measures (query-only)
    MEASURE _Measures[Test Last Date] =
        MAX ( fact_portfolio_snapshot[snapshot_date] )
    MEASURE _Measures[Test Valid Rows] =
        VAR d = MAX ( fact_portfolio_snapshot[snapshot_date] )
        RETURN
            COUNTROWS (
                FILTER (
                    fact_portfolio_snapshot,
                    fact_portfolio_snapshot[snapshot_date] = d
                        && fact_portfolio_snapshot[is_return_suspect] <> 1
                )
            )
    MEASURE _Measures[Test Suspect Rows Excluded] =
        VAR d = MAX ( fact_portfolio_snapshot[snapshot_date] )
        RETURN
            COUNTROWS (
                FILTER (
                    fact_portfolio_snapshot,
                    fact_portfolio_snapshot[snapshot_date] = d
                        && fact_portfolio_snapshot[is_return_suspect] = 1
                )
            )
    MEASURE _Measures[Test Valid AUM] =
        VAR d = MAX ( fact_portfolio_snapshot[snapshot_date] )
        RETURN
            SUMX (
                FILTER (
                    fact_portfolio_snapshot,
                    fact_portfolio_snapshot[snapshot_date] = d
                        && fact_portfolio_snapshot[is_return_suspect] <> 1
                ),
                fact_portfolio_snapshot[aum]
            )

EVALUATE
UNION (
    ROW (
        "Scope", "1 Grand total",
        "Group", "All",
        "Last snapshot", [Test Last Date],
        "Valid rows", [Test Valid Rows],
        "Suspect excluded", [Test Suspect Rows Excluded],
        "Valid AUM", [Test Valid AUM],
        "AUM-Weighted Alpha", [AUM-Weighted Alpha]
    ),
    SELECTCOLUMNS (
        SUMMARIZECOLUMNS (
            dim_date[Year],
            FILTER ( ALL ( dim_date[Year] ), dim_date[Year] >= 2020 && dim_date[Year] <= 2024 ),
            "LastDate", [Test Last Date],
            "ValidRows", [Test Valid Rows],
            "SuspectRows", [Test Suspect Rows Excluded],
            "ValidAUM", [Test Valid AUM],
            "Alpha", [AUM-Weighted Alpha]
        ),
        "Scope", "2 By year",
        "Group", FORMAT ( dim_date[Year], "0" ),
        "Last snapshot", [LastDate],
        "Valid rows", [ValidRows],
        "Suspect excluded", [SuspectRows],
        "Valid AUM", [ValidAUM],
        "AUM-Weighted Alpha", [Alpha]
    ),
    SELECTCOLUMNS (
        SUMMARIZECOLUMNS (
            dim_client[client_tier],
            TREATAS ( { 2024 }, dim_date[Year] ),
            "LastDate", [Test Last Date],
            "ValidRows", [Test Valid Rows],
            "SuspectRows", [Test Suspect Rows Excluded],
            "ValidAUM", [Test Valid AUM],
            "Alpha", [AUM-Weighted Alpha]
        ),
        "Scope", "3 Tier, 2024",
        "Group", dim_client[client_tier],
        "Last snapshot", [LastDate],
        "Valid rows", [ValidRows],
        "Suspect excluded", [SuspectRows],
        "Valid AUM", [ValidAUM],
        "AUM-Weighted Alpha", [Alpha]
    )
)
ORDER BY [Scope], [Group]
What to check in the result:

Every “Last snapshot” should be December 1 of the relevant year, and 2024-12-01 for the grand total and the tier rows.
“Valid rows” plus “Suspect excluded” should equal the number of clients present in that scope.
Valid AUM across the three tiers should add up to the 2024 row’s Valid AUM. The alphas should not add up, since they are weighted averages.
Spot-check one row by hand: sum of aum × active_alpha_ytd divided by sum of aum over the valid rows.
4. Assumptions and uncertainties
“Last snapshot date in the current filter” is taken literally. It is the latest date among all fact rows in the filter, before excluding suspect rows. If every row on that date were suspect, the result would be blank rather than falling back to an earlier month. If you want the last date that has valid rows, move the is_return_suspect <> 1 condition into the MAX calculation.
Blank flags count as valid. I wrote <> 1 to match “excluding rows where is_return_suspect = 1”. A blank flag therefore stays in. = 0 would behave the same in DAX, because BLANK() = 0 is true.
Blank aum or active_alpha_ytd rows are dropped. Otherwise a row with aum but no alpha would add to the denominator and not the numerator, which pulls the average toward zero. I don’t know whether the data has such rows.
Date filtering uses fact_portfolio_snapshot[snapshot_date] through the active dim_date relationship. This also works if someone puts dim_date[Month] or another date column in a visual. I used dim_date[Year] in the test query to match what you described. The fact table also has its own Year and Month columns, which the measure does not use. Don’t build visuals on those, because they wouldn’t filter through dim_date.
Clients with no row on the last date are simply absent from that date’s weighting. The model has no inactive-client logic for snapshots. I assumed that’s intended, since dim_client[is_active] isn’t mentioned.
Tier slices that have no valid rows in a context return blank. In a table, that row will appear empty or be hidden, depending on the visual settings.