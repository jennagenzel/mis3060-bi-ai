"""
01_reconcile_measures.py  –  HW06 measure reconciliation (Power BI vs. pandas)

Recomputes every HW06 DAX measure independently in pandas from the raw
Wildcat Capital CSVs, then compares the results with the values exported
from Power BI (reports/powerbi_values.csv).

Usage (run from the hw06 folder with the venv active):
    python scripts/01_reconcile_measures.py              # reconcile
    python scripts/01_reconcile_measures.py --write-dax  # only (re)write the DAX export query

Inputs
    Wildcat Capital Clean/*.csv     raw data (never anything from Power BI)
    reports/powerbi_values.csv      columns: measure, slice, value
                                    (export with scripts/powerbi_values_query.dax
                                     in Power BI's DAX query view)
Output
    reports/measure_reconciliation.csv
        columns: measure, slice, powerbi_value, pandas_value, abs_diff, match
"""
from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path

import pandas as pd

# --------------------------------------------------------------------------
# Paths and tolerances
# --------------------------------------------------------------------------
HW_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = HW_DIR / "Wildcat Capital Clean"
REPORTS_DIR = HW_DIR / "reports"
PBI_FILE = REPORTS_DIR / "powerbi_values.csv"
OUT_FILE = REPORTS_DIR / "measure_reconciliation.csv"
DAX_FILE = HW_DIR / "scripts" / "powerbi_values_query.dax"

CURRENCY_TOL = 0.01      # dollars (and client counts)
RATIO_TOL = 0.0001       # percentages, bps, ratios

CURRENCY_MEASURES = {
    "AUM (naive SUM)", "Ending AUM", "Ending Clients", "Avg AUM per Client",
    "Ending AUM LY", "Ending AUM PM", "Avg Monthly AUM", "Total Fees", "Net Flows",
}
TEXT_MEASURES = {"Alpha Signal"}

# The 8 Wildcat Capital Clean tables. Only dim_date, dim_client and the three fact
# tables feed the HW06 measures; the others are checked for presence and row counts.
TABLES = ["dim_advisor", "dim_benchmark", "dim_client", "dim_date", "dim_security",
          "fact_fees", "fact_portfolio_snapshot", "fact_transactions"]


def load_tables(data_dir: Path) -> dict[str, pd.DataFrame]:
    missing = [t for t in TABLES if not (data_dir / f"{t}.csv").exists()]
    if missing:
        sys.exit(f"Missing CSV(s) in {data_dir}: {missing}")
    dates = {"dim_date": ["date"], "fact_fees": ["fee_date"],
             "fact_portfolio_snapshot": ["snapshot_date"], "fact_transactions": ["txn_date"]}
    return {t: pd.read_csv(data_dir / f"{t}.csv", parse_dates=dates.get(t, False)) for t in TABLES}


# --------------------------------------------------------------------------
# Filter context: a date range (like the dates visible in dim_date) + optional tier
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Ctx:
    start: pd.Timestamp
    end: pd.Timestamp
    tier: str | None = None

    def shift(self, **offset) -> "Ctx":
        """Shift the date range, like SAMEPERIODLASTYEAR (years=-1) or DATEADD (months=-1)."""
        off = pd.DateOffset(**offset)
        return replace(self, start=self.start + off, end=self.end + off)


def year_ctx(y: int, tier: str | None = None) -> Ctx:
    return Ctx(pd.Timestamp(y, 1, 1), pd.Timestamp(y, 12, 31), tier)




def nan_div(num: float, den: float) -> float:
    """DAX DIVIDE: blank when either side is blank or the denominator is 0."""
    if num is None or den is None or pd.isna(num) or pd.isna(den) or den == 0:
        return math.nan
    return num / den


