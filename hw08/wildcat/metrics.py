"""KPI functions for the Wildcat Capital app (Assignment 8). No Streamlit code in this file.

Each KPI takes an already-filtered DataFrame and returns one number, mirroring the
Assignment 6 measures behind the Assignment 7 Power BI report. They accept either
table from wildcat/data.py:
  * the monthly table (build_monthly):      AUM column "ending_aum", client count "clients"
  * the client table  (client_snapshots):  AUM column "aum",        one row per client-month

Rules:
  * AUM, client counts and alpha are balances: read at the LAST month in the selection.
  * Flows and fees are summed. Net flows = Deposits - Withdrawals only.
  * Rates are recomputed from sums, never averaged.
  * "No value" is NaN, never 0: e.g. the first year (2020) has no prior year.
"""

import math

import pandas as pd

NAN = float("nan")

# Alpha Signal thresholds (Assignment 6 definition), applied to AUM-weighted alpha.
ALPHA_OUTPERFORM = 0.02   # alpha >= +2.00%  -> "Outperforming"
ALPHA_LAG = -0.02         # alpha <= -2.00%  -> "Lagging"; anything between -> "In line"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _aum_col(df):
    """Name of the AUM column: "ending_aum" in the monthly table, "aum" in the client table."""
    return "ending_aum" if "ending_aum" in df.columns else "aum"


def _last_month_rows(df):
    """Rows of the last month in df that has AUM above 0 (empty if there is none)."""
    col = _aum_col(df)
    with_aum = df[df[col] > 0]
    if with_aum.empty:
        return with_aum
    return df[df["month"] == with_aum["month"].max()]


def _div(num, den):
    """num / den, or NaN when either is missing or den is 0 (like DAX DIVIDE)."""
    if num is None or den is None or pd.isna(num) or pd.isna(den) or den == 0:
        return NAN
    return num / den


# ---------------------------------------------------------------------------
# KPIs from ICE 13
# ---------------------------------------------------------------------------

def ending_aum(df):
    """Ending AUM = AUM summed within the last month that has AUM (a balance: never summed across months); NaN if none."""
    rows = _last_month_rows(df)
    return rows[_aum_col(df)].sum() if not rows.empty else NAN


def total_fees(df):
    """Total fees = sum of fee dollars in df."""
    return df["fees"].sum()


def net_flows(df):
    """Net flows = sum of Deposits - Withdrawals in df (dividends, buys and sells excluded)."""
    return df["net_flows"].sum()


def effective_fee_rate_bps(df):
    """Effective fee rate (bps) = fees x 12 x 10,000 / fee_basis (monthly table only); NaN if fee_basis is 0."""
    return _div(df["fees"].sum() * 12 * 10_000, df["fee_basis"].sum())


# ---------------------------------------------------------------------------
# New KPIs (Assignment 6 measures)
# ---------------------------------------------------------------------------

def ending_clients(df):
    """Ending clients = number of clients in the last month that has AUM (a balance); NaN if none."""
    rows = _last_month_rows(df)
    if rows.empty:
        return NAN
    return rows["clients"].sum() if "clients" in rows.columns else rows["client_id"].nunique()


def avg_aum_per_client(df):
    """Avg AUM per client = Ending AUM / Ending clients."""
    return _div(ending_aum(df), ending_clients(df))


def fee_yield_bps(df):
    """Fee yield (bps) = fees x 12 x 10,000 / sum of monthly AUM in df (= 12 x average monthly AUM)."""
    return _div(df["fees"].sum() * 12 * 10_000, df[_aum_col(df)].sum())


def weighted_alpha(df):
    """AUM-weighted alpha = alpha_num / alpha_den at the last month (suspect returns excluded); NaN if none."""
    rows = _last_month_rows(df)
    if rows.empty:
        return NAN
    return _div(rows["alpha_num"].sum(), rows["alpha_den"].sum())


def alpha_signal(df_or_alpha):
    """Alpha signal = "Outperforming" if alpha >= +2%, "Lagging" if <= -2%, else "In line"; "n/a" if no alpha."""
    alpha = weighted_alpha(df_or_alpha) if isinstance(df_or_alpha, pd.DataFrame) else df_or_alpha
    if alpha is None or pd.isna(alpha):
        return "n/a"
    if alpha >= ALPHA_OUTPERFORM:
        return "Outperforming"
    if alpha <= ALPHA_LAG:
        return "Lagging"
    return "In line"


