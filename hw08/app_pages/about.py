"""About — KPI definitions, data limitations and the audited AI-assisted summary."""

import inspect
from pathlib import Path

import streamlit as st

from app_pages.common import filter_caption
from wildcat import metrics as k

st.title("About this app")
filter_caption("The sidebar filters don't change anything on this page")
st.markdown(
    "One app for the managing director's request: *see how the firm, each advisor and each client "
    "is doing — and trust the numbers.* It rebuilds the Assignment 7 Power BI report "
    "(Growth Overview) and adds an Advisor Explorer and a Client Explorer. Every number comes from "
    "`wildcat/metrics.py`, and `tests/test_metrics.py` checks those functions against the values "
    "verified in Assignments 6 and 7."
)

# --- KPI definitions: read from the docstrings, so the page can't drift from the code ----
st.subheader("KPI definitions")
KPIS = [
    ("Ending AUM", k.ending_aum, "Balance"),
    ("Ending Clients", k.ending_clients, "Balance"),
    ("Avg AUM per Client", k.avg_aum_per_client, "Rate"),
    ("Net Flows", k.net_flows, "Flow"),
    ("Total Fees", k.total_fees, "Flow"),
    ("Fee Yield (bps)", k.fee_yield_bps, "Rate"),
    ("Growth split: Ending AUM LY, Market Change, AUM YoY %, Organic Growth", k.growth_split, "Flow / Rate"),
    ("AUM-Weighted Alpha", k.weighted_alpha, "Balance (YTD)"),
    ("Alpha Signal", k.alpha_signal, "Label"),
    ("Gap vs firm (Advisor Explorer)", k.advisor_scorecard, "Rate"),
]
# advisor_scorecard's first docstring line describes the table, so its KPI gets an explicit definition.
OVERRIDES = {"Gap vs firm (Advisor Explorer)":
             f"Gap vs firm (bps) = advisor fee yield − firm fee yield; flagged at ±{k.FEE_GAP_FLAG_BPS:.0f} bps."}
definition_rows = "\n".join(
    f"| {name} | {kind} | {OVERRIDES.get(name, inspect.getdoc(fn).splitlines()[0]).replace('|', '/')} "
    f"| `metrics.{fn.__name__}` |"
    for name, fn, kind in KPIS)
st.markdown("| KPI | Type | Definition | Function |\n|---|---|---|---|\n" + definition_rows)
st.markdown(
    "- **Balances** (AUM, clients, YTD returns and alpha) are read at the last month of the selection "
    "and never added across months. **Flows** (net flows, fees) are summed. **Rates** are recomputed "
    "from the sums, never averaged.\n"
    "- **Net Flows** count Deposits − Withdrawals only. Dividends, buys and sells are not new money.\n"
    f"- **Alpha Signal:** ≥ +{k.ALPHA_OUTPERFORM:.0%} Outperforming, ≤ {k.ALPHA_LAG:.0%} Lagging, "
    "otherwise In line.\n"
    f"- **Advisor flag:** fee yield ≥ {k.FEE_GAP_FLAG_BPS:.0f} bps above the firm is *Above firm*, "
    f"≥ {k.FEE_GAP_FLAG_BPS:.0f} bps below is *Below firm*. The \"firm\" is every advisor in the "
    "current tier and region filters.\n"
    "- **Region** follows the advisor on each transaction, fee and snapshot row, as in the Power BI model."
)

st.subheader("Data limitations")
st.markdown(
    "- **Synthetic data.** Wildcat Capital is a fictional firm; the numbers are realistic in shape "
    "but describe no real clients.\n"
    "- **Market Change is a residual.** It is the AUM change not explained by net flows, so it includes "
    "investment performance plus fees and other cash effects, and the AUM of clients who left without "
    "a recorded withdrawal (in 2023, 162 clients held \\$358.7M at their last snapshot but had only \\$4.8M "
    "of net flows, so about \\$354M of departures sits inside Market Change). It is not a pure market return.\n"
    "- **Snapshots are monthly, dated the 1st.** Year-end AUM is the December 1 snapshot, so December's "
    "flows fall after it. 2020 is the first year, so it has no Market Change, YoY or Organic Growth.\n"
    "- **Suspect returns.** Snapshot rows flagged `is_return_suspect` are excluded from AUM-Weighted "
    "Alpha everywhere, and the Client Explorer can hide clients that have any. Their AUM still counts.\n"
    "- **Current tier only.** Each client has one tier in `dim_client`; a client who changed tier is "
    "reported under today's tier for every year.\n"
    "- **Advisor AUM targets are not shown.** `dim_advisor.aum_target_mm` puts every advisor at "
    "1.6×–13× target in 2024, so it doesn't fit the AUM data.\n"
    "- **Post-departure flows.** 516 deposits and withdrawals (\\$1.56M net, all in 2023) are flagged "
    "`is_post_departure_txn = 1`: recorded after the client left. They count in Net Flows, as in the "
    "Power BI model, so the firm totals reconcile; such clients have no AUM snapshot in those months.\n"
    "- **Clients who left.** Ending AUM is read at the year's last month, so a client who left mid-year "
    "shows a blank Ending AUM and a *Left* month in the Client Explorer, and is left out of top-10 tables."
)

st.subheader("AI-assisted summary (audited)")
# Static text (no live API call): read from claude/audited_summary.md, between the app markers.
SUMMARY_FILE = Path(__file__).resolve().parent.parent / "claude" / "audited_summary.md"
summary = SUMMARY_FILE.read_text(encoding="utf-8")
if "<!-- app:start -->" not in summary or "<!-- app:end -->" not in summary:
    st.warning("The audited summary couldn't be shown: `claude/audited_summary.md` needs the "
               "`<!-- app:start -->` and `<!-- app:end -->` markers around the summary and audit table.")
    st.stop()
summary = summary.split("<!-- app:start -->")[1].split("<!-- app:end -->")[0].strip()
st.info("**AI-assisted and audited.** Drafted by Claude from my verified 2024 numbers, then edited by me. "
        "Every number below is traced in the audit table to a `metrics.py` function and to a test or a "
        "reconciliation row. The prompt, Claude's draft and my edits are in `claude/audited_summary.md`.")
st.markdown(summary.replace("$", "\\$"))
