"""Data layer for the Wildcat Capital Streamlit app (Assignment 8).

Loads the Wildcat Capital Clean CSVs and builds the two tables the pages use:
  * build_monthly()     month x client_tier x advisor_id (4,500 rows), for the KPI cards
  * client_snapshots()  client x month, for the Client Explorer and the client tables

No Streamlit code here: streamlit_app.py wraps these functions in @st.cache_data,
so the raw facts are read once per session, not on every click.

Business rules (unchanged from ICE 13):
  * AUM is a balance: summed across clients/advisors within ONE month, never across months.
  * Flows (net flows) and fees are summed.
  * Net flows = Deposits - Withdrawals only (dividends, buys, sells are not flows).
  * Tier comes from dim_client; region comes from the FACT row's advisor_id (as in Power BI).
"""

from pathlib import Path

import pandas as pd

# data.py lives in hw08/wildcat/, so the CSVs are one folder up: hw08/data/wildcat/.
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

# The six files the app uses, and which columns in each are dates.
TABLE_DATE_COLUMNS = {
    "dim_client": ["client_since"],
    "dim_advisor": [],
    "dim_benchmark": [],
    "fact_portfolio_snapshot": ["snapshot_date"],
    "fact_fees": ["fee_date"],
    "fact_transactions": ["txn_date"],
}

KEYS = ["month", "client_tier", "advisor_id"]


def load_tables(data_dir=DATA_DIR):
    """Read the six CSVs into a dict keyed by file name without ".csv" (e.g. tables["fact_fees"])."""
    tables = {}
    for name, date_cols in TABLE_DATE_COLUMNS.items():
        tables[name] = pd.read_csv(Path(data_dir) / f"{name}.csv", parse_dates=date_cols)

    # Display names, e.g. "Danielle Johnson".
    advisors = tables["dim_advisor"]
    advisors["advisor"] = advisors["first_name"] + " " + advisors["last_name"]
    clients = tables["dim_client"]
    clients["client_name"] = clients["first_name"] + " " + clients["last_name"]
    # Client label with the id, so two clients with the same name never merge (as in Assignment 7).
    clients["client"] = clients["client_name"] + " (#" + clients["client_id"].astype(str) + ")"
    return tables


def _flows(tables):
    """Deposit and Withdrawal rows only, with a signed amount and the first day of their month."""
    txn = tables["fact_transactions"]
    txn = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    txn["month"] = txn["txn_date"].dt.to_period("M").dt.to_timestamp()
    txn["signed_amount"] = txn["amount"].where(txn["txn_type"] == "Deposit", -txn["amount"])
    return txn


def build_monthly(tables):
    """One row per month x client_tier x advisor_id (4,500 rows for 2020-2024).

    Columns: month, year, client_tier, advisor_id, advisor, region,
    ending_aum, clients, fees, fee_basis, net_flows, alpha_num, alpha_den.

    alpha_num = sum of aum x active_alpha_ytd and alpha_den = sum of aum, both over
    snapshot rows with is_return_suspect = 0 only; metrics.weighted_alpha() divides
    them at the last month. ending_aum and the alpha parts are balances: summed
    within a month here, never across months.
    """
    client_tier = tables["dim_client"][["client_id", "client_tier"]]

    # a. Snapshots -> ending AUM, clients, and the two alpha parts per group.
    snap = tables["fact_portfolio_snapshot"].merge(client_tier, on="client_id", how="left")
    snap["month"] = snap["snapshot_date"]
    clean = snap["is_return_suspect"] == 0
    snap["alpha_num"] = (snap["aum"] * snap["active_alpha_ytd"]).where(clean, 0.0)
    snap["alpha_den"] = snap["aum"].where(clean, 0.0)
    snap_monthly = snap.groupby(KEYS, as_index=False).agg(
        ending_aum=("aum", "sum"),
        clients=("client_id", "nunique"),
        alpha_num=("alpha_num", "sum"),
        alpha_den=("alpha_den", "sum"),
    )

    # b. Fees -> total fees and the AUM they were charged on.
    fees = tables["fact_fees"].merge(client_tier, on="client_id", how="left")
    fees["month"] = fees["fee_date"]
    fee_monthly = fees.groupby(KEYS, as_index=False).agg(
        fees=("amount", "sum"),
        fee_basis=("aum_basis", "sum"),
    )

    # c. Transactions -> net flows (deposits minus withdrawals).
    txn = _flows(tables).merge(client_tier, on="client_id", how="left")
    flow_monthly = txn.groupby(KEYS, as_index=False).agg(net_flows=("signed_amount", "sum"))

    # d. Combine a, b and c; keep every row that appears in any of them.
    monthly = (
        snap_monthly
        .merge(fee_monthly, on=KEYS, how="outer")
        .merge(flow_monthly, on=KEYS, how="outer")
    )
    number_cols = ["ending_aum", "clients", "fees", "fee_basis", "net_flows", "alpha_num", "alpha_den"]
    monthly[number_cols] = monthly[number_cols].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)

    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    monthly = monthly.merge(advisors, on="advisor_id", how="left")
    monthly["year"] = monthly["month"].dt.year

    columns = [
        "month", "year", "client_tier", "advisor_id", "advisor", "region",
        "ending_aum", "clients", "fees", "fee_basis", "net_flows", "alpha_num", "alpha_den",
    ]
    return monthly[columns].sort_values(KEYS).reset_index(drop=True)


