"""
01_reconcile_kpis.py  -  HW07 KPI reconciliation (Power BI vs. pandas)

Extends hw06/scripts/01_reconcile_measures.py to the HW07 report. Every value
is recomputed independently in pandas from the raw Wildcat Capital CSVs and
compared with the values read from Power BI (reports/powerbi_values.csv).

Reconciled, all for 2024:
  * Page 1 cards at firm level: Ending AUM, AUM YoY %, Net Flows, Market Change,
    Organic Growth Rate (plus Ending AUM LY, the base of YoY and organic growth)
  * Flows/market split for each client tier and each region:
    Net Flows, Market Change, AUM Change
  * Page 2 cards for one tier (UHNW): Ending AUM, Ending Clients,
    Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha, Alpha Signal
  * AUM-Weighted Alpha + Alpha Signal also for Retail: UHNW has no suspect
    returns in 2024, so only Retail (148 suspect rows) actually tests the
    is_return_suspect = 0 filter (2.40% with it, 7.62% without).
Then (Part D.3) checks that data/growth_extract.csv, summed to tier and to
region for 2024, matches the tier and region rows of the reconciliation.

Usage (from the hw07 folder, venv active):
    python scripts/01_reconcile_kpis.py --write-dax   # (re)write the DAX export query only
    python scripts/01_reconcile_kpis.py               # reconcile + extract check

Inputs
    ../hw06/Wildcat Capital Clean/*.csv   raw data (never anything from Power BI)
    reports/powerbi_values.csv            columns: measure, slice, value
                                          (export with scripts/powerbi_kpi_query.dax)
    data/growth_extract.csv               from scripts/00_make_extract.py
Outputs
    reports/kpi_reconciliation.csv        measure, slice, powerbi_value, pandas_value, abs_diff, match
    reports/extract_check.csv             extract sums vs. reconciliation rows
"""
from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path

import pandas as pd

# --------------------------------------------------------------------------
# Paths and tolerances (tolerances identical to Assignment 6)
# --------------------------------------------------------------------------
HW_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = HW_DIR.parent / "hw06" / "Wildcat Capital Clean"
REPORTS_DIR = HW_DIR / "reports"
PBI_FILE = REPORTS_DIR / "powerbi_values.csv"
OUT_FILE = REPORTS_DIR / "kpi_reconciliation.csv"
EXTRACT_FILE = HW_DIR / "data" / "growth_extract.csv"
EXTRACT_OUT = REPORTS_DIR / "extract_check.csv"
DAX_FILE = HW_DIR / "scripts" / "powerbi_kpi_query.dax"

CURRENCY_TOL = 0.01      # dollars (and client counts)
RATIO_TOL = 0.0001       # percentages, bps, ratios

YEAR = 2024
DETAIL_TIER = "UHNW"     # the tier whose Page 2 cards are reconciled
SUSPECT_TIER = "Retail"  # alpha re-checked here: the only tier with suspect returns in 2024

CURRENCY_MEASURES = {"Ending AUM", "Ending AUM LY", "Net Flows", "Market Change", "AUM Change",
                     "Ending Clients", "Avg AUM per Client"}
TEXT_MEASURES = {"Alpha Signal"}

TABLES = ["dim_advisor", "dim_client", "dim_date", "fact_fees",
          "fact_portfolio_snapshot", "fact_transactions"]


def load_tables(data_dir: Path) -> dict[str, pd.DataFrame]:
    missing = [t for t in TABLES if not (data_dir / f"{t}.csv").exists()]
    if missing:
        sys.exit(f"Missing CSV(s) in {data_dir}: {missing}")
    dates = {"dim_date": ["date"], "fact_fees": ["fee_date"],
             "fact_portfolio_snapshot": ["snapshot_date"], "fact_transactions": ["txn_date"]}
    return {t: pd.read_csv(data_dir / f"{t}.csv", parse_dates=dates.get(t, False)) for t in TABLES}


