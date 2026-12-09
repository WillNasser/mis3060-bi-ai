"""KPI functions. Each takes a filtered monthly table. No Streamlit code here."""

import pandas as pd

NAN = float("nan")


def _last_month_rows(df):
    """Rows from the last month in df that has AUM above 0."""
    with_aum = df[df["ending_aum"] > 0]
    if with_aum.empty:
        return with_aum
    return df[df["month"] == with_aum["month"].max()]


def _ratio(top, bottom):
    """top / bottom, or NaN when the bottom is 0 or missing."""
    if pd.isna(bottom) or bottom == 0:
        return NAN
    return top / bottom


def ending_aum(df):
    """AUM at the last month of the selection (a balance, never summed across months)."""
    return _last_month_rows(df)["ending_aum"].sum()


def ending_clients(df):
    """Number of clients at the last month of the selection."""
    return int(_last_month_rows(df)["clients"].sum())


def total_fees(df):
    """Sum of fee dollars."""
    return df["fees"].sum()


def net_flows(df):
    """Deposits minus withdrawals."""
    return df["net_flows"].sum()


def effective_fee_rate_bps(df):
    """Fees x 12 x 10,000 / sum of fee basis."""
    return _ratio(df["fees"].sum() * 12 * 10_000, df["fee_basis"].sum())


def fee_yield_bps(df):
    """Fees x 12 x 10,000 / sum of monthly AUM."""
    return _ratio(df["fees"].sum() * 12 * 10_000, df["ending_aum"].sum())


def growth_split(df, year):
    """Split a year's AUM change into net flows and market change.

    df must be filtered by tier, region or advisor only, NOT by year,
    because last year's rows are needed. Missing prior year gives NaN.
    """
    this_year = df[df["year"] == year]
    last_year = df[df["year"] == year - 1]
    aum = ending_aum(this_year)
    aum_ly = ending_aum(last_year) if not last_year.empty else NAN
    flows = net_flows(this_year)
    return {
        "ending_aum": aum,
        "ending_aum_ly": aum_ly,
        "aum_yoy_pct": _ratio(aum - aum_ly, aum_ly),
        "net_flows": flows,
        "market_change": (aum - aum_ly) - flows,
        "organic_growth_rate": _ratio(flows, aum_ly),
    }


def weighted_alpha(df):
    """AUM-weighted alpha at the last month, excluding suspect returns."""
    last = _last_month_rows(df)
    return _ratio(last["alpha_num"].sum(), last["alpha_den"].sum())


def alpha_signal(alpha):
    """Outperforming at +2% or more, Lagging at -2% or less, otherwise In line."""
    if pd.isna(alpha):
        return "n/a"
    if alpha >= 0.02:
        return "Outperforming"
    if alpha <= -0.02:
        return "Lagging"
    return "In line"


def money(x):
    """Format dollars as $B, $M or $K, with the minus sign first; NaN shows n/a."""
    if pd.isna(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    x = abs(x)
    if x >= 1e9:
        return f"{sign}${x / 1e9:.2f}B"
    if x >= 1e6:
        return f"{sign}${x / 1e6:.1f}M"
    return f"{sign}${x / 1e3:.0f}K"