def growth_split(df, year):
    """Growth bridge for one year: Ending AUM, Ending AUM LY, AUM change, AUM YoY %, Net Flows, Market Change, Organic Growth.

    df holds ALL years (already filtered by tier/region) so last year can be read.
    Market Change = (Ending AUM - Ending AUM LY) - Net Flows.
    Organic Growth Rate = Net Flows / Ending AUM LY.
    The first year has no prior year: Ending AUM LY and everything built on it are NaN, not 0.
    """
    this_year = df[df["year"] == year]
    last_year = df[df["year"] == year - 1]
    end = ending_aum(this_year)
    end_ly = ending_aum(last_year)
    flows = net_flows(this_year)
    change = end - end_ly          # NaN when either balance is missing
    return {
        "ending_aum": end,
        "ending_aum_ly": end_ly,
        "aum_change": change,
        "aum_yoy": _div(change, end_ly),
        "net_flows": flows,
        "market_change": change - flows if not pd.isna(change) else NAN,
        "organic_growth": _div(flows, end_ly),
    }


# ---------------------------------------------------------------------------
# Helpers for the pages: tables built ONLY from the KPI functions above,
# so a page never recomputes a KPI itself.
# ---------------------------------------------------------------------------

def growth_by(df, year, column):
    """growth_split() for each value of column (e.g. client_tier, region), sorted by AUM change, largest first."""
    rows = []
    for value, group in df.groupby(column):
        rows.append({column: value, **growth_split(group, year)})
    table = pd.DataFrame(rows)
    return table.sort_values("aum_change", ascending=False).reset_index(drop=True)


def growth_by_year(df, years):
    """growth_split() for each year in years: one row per year."""
    return pd.DataFrame([{"year": y, **growth_split(df, y)} for y in years])


def aum_by_month(df):
    """Ending AUM per month, summed within each month only (a balance is never added across months)."""
    col = _aum_col(df)
    out = df.groupby("month", as_index=False)[col].sum().rename(columns={col: "ending_aum"})
    return out.sort_values("month").reset_index(drop=True)


def pct_change(current, previous):
    """% change = (current - previous) / |previous|; NaN when previous is missing or 0."""
    if previous is None or pd.isna(previous) or previous == 0 or current is None or pd.isna(current):
        return NAN
    return (current - previous) / abs(previous)


# ---------------------------------------------------------------------------
# Insight-title wording, so a page never states a share or a ranking that the
# numbers don't support (e.g. "-19% came from markets" or "drove the most (-$24M)").
# ---------------------------------------------------------------------------

def growth_source(market_change, net_flows):
    """Words for where a rise in AUM came from, correct when markets or flows were negative."""
    change = market_change + net_flows
    if pd.isna(change) or change <= 0:
        return "AUM fell"
    if market_change < 0:
        return f"all from net new money (markets subtracted {money(-market_change)})"
    if net_flows < 0:
        return f"all from markets (net outflows of {money(-net_flows)})"
    share = market_change / change
    if share >= 0.9:
        return "almost all of it from markets"
    if share >= 0.6:
        return "mostly from markets"
    if share >= 0.4:
        return "split between markets and new money"
    return "mostly from new money"


def bridge_title(g, label):
    """Insight title for the growth waterfall built from a growth_split() result."""
    change, market, flows = g["aum_change"], g["market_change"], g["net_flows"]
    if pd.isna(change):
        return f"{label}: no prior year to compare"
    if change > 0 and market >= 0 and flows >= 0:
        share = market / change
        return (f"{label}: {share:.0%} of the {money(change)} AUM gain came from markets, "
                f"{1 - share:.0%} from net new money")
    if change > 0 and market < 0:
        return (f"{label}: AUM rose {money(change)} as net new money ({money(flows)}) more than "
                f"offset a {money(-market)} market loss")
    if change > 0:
        return f"{label}: AUM rose {money(change)}: markets added {money(market)}, net outflows took {money(-flows)}"
    return (f"{label}: AUM fell {money(-change)}; market change was {money(market)} and "
            f"net flows {money(flows)}")


def split_title(table, column):
    """Insight title for a growth_by() table (largest AUM change first), worded correctly when values fall."""
    if table.empty or pd.isna(table.iloc[0]["aum_change"]):
        return ""
    noun = "tier" if column == "client_tier" else "region"
    top = table.iloc[0]
    if top["aum_change"] <= 0:
        return f"Every {noun} lost AUM; {top[column]} lost the least ({money(top['aum_change'])})"
    if column != "client_tier":
        return (f"{top[column]} added the most AUM ({money(top['aum_change'])}), "
                f"{growth_source(top['market_change'], top['net_flows'])}")
    title = f"{top[column]} drove the most dollars ({money(top['aum_change'])})"
    # A share of new money only makes sense where both parts are positive.
    clean = table[(table["aum_change"] > 0) & (table["net_flows"] >= 0) & (table["market_change"] >= 0)]
    if len(clean) > 1:
        shares = clean["net_flows"] / clean["aum_change"]
        lead = clean.loc[shares.idxmax()]
        title += f"; {lead[column]} gets the largest share from new money ({shares.max():.0%})"
    return title