# --------------------------------------------------------------------------
# Filter context: a date range + optional tier and region (like slicers/drill-through)
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Ctx:
    start: pd.Timestamp
    end: pd.Timestamp
    tier: str | None = None
    region: str | None = None

    def shift(self, **offset) -> "Ctx":
        """Shift the date range, like SAMEPERIODLASTYEAR (years=-1)."""
        off = pd.DateOffset(**offset)
        return replace(self, start=self.start + off, end=self.end + off)


def year_ctx(y: int, tier: str | None = None, region: str | None = None) -> Ctx:
    return Ctx(pd.Timestamp(y, 1, 1), pd.Timestamp(y, 12, 31), tier, region)


def dax_sub(a: float, b: float) -> float:
    """DAX subtraction: blank only if BOTH sides are blank; otherwise blank counts as 0."""
    if pd.isna(a) and pd.isna(b):
        return math.nan
    return (0 if pd.isna(a) else a) - (0 if pd.isna(b) else b)


def nan_div(num: float, den: float) -> float:
    """DAX DIVIDE: blank when either side is blank or the denominator is 0."""
    if num is None or den is None or pd.isna(num) or pd.isna(den) or den == 0:
        return math.nan
    return num / den


# --------------------------------------------------------------------------
# Independent pandas versions of the measures
# --------------------------------------------------------------------------
class Wildcat:
    def __init__(self, t: dict[str, pd.DataFrame]):
        clients = t["dim_client"][["client_id", "client_tier"]]
        advisors = t["dim_advisor"][["advisor_id", "region"]]

        def dims(df: pd.DataFrame) -> pd.DataFrame:
            # tier via client_id; region via the FACT row's advisor_id (the model's relationships)
            out = (df.merge(clients, on="client_id", how="left", validate="m:1")
                     .merge(advisors, on="advisor_id", how="left", validate="m:1"))
            if out["client_tier"].isna().any() or out["region"].isna().any():
                sys.exit("Fact rows without a matching client or advisor - check the keys.")
            return out

        self.snap = dims(t["fact_portfolio_snapshot"])
        self.fees = dims(t["fact_fees"])
        self.txns = dims(t["fact_transactions"])
        self.tiers = sorted(clients["client_tier"].dropna().unique())
        self.regions = sorted(advisors["region"].dropna().unique())

    @staticmethod
    def _filter(df: pd.DataFrame, date_col: str, ctx: Ctx) -> pd.DataFrame:
        m = (df[date_col] >= ctx.start) & (df[date_col] <= ctx.end)
        if ctx.tier is not None:
            m &= df["client_tier"] == ctx.tier
        if ctx.region is not None:
            m &= df["region"] == ctx.region
        return df[m]

    def _at_last(self, ctx: Ctx) -> pd.DataFrame:
        """Rows on LASTNONBLANK(dim_date[date], COUNTROWS(snapshot)) within the context."""
        s = self._filter(self.snap, "snapshot_date", ctx)
        return s if s.empty else s[s["snapshot_date"] == s["snapshot_date"].max()]

    # ---- base -----------------------------------------------------------------
    def ending_aum(self, ctx):
        r = self._at_last(ctx)
        return r["aum"].sum() if not r.empty else math.nan

    def ending_aum_ly(self, ctx):
        return self.ending_aum(ctx.shift(years=-1))

    def net_flows(self, ctx):
        t = self._filter(self.txns, "txn_date", ctx)
        dep = t.loc[t["txn_type"] == "Deposit", "amount"]
        wd = t.loc[t["txn_type"] == "Withdrawal", "amount"]
        # [Deposit] and [Withdraws] are BLANK when they have no rows; blank - blank = BLANK
        return dax_sub(dep.sum() if len(dep) else math.nan, wd.sum() if len(wd) else math.nan)

    def total_fees(self, ctx):
        f = self._filter(self.fees, "fee_date", ctx)
        return f["amount"].sum() if not f.empty else math.nan

    # ---- Page 1 ---------------------------------------------------------------
    def aum_change(self, ctx):
        return dax_sub(self.ending_aum(ctx), self.ending_aum_ly(ctx))

    def aum_yoy(self, ctx):
        return nan_div(self.aum_change(ctx), self.ending_aum_ly(ctx))

    def market_change(self, ctx):
        return dax_sub(self.aum_change(ctx), self.net_flows(ctx))

    def organic_growth(self, ctx):
        return nan_div(self.net_flows(ctx), self.ending_aum_ly(ctx))

    # ---- Page 2 ---------------------------------------------------------------
    def ending_clients(self, ctx):
        r = self._at_last(ctx)
        return float(r["client_id"].nunique()) if not r.empty else math.nan

    def avg_aum_per_client(self, ctx):
        return nan_div(self.ending_aum(ctx), self.ending_clients(ctx))

    def fee_yield_bps(self, ctx):
        fees = self.total_fees(ctx)
        aum = self._filter(self.snap, "snapshot_date", ctx)["aum"].sum()
        return nan_div(math.nan if pd.isna(fees) else fees * 12 * 10_000, aum)

    def weighted_alpha(self, ctx):
        r = self._at_last(ctx)
        r = r[r["is_return_suspect"] == 0]
        if r.empty:
            return math.nan
        return nan_div((r["aum"] * r["active_alpha_ytd"]).sum(), r["aum"].sum())

    def alpha_signal(self, ctx):
        a = self.weighted_alpha(ctx)
        if pd.isna(a):
            return ""
        return "Outperforming" if a >= 0.02 else "Lagging" if a <= -0.02 else "In line"