# --------------------------------------------------------------------------
# Independent pandas versions of the measures
# --------------------------------------------------------------------------
class Wildcat:
    def __init__(self, tables: dict[str, pd.DataFrame]):
        clients = tables["dim_client"][["client_id", "client_tier"]]
        snap, fees, txns = (tables[t] for t in
                            ("fact_portfolio_snapshot", "fact_fees", "fact_transactions"))
        cal = tables["dim_date"]
        # Grand total = every date in dim_date (no filter), exactly as in Power BI
        self.total_ctx = Ctx(cal["date"].min(), cal["date"].max())
        self.years = sorted(cal["year"].unique().tolist())
        self.tiers = sorted(clients["client_tier"].dropna().unique().tolist())
        self.snap = snap.merge(clients, on="client_id", how="left")
        self.fees = fees.merge(clients, on="client_id", how="left")
        self.txns = txns.merge(clients, on="client_id", how="left")

    # ---- filtering helpers -------------------------------------------------
    @staticmethod
    def _filter(df: pd.DataFrame, date_col: str, ctx: Ctx) -> pd.DataFrame:
        mask = (df[date_col] >= ctx.start) & (df[date_col] <= ctx.end)
        if ctx.tier is not None:
            mask &= df["client_tier"] == ctx.tier
        return df[mask]

    def snaps(self, ctx: Ctx) -> pd.DataFrame:
        return self._filter(self.snap, "snapshot_date", ctx)

    def last_snapshot(self, ctx: Ctx, s: pd.DataFrame | None = None):
        """LASTNONBLANK(dim_date[date], SUM(aum)): latest date in context with AUM rows."""
        s = self.snaps(ctx) if s is None else s
        s = s[s["aum"].notna()]
        return None if s.empty else s["snapshot_date"].max()

    def _at_last(self, ctx: Ctx) -> pd.DataFrame:
        s = self.snaps(ctx)
        d = self.last_snapshot(ctx, s)
        return s.iloc[0:0] if d is None else s[s["snapshot_date"] == d]

    # ---- base measures -----------------------------------------------------
    def total_fees(self, ctx):
        f = self._filter(self.fees, "fee_date", ctx)
        return f["amount"].sum() if not f.empty else math.nan

    def net_flows(self, ctx):
        t = self._filter(self.txns, "txn_date", ctx)
        dep = t.loc[t["txn_type"] == "Deposit", "amount"].sum()
        wd = t.loc[t["txn_type"] == "Withdrawal", "amount"].sum()
        return math.nan if t.empty else dep - wd

    # ---- HW06 measures -----------------------------------------------------
    def aum_naive(self, ctx):                       # 0  (the trap)
        s = self.snaps(ctx)
        return s["aum"].sum() if not s.empty else math.nan

    def ending_aum(self, ctx):                      # 1  last balance
        r = self._at_last(ctx)
        return r["aum"].sum() if not r.empty else math.nan

    def ending_clients(self, ctx):                  # 2  last balance
        r = self._at_last(ctx)
        return float(r["client_id"].nunique()) if not r.empty else math.nan

    def avg_aum_per_client(self, ctx):              # 3
        return nan_div(self.ending_aum(ctx), self.ending_clients(ctx))

    def ending_aum_ly(self, ctx):                   # 4  SAMEPERIODLASTYEAR
        return self.ending_aum(ctx.shift(years=-1))

    def aum_yoy(self, ctx):
        cur, ly = self.ending_aum(ctx), self.ending_aum_ly(ctx)
        num = math.nan if pd.isna(cur) else cur - (0 if pd.isna(ly) else ly)
        return nan_div(num, ly)

    def ending_aum_pm(self, ctx):                   # 5  DATEADD -1 MONTH
        return self.ending_aum(ctx.shift(months=-1))

    def aum_mom(self, ctx):
        cur, pm = self.ending_aum(ctx), self.ending_aum_pm(ctx)
        num = math.nan if pd.isna(cur) else cur - (0 if pd.isna(pm) else pm)
        return nan_div(num, pm)

    def avg_monthly_aum(self, ctx):                 # 6
        s = self.snaps(ctx)
        return nan_div(s["aum"].sum(), s["snapshot_date"].nunique())

    def fee_yield_bps(self, ctx):                   # 7  two fact tables
        fees = self.total_fees(ctx)
        return nan_div(fees * 12 * 10_000 if not pd.isna(fees) else math.nan,
                       self.snaps(ctx)["aum"].sum())

    def organic_growth(self, ctx):                  # 8
        return nan_div(self.net_flows(ctx), self.ending_aum_ly(ctx))

    def weighted_alpha(self, ctx):                  # 9
        r = self._at_last(ctx)
        r = r[r["is_return_suspect"] == 0]
        weighted = (r["aum"] * r["active_alpha_ytd"]).sum()
        return nan_div(weighted if not r.empty else math.nan, r["aum"].sum())

    def alpha_signal(self, ctx):                    # 10
        a = self.weighted_alpha(ctx)
        if pd.isna(a):
            return ""
        if a >= 0.02:
            return "Outperforming"
        if a <= -0.02:
            return "Lagging"
        return "In line"

    def top10_share(self, ctx):                     # 11
        r = self._at_last(ctx)
        if r.empty:
            return math.nan
        by_client = r.groupby("client_id")["aum"].sum()
        return nan_div(by_client.nlargest(10).sum(), by_client.sum())


