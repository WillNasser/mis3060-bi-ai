"""HW6 Part B: reconcile Power BI measures against independent pandas calculations.

Usage (run from the hw06 folder):
    python scripts/01_reconcile_measures.py --write-dax   # writes powerbi/export_values_query.dax
    python scripts/01_reconcile_measures.py               # reconciles; writes reports/measure_reconciliation.csv

The pandas side reads only the Wildcat Capital Clean CSVs. It never reads anything from Power BI.
The Power BI side is read from reports/powerbi_values.csv (columns: measure, slice, value).

Slice names:  grand_total | year=2021 | tier=HNW|2024 | month=2024-12
Tolerance: 0.01 for currency and counts, 0.0001 for ratios and bps (see TOL below).
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------- measures and tolerances
CURRENCY = 0.01
RATIO = 0.0001
TOL = {
    "AUM (naive SUM)": CURRENCY, "Ending AUM": CURRENCY, "Ending Clients": CURRENCY,
    "Avg AUM per Client": CURRENCY, "Ending AUM LY": CURRENCY, "Ending AUM PM": CURRENCY,
    "Avg Monthly AUM": CURRENCY,
    "AUM YoY %": RATIO, "AUM MoM %": RATIO, "Fee Yield (bps)": RATIO,
    "Organic Growth Rate": RATIO, "AUM-Weighted Alpha": RATIO, "Top 10 Client Share": RATIO,
    "Alpha Signal": None,  # text: must be equal
}

ALL = list(TOL)
YEAR_MEASURES = ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Avg Monthly AUM", "Fee Yield (bps)",
                 "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal"]
TIER_MEASURES = ["Ending AUM", "Avg AUM per Client", "Ending AUM LY", "AUM YoY %", "Fee Yield (bps)",
                 "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal", "Top 10 Client Share"]
DEC_MEASURES = ["Ending AUM PM", "AUM MoM %"]
TIERS = ["HNW", "Retail", "UHNW"]
YEARS = [2020, 2021, 2022, 2023, 2024]

# ---------------------------------------------------------------- slice specification (single source of truth)
def build_slices():
    """Each slice: (label, start, end, tier or None, DAX filter arguments, measures)."""
    s = [("grand_total", "2020-01-01", "2024-12-31", None, "", ALL)]
    for y in YEARS:
        s.append((f"year={y}", f"{y}-01-01", f"{y}-12-31", None, f"dim_date[year] = {y}", YEAR_MEASURES))
    for t in TIERS:
        s.append((f"tier={t}|2024", "2024-01-01", "2024-12-31", t,
                  f'dim_date[year] = 2024, dim_client[client_tier] = "{t}"', TIER_MEASURES))
    s.append(("month=2024-12", "2024-12-01", "2024-12-31", None,
              "dim_date[year] = 2024, dim_date[month] = 12", DEC_MEASURES))
    return s

# ---------------------------------------------------------------- data
def find_data_dir(arg):
    for c in ([Path(arg)] if arg else []) + [HW / "data", HW.parent / "hw05" / "data"]:
        if (c / "fact_portfolio_snapshot.csv").exists():
            return c
    sys.exit("Could not find the Wildcat Capital Clean CSVs. Pass --data-dir.")


def load(data_dir):
    snap = pd.read_csv(data_dir / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
    fees = pd.read_csv(data_dir / "fact_fees.csv", parse_dates=["fee_date"])
    tx = pd.read_csv(data_dir / "fact_transactions.csv", parse_dates=["txn_date"])
    tier = pd.read_csv(data_dir / "dim_client.csv").set_index("client_id")["client_tier"]
    for df in (snap, fees, tx):
        df["tier"] = df["client_id"].map(tier)
    return snap, fees, tx

# ---------------------------------------------------------------- independent pandas measures
class Model:
    def __init__(self, snap, fees, tx):
        self.snap, self.fees, self.tx = snap, fees, tx

    @staticmethod
    def _sel(df, col, s, e, tier):
        m = (df[col] >= s) & (df[col] <= e)
        if tier:
            m &= df["tier"] == tier
        return df[m]

    def _last_rows(self, s, e, tier):
        r = self._sel(self.snap, "snapshot_date", s, e, tier)
        return r[r["snapshot_date"] == r["snapshot_date"].max()] if len(r) else r

    def ending_aum(self, s, e, tier):
        r = self._last_rows(s, e, tier)
        return r["aum"].sum() if len(r) else np.nan

    def compute(self, s, e, tier):
        s, e = pd.Timestamp(s), pd.Timestamp(e)
        yr = pd.DateOffset(years=1)
        mo = pd.DateOffset(months=1)
        rows = self._sel(self.snap, "snapshot_date", s, e, tier)
        last = self._last_rows(s, e, tier)
        end = self.ending_aum(s, e, tier)
        ly = self.ending_aum(s - yr, e - yr, tier)
        pm = self.ending_aum(s - mo, e - mo, tier)
        fees = self._sel(self.fees, "fee_date", s, e, tier)["amount"].sum()
        x = self._sel(self.tx, "txn_date", s, e, tier)
        net = (x.loc[x["txn_type"] == "Deposit", "amount"].sum()
               - x.loc[x["txn_type"] == "Withdrawal", "amount"].sum())
        clients = last["client_id"].nunique()

        def ratio(a, b):
            return np.nan if (b != b or b == 0 or a != a) else a / b

        ok = last[last["is_return_suspect"] != 1]
        alpha = ratio((ok["aum"] * ok["active_alpha_ytd"]).sum(), ok["aum"].sum()) if len(ok) else np.nan
        # Top 10: each client's own last balance in the filter, as SUMX over VALUES(client_id) does
        own_last = rows.groupby("client_id")["snapshot_date"].transform("max")
        per_client = rows[rows["snapshot_date"] == own_last].groupby("client_id")["aum"].sum()
        top10 = ratio(per_client.nlargest(10, keep="all").sum(), end)

        if alpha != alpha:
            signal = None
        elif alpha >= 0.02:
            signal = "Outperforming"
        elif alpha <= -0.02:
            signal = "Lagging"
        else:
            signal = "In line"

        return {
            "AUM (naive SUM)": rows["aum"].sum(), "Ending AUM": end, "Ending Clients": clients,
            "Avg AUM per Client": ratio(end, clients), "Ending AUM LY": ly,
            "AUM YoY %": ratio(end - ly, ly), "Ending AUM PM": pm, "AUM MoM %": ratio(end - pm, pm),
            "Avg Monthly AUM": ratio(rows["aum"].sum(), rows["snapshot_date"].nunique()),
            "Fee Yield (bps)": ratio(fees * 12 * 10000, rows["aum"].sum()),
            "Organic Growth Rate": ratio(net, ly), "AUM-Weighted Alpha": alpha,
            "Alpha Signal": signal, "Top 10 Client Share": top10,
        }

# ---------------------------------------------------------------- DAX query writer
def write_dax(path):
    parts = []
    for label, _s, _e, _t, filt, measures in build_slices():
        for m in measures:
            expr = f"CALCULATE ( [{m}]" + (f", {filt}" if filt else "") + " )"
            parts.append(
                f'    ROW ( "measure", "{m}", "slice", "{label}", "value", '
                f'VAR v = {expr} RETURN IF ( ISBLANK ( v ), "", '
                + ('v' if m == "Alpha Signal" else 'FORMAT ( v, "0.0000000000" )') + " ) )"
            )
    text = ("// Run in Power BI DAX query view. Copy the result grid into reports/powerbi_values.csv\n"
            "// (columns: measure, slice, value). Generated by 01_reconcile_measures.py --write-dax\n"
            "EVALUATE\nUNION (\n" + ",\n".join(parts) + "\n)\n")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8")
    print(f"Wrote {path} ({len(parts)} rows)")

# ---------------------------------------------------------------- reconciliation
def to_num(v):
    if v is None or (isinstance(v, float) and v != v):
        return np.nan
    t = str(v).strip().replace("$", "").replace(",", "")
    if t == "":
        return np.nan
    pct = t.endswith("%")
    try:
        return float(t.rstrip("%")) / (100 if pct else 1)
    except ValueError:
        return np.nan  # unparseable value: that row shows match=False instead of crashing the run


def reconcile(model, pbi_path, out_path):
    pbi = pd.read_csv(pbi_path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    pbi.columns = [c.strip().strip("[]") for c in pbi.columns]  # DAX query view may label columns [measure]
    keys = list(zip(pbi["measure"].str.strip(), pbi["slice"].str.strip()))
    dupes = sorted({k for k in keys if keys.count(k) > 1})
    if dupes:
        print(f"WARNING: duplicate rows in {pbi_path} (the last one is used): {dupes}")
    lookup = {k: v for k, v in zip(keys, pbi["value"])}
    expected = {(m, label) for label, *_rest, measures in build_slices() for m in measures}
    unused = sorted(set(lookup) - expected)
    if unused:
        print(f"WARNING: {len(unused)} row(s) in {pbi_path} match no expected measure/slice and were ignored: {unused}")
    out = []
    for label, s, e, tier, _f, measures in build_slices():
        vals = model.compute(s, e, tier)
        for m in measures:
            pv_raw = lookup.get((m, label))
            pd_val = vals[m]
            if m == "Alpha Signal":
                p = (pv_raw or "").strip() or None
                q = pd_val
                match = pv_raw is not None and p == q
                diff = np.nan
            else:
                p = to_num(pv_raw) if pv_raw is not None else np.nan
                q = pd_val
                if pv_raw is None:
                    match, diff = False, np.nan
                elif p != p and q != q:  # both blank
                    match, diff = True, 0.0
                elif p != p or q != q:
                    match, diff = False, np.nan
                else:
                    diff = abs(p - q)
                    match = diff <= TOL[m]
            out.append({"measure": m, "slice": label, "powerbi_value": p, "pandas_value": q,
                        "abs_diff": diff, "match": bool(match)})
    df = pd.DataFrame(out)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    bad = df[~df["match"]]
    print(f"{len(df)} rows written to {out_path}; {int(df['match'].sum())} match, {len(bad)} do not.")
    if len(bad):
        print(bad.to_string(index=False))
    return df


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir")
    ap.add_argument("--powerbi", default=str(HW / "reports" / "powerbi_values.csv"))
    ap.add_argument("--out", default=str(HW / "reports" / "measure_reconciliation.csv"))
    ap.add_argument("--dax-out", default=str(HW / "powerbi" / "export_values_query.dax"))
    ap.add_argument("--write-dax", action="store_true", help="write the DAX export query and stop")
    a = ap.parse_args()
    if a.write_dax:
        return write_dax(a.dax_out)
    if not Path(a.powerbi).exists():
        sys.exit(f"{a.powerbi} not found. Run with --write-dax, run the query in Power BI, and save the result there.")
    data_dir = find_data_dir(a.data_dir)
    print(f"Reading CSVs from {data_dir}")
    model = Model(*load(data_dir))
    df = reconcile(model, a.powerbi, a.out)
    sys.exit(0 if df["match"].all() else 1)


if __name__ == "__main__":
    main()