MEASURES = {
    "Ending AUM": Wildcat.ending_aum, "Ending AUM LY": Wildcat.ending_aum_ly,
    "AUM YoY %": Wildcat.aum_yoy, "Net Flows": Wildcat.net_flows,
    "Market Change": Wildcat.market_change, "AUM Change": Wildcat.aum_change,
    "Organic Growth Rate": Wildcat.organic_growth, "Ending Clients": Wildcat.ending_clients,
    "Avg AUM per Client": Wildcat.avg_aum_per_client, "Fee Yield (bps)": Wildcat.fee_yield_bps,
    "AUM-Weighted Alpha": Wildcat.weighted_alpha, "Alpha Signal": Wildcat.alpha_signal,
}
PAGE1_CARDS = ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Net Flows", "Market Change",
               "Organic Growth Rate"]
SPLIT = ["Net Flows", "Market Change", "AUM Change"]
PAGE2_CARDS = ["Ending AUM", "Ending Clients", "Avg AUM per Client", "Fee Yield (bps)",
               "AUM-Weighted Alpha", "Alpha Signal"]


def checks(wc: Wildcat) -> list[tuple[str, str, Ctx, str]]:
    """(measure, slice label, pandas context, DAX filter arguments)."""
    y = f"dim_date[year] = {YEAR}"
    out = [(m, f"{YEAR}", year_ctx(YEAR), y) for m in PAGE1_CARDS]
    for t in wc.tiers:
        out += [(m, f"{YEAR} tier {t}", year_ctx(YEAR, tier=t),
                 f'{y}, dim_client[client_tier] = "{t}"') for m in SPLIT]
    for r in wc.regions:
        out += [(m, f"{YEAR} region {r}", year_ctx(YEAR, region=r),
                 f'{y}, dim_advisor[region] = "{r}"') for m in SPLIT]
    out += [(m, f"{YEAR} detail {DETAIL_TIER}", year_ctx(YEAR, tier=DETAIL_TIER),
             f'{y}, dim_client[client_tier] = "{DETAIL_TIER}"') for m in PAGE2_CARDS]
    out += [(m, f"{YEAR} detail {SUSPECT_TIER}", year_ctx(YEAR, tier=SUSPECT_TIER),
             f'{y}, dim_client[client_tier] = "{SUSPECT_TIER}"')
            for m in ("AUM-Weighted Alpha", "Alpha Signal")]
    return out


