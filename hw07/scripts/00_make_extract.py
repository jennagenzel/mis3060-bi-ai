"""
00_make_extract.py  -  HW07 growth extract (pandas, independent of Power BI)

Builds data/growth_extract.csv: one row per year x client tier x region
(5 years x 3 tiers x 5 regions = 75 rows) with the AUM growth bridge

    ending_aum  =  ending_aum_ly  +  net_flows  +  market_change

Source: the same Wildcat Capital Clean CSVs that hw06/scripts/01_reconcile_measures.py
reads. Nothing comes from Power BI.

Usage (run from the hw07 folder with the venv active):
    python scripts/00_make_extract.py
    python scripts/00_make_extract.py --data-dir "..\\hw06\\Wildcat Capital Clean"

Definitions (mirror the Power BI model):
    region         dim_advisor[region], joined on the FACT row's advisor_id
                   (fact_portfolio_snapshot[advisor_id] / fact_transactions[advisor_id]
                   -> dim_advisor[advisor_id]), the same relationships the model uses.
                   dim_client[advisor_id] is NOT used.
    client_tier    dim_client[client_tier], joined on client_id.
    ending_aum     BALANCE. Sum of aum on the last snapshot date in the year for that
                   tier x region cell - the same per-cell LASTNONBLANK logic Power BI uses.
                   In this data that is always the December snapshot (YYYY-12-01).
    ending_aum_ly  BALANCE. ending_aum of the same tier x region one year earlier.
                   Blank for the first year in the data.
    net_flows      FLOW. Deposits minus withdrawals, summed over the calendar year by
                   txn_date (same as [Deposit] - [Withdraws]). Blank if the cell has no
                   transactions, as in Power BI.
    market_change  FLOW. ending_aum - ending_aum_ly - net_flows. Blank when
                   ending_aum_ly is blank.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

HW_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = HW_DIR.parent / "hw06" / "Wildcat Capital Clean"
OUT_FILE = HW_DIR / "data" / "growth_extract.csv"

COLUMNS = ["year", "client_tier", "region", "ending_aum", "ending_aum_ly",
           "net_flows", "market_change"]
TOL = 0.01  # dollars

# Power BI reference values for dim_date[year] = 2024 (external tie-out).
PBI_2024 = {"ending_aum": 12_729_572_078.86, "ending_aum_ly": 10_644_971_737.00,
            "net_flows": 77_513_055.26, "market_change": 2_007_087_286.60}


def load(data_dir: Path) -> dict[str, pd.DataFrame]:
    need = ["dim_advisor", "dim_client", "dim_date", "fact_portfolio_snapshot", "fact_transactions"]
    missing = [t for t in need if not (data_dir / f"{t}.csv").exists()]
    if missing:
        sys.exit(f"Missing CSV(s) in {data_dir}: {missing}")
    dates = {"dim_date": ["date"], "fact_portfolio_snapshot": ["snapshot_date"],
             "fact_transactions": ["txn_date"]}
    return {t: pd.read_csv(data_dir / f"{t}.csv", parse_dates=dates.get(t, False)) for t in need}


def attach_dims(fact: pd.DataFrame, clients: pd.DataFrame, advisors: pd.DataFrame) -> pd.DataFrame:
    """Add client_tier (via client_id) and region (via the fact row's advisor_id)."""
    out = (fact.merge(clients[["client_id", "client_tier"]], on="client_id", how="left", validate="m:1")
               .merge(advisors[["advisor_id", "region"]], on="advisor_id", how="left", validate="m:1"))
    unmatched = out["client_tier"].isna().sum() + out["region"].isna().sum()
    if unmatched:
        sys.exit(f"{unmatched} fact rows did not match dim_client/dim_advisor - check the keys.")
    return out


def build(t: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    clients, advisors = t["dim_client"], t["dim_advisor"]
    snap = attach_dims(t["fact_portfolio_snapshot"], clients, advisors)
    txns = attach_dims(t["fact_transactions"], clients, advisors)

    keys = ["year", "client_tier", "region"]

    # Years come from the fact data ("first year in the data"), and must sit inside dim_date.
    years = sorted(snap["snapshot_date"].dt.year.unique())
    cal = t["dim_date"]["date"]
    if snap["snapshot_date"].min() < cal.min() or snap["snapshot_date"].max() > cal.max():
        sys.exit("Snapshot dates fall outside dim_date - the model's date relationship would drop them.")

    # Full grid: every year x every tier x every region (keeps empty cells).
    grid = pd.MultiIndex.from_product(
        [years, sorted(clients["client_tier"].dropna().unique()),
         sorted(advisors["region"].dropna().unique())], names=keys).to_frame(index=False)

    # ending_aum: per-cell LASTNONBLANK - the last snapshot date in the year for each
    # tier x region cell, summed on that date (a balance - never summed across dates).
    snap = snap.copy()
    snap["year"] = snap["snapshot_date"].dt.year
    last = snap.groupby(keys)["snapshot_date"].transform("max")
    at_last = snap[snap["snapshot_date"] == last]
    ending = at_last.groupby(keys, as_index=False)["aum"].sum().rename(columns={"aum": "ending_aum"})
    not_dec = at_last.loc[at_last["snapshot_date"].dt.month != 12, keys].drop_duplicates()
    if len(not_dec):
        print(f"Note: {len(not_dec)} cell(s) have no December snapshot; using their last earlier "
              f"snapshot, as Power BI's LASTNONBLANK would.")

    # net_flows: deposits - withdrawals over the calendar year (a flow).
    flows = txns[txns["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    flows["year"] = flows["txn_date"].dt.year
    flows["signed"] = flows["amount"].where(flows["txn_type"] == "Deposit", -flows["amount"])
    net = flows.groupby(keys, as_index=False)["signed"].sum().rename(columns={"signed": "net_flows"})

    df = grid.merge(ending, on=keys, how="left").merge(net, on=keys, how="left")
    empty = df[["ending_aum", "net_flows"]].isna().sum()
    if empty.any():  # left blank, like Power BI - not $0
        print(f"Note: blank cells -> ending_aum: {empty['ending_aum']}, net_flows: {empty['net_flows']}")

    # ending_aum_ly: same tier x region, previous year. First year stays blank.
    prev = df[keys + ["ending_aum"]].copy()
    prev["year"] = prev["year"] + 1
    df = df.merge(prev.rename(columns={"ending_aum": "ending_aum_ly"}), on=keys, how="left")
    df.loc[df["year"] == min(years), "ending_aum_ly"] = float("nan")  # explicit, though the merge already leaves it blank

    df["market_change"] = df["ending_aum"] - df["ending_aum_ly"] - df["net_flows"]
    return df[COLUMNS].sort_values(keys).reset_index(drop=True), snap, txns


def check(df: pd.DataFrame, snap: pd.DataFrame, txns: pd.DataFrame) -> None:
    """Fail loudly if the extract doesn't reconcile to firm-level totals."""
    assert len(df) == 75, f"expected 75 rows, got {len(df)}"
    assert not df.duplicated(["year", "client_tier", "region"]).any(), "duplicate grain rows"
    first = df["year"].min()
    assert df.loc[df["year"] == first, ["ending_aum_ly", "market_change"]].isna().all().all()

    for y in sorted(df["year"].unique()):
        cells = df[df["year"] == y]
        sy = snap[snap["snapshot_date"].dt.year == y]
        firm_end = sy.loc[sy["snapshot_date"] == sy["snapshot_date"].max(), "aum"].sum()
        t = txns[txns["txn_date"].dt.year == y]
        firm_flow = (t.loc[t["txn_type"] == "Deposit", "amount"].sum()
                     - t.loc[t["txn_type"] == "Withdrawal", "amount"].sum())
        assert abs(cells["ending_aum"].sum() - firm_end) < TOL, f"{y} ending_aum does not tie out"
        assert abs(cells["net_flows"].sum() - firm_flow) < TOL, f"{y} net_flows does not tie out"
        if y > first:  # the bridge must close
            gap = (cells["ending_aum_ly"] + cells["net_flows"] + cells["market_change"]
                   - cells["ending_aum"]).abs().max()
            assert gap < TOL, f"{y} bridge does not close"

    # External check: tie 2024 firm totals to the Power BI measure values.
    if 2024 in set(df["year"]):
        tot = df[df["year"] == 2024][list(PBI_2024)].sum()
        for col, ref in PBI_2024.items():
            assert abs(tot[col] - ref) < TOL, f"2024 {col} {tot[col]:,.2f} != Power BI {ref:,.2f}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=OUT_FILE, help="output CSV path")
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR,
                    help="folder with the Wildcat Capital Clean CSVs (default: ../hw06/Wildcat Capital Clean)")
    args = ap.parse_args()

    df, snap, txns = build(load(args.data_dir))
    check(df, snap, txns)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False, float_format="%.2f")
    print(f"Wrote {args.out} ({len(df)} rows)")

    by_year = df.groupby("year")[["ending_aum", "ending_aum_ly", "net_flows", "market_change"]].sum(min_count=1)
    print("\nFirm totals by year (sum of the 15 cells; a check, not a reportable 5-year total):")
    print(by_year.to_string(float_format=lambda v: f"{v:,.0f}", na_rep=""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
