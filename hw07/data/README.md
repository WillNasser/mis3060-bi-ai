# data/growth_extract.csv

Built by `scripts/00_make_extract.py` from the Wildcat Capital Clean CSVs in `hw05/data` (pandas only, nothing from Power BI).

**Grain:** one row per year x client tier x region = 5 years x 3 tiers x 5 regions = 75 rows.
Tier is `dim_client[client_tier]`. Region is `dim_advisor[region]`, reached through the fact table's `advisor_id`, the same relationship the Power BI model uses.

| Column | Type | Definition |
|---|---|---|
| `year` | key | Calendar year, 2020 to 2024 |
| `client_tier` | key | HNW, Retail or UHNW |
| `region` | key | Mid-Atlantic, Midwest, Northeast, Southeast or West |
| `ending_aum` | **balance** | Point-in-time snapshot: AUM on the last (December 1) month-end snapshot of the year. Cannot be added across years or months. |
| `ending_aum_ly` | **balance** | The same balance one year earlier. Blank in 2020 (no 2019 data). Cannot be added across years. |
| `net_flows` | **flow** | Deposit minus Withdrawal amounts summed over the calendar year (Jan 1 to Dec 31). Other transaction types are ignored. Can be added across years and across tiers or regions. |
| `market_change` | derived (balance change minus a flow) | `ending_aum - ending_aum_ly - net_flows`. Blank in 2020. Is a change over the year, so it adds across tiers and regions for one year, but it is not a balance. |

## How to add the columns up
- **Across tier or region within one year:** all four numeric columns add correctly (checked: tier x region sums equal the firm total for every year).
- **Across years:** only `net_flows` and `market_change` add. Never sum `ending_aum` or `ending_aum_ly` over years. Use the single year's value.

## Caveats
1. **`market_change` is a residual, not pure market return.** It also contains fees and other cash effects, and any client who left without a Withdrawal record. For 2023, 175 clients held $400.4M on 2022-12-01 and have no balance on 2023-12-01. That amount sits inside 2023's `market_change`. For 2024 no client left and none joined, so this does not affect 2024.
2. **Timing gap.** Balances are taken on December 1, but `net_flows` covers through December 31. Flows dated December 2 to 31 (for example about $4.55M of 2024's $77.5M) are counted in the flow column but their effect on AUM only shows in the next year's balance. Power BI has the same gap, so the two reconcile.
3. **Post-departure transactions are included.** `Net Flows` in DAX does not filter on `is_post_departure_txn`, so neither does this script (2,410 such rows overall, all in 2023 by Claude Code's check).
4. **Cells with no data would be 0, not blank.** No such cell exists today (the smallest 2024 cell holds $10.4M).