def build_dax(wc: Wildcat) -> str:
    rows = []
    for measure, label, _, filt in checks(wc):
        expr = f"CALCULATE ( [{measure}], {filt} )"
        if measure not in TEXT_MEASURES:
            expr = f'FORMAT ( {expr}, "0.000000000000", "en-US" )'
        rows.append(f'    ROW ( "measure", "{measure}", "slice", "{label}", "value", {expr} )')
    return ("// HW07 - export KPI values for reconciliation.\n"
            "// Paste into DAX query view, Run, then copy the result into reports/powerbi_values.csv\n"
            "// (generated by scripts/01_reconcile_kpis.py --write-dax)\n"
            "EVALUATE\nUNION (\n" + ",\n".join(rows) + "\n)\n")


# --------------------------------------------------------------------------
# Reading the Power BI export and comparing (same rules as Assignment 6)
# --------------------------------------------------------------------------
def parse_number(raw: str) -> float:
    s = str(raw).strip()
    if s == "":
        return math.nan
    if s.count(".") > 1 or ("," in s and "." not in s and len(s.split(",")[-1]) != 3):
        raise ValueError(f"ambiguous number format: {raw!r} (export with the en-US FORMAT query)")
    pct = s.endswith("%")
    neg = s.startswith("(") and s.endswith(")")
    s = s.replace("$", "").replace(",", "").replace("%", "").strip("() ")
    val = float(s)
    val = -val if neg else val
    return val / 100 if pct else val


def read_powerbi(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep=None, engine="python", dtype=str,
                     keep_default_na=False, encoding="utf-8-sig")
    df.columns = [c.strip().strip("[]").lower() for c in df.columns]
    missing = {"measure", "slice", "value"} - set(df.columns)
    if missing:
        sys.exit(f"{path} is missing column(s): {sorted(missing)}")
    for c in ("measure", "slice", "value"):
        df[c] = df[c].str.strip()
    dup = df.duplicated(["measure", "slice"])
    if dup.any():
        sys.exit(f"{path} has duplicate measure/slice rows: {df[dup][['measure', 'slice']].values.tolist()}")
    return df[["measure", "slice", "value"]]


def compare(measure: str, pbi_raw: str | None, pandas_val):
    """Returns (powerbi_value, pandas_value, abs_diff, match, note)."""
    if pbi_raw is None:
        return math.nan, pandas_val, math.nan, False, "missing in powerbi_values.csv"
    if measure in TEXT_MEASURES:
        ok = pbi_raw == pandas_val and pbi_raw != ""
        return pbi_raw, pandas_val, math.nan, ok, "" if ok else "text differs or blank"
    try:
        pbi_val = parse_number(pbi_raw)
    except ValueError as e:
        return math.nan, pandas_val, math.nan, False, f"unparseable: {e}"
    if pd.isna(pbi_val) and pd.isna(pandas_val):
        # every reconciled 2024 card should have a value: blank on both sides means a bad slice
        return pbi_val, pandas_val, math.nan, False, "blank on both sides"
    if pd.isna(pbi_val) or pd.isna(pandas_val):
        return pbi_val, pandas_val, math.nan, False, "blank on one side"
    diff = abs(pbi_val - pandas_val)
    tol = CURRENCY_TOL if measure in CURRENCY_MEASURES else RATIO_TOL
    return pbi_val, pandas_val, diff, diff <= tol, ""


