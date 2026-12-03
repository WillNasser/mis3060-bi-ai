"""HW7 Part A: build data/growth_extract.csv (one row per year x client tier x region).

Usage (run from the hw07 folder, repo venv active; needs pandas and numpy):
    python scripts/00_make_extract.py [--data-dir PATH] [--out data/growth_extract.csv]

Reads only the Wildcat Capital Clean CSVs (default: ../hw05/data). Never reads anything from Power BI.

Columns
    year           calendar year
    client_tier    dim_client[client_tier]
    region         dim_advisor[region], reached the way the Power BI model reaches it:
                   fact table [advisor_id] -> dim_advisor[advisor_id]
    ending_aum     BALANCE: sum of aum on the last (December) month-end snapshot of the year
    ending_aum_ly  BALANCE: the same balance one year earlier (blank in the first year)
    net_flows      FLOW: Deposit minus Withdrawal amounts summed over the calendar year
                   (same definition as the Net Flows measure; no other txn type counts)
    market_change  ending_aum - ending_aum_ly - net_flows (blank in the first year)

Caveats (see data/README.md): market_change is a residual, not pure market return. It also holds
fees, clients who left without a Withdrawal record, and the Dec 1 vs Dec 31 timing gap between the
balance snapshots and the calendar-year flows. Power BI's Market Change measure has the same residual.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW = Path(__file__).resolve().parents[1]
KEYS = ["year", "client_tier", "region"]


def find_data_dir(arg):
    c = Path(arg) if arg else HW.parent / "hw05" / "data"
    need = ["fact_portfolio_snapshot.csv", "fact_transactions.csv", "dim_client.csv", "dim_advisor.csv"]
    missing = [f for f in need if not (c / f).exists()]
    if missing:
        sys.exit(f"{c} is missing {missing}. Pass a valid --data-dir.")
    return c


def build(data_dir):
    snap = pd.read_csv(data_dir / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"],
                       usecols=["client_id", "advisor_id", "snapshot_date", "year", "aum"])
    tx = pd.read_csv(data_dir / "fact_transactions.csv", parse_dates=["txn_date"],
                     usecols=["client_id", "advisor_id", "txn_date", "txn_type", "amount"])
    tier = pd.read_csv(data_dir / "dim_client.csv").set_index("client_id")["client_tier"]
    region = pd.read_csv(data_dir / "dim_advisor.csv").set_index("advisor_id")["region"]
    if tier.isna().any() or region.isna().any():
        sys.exit("dim_client[client_tier] or dim_advisor[region] has blanks: fix the dimension first.")

    for df in (snap, tx):
        df["client_tier"] = df["client_id"].map(tier)
        df["region"] = df["advisor_id"].map(region)
        if df[["client_tier", "region"]].isna().any().any():
            sys.exit("Some rows have no tier or region: check the keys.")
    tx["year"] = tx["txn_date"].dt.year

    # BALANCE: only the last snapshot date in each year x tier x region cell, as LASTNONBLANK does
    # inside each filter. Never a sum across months.
    last = snap.groupby(KEYS)["snapshot_date"].transform("max")
    firm_last = snap.groupby("year")["snapshot_date"].transform("max")
    off = snap[last != firm_last].groupby(KEYS).size()
    if len(off):
        print(f"WARNING: {len(off)} cell(s) have no snapshot on the firm's last date of the year; "
              f"their balance comes from an earlier date, as Power BI would show: {list(off.index)[:5]}")
    ending = (snap[snap["snapshot_date"] == last]
              .groupby(KEYS, as_index=False)["aum"].sum().rename(columns={"aum": "ending_aum"}))

    # FLOW: deposits minus withdrawals over the calendar year
    d = tx[tx["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    d["signed"] = np.where(d["txn_type"] == "Deposit", d["amount"], -d["amount"])
    flows = d.groupby(KEYS, as_index=False)["signed"].sum().rename(columns={"signed": "net_flows"})

    # full grid so every year x tier x region keeps a row
    years = sorted(snap["year"].unique())
    grid = pd.MultiIndex.from_product([years, sorted(tier.unique()), sorted(region.unique())],
                                      names=KEYS).to_frame(index=False)
    out = grid.merge(ending, on=KEYS, how="left").merge(flows, on=KEYS, how="left")
    out[["ending_aum", "net_flows"]] = out[["ending_aum", "net_flows"]].fillna(0.0)

    # same balance one year earlier; first year stays blank
    ly = out[KEYS + ["ending_aum"]].copy()
    ly["year"] += 1
    out = out.merge(ly.rename(columns={"ending_aum": "ending_aum_ly"}), on=KEYS, how="left")
    out[["ending_aum", "ending_aum_ly", "net_flows"]] = out[["ending_aum", "ending_aum_ly", "net_flows"]].round(2)
    out["market_change"] = (out["ending_aum"] - out["ending_aum_ly"] - out["net_flows"]).round(2)
    out = out[KEYS + ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]]
    out = out.sort_values(KEYS).reset_index(drop=True)
    return out, snap, tx


def fail(msg):
    sys.exit(f"CHECK FAILED: {msg}")


def checks(out, snap, tx):
    n_exp = out["year"].nunique() * out["client_tier"].nunique() * out["region"].nunique()
    if len(out) != n_exp:
        fail(f"expected {n_exp} rows (years x tiers x regions), got {len(out)}")
    if len(out) != 75:
        fail(f"the brief expects 75 rows, got {len(out)}")
    if out.duplicated(KEYS).any():
        fail("duplicate grain rows")
    first = out["year"].min()
    if not out.loc[out["year"] == first, ["ending_aum_ly", "market_change"]].isna().all().all():
        fail("first-year ending_aum_ly and market_change must be blank")
    ident = (out["ending_aum"] - out["ending_aum_ly"] - out["net_flows"] - out["market_change"]).abs().max()
    if ident > 0.011:
        fail(f"market_change identity off by {ident}")
    # independent firm-level totals (no tier/region grouping) must equal the grid totals
    for y, g in out.groupby("year"):
        s = snap[snap["year"] == y]
        firm_aum = s.loc[s["snapshot_date"] == s["snapshot_date"].max(), "aum"].sum()
        t = tx[tx["year"] == y]
        firm_flows = (t.loc[t["txn_type"] == "Deposit", "amount"].sum()
                      - t.loc[t["txn_type"] == "Withdrawal", "amount"].sum())
        if abs(g["ending_aum"].sum() - firm_aum) > 0.05:
            fail(f"{y}: ending_aum does not add to the firm total")
        if abs(g["net_flows"].sum() - firm_flows) > 0.05:
            fail(f"{y}: net_flows does not add to the firm total")
    print("checks passed: 75 rows, no duplicate grain, first-year blanks, identity holds, tier x region sums = firm totals")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir")
    ap.add_argument("--out", default=str(HW / "data" / "growth_extract.csv"))
    a = ap.parse_args()
    data_dir = find_data_dir(a.data_dir)
    print(f"Reading CSVs from {data_dir}")
    out, snap, tx = build(data_dir)
    checks(out, snap, tx)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(a.out, index=False, float_format="%.2f")
    print(f"Wrote {a.out} ({len(out)} rows)")
    yr = int(out["year"].max())
    f = out[out["year"] == yr]
    print(f"\n{yr} firm level:")
    print(f[["ending_aum", "ending_aum_ly", "net_flows", "market_change"]].sum(min_count=1).round(2).to_string())
    print(f"\n{yr} by tier:")
    print(f.groupby("client_tier")[["ending_aum", "net_flows", "market_change"]].sum().round(0).to_string())
    print(f"\n{yr} by region:")
    print(f.groupby("region")[["ending_aum", "net_flows", "market_change"]].sum().round(0).to_string())


if __name__ == "__main__":
    main()