# Advisor scorecard: an advisor is flagged when their fee yield is this far from the firm's.
FEE_GAP_FLAG_BPS = 3.0


def advisor_scorecard(df, year):
    """One row per advisor for year: Ending AUM, YoY %, clients, net flows, fee yield, gap vs firm (bps) and flag.

    df holds ALL years, already filtered by tier/region; "firm" means every advisor in df.
    Gap vs firm = advisor fee yield - firm fee yield (bps). Flag: "Above firm" if
    gap >= +FEE_GAP_FLAG_BPS, "Below firm" if gap <= -FEE_GAP_FLAG_BPS, else "In line".
    """
    firm_yield = fee_yield_bps(df[df["year"] == year])
    rows = []
    for (advisor_id, advisor, region), group in df.groupby(["advisor_id", "advisor", "region"]):
        this_year = group[group["year"] == year]
        if this_year.empty:
            continue
        growth = growth_split(group, year)
        fee_yield = fee_yield_bps(this_year)
        gap = fee_yield - firm_yield
        if pd.isna(gap):
            flag = "n/a"
        elif gap >= FEE_GAP_FLAG_BPS:
            flag = "Above firm"
        elif gap <= -FEE_GAP_FLAG_BPS:
            flag = "Below firm"
        else:
            flag = "In line"
        rows.append({
            "advisor_id": advisor_id, "advisor": advisor, "region": region,
            "ending_aum": growth["ending_aum"], "aum_yoy": growth["aum_yoy"],
            "clients": ending_clients(this_year), "net_flows": growth["net_flows"],
            "fee_yield_bps": fee_yield, "gap_vs_firm_bps": gap, "flag": flag,
        })
    columns = ["advisor_id", "advisor", "region", "ending_aum", "aum_yoy", "clients",
               "net_flows", "fee_yield_bps", "gap_vs_firm_bps", "flag"]
    table = pd.DataFrame(rows, columns=columns)
    return table.sort_values("ending_aum", ascending=False).reset_index(drop=True)


def client_summary(df, year):
    """One row per client for year (client table): Ending AUM at the selection's last month, AUM LY, YoY %, flows, fees, YTD return/benchmark/alpha at the client's own last snapshot, suspect flag.

    Ending AUM is a balance, so it is read at the selection's last month for every
    client: a client who left earlier in the year has a blank Ending AUM and a
    left_month, and the clients' Ending AUM adds up to ending_aum() of the same rows.
    The YTD return, benchmark and alpha are read at the client's own last snapshot.
    is_return_suspect = 1 if ANY snapshot in the year is suspect.
    """
    this_year = df[df["year"] == year]
    if this_year.empty:
        return pd.DataFrame()

    def balances_at_last_month(rows):
        """Each client's AUM in the selection's last month with AUM (a balance); clients who left earlier are absent."""
        rows = rows[rows["aum"] > 0]
        if rows.empty:
            return pd.Series(dtype=float)
        return rows[rows["month"] == rows["month"].max()].groupby("client_id")["aum"].sum()

    def at_own_last_snapshot(rows):
        """Each client's row at their own last snapshot with AUM (for YTD return, benchmark and alpha)."""
        rows = rows[rows["aum"] > 0]
        return rows.loc[rows.groupby("client_id")["month"].idxmax()].set_index("client_id")

    info_cols = ["client", "client_name", "client_tier", "risk_profile", "client_since",
                 "advisor_id", "advisor", "region", "benchmark", "benchmark_class"]
    info = this_year.groupby("client_id")[info_cols].first()
    own = at_own_last_snapshot(this_year)[["month", "return_ytd", "benchmark_return_ytd",
                                           "active_alpha_ytd", "is_return_suspect"]]
    own = own.rename(columns={"month": "last_month", "is_return_suspect": "last_return_suspect"})
    ending = balances_at_last_month(this_year).rename("ending_aum")
    ending_ly = balances_at_last_month(df[df["year"] == year - 1]).rename("ending_aum_ly")
    sums = this_year.groupby("client_id")[["net_flows", "fees"]].sum()
    suspect = this_year.groupby("client_id")["is_return_suspect"].max().fillna(0).astype(int)

    out = info.join(own).join(ending).join(ending_ly).join(sums).join(suspect)
    selection_end = this_year.loc[this_year["aum"] > 0, "month"].max()
    out["left_month"] = out["last_month"].where(out["last_month"] < selection_end)
    out["aum_yoy"] = [pct_change(c, p) for c, p in zip(out["ending_aum"], out["ending_aum_ly"])]
    return out.reset_index().sort_values("ending_aum", ascending=False, na_position="last").reset_index(drop=True)