# --------------------------------------------------------------------------
# Part D.3 - extract check
# --------------------------------------------------------------------------
def extract_check(result: pd.DataFrame, wc: Wildcat) -> pd.DataFrame:
    """Every expected tier and region slice (8 x 3 measures = 24 rows), whether or not
    it appears in the extract - a missing slice is a mismatch, not a skipped row."""
    ex = pd.read_csv(EXTRACT_FILE)
    ex = ex[ex["year"] == YEAR].copy()
    ex["aum_change"] = ex["ending_aum"] - ex["ending_aum_ly"]
    cols = {"Net Flows": "net_flows", "Market Change": "market_change", "AUM Change": "aum_change"}
    res = result.copy()
    for c in ("powerbi_value", "pandas_value"):
        res[c] = pd.to_numeric(res[c], errors="coerce")
    rows = []
    for dim, kind, members in (("client_tier", "tier", wc.tiers), ("region", "region", wc.regions)):
        sums = ex.groupby(dim)[list(cols.values())].sum(min_count=1)   # blank stays blank
        for member in members:
            for measure, col in cols.items():
                label = f"{YEAR} {kind} {member}"
                ext = sums.at[member, col] if member in sums.index else math.nan
                rec = res[(res["measure"] == measure) & (res["slice"] == label)]
                pbi = rec["powerbi_value"].iloc[0] if len(rec) else math.nan
                pdv = rec["pandas_value"].iloc[0] if len(rec) else math.nan
                d_pbi, d_pd = abs(ext - pbi), abs(ext - pdv)        # NaN if anything is missing
                rows.append({"measure": measure, "slice": label,
                             "extract_value": round(ext, 2) if not pd.isna(ext) else math.nan,
                             "powerbi_value": pbi, "pandas_value": pdv,
                             "diff_vs_powerbi": d_pbi, "diff_vs_pandas": d_pd,
                             "match": bool(d_pbi <= CURRENCY_TOL and d_pd <= CURRENCY_TOL)})
    out = pd.DataFrame(rows)
    expected = (len(wc.tiers) + len(wc.regions)) * len(cols)
    assert len(out) == expected, f"extract check built {len(out)} rows, expected {expected}"
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write-dax", action="store_true", help="only write the DAX export query")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    args = ap.parse_args()

    wc = Wildcat(load_tables(args.data_dir))
    if args.write_dax or not DAX_FILE.exists():   # never overwrite a hand-edited query silently
        DAX_FILE.write_text(build_dax(wc), encoding="utf-8")
        print(f"Wrote {DAX_FILE}")
    if args.write_dax:
        return 0

    pandas_rows = [(m, label, MEASURES[m](wc, ctx)) for m, label, ctx, _ in checks(wc)]
    REPORTS_DIR.mkdir(exist_ok=True)

    if not PBI_FILE.exists():
        pd.DataFrame(pandas_rows, columns=["measure", "slice", "pandas_value"]) \
          .to_csv(REPORTS_DIR / "pandas_values_preview.csv", index=False)
        print(f"Missing {PBI_FILE}.\nRun {DAX_FILE.name} in Power BI DAX query view and save the "
              f"result there. (A pandas-only preview was written to reports/pandas_values_preview.csv.)")
        return 1

    lookup = {(r.measure, r.slice): r.value for r in read_powerbi(PBI_FILE).itertuples(index=False)}
    unused = set(lookup) - {(m, label) for m, label, _ in pandas_rows}
    if unused:
        print(f"Note: {len(unused)} row(s) in {PBI_FILE.name} are not reconciled: {sorted(unused)}")
    out, notes = [], {}
    for m, label, val in pandas_rows:
        pbi_val, pd_val, diff, ok, note = compare(m, lookup.get((m, label)), val)
        out.append({"measure": m, "slice": label, "powerbi_value": pbi_val,
                    "pandas_value": pd_val, "abs_diff": diff, "match": ok})
        if note:
            notes[(m, label)] = note
    result = pd.DataFrame(out)
    result.to_csv(OUT_FILE, index=False)
    n_ok = int(result["match"].sum())
    print(f"Wrote {OUT_FILE}  -  {n_ok}/{len(result)} rows match")

    for (m, label), note in notes.items():
        print(f"  {m} / {label}: {note}")

    ec = extract_check(result, wc)
    ec.to_csv(EXTRACT_OUT, index=False)
    print(f"Wrote {EXTRACT_OUT}  -  {int(ec['match'].sum())}/{len(ec)} extract rows match")

    bad = result[~result["match"]]
    if not bad.empty:
        print("\nMismatches:\n" + bad.to_string(index=False))
    if not ec["match"].all():
        print("\nExtract mismatches:\n" + ec[~ec["match"]].to_string(index=False))
    return 0 if bad.empty and ec["match"].all() else 1


if __name__ == "__main__":
    sys.exit(main())