MEASURES = {
    "AUM (naive SUM)": Wildcat.aum_naive,
    "Ending AUM": Wildcat.ending_aum,
    "Ending Clients": Wildcat.ending_clients,
    "Avg AUM per Client": Wildcat.avg_aum_per_client,
    "Ending AUM LY": Wildcat.ending_aum_ly,
    "AUM YoY %": Wildcat.aum_yoy,
    "Ending AUM PM": Wildcat.ending_aum_pm,
    "AUM MoM %": Wildcat.aum_mom,
    "Avg Monthly AUM": Wildcat.avg_monthly_aum,
    "Fee Yield (bps)": Wildcat.fee_yield_bps,
    "Organic Growth Rate": Wildcat.organic_growth,
    "AUM-Weighted Alpha": Wildcat.weighted_alpha,
    "Alpha Signal": Wildcat.alpha_signal,
    "Top 10 Client Share": Wildcat.top10_share,
    "Total Fees": Wildcat.total_fees,
    "Net Flows": Wildcat.net_flows,
}

BY_YEAR = ["AUM (naive SUM)", "Ending AUM", "Ending AUM LY", "AUM YoY %", "Avg Monthly AUM",
           "Fee Yield (bps)", "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal"]
BY_TIER_2024 = ["Ending AUM", "Avg AUM per Client", "Ending AUM LY", "AUM YoY %",
                "Fee Yield (bps)", "Organic Growth Rate", "AUM-Weighted Alpha",
                "Alpha Signal", "Top 10 Client Share"]
DEC_2024 = ["Ending AUM", "Ending AUM PM", "AUM MoM %"]


def checks(wc: "Wildcat") -> list[tuple[str, str, Ctx, str | None]]:
    """(measure, slice label, pandas context, DAX filter arguments)."""
    out = [(m, "Total", wc.total_ctx, None) for m in MEASURES]
    for y in wc.years:
        out += [(m, str(y), year_ctx(y), f"dim_date[year] = {y}") for m in BY_YEAR]
    for t in wc.tiers:
        out += [(m, f"2024 {t}", year_ctx(2024, t),
                 f'dim_date[year] = 2024, dim_client[client_tier] = "{t}"') for m in BY_TIER_2024]
    dec = Ctx(pd.Timestamp(2024, 12, 1), pd.Timestamp(2024, 12, 31))
    out += [(m, "2024-12", dec, "dim_date[year] = 2024, dim_date[month] = 12") for m in DEC_2024]
    return out


# --------------------------------------------------------------------------
# DAX export query (paste into Power BI DAX query view)
# --------------------------------------------------------------------------
def build_dax(wc: "Wildcat") -> str:
    rows = []
    for measure, label, _, filt in checks(wc):
        expr = f"[{measure}]" if filt is None else f"CALCULATE ( [{measure}], {filt} )"
        if measure not in TEXT_MEASURES:
            expr = f'FORMAT ( {expr}, "0.000000000000" )'
        rows.append(f'    ROW ( "measure", "{measure}", "slice", "{label}", "value", {expr} )')
    return ("// HW06 – export measure values for reconciliation.\n"
            "// Paste into DAX query view, Run, then copy the result into reports/powerbi_values.csv\n"
            "// (generated by scripts/01_reconcile_measures.py --write-dax)\n"
            "EVALUATE\nUNION (\n" + ",\n".join(rows) + "\n)\n")


