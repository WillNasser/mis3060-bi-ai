"""About: definitions, limitations and the audited AI-assisted summary."""

import pandas as pd
import streamlit as st

# Static text written once and audited. No live AI calls.
SUMMARY = """Wildcat Capital finished 2024 with $12.73B in assets under management, a 19.6% increase from $10.64B in 2023. Market change accounted for most of that growth, contributing $2.01B, while net flows added $77.5M. Those net flows represent an organic growth rate of 0.73%. Market change represents the increase in AUM that net flows do not explain, so it should not be treated as pure investment return.

UHNW clients drove 76% of the firm’s growth, while the Northeast contributed 35%. Total fees for the year were $48.7M, with an effective fee rate of 45.5 basis points.

For leadership, the main takeaway is that strong AUM growth does not necessarily mean strong growth in new client money. Although total assets increased by 19.6%, organic growth was much more modest at 0.73%."""


def md(text):
    """Show Markdown, keeping dollar signs from being read as math."""
    st.markdown(text.replace("$", "\\$"))


st.title("About these numbers")

st.header("2024 summary for the managing director")
st.info("AI-assisted (drafted with Claude), then edited and audited by the author. "
        "It describes the whole firm in 2024 and does not change with the filters.")
md(SUMMARY)

st.subheader("Audit table")
audit = pd.DataFrame(
    [
        ("$12.73B Ending AUM", "ending_aum", "test_firm_kpis_2024"),
        ("$10.64B Ending AUM 2023", "growth_split", "HW7 reconciliation: Ending AUM LY, year=2024"),
        ("19.6% AUM growth", "growth_split", "HW7 reconciliation: AUM YoY %, year=2024"),
        ("$2.01B Market Change", "growth_split", "test_growth_split_2024"),
        ("$77.5M Net Flows", "net_flows", "test_firm_kpis_2024"),
        ("0.73% Organic Growth Rate", "growth_split", "test_growth_split_2024"),
        ("76% of growth from UHNW", "growth_split by tier, divided by firm growth",
         "HW7 reconciliation: Ending AUM and Ending AUM LY, tier=UHNW and firm"),
        ("35% of growth from Northeast", "growth_split by region, divided by firm growth",
         "HW7 reconciliation: Ending AUM and Ending AUM LY, region=Northeast and firm"),
        ("$48.7M Total Fees", "total_fees", "test_firm_kpis_2024"),
        ("45.5 bps Effective Fee Rate", "effective_fee_rate_bps", "test_firm_kpis_2024"),
    ],
    columns=["Number", "Metric function", "Test or reconciliation row"],
)
st.table(audit.apply(lambda col: col.str.replace("$", "\\$", regex=False)))

st.header("KPI definitions")
md("""
- **Ending AUM:** assets at the last month of the selection. A balance, never added across months.
- **Ending Clients:** clients at that same last month.
- **Net Flows:** Deposits minus Withdrawals only.
- **Total Fees:** sum of fee amounts.
- **Effective Fee Rate (bps):** fees x 12 x 10,000 / sum of fee basis (billed AUM).
- **Fee Yield (bps):** fees x 12 x 10,000 / sum of monthly AUM (all AUM).
- **AUM YoY %:** (Ending AUM - Ending AUM last year) / Ending AUM last year.
- **Market Change:** (Ending AUM - Ending AUM last year) - Net Flows.
- **Organic Growth Rate:** Net Flows / Ending AUM last year.
- **AUM-Weighted Alpha:** alpha weighted by AUM at the last month, excluding suspect returns.
- **Alpha Signal:** Outperforming at +2% or more, Lagging at -2% or less, otherwise In line.
- **Advisor flag:** "Below firm" when the effective fee rate is more than 2 bps under the firm's.
""")

st.header("Data limitations")
md("""
- **Synthetic data:** Wildcat Capital's data is made up for coursework and describes no real firm or client.
- **Market Change is not pure market return:** it is whatever net flows do not explain, including fees,
  other cash effects and clients who leave without a recorded withdrawal.
- **Suspect returns:** rows flagged as suspect are left out of weighted alpha. Client Explorer still
  shows them unless you choose to exclude them.
- **Missing fee rows:** some client-months have no fee record, so Fee Yield is lower than the Effective Fee Rate.
- **Timing:** year-end balances are dated December 1, while flows cover the full year.
- **No prior year for 2020:** growth measures show n/a.
""")
