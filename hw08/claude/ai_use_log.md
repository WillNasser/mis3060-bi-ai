# AI use log

## Prompt 1: summary for the managing director (About page)
Tool: Claude Desktop

**Prompt** (Claude suggested the wording; I sent it)

> Write a 120-150 word summary for Wildcat Capital's managing director using only these verified 2024 numbers:
> - Ending AUM $12.73B, up 19.6% from $10.64B in 2023
> - Net flows $77.5M
> - Market change $2.01B
> - Organic growth rate 0.73%
> - Total fees $48.7M
> - Effective fee rate 45.5 bps
> - UHNW added 76% of firm growth
> - Northeast added 35% of firm growth
> Market change is not pure market return. Do not add any other numbers or claims.

**Claude's draft**

> Wildcat Capital ended 2024 with $12.73B in assets under management, up 19.6% from $10.64B in 2023. Most of that increase came from market change of $2.01B, while net flows contributed $77.5M, an organic growth rate of 0.73%. Market change is the part of AUM growth that net flows do not explain, so it should not be read as pure market return.
>
> By client segment, UHNW clients accounted for 76% of firm growth. By region, the Northeast accounted for 35% of firm growth.
>
> Total fees for the year were $48.7M, at an effective fee rate of 45.5 basis points.
>
> For leadership, the key distinction is between growth in total assets and growth from new client money. The 19.6% increase in AUM was much larger than the 0.73% organic growth rate.

**What I used (final version in the app)**

> Wildcat Capital finished 2024 with $12.73B in assets under management, a 19.6% increase from $10.64B in 2023. Market change accounted for most of that growth, contributing $2.01B, while net flows added $77.5M. Those net flows represent an organic growth rate of 0.73%. Market change represents the increase in AUM that net flows do not explain, so it should not be treated as pure investment return.
>
> UHNW clients drove 76% of the firm’s growth, while the Northeast contributed 35%. Total fees for the year were $48.7M, with an effective fee rate of 45.5 basis points.
>
> For leadership, the main takeaway is that strong AUM growth does not necessarily mean strong growth in new client money. Although total assets increased by 19.6%, organic growth was much more modest at 0.73%.

**What changed and why**
- I rewrote the wording throughout, including the leadership takeaway.
- My edit said "This resulted in an organic growth rate of 0.73%". Claude pointed out that "This" could
  include market change, and organic growth comes only from net flows. I accepted "Those net flows represent...".

## Error caught: trend charts ignored the Year filter (Growth Overview and Advisor Explorer)
Tool: Claude (the code was written by Claude; I found the error)

**The error (Claude's):** Claude built the AUM trend chart on Growth Overview and the trend chart on Advisor
Explorer from the full table, so with Year = 2022 the Ending AUM card correctly showed $9.31B but the chart
still ran through December 2024 and ended at $12.73B. Claude had even written "all years" into both chart
titles. Assignment Part C says the shared Year filter applies to every page.

**How I caught it:** I selected 2022 on Growth Overview and compared the Ending AUM card with the end of the
trend chart. They disagreed, and the same happened on Advisor Explorer. Claude's own tests had not caught it:
the pytest tests only call the metrics functions, and Claude's page checks looked at titles, cards and warnings
(and the screenshots were all taken with 2024, where the chart's last point happens to equal the card).

**Cause (confirmed in the code):** Growth Overview built the trend from `monthly` and Advisor Explorer from
`history`, both of which keep every year because growth and YoY need the prior year. The cards used the
year-filtered rows; the charts did not. Segment Detail was already correct (it uses the year-filtered rows).

**What changed:** The trend on each page now uses only the selected year's rows (`monthly[monthly["year"] == year]`
on Growth Overview, `current` on Advisor Explorer). The full table is still passed to `growth_split`, so YoY,
Market Change and Organic Growth still use the prior year. Chart titles no longer say "all years".

**Check after the fix:** With 2022 selected, both charts run Jan 2022 to Dec 2022 (12 months) and end at
$9.31B (firm) and $289.1M (Amanda Dudley), matching the cards. 2020 and 2024 also show 12 months. `pytest -q`:
6 passed.

## Prompt 3: why is Fee Yield lower than the Effective Fee Rate?
Tool: Claude

**Prompt**

> Using the Wildcat data, explain why Fee Yield (43.15 bps) is lower than the Effective Fee Rate (45.5 bps) for 2024. Include the numbers that cause the gap.

**What I used:** Claude computed it from the data: the same fees ($48,714,006), divided by all snapshot AUM
($135.46B) for Fee Yield and by billed AUM ($128.39B) for the Effective Fee Rate. 1,684 of 27,900 client-months
(6.0%) have no fee row, holding $7.07B (5.2% of AUM); 43.15 / 45.53 = 0.948.

**What I changed / checked:** I compared it with my Assignment 6 notes (1,684 client-months, 6.0%, $7.07B, 5.2%).
Everything matched, so this prompt did not catch an error. I used the explanation for the "missing fee rows"
limitation on the About page and in the README.

## Prompt 4: Claude Code review of the whole hw08 folder
Tool: Claude

**Prompt:** I asked Claude to review `hw08/` for balances vs. flows, caching, empty states and deployment readiness
(it did not change any code).

**What I used:** the findings table below.

**What I changed:** I decided fix or won't fix for each finding.

| # | Finding | Decision |
|---|---|---|
| 1 | Balances use the last month only; fees and flows are summed; rates recomputed from sums | Pass, no change |
| 2 | Advisor Explorer headline read "1 of 25 advisors are" and "0 of 1 advisors are" | **Fix:** singular and plural now match |
| 3 | If net flows exceed total growth, the Growth Overview headline can say flows drove over 100% of growth | **Won't fix:** the number is correct and the case is rare |
| 4 | If a segment had zero AUM last year, Market Change would be computed against $0 | **Won't fix:** does not occur in this data (every tier and region checked) |
| 5 | Data is read once with `@st.cache_data`; pages only filter copies | Pass, no change |
| 6 | Every page shows `st.warning` and `st.stop()` for empty filter combinations | Pass, no change |
| 7 | Relative paths, theme at the repo root, complete `requirements.txt` | Pass, no change |

## Prompt 5: fix the Year filter bug and the headline grammar
The prompt was my bug report above ("Please confirm the cause and fix both trend charts so they show only the
selected year. Keep the prior-year data available for YoY and growth calculations...") plus, after the review,
"fix the grammar bug". I used both fixes as written by Claude and checked them with 2020, 2022 and 2024 and with
Retail plus Midwest selected: the headline now reads "1 of 25 advisors is..." and "0 of 1 advisor is...".
