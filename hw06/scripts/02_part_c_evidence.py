"""HW6 Part C: pandas evidence for design questions (a)-(d).

Usage (from the hw06 folder):  python scripts/02_part_c_evidence.py [--data-dir PATH]
Reads only the Wildcat Capital Clean CSVs and prints the numbers quoted in powerbi/measures.md.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW = Path(__file__).resolve().parents[1]


def find_data_dir(arg):
    for c in ([Path(arg)] if arg else []) + [HW / "data", HW.parent / "hw05" / "data"]:
        if (c / "fact_portfolio_snapshot.csv").exists():
            return c
    sys.exit("Could not find the Wildcat Capital Clean CSVs. Pass --data-dir.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir")
    d = find_data_dir(ap.parse_args().data_dir)
    print(f"Reading CSVs from {d}\n")
    snap = pd.read_csv(d / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
    fees = pd.read_csv(d / "fact_fees.csv", parse_dates=["fee_date"])
    tx = pd.read_csv(d / "fact_transactions.csv", parse_dates=["txn_date"])
    tier = pd.read_csv(d / "dim_client.csv").set_index("client_id")["client_tier"]
    last = snap["snapshot_date"].max()

    # ---------------------------------------------------------------- (a)
    print("== (a) Ending AUM vs SUMX over clients ==")
    own_last = snap.groupby("client_id")["snapshot_date"].transform("max")
    per = snap[snap["snapshot_date"] == own_last].groupby("client_id").agg(
        aum=("aum", "sum"), last=("snapshot_date", "max"))
    ending = snap.loc[snap["snapshot_date"] == last, "aum"].sum()
    sumx = per["aum"].sum()
    gone = per[per["last"] < last]
    print(f"Ending AUM (last snapshot {last.date()}): {ending:,.2f}")
    print(f"SUMX over clients (each at own last snapshot): {sumx:,.2f}")
    print(f"Difference: {sumx - ending:,.2f}")
    print(f"Clients with a last snapshot before {last.date()}: {len(gone)} of {len(per)} "
          f"(by year of last snapshot: {gone['last'].dt.year.value_counts().sort_index().to_dict()})")
    print(f"Sum of those clients' last balances: {gone['aum'].sum():,.2f}\n")

    # ---------------------------------------------------------------- (b)
    print("== (b) Fee Yield (bps) vs a fee-table-based effective rate, 2024 ==")
    f24 = fees[fees["fee_date"].dt.year == 2024]
    s24 = snap[snap["snapshot_date"].dt.year == 2024]
    print(f"Fees 2024: {f24['amount'].sum():,.2f}")
    print(f"Sum snapshot aum 2024: {s24['aum'].sum():,.2f}   Sum fees aum_basis 2024: {f24['aum_basis'].sum():,.2f}")
    print(f"Fee Yield (fees*12*10000 / sum snapshot aum): {f24['amount'].sum() * 12 * 1e4 / s24['aum'].sum():.2f}")
    print(f"Fees*12*10000 / sum aum_basis: {f24['amount'].sum() * 12 * 1e4 / f24['aum_basis'].sum():.2f}")
    m = s24.merge(f24[["client_id", "fee_date", "amount", "aum_basis"]],
                  left_on=["client_id", "snapshot_date"], right_on=["client_id", "fee_date"], how="left")
    both = m.dropna(subset=["amount"])
    nofee = m[m["amount"].isna()]
    print(f"aum_basis / snapshot aum where both exist: {both['aum_basis'].sum() / both['aum'].sum():.6f}")
    print(f"Snapshot client-months: {len(m):,}; with no fee row: {len(nofee):,} ({len(nofee) / len(m):.1%}); "
          f"their AUM: {nofee['aum'].sum():,.2f} ({nofee['aum'].sum() / m['aum'].sum():.1%} of AUM)")
    print(f"Fee rows with no snapshot: {len(f24) - len(both)}\n")

    # ---------------------------------------------------------------- (c)
    print(f"== (c) Alpha at the last snapshot ({last.date()}) ==")
    l = snap[snap["snapshot_date"] == last]
    ok = l[l["is_return_suspect"] != 1]
    sus = l[l["is_return_suspect"] == 1]

    def w(x):
        return (x["aum"] * x["active_alpha_ytd"]).sum() / x["aum"].sum()

    print(f"Rows: {len(l):,}; suspect: {len(sus)}; valid: {len(ok):,}")
    print(f"Weighted, suspects excluded (the measure): {w(ok):.6f}")
    print(f"Simple mean, same rows: {ok['active_alpha_ytd'].mean():.6f}")
    print(f"Weighted, suspects included: {w(l):.6f}")
    print(f"Simple mean, suspects included: {l['active_alpha_ytd'].mean():.6f}")
    print(f"Suspect alpha range: {sus['active_alpha_ytd'].min():.3f} to {sus['active_alpha_ytd'].max():.3f}; "
          f"suspect share of AUM: {sus['aum'].sum() / l['aum'].sum():.4%}")
    print(f"Simple mean of valid rows across all months: {snap.loc[snap['is_return_suspect'] != 1, 'active_alpha_ytd'].mean():.6f}\n")

    # ---------------------------------------------------------------- (d)
    print("== (d) Organic growth vs AUM growth by tier, 2024 ==")
    e24 = snap[snap["snapshot_date"] == "2024-12-01"]
    e23 = snap[snap["snapshot_date"] == "2023-12-01"]
    e24 = e24.groupby(e24["client_id"].map(tier))["aum"].sum()
    e23 = e23.groupby(e23["client_id"].map(tier))["aum"].sum()
    x = tx[tx["txn_date"].dt.year == 2024]
    g = x.groupby([x["client_id"].map(tier), "txn_type"])["amount"].sum().unstack()
    net = g["Deposit"] - g["Withdrawal"]
    out = pd.DataFrame({"end_2024": e24, "end_2023": e23, "growth_$": e24 - e23, "yoy": (e24 - e23) / e23,
                        "deposits": g["Deposit"], "withdrawals": g["Withdrawal"], "net_flows": net,
                        "organic": net / e23, "flows_share_of_growth": net / (e24 - e23)})
    pd.set_option("display.width", 250)
    pd.set_option("display.float_format", lambda v: f"{v:,.4f}")
    print(out.to_string())
    print(f"Total net flows {net.sum():,.2f} of total growth {(e24 - e23).sum():,.2f} "
          f"= {net.sum() / (e24 - e23).sum():.2%}")


if __name__ == "__main__":
    main()
