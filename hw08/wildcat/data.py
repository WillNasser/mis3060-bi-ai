"""Data layer: load the Wildcat CSV files and combine them into tables."""

from pathlib import Path

import pandas as pd

# This file is in hw08/wildcat/, so go up one folder to reach hw08/data/wildcat/.
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

# The six files we need, and which columns in each are dates.
TABLE_DATE_COLUMNS = {
    "dim_client": [],
    "dim_advisor": [],
    "dim_benchmark": [],
    "fact_portfolio_snapshot": ["snapshot_date"],
    "fact_fees": ["fee_date"],
    "fact_transactions": ["txn_date"],
}

KEYS = ["month", "client_tier", "advisor_id"]


def load_tables():
    """Read the six CSV files into a dictionary keyed by file name."""
    tables = {}
    for name, date_cols in TABLE_DATE_COLUMNS.items():
        tables[name] = pd.read_csv(DATA_DIR / f"{name}.csv", parse_dates=date_cols)

    advisors = tables["dim_advisor"]
    advisors["advisor"] = advisors["first_name"] + " " + advisors["last_name"]
    return tables


def build_monthly(tables):
    """Return one row per month x client tier x advisor.

    AUM is a balance: it is summed across clients within one month here,
    and must never be summed across months to report AUM.
    """
    client_tier = tables["dim_client"][["client_id", "client_tier"]]

    # Snapshots: AUM, client count, and the two parts of weighted alpha.
    snap = tables["fact_portfolio_snapshot"].merge(client_tier, on="client_id", how="left")
    snap["month"] = snap["snapshot_date"]
    # Suspect returns count as 0 in both parts, so they are left out of alpha.
    valid = snap["is_return_suspect"] == 0
    snap["alpha_num"] = (snap["aum"] * snap["active_alpha_ytd"]).where(valid, 0)
    # A row with no alpha value must not add weight either.
    snap["alpha_den"] = snap["aum"].where(valid & snap["active_alpha_ytd"].notna(), 0)
    snap_monthly = snap.groupby(KEYS, as_index=False).agg(
        ending_aum=("aum", "sum"),
        clients=("client_id", "nunique"),
        alpha_num=("alpha_num", "sum"),
        alpha_den=("alpha_den", "sum"),
    )

    # Fees: total charged and the AUM it was charged on.
    fees = tables["fact_fees"].merge(client_tier, on="client_id", how="left")
    fees["month"] = fees["fee_date"]
    fee_monthly = fees.groupby(KEYS, as_index=False).agg(
        fees=("amount", "sum"),
        fee_basis=("aum_basis", "sum"),
    )

    # Net flows: deposits minus withdrawals only.
    txn = tables["fact_transactions"]
    txn = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    txn = txn.merge(client_tier, on="client_id", how="left")
    txn["month"] = txn["txn_date"].dt.to_period("M").dt.to_timestamp()
    txn["signed_amount"] = txn["amount"].where(txn["txn_type"] == "Deposit", -txn["amount"])
    flow_monthly = txn.groupby(KEYS, as_index=False).agg(net_flows=("signed_amount", "sum"))

    monthly = (
        snap_monthly
        .merge(fee_monthly, on=KEYS, how="outer")
        .merge(flow_monthly, on=KEYS, how="outer")
    )
    number_cols = ["ending_aum", "clients", "fees", "fee_basis", "net_flows",
                   "alpha_num", "alpha_den"]
    monthly[number_cols] = monthly[number_cols].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)

    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    monthly = monthly.merge(advisors, on="advisor_id", how="left")
    monthly["year"] = monthly["month"].dt.year

    columns = ["month", "year", "client_tier", "advisor_id", "advisor", "region"] + number_cols
    return monthly[columns].sort_values(KEYS).reset_index(drop=True)


def client_snapshots(tables):
    """Return one row per client per month, with names and descriptions added."""
    clients = tables["dim_client"][
        ["client_id", "first_name", "last_name", "client_tier", "risk_profile"]
    ].copy()
    clients["client"] = clients["first_name"] + " " + clients["last_name"]
    clients = clients.drop(columns=["first_name", "last_name"])
    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    benchmarks = tables["dim_benchmark"][["benchmark_id", "name"]].rename(
        columns={"name": "benchmark"}
    )

    snap = tables["fact_portfolio_snapshot"][
        ["snapshot_date", "client_id", "advisor_id", "benchmark_id", "aum",
         "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"]
    ].rename(columns={"snapshot_date": "month"})
    snap = (
        snap.merge(clients, on="client_id", how="left")
        .merge(advisors, on="advisor_id", how="left")
        .merge(benchmarks, on="benchmark_id", how="left")
    )
    snap["year"] = snap["month"].dt.year
    return snap