def clients_ending_aum(summary):
    """Total Ending AUM of the clients in a client_summary() table (equals ending_aum() of the same rows)."""
    return summary["ending_aum"].sum(min_count=1) if len(summary) else NAN


def beat_benchmark(summary):
    """(clients whose YTD return beat their benchmark, clients with a usable return); suspect returns are left out of both."""
    usable = summary[summary["return_ytd"].notna() & (summary["is_return_suspect"] == 0)]
    return int((usable["return_ytd"] > usable["benchmark_return_ytd"]).sum()), len(usable)


def share_of(part, total):
    """part / total as a share (0.75 = 75%); NaN when total is 0 or missing."""
    return _div(part, total)


def top_clients(df, year, n=10):
    """The n clients with the largest Ending AUM in year (rows of client_summary); clients who left are not included."""
    summary = client_summary(df, year)
    if summary.empty:
        return summary
    return summary[summary["ending_aum"].notna()].head(n).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Advisor comparison (enhancement): any two rate measures, each advisor vs the firm.
# Only rates are offered, because a rate can be compared across books of different
# sizes; the firm line is the firm's own rate recomputed from sums, not an average
# of the advisors' rates.
# ---------------------------------------------------------------------------

COMPARISON_MEASURES = {
    "organic_growth": "Organic growth",
    "aum_yoy": "AUM YoY %",
    "fee_yield_bps": "Fee yield (bps)",
    "weighted_alpha": "AUM-weighted alpha",
}


def advisor_comparison(df, year):
    """One row per advisor for year: the scorecard plus organic growth and AUM-weighted alpha (df holds ALL years, filtered by tier/region)."""
    scorecard = advisor_scorecard(df, year)
    extra = []
    for advisor_id, group in df.groupby("advisor_id"):
        if advisor_id not in set(scorecard["advisor_id"]):
            continue
        extra.append({
            "advisor_id": advisor_id,
            "organic_growth": growth_split(group, year)["organic_growth"],
            "weighted_alpha": weighted_alpha(group[group["year"] == year]),
        })
    return scorecard.merge(pd.DataFrame(extra, columns=["advisor_id", "organic_growth", "weighted_alpha"]),
                           on="advisor_id", how="left")


def firm_reference(df, year):
    """The firm's own value of each comparison measure for year (recomputed from sums, not averaged over advisors)."""
    g = growth_split(df, year)
    this_year = df[df["year"] == year]
    return {
        "organic_growth": g["organic_growth"],
        "aum_yoy": g["aum_yoy"],
        "fee_yield_bps": fee_yield_bps(this_year),
        "weighted_alpha": weighted_alpha(this_year),
    }


def quadrant_counts(comparison, firm, x, y):
    """How many advisors are above/below the firm on measures x and y: dict with keys "both_above", "x_only", "y_only", "both_below", "n/a"."""
    counts = {"both_above": 0, "x_only": 0, "y_only": 0, "both_below": 0, "n/a": 0}
    for xv, yv in zip(comparison[x], comparison[y]):
        if pd.isna(xv) or pd.isna(yv) or pd.isna(firm[x]) or pd.isna(firm[y]):
            counts["n/a"] += 1
        elif xv >= firm[x] and yv >= firm[y]:
            counts["both_above"] += 1
        elif xv >= firm[x]:
            counts["x_only"] += 1
        elif yv >= firm[y]:
            counts["y_only"] += 1
        else:
            counts["both_below"] += 1
    return counts


# ---------------------------------------------------------------------------
# Formatting (display only; never used inside a calculation)
# ---------------------------------------------------------------------------

def _missing(x):
    """True when x has no value (None or NaN)."""
    return x is None or (isinstance(x, float) and math.isnan(x)) or pd.isna(x)


def money(x):
    """Dollar amount with the sign first: $12.73B, -$1.2M, $512K, $950; "n/a" when missing."""
    if _missing(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    x = abs(x)
    if x >= 1e9:
        return f"{sign}${x / 1e9:.2f}B"
    if x >= 1e6:
        return f"{sign}${x / 1e6:.1f}M"
    if x >= 1e3:
        return f"{sign}${x / 1e3:.0f}K"
    return f"{sign}${x:,.0f}"


def pct(x, decimals=2):
    """Percentage with the sign only when negative: 19.58%, -2.10%; "n/a" when missing."""
    return "n/a" if _missing(x) else f"{x * 100:.{decimals}f}%"


def bps(x):
    """Basis points with one decimal: 36.1 bps; "n/a" when missing."""
    return "n/a" if _missing(x) else f"{x:.1f} bps"