# --------------------------------------------------------------------------
# Reading the Power BI export and comparing
# --------------------------------------------------------------------------
def parse_number(raw: str) -> float:
    s = str(raw).strip()
    if s == "":
        return math.nan
    pct = s.endswith("%")
    neg = s.startswith("(") and s.endswith(")")
    s = s.replace("$", "").replace(",", "").replace("%", "").strip("() ")
    val = float(s)
    val = -val if neg else val
    return val / 100 if pct else val


def read_powerbi(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep=None, engine="python", dtype=str,
                     keep_default_na=False, encoding="utf-8-sig")
    # DAX query view headers look like "[measure]"
    df.columns = [c.strip().strip("[]").lower() for c in df.columns]
    missing = {"measure", "slice", "value"} - set(df.columns)
    if missing:
        sys.exit(f"{path} is missing column(s): {sorted(missing)}")
    for c in ("measure", "slice", "value"):
        df[c] = df[c].str.strip()
    return df[["measure", "slice", "value"]]


def compare(measure: str, pbi_raw: str | None, pandas_val):
    if pbi_raw is None:
        return "", pandas_val, math.nan, False
    if measure in TEXT_MEASURES:
        return pbi_raw, pandas_val, math.nan, pbi_raw == pandas_val
    pbi_val = parse_number(pbi_raw)
    if pd.isna(pbi_val) and pd.isna(pandas_val):
        return pbi_val, pandas_val, math.nan, True            # both blank
    if pd.isna(pbi_val) or pd.isna(pandas_val):
        return pbi_val, pandas_val, math.nan, False
    diff = abs(pbi_val - pandas_val)
    tol = CURRENCY_TOL if measure in CURRENCY_MEASURES else RATIO_TOL
    return pbi_val, pandas_val, diff, diff <= tol


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write-dax", action="store_true", help="only write the DAX export query")
    args = ap.parse_args()

    tables = load_tables(DATA_DIR)
    print("Loaded", ", ".join(f"{t} ({len(df):,})" for t, df in tables.items()))
    wc = Wildcat(tables)

    DAX_FILE.write_text(build_dax(wc), encoding="utf-8")
    if args.write_dax:
        print(f"Wrote {DAX_FILE}")
        return 0

    pandas_rows = [(m, label, MEASURES[m](wc, ctx)) for m, label, ctx, _ in checks(wc)]

    if not PBI_FILE.exists():
        REPORTS_DIR.mkdir(exist_ok=True)
        pd.DataFrame(pandas_rows, columns=["measure", "slice", "pandas_value"]) \
          .to_csv(REPORTS_DIR / "pandas_values_preview.csv", index=False)
        print(f"Missing {PBI_FILE}.\nRun {DAX_FILE.name} in Power BI DAX query view and save the "
              f"result there. (A pandas-only preview was written to reports/pandas_values_preview.csv.)")
        return 1

    pbi = read_powerbi(PBI_FILE)
    lookup = {(r.measure, r.slice): r.value for r in pbi.itertuples(index=False)}

    out = []
    for m, label, val in pandas_rows:
        pbi_val, pd_val, diff, ok = compare(m, lookup.get((m, label)), val)
        out.append({"measure": m, "slice": label, "powerbi_value": pbi_val,
                    "pandas_value": pd_val, "abs_diff": diff, "match": ok})
    result = pd.DataFrame(out)
    result.to_csv(OUT_FILE, index=False)

    n_ok = int(result["match"].sum())
    print(f"Wrote {OUT_FILE}  –  {n_ok}/{len(result)} rows match")
    bad = result[~result["match"]]
    if not bad.empty:
        print("\nMismatches:")
        print(bad.to_string(index=False))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
