"""
02_design_questions.py  –  pandas evidence for the HW06 design questions (a)–(d).

Run from the hw06 folder:  python scripts/02_design_questions.py
Reads only the Wildcat Capital Clean CSVs.
"""
from pathlib import Path
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "Wildcat Capital Clean"
clients = pd.read_csv(DATA / "dim_client.csv")
snap = pd.read_csv(DATA / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
fees = pd.read_csv(DATA / "fact_fees.csv", parse_dates=["fee_date"])
txns = pd.read_csv(DATA / "fact_transactions.csv", parse_dates=["txn_date"])
tier = clients[["client_id", "client_tier"]]
LAST = snap["snapshot_date"].max()


def money(x): return f"${x:,.2f}"
def pct(x): return f"{x:.2%}"
def wavg(d): return (d["aum"] * d["active_alpha_ytd"]).sum() / d["aum"].sum()


# (a) Ending AUM vs SUMX over clients ------------------------------------------
print("(a) Ending AUM vs SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] )")
ending = snap.loc[snap["snapshot_date"] == LAST, "aum"].sum()
own_last = snap[snap.groupby("client_id")["snapshot_date"].transform("max") == snap["snapshot_date"]]
sumx = own_last["aum"].sum()
gone = own_last[own_last["snapshot_date"] < LAST]
print(f"  Ending AUM (firm-wide last snapshot {LAST:%Y-%m-%d}): {money(ending)}")
print(f"  SUMX of each client's own last balance:            {money(sumx)}")
print(f"  Difference:                                        {money(sumx - ending)}")
print(f"  = last balances of {len(gone)} clients with no {LAST:%b %Y} snapshot: {money(gone['aum'].sum())}")
print(f"    year of their last snapshot: {gone['snapshot_date'].dt.year.value_counts().sort_index().to_dict()}")
print(f"    is_active for them: {clients[clients.client_id.isin(gone.client_id)].is_active.value_counts().to_dict()}")

# (b) Fee Yield vs Effective Fee Rate, 2024 -------------------------------------
print("\n(b) 2024 Fee Yield (bps) vs Effective Fee Rate (bps)")
s24 = snap[snap["snapshot_date"].dt.year == 2024].copy()
f24 = fees[fees["fee_date"].dt.year == 2024]
fee_total = f24["amount"].sum()
fee_yield = fee_total * 12 * 10_000 / s24["aum"].sum()
eff_rate = fee_total * 12 * 10_000 / f24["aum_basis"].sum()
print(f"  Fee Yield      = fees x 12 x 10,000 / snapshot AUM  = {fee_yield:.2f} bps")
print(f"  Effective Rate = fees x 12 x 10,000 / fee aum_basis = {eff_rate:.2f} bps")
print(f"  (AUM-weighted bps_charged = "
      f"{(f24.bps_charged * f24.aum_basis).sum() / f24.aum_basis.sum():.2f} bps)")
billed = f24[["client_id", "fee_date"]].drop_duplicates().assign(billed=True)
s24 = s24.merge(billed, left_on=["client_id", "snapshot_date"],
                right_on=["client_id", "fee_date"], how="left")
s24["billed"] = s24["billed"].notna()
s24 = s24.merge(tier, on="client_id")
unbilled = s24[~s24["billed"]]
print(f"  Snapshot client-months 2024: {len(s24):,}; with no fee row: {len(unbilled):,} "
      f"({len(unbilled) / len(s24):.1%})")
print(f"  AUM with a fee row: {money(s24.loc[s24.billed, 'aum'].sum())}  "
      f"(= fee aum_basis {money(f24['aum_basis'].sum())})")
print(f"  AUM with NO fee row: {money(unbilled['aum'].sum())} "
      f"({unbilled['aum'].sum() / s24['aum'].sum():.1%} of the denominator)")
print(f"  Check: {eff_rate:.2f} x billed share {s24.loc[s24.billed, 'aum'].sum() / s24['aum'].sum():.4f}"
      f" = {eff_rate * s24.loc[s24.billed, 'aum'].sum() / s24['aum'].sum():.2f} bps")
print(f"  Gaps spread across tiers: {unbilled.groupby('client_tier').size().to_dict()}, "
      f"clients affected: {unbilled.client_id.nunique()}")
print(f"  Gaps per month: {unbilled.snapshot_date.dt.month.value_counts().sort_index().to_dict()}")
amt_check = (f24["amount"] / (f24["aum_basis"] * f24["bps_charged"] / 120_000)).median()
print(f"  Billed rows themselves are consistent: median amount / (basis x bps / 12) = {amt_check:.4f}")

# (c) AUM-Weighted Alpha ---------------------------------------------------------
print(f"\n(c) Alpha at last snapshot {LAST:%Y-%m-%d}")
L = snap[snap["snapshot_date"] == LAST]
clean, sus = L[L.is_return_suspect == 0], L[L.is_return_suspect == 1]
print(f"  rows {len(L):,}: clean {len(clean):,}, suspect {len(sus):,}")
print(f"  AUM-weighted, suspects excluded (the measure): {pct(wavg(clean))}")
print(f"  Simple mean, same rows:                        {pct(clean.active_alpha_ytd.mean())}")
print(f"  AUM-weighted, suspects included:               {pct(wavg(L))}")
print(f"  Simple mean, suspects included:                {pct(L.active_alpha_ytd.mean())}")
print(f"  Suspect alpha range: {sus.active_alpha_ytd.min():.2%} to {sus.active_alpha_ytd.max():.2%}")
c24 = snap[(snap.snapshot_date.dt.year == 2024) & (snap.is_return_suspect == 0)]
print(f"  Wrong way – weighting all 12 months of 2024 YTD values: {pct(wavg(c24))}")
print("  Weighted YTD alpha by month 2024:",
      {m: f"{wavg(c24[c24.snapshot_date.dt.month == m]):.2%}" for m in range(1, 13)})

# (d) Organic growth vs AUM YoY by tier, 2024 -------------------------------------
print("\n(d) 2024 by client tier")
s = snap.merge(tier, on="client_id")
t = txns[txns.txn_date.dt.year == 2024].merge(tier, on="client_id")
end = s[s.snapshot_date == "2024-12-01"].groupby("client_tier")["aum"].sum()
ly = s[s.snapshot_date == "2023-12-01"].groupby("client_tier")["aum"].sum()
nf = (t[t.txn_type == "Deposit"].groupby("client_tier")["amount"].sum()
      - t[t.txn_type == "Withdrawal"].groupby("client_tier")["amount"].sum())
d = pd.DataFrame({"AUM LY": ly, "Ending AUM": end, "Net Flows": nf})
d.loc["Total"] = d.sum()
d["AUM change"] = d["Ending AUM"] - d["AUM LY"]
d["Other (market etc.)"] = d["AUM change"] - d["Net Flows"]
d["Organic %"] = d["Net Flows"] / d["AUM LY"]
d["YoY %"] = d["AUM change"] / d["AUM LY"]
d["Share of net flows"] = d["Net Flows"] / d.loc["Total", "Net Flows"]
d["Share of AUM"] = d["Ending AUM"] / d.loc["Total", "Ending AUM"]
fmt = {c: money for c in ["AUM LY", "Ending AUM", "Net Flows", "AUM change", "Other (market etc.)"]}
fmt.update({c: pct for c in ["Organic %", "YoY %", "Share of net flows", "Share of AUM"]})
print(d.apply(lambda col: col.map(fmt[col.name])).to_string())
n23 = s[s.snapshot_date == "2023-12-01"].groupby("client_tier").client_id.nunique().to_dict()
n24 = s[s.snapshot_date == "2024-12-01"].groupby("client_tier").client_id.nunique().to_dict()
print(f"  Clients Dec 2023: {n23}\n  Clients Dec 2024: {n24}")
print(f"  Clients with client_since in 2024: "
      f"{(pd.to_datetime(clients.client_since).dt.year == 2024).sum()}")
