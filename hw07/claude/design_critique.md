# Design Critique with Claude (HW07)

**Audience:** the managing director of Wildcat Capital.
**Question:** "Where did 2024 AUM growth come from: the market or new money, and which segments?"

I gave Claude Desktop a screenshot of each page (`dashboard/page1.png`, `dashboard/page2.png`), the audience and the question, and asked for a critique against the Week 11 checklist plus the top three changes. Below is each suggestion with my decision.

## Suggestions and decisions

| # | Claude's suggestion | Decision | Reason |
|---|---|---|---|
| 1 | Label the net flows slivers, and label Retail and Midwest | **Accept** | The question asks "market or new money," so the flows half has to be readable by segment. |
| 2 | Put the tier and region charts on the same scale | **Adapt** | Matching scales helps comparison, but a fixed 1.8B max would clip other years. Keep auto scale, or set the same max only while 2024 is selected. |
| 3 | Move the firm chart to the left and retitle it as a finding | **Adapt** | Moving it makes sense, but its title must stay a measure so it updates with the slicers. A static "96%" would be wrong for other years. |
| 4 | Fix number formats ("2007.09M" with no $, axis "0bn", over-precise KPI values) | **Accept** | Cheapest fix with the clearest before/after. This is the change I built (see below). |
| 5 | Replace the Page 2 labels with insight titles | **Adapt** | Page 2 serves every tier, so the title must be a measure, not static text. |
| 6 | Add Market Change and Net Flows to the Page 2 KPI strip | **Accept** | Without them, drilling in drops the question. |
| 7 | Explain what Alpha Signal is "in line" with | **Adapt** | Add a short footnote or tooltip. |
| 8 | Fix the Top 10 "Total" and the raw `client_id` header | **Accept** | The $784M total is about 8% of UHNW AUM ($9.65B) and could be read as the segment total. |
| 9 | Add a hint that you can drill through from a tier | **Accept** | The interaction is not discoverable. |
| 10 | Fix Page 2 alignment and label the Back button | **Adapt** | Label the Back button and align the visuals; no time for further spacing work. |
| 11 | Use a different color for the headline than for Market Change | **Reject** | The blue headline is the single accent, and blue also marks Market Change. Adding another color gains little. |
| 12 | Switch the tier and region charts to clustered bars | **Reject** | I chose stacked (prototypes 2a/3a) to show how each bar splits. Flows are only about $8M for UHNW, so clustered bars at that scale would be just as invisible. Labels solve it. |
| 13 | Replace the KPI strips with Card (new) | **Reject** | Cards rendered blank in my Apporto session. I kept single-row tables and changed their display units instead. |

**Accepted but not implemented yet:** #1 (labels on Retail and Midwest), #6, #8, #9. Only #4 is built and shown in the before/after below.

## One claim Claude got wrong

Claude said the screenshots don't show whether my titles update with the slicers, and suggested making them measure-driven "if they don't." They already are: the three Page 1 chart titles and the Page 2 trend and Top 10 titles use fx (measure) titles, and the headline and Page 2 subtitle use measures too. It also told me to replace the headline with a new Card and to check the drill-through well and Keep all filters. The drill-through was already set up, and a Card would render blank in my environment. In short, Claude assumed work was missing that was already built.

## Before and after (change #4: number formats)

**What changed:**
- Firm chart: data labels now in millions with a $ sign and one decimal (for example $2,007.1M and $77.5M), via the Driver Value measure format and the data label units.
- KPI table: Ending AUM in billions (2 decimals), Net Flows in millions (1 decimal), Market Change in billions (2 decimals).

**Why:** the original values ($12,729,572,079 and $77,513,055.26) were far too precise for an executive to scan, and the firm chart labels had no $ sign.

| Before | After |
|---|---|
| ![Before](before.png) | ![After](after.png) |