def client_snapshots(tables):
    """One row per client x month, with the client's name, tier, risk profile, advisor, region and benchmark.

    Columns: month, year, client_id, client, client_name, client_tier, risk_profile,
    client_since, advisor_id, advisor, region, benchmark, benchmark_class,
    aum, return_ytd, benchmark_return_ytd, active_alpha_ytd, is_return_suspect,
    fees, net_flows, plus alpha_num and alpha_den (same rule as build_monthly).

    Months where a client has fees or flows but no snapshot are kept (aum is
    blank there), so the client's net flows add up to the firm total. aum and
    the *_ytd columns are balances: read them at the last month, never sum them.
    """
    # The CSV's own integer year/month columns are dropped; month becomes the snapshot date.
    snap = (tables["fact_portfolio_snapshot"].drop(columns=["year", "month"])
            .rename(columns={"snapshot_date": "month"}))
    clean = snap["is_return_suspect"] == 0
    snap["alpha_num"] = (snap["aum"] * snap["active_alpha_ytd"]).where(clean, 0.0)
    snap["alpha_den"] = snap["aum"].where(clean, 0.0)
    snap = snap[[
        "client_id", "month", "benchmark_id", "aum", "return_ytd", "benchmark_return_ytd",
        "active_alpha_ytd", "is_return_suspect", "alpha_num", "alpha_den",
    ]]

    fees = (tables["fact_fees"].rename(columns={"fee_date": "month"})
            .groupby(["client_id", "month"], as_index=False)["amount"].sum()
            .rename(columns={"amount": "fees"}))
    flows = (_flows(tables).groupby(["client_id", "month"], as_index=False)["signed_amount"].sum()
             .rename(columns={"signed_amount": "net_flows"}))

    rows = (snap.merge(fees, on=["client_id", "month"], how="outer")
                .merge(flows, on=["client_id", "month"], how="outer"))
    rows[["fees", "net_flows", "alpha_num", "alpha_den"]] = (
        rows[["fees", "net_flows", "alpha_num", "alpha_den"]].fillna(0))

    # Each client has exactly one benchmark; fill it into months without a snapshot.
    bench_of_client = snap.groupby("client_id")["benchmark_id"].first()
    rows["benchmark_id"] = rows["client_id"].map(bench_of_client)
    bench = tables["dim_benchmark"].rename(columns={"name": "benchmark", "asset_class": "benchmark_class"})
    rows = rows.merge(bench[["benchmark_id", "benchmark", "benchmark_class"]], on="benchmark_id", how="left")

    clients = tables["dim_client"][[
        "client_id", "client", "client_name", "client_tier", "risk_profile", "client_since", "advisor_id",
    ]]
    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    # The fact advisor_id always equals dim_client.advisor_id in this data (checked in Assignment 7),
    # so the client's advisor also covers months that only have fees or flows.
    rows = rows.merge(clients, on="client_id", how="left").merge(advisors, on="advisor_id", how="left")
    rows["year"] = rows["month"].dt.year

    columns = [
        "month", "year", "client_id", "client", "client_name", "client_tier", "risk_profile",
        "client_since", "advisor_id", "advisor", "region", "benchmark", "benchmark_class",
        "aum", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect",
        "fees", "net_flows", "alpha_num", "alpha_den",
    ]
    return rows[columns].sort_values(["client_id", "month"]).reset_index(drop=True)
