"""HW7 Part D: reconcile the Power BI dashboard KPIs against independent pandas calculations (2024).

Usage (run from the hw07 folder, repo venv active; needs pandas and numpy):
    python scripts/01_reconcile_kpis.py --write-dax    # writes powerbi/export_values_query.dax
    python scripts/01_reconcile_kpis.py                # reconciles; writes reports/kpi_reconciliation.csv
                                                       # and checks data/growth_extract.csv against it

The pandas side reads only the Wildcat Capital Clean CSVs (default ../hw05/data). It never reads Power BI.
The Power BI side is read from reports/powerbi_values.csv (columns: measure, slice, value).

Slices (all for 2024):  year=2024 | tier=HNW|2024 | region=Northeast|2024
    firm level            : the five Page 1 cards (Ending AUM, AUM YoY %, Net Flows, Market Change, Organic Growth Rate)
                            plus Ending AUM LY
    each tier, each region: Ending AUM, Ending AUM LY, Net Flows, Market Change (the flows vs. market split)
    one tier (--page2-tier): the Page 2 cards (Ending AUM, Ending Clients, Avg AUM per Client,
                            Fee Yield (bps), AUM-Weighted Alpha, Alpha Signal)
Tolerance: 0.01 for currency and counts, 0.0001 for ratios and bps (same as Assignment 6).
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW = Path(__file__).resolve().parents[1]
YEAR = 2024
CURRENCY, RATIO = 0.01, 0.0001
TOL = {
    "Ending AUM": CURRENCY, "Ending AUM LY": CURRENCY, "Net Flows": CURRENCY, "Market Change": CURRENCY,
    "Ending Clients": CURRENCY, "Avg AUM per Client": CURRENCY,
    "AUM YoY %": RATIO, "Organic Growth Rate": RATIO, "Fee Yield (bps)": RATIO, "AUM-Weighted Alpha": RATIO,
    "Alpha Signal": None,  # text: must be equal
}
FIRM_MEASURES = ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Net Flows", "Market Change", "Organic Growth Rate"]
SPLIT_MEASURES = ["Ending AUM", "Ending AUM LY", "Net Flows", "Market Change"]
PAGE2_MEASURES = ["Ending AUM", "Ending Clients", "Avg AUM per Client", "Fee Yield (bps)",
                  "AUM-Weighted Alpha", "Alpha Signal"]
TIERS = ["HNW", "Retail", "UHNW"]
REGIONS = ["Mid-Atlantic", "Midwest", "Northeast", "Southeast", "West"]


# ---------------------------------------------------------------- slice specification (single source of truth)
def build_slices(page2_tier):
    """Each slice: (label, tier or None, region or None, DAX filter arguments, measures)."""
    yr = f"dim_date[year] = {YEAR}"
    s = [(f"year={YEAR}", None, None, yr, FIRM_MEASURES)]
    for t in TIERS:
        ms = SPLIT_MEASURES + ([m for m in PAGE2_MEASURES if m not in SPLIT_MEASURES] if t == page2_tier else [])
        s.append((f"tier={t}|{YEAR}", t, None, f'{yr}, dim_client[client_tier] = "{t}"', ms))
    for r in REGIONS:
        s.append((f"region={r}|{YEAR}", None, r, f'{yr}, dim_advisor[region] = "{r}"', SPLIT_MEASURES))
    return s


# ---------------------------------------------------------------- data
def find_data_dir(arg):
    c = Path(arg) if arg else HW.parent / "hw05" / "data"
    need = ["fact_portfolio_snapshot.csv", "fact_fees.csv", "fact_transactions.csv",
            "dim_client.csv", "dim_advisor.csv"]
    missing = [f for f in need if not (c / f).exists()]
    if missing:
        sys.exit(f"{c} is missing {missing}. Pass a valid --data-dir.")
    return c


REQUIRED = {
    "fact_portfolio_snapshot.csv": ["client_id", "advisor_id", "snapshot_date", "aum", "active_alpha_ytd", "is_return_suspect"],
    "fact_fees.csv": ["client_id", "advisor_id", "fee_date", "amount"],
    "fact_transactions.csv": ["client_id", "advisor_id", "txn_date", "txn_type", "amount"],
    "dim_client.csv": ["client_id", "client_tier"],
    "dim_advisor.csv": ["advisor_id", "region"],
}


def load(data_dir):
    for f, cols in REQUIRED.items():  # clear message instead of a raw KeyError
        have = pd.read_csv(data_dir / f, nrows=0).columns
        miss = [c for c in cols if c not in have]
        if miss:
            sys.exit(f"{data_dir / f} is missing column(s) {miss}.")
    snap = pd.read_csv(data_dir / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
    fees = pd.read_csv(data_dir / "fact_fees.csv", parse_dates=["fee_date"])
    tx = pd.read_csv(data_dir / "fact_transactions.csv", parse_dates=["txn_date"])
    tier = pd.read_csv(data_dir / "dim_client.csv").set_index("client_id")["client_tier"]
    region = pd.read_csv(data_dir / "dim_advisor.csv").set_index("advisor_id")["region"]
    # the hardcoded slice lists must match the dimensions, or a new/renamed tier or region would be skipped
    if set(TIERS) != set(tier.dropna().unique()) or set(REGIONS) != set(region.dropna().unique()):
        sys.exit("TIERS/REGIONS in this script do not match dim_client/dim_advisor: "
                 f"tiers {sorted(tier.dropna().unique())}, regions {sorted(region.dropna().unique())}.")
    for df in (snap, fees, tx):  # same relationships as the Power BI model
        df["tier"] = df["client_id"].map(tier)
        df["region"] = df["advisor_id"].map(region)
        if df[["tier", "region"]].isna().any().any():
            sys.exit("Some rows have no tier or region: check the keys.")
    return snap, fees, tx


# ---------------------------------------------------------------- independent pandas measures
class Model:
    def __init__(self, snap, fees, tx):
        self.snap, self.fees, self.tx = snap, fees, tx

    @staticmethod
    def _sel(df, col, s, e, tier, region):
        m = (df[col] >= s) & (df[col] <= e)
        if tier:
            m &= df["tier"] == tier
        if region:
            m &= df["region"] == region
        return df[m]

    def _last_rows(self, s, e, tier, region):
        r = self._sel(self.snap, "snapshot_date", s, e, tier, region)
        return r[r["snapshot_date"] == r["snapshot_date"].max()] if len(r) else r

    def ending_aum(self, s, e, tier, region):
        r = self._last_rows(s, e, tier, region)
        return r["aum"].sum() if len(r) else np.nan

    def compute(self, tier=None, region=None):
        s, e = pd.Timestamp(f"{YEAR}-01-01"), pd.Timestamp(f"{YEAR}-12-31")
        yr = pd.DateOffset(years=1)
        rows = self._sel(self.snap, "snapshot_date", s, e, tier, region)
        last = self._last_rows(s, e, tier, region)
        end = self.ending_aum(s, e, tier, region)
        ly = self.ending_aum(s - yr, e - yr, tier, region)
        fees = self._sel(self.fees, "fee_date", s, e, tier, region)["amount"].sum()
        x = self._sel(self.tx, "txn_date", s, e, tier, region)
        net = (x.loc[x["txn_type"] == "Deposit", "amount"].sum()
               - x.loc[x["txn_type"] == "Withdrawal", "amount"].sum())
        clients = last["client_id"].nunique()

        def ratio(a, b):
            return np.nan if (b != b or b == 0 or a != a) else a / b

        ok = last[last["is_return_suspect"] != 1]
        alpha = ratio((ok["aum"] * ok["active_alpha_ytd"]).sum(), ok["aum"].sum()) if len(ok) else np.nan
        if alpha != alpha:
            signal = None
        elif alpha >= 0.02:
            signal = "Outperforming"
        elif alpha <= -0.02:
            signal = "Lagging"
        else:
            signal = "In line"
        market = end - ly - net if (end == end and ly == ly) else np.nan
        return {
            "Ending AUM": end, "Ending AUM LY": ly, "AUM YoY %": ratio(end - ly, ly), "Net Flows": net,
            "Market Change": market, "Organic Growth Rate": ratio(net, ly), "Ending Clients": clients,
            "Avg AUM per Client": ratio(end, clients),
            "Fee Yield (bps)": ratio(fees * 12 * 10000, rows["aum"].sum()),
            "AUM-Weighted Alpha": alpha, "Alpha Signal": signal,
        }


# ---------------------------------------------------------------- DAX query writer
def write_dax(path, page2_tier):
    parts = []
    for label, _t, _r, filt, measures in build_slices(page2_tier):
        for m in measures:
            expr = f"CALCULATE ( [{m}], {filt} )"
            parts.append(
                f'    ROW ( "measure", "{m}", "slice", "{label}", "value", '
                f'VAR v = {expr} RETURN IF ( ISBLANK ( v ), "", '
                + ('v' if m == "Alpha Signal" else 'FORMAT ( v, "0.0000000000" )') + " ) )"
            )
    text = ("// Run in Power BI DAX query view. Copy the result grid into reports/powerbi_values.csv\n"
            "// (columns: measure, slice, value). Generated by 01_reconcile_kpis.py --write-dax\n"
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


BLANK_OK = set()  # measures allowed to be blank on both sides (none for the 2024 slices)


def reconcile(model, pbi_path, out_path, page2_tier):
    pbi = pd.read_csv(pbi_path, dtype=str, keep_default_na=False, encoding="utf-8-sig", sep=None, engine="python")  # comma or tab
    pbi.columns = [c.strip().strip("[]") for c in pbi.columns]  # DAX query view may label columns [measure]
    if not {"measure", "slice", "value"} <= set(pbi.columns):
        sys.exit(f"{pbi_path} needs the columns measure, slice and value; found {list(pbi.columns)}.")
    keys = list(zip(pbi["measure"].str.strip(), pbi["slice"].str.strip()))
    problems = []
    dupes = sorted({k for k in keys if keys.count(k) > 1})
    if dupes:
        problems.append(f"duplicate rows in {pbi_path}: {dupes}")
    lookup = {k: v for k, v in zip(keys, pbi["value"])}
    slices = build_slices(page2_tier)
    expected = {(m, label) for label, *_rest, measures in slices for m in measures}
    unused = sorted(set(lookup) - expected)
    if unused:
        problems.append(f"{len(unused)} row(s) in {pbi_path} match no expected measure/slice: {unused}")
    out = []
    for label, tier, region, _f, measures in slices:
        vals = model.compute(tier, region)
        if vals["Ending AUM"] != vals["Ending AUM"]:
            sys.exit(f"Slice {label} matches no snapshot rows in the data: check the tier/region names.")
        for m in measures:
            pv_raw = lookup.get((m, label))
            q = vals[m]
            if m == "Alpha Signal":
                p = (pv_raw or "").strip() or None
                match, diff = pv_raw is not None and p == q, np.nan
            else:
                p = to_num(pv_raw) if pv_raw is not None else np.nan
                if pv_raw is None:
                    match, diff = False, np.nan
                elif p != p and q != q:  # both blank: only a match if this measure is expected to be blank
                    match, diff = (m in BLANK_OK), 0.0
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
    for pr in problems:
        print("ERROR:", pr)
    return df, problems


# ---------------------------------------------------------------- extract check (Part D item 3)
def extract_check(extract_path, rec):
    """2024 rows of growth_extract.csv, summed to firm, tier and region, vs. the reconciliation rows.
    Compared with BOTH the pandas value and the Power BI value; a row passes only if both agree."""
    if not Path(extract_path).exists():
        print(f"Extract check skipped: {extract_path} not found. Run scripts/00_make_extract.py first.")
        return None
    ex = pd.read_csv(extract_path)
    ex = ex[ex["year"] == YEAR]
    pairs = [("ending_aum", "Ending AUM"), ("ending_aum_ly", "Ending AUM LY"),
             ("net_flows", "Net Flows"), ("market_change", "Market Change")]
    rec = rec.set_index(["measure", "slice"])
    groups = [(f"year={YEAR}", ex[[c for c, _ in pairs]].sum())]
    for key, prefix, members in (("client_tier", "tier", TIERS), ("region", "region", REGIONS)):
        sums = ex.groupby(key)[[c for c, _ in pairs]].sum()
        groups += [(f"{prefix}={mem}|{YEAR}", sums.loc[mem]) for mem in members]
    rows = []
    for label, vals in groups:
        for c, m in pairs:
            pd_v = rec.loc[(m, label), "pandas_value"]
            pb_v = rec.loc[(m, label), "powerbi_value"]
            d_pd = abs(vals[c] - pd_v) if pd_v == pd_v else np.nan
            d_pb = abs(vals[c] - pb_v) if pb_v == pb_v else np.nan
            rows.append({"slice": label, "measure": m, "extract": vals[c], "reconciliation_pandas": pd_v,
                         "reconciliation_powerbi": pb_v, "match": bool(d_pd <= 0.01 and d_pb <= 0.01)})
    df = pd.DataFrame(rows)
    bad = df[~df["match"]]
    print(f"Extract check: {int(df['match'].sum())} of {len(df)} firm, tier and region sums match both the pandas and "
          f"the Power BI reconciliation values (tolerance 0.01).")
    if len(bad):
        print(bad.to_string(index=False))
    return df


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir")
    ap.add_argument("--page2-tier", default="UHNW", choices=TIERS, help="tier shown on Page 2 (default UHNW)")
    ap.add_argument("--powerbi", default=str(HW / "reports" / "powerbi_values.csv"))
    ap.add_argument("--out", default=str(HW / "reports" / "kpi_reconciliation.csv"))
    ap.add_argument("--extract", default=str(HW / "data" / "growth_extract.csv"))
    ap.add_argument("--dax-out", default=str(HW / "powerbi" / "export_values_query.dax"))
    ap.add_argument("--write-dax", action="store_true", help="write the DAX export query and stop")
    a = ap.parse_args()
    if a.write_dax:
        return write_dax(a.dax_out, a.page2_tier)
    if not Path(a.powerbi).exists():
        sys.exit(f"{a.powerbi} not found. Run with --write-dax, run the query in Power BI, and save the result there.")
    data_dir = find_data_dir(a.data_dir)
    print(f"Reading CSVs from {data_dir}")
    model = Model(*load(data_dir))
    rec, problems = reconcile(model, a.powerbi, a.out, a.page2_tier)
    chk = extract_check(a.extract, rec)
    ok = rec["match"].all() and not problems and (chk is None or chk["match"].all())
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
