"""Growth Overview — the Assignment 7 Power BI report rebuilt in Streamlit.

Top: Page 1 "Growth Drivers" (cards, waterfall, by-year split, tier and region splits, AUM trend).
Bottom: Page 2 "Segment Detail" (one client tier: cards, monthly AUM, top 10 clients).
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app_pages.common import (ACCENT, DOWN, LIGHT, NEUTRAL, TIER_ORDER, apply_sidebar,
                              filter_caption, get_tables, remembered_selectbox, selection,
                              stop_if_empty, show_chart)
from wildcat import metrics as k

monthly, clients = get_tables()
year, tiers, regions = selection()

st.title("Where did AUM growth come from?")
filter_caption()

filtered = apply_sidebar(monthly)                 # selected tiers + regions, ALL years
this_year = filtered[filtered["year"] == year]
stop_if_empty(this_year)

g = k.growth_split(filtered, year)
has_prior = not filtered[filtered["year"] == year - 1].empty

# --- KPI cards (Power BI cards K1-K4) ------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Ending AUM", k.money(g["ending_aum"]),
          None if not has_prior else f"{k.pct(g['aum_yoy'])} vs {year - 1}", border=True)
c2.metric("Net Flows", k.money(g["net_flows"]), border=True,
          help="Deposits − Withdrawals in the year.")
c3.metric("Market Change", k.money(g["market_change"]), border=True,
          help="(Ending AUM − Ending AUM last year) − Net Flows. See the caveat below.")
c4.metric("Organic Growth Rate", k.pct(g["organic_growth"]), border=True,
          help="Net Flows ÷ Ending AUM last year.")

if not has_prior:
    st.info(f"{year} is the first year in the data: there is no prior year, so the growth "
            "split (Ending AUM last year, Market Change, YoY, Organic Growth) is n/a.")


def split_bar(table, column, title):
    """Horizontal stacked bar (Net Flows + Market Change) per tier or region, largest change on top."""
    table = table.iloc[::-1]  # Plotly draws the first row at the bottom
    fig = go.Figure()
    fig.add_bar(y=table[column], x=table["net_flows"], name="Net Flows", orientation="h",
                marker_color=NEUTRAL, customdata=table["net_flows"].map(k.money),
                hovertemplate="%{y} net flows: %{customdata}<extra></extra>")
    fig.add_bar(y=table[column], x=table["market_change"], name="Market Change", orientation="h",
                marker_color=ACCENT, customdata=table["market_change"].map(k.money),
                hovertemplate="%{y} market change: %{customdata}<extra></extra>")
    # Total AUM change printed at the end of each bar (the Power BI total label).
    fig.add_scatter(y=table[column], x=table[["net_flows", "market_change"]].clip(lower=0).sum(axis=1),
                    mode="text", text=table["aum_change"].map(k.money), textposition="middle right",
                    showlegend=False, hoverinfo="skip")
    fig.update_layout(barmode="relative", title=title)
    # Leave room at the right for the total labels, and at the left for negative bars (e.g. 2022).
    right = table[["net_flows", "market_change"]].clip(lower=0).sum(axis=1).max()
    left = min(table[["net_flows", "market_change"]].clip(upper=0).sum(axis=1).min(), 0)
    fig.update_xaxes(tickprefix="$", zeroline=True, zerolinecolor="#9CA3AF",
                     range=[left * 1.1, right * 1.22])
    return fig


if has_prior:
    # --- Waterfall (V1) + by-year split (V2) --------------------------------------
    left, right = st.columns(2)
    with left:
        title = k.bridge_title(g, year)
        steps = [f"Ending AUM {year - 1}", "Net Flows", "Market Change", f"Ending AUM {year}"]
        values = [g["ending_aum_ly"], g["net_flows"], g["market_change"], g["ending_aum"]]
        fig = go.Figure(go.Waterfall(
            x=steps, y=values, measure=["absolute", "relative", "relative", "total"],
            text=[k.money(v) for v in values], textposition="outside",
            increasing=dict(marker=dict(color=ACCENT)), decreasing=dict(marker=dict(color=DOWN)),
            totals=dict(marker=dict(color=LIGHT)), connector=dict(line=dict(color="#D1D5DB")),
            hovertemplate="%{x}: %{text}<extra></extra>",
        ))
        fig.update_layout(title=title, showlegend=False)
        fig.update_yaxes(rangemode="tozero", tickprefix="$")
        show_chart(fig)

    with right:
        years = [y for y in sorted(filtered["year"].unique()) if y - 1 in set(filtered["year"])]
        by_year = k.growth_by_year(filtered, years)
        title = (f"Net new money stayed between {k.money(by_year['net_flows'].min())} and "
                 f"{k.money(by_year['net_flows'].max())} a year; markets swung from "
                 f"{k.money(by_year['market_change'].min())} to {k.money(by_year['market_change'].max())}")
        fig = go.Figure()
        fig.add_bar(x=by_year["year"].astype(str), y=by_year["net_flows"], name="Net Flows",
                    marker_color=NEUTRAL, customdata=by_year["net_flows"].map(k.money),
                    hovertemplate="%{x} net flows: %{customdata}<extra></extra>")
        fig.add_bar(x=by_year["year"].astype(str), y=by_year["market_change"], name="Market Change",
                    marker_color=ACCENT, customdata=by_year["market_change"].map(k.money),
                    hovertemplate="%{x} market change: %{customdata}<extra></extra>")
        fig.update_layout(barmode="relative", title=title)
        fig.update_yaxes(tickprefix="$", zeroline=True, zerolinecolor="#9CA3AF")
        show_chart(fig)
        st.caption("Context chart: shows every year with a prior year, whatever year is selected "
                   "(as in the Power BI report). It follows the tier and region filters.")

    # --- Split by client tier (V3) and region (V7) ---------------------------------
    by_tier = k.growth_by(filtered, year, "client_tier")
    by_region = k.growth_by(filtered, year, "region")
    left, right = st.columns(2)
    with left:
        title = k.split_title(by_tier, "client_tier")
        event = show_chart(split_bar(by_tier, "client_tier", title), height=300,
                           on_select="rerun", selection_mode="points", key="tier_bar")
        st.caption("Click a tier to open its segment detail below.")
        points = event.selection.points if event and event.selection else []
        clicked = points[0]["y"] if points else None
        # Apply a click once: the selection stays on the chart across reruns, and
        # re-applying it would undo a later change in the segment selectbox.
        if clicked and clicked != st.session_state.get("_tier_click_applied"):
            st.session_state["segment_tier"] = clicked
        st.session_state["_tier_click_applied"] = clicked
    with right:
        title = k.split_title(by_region, "region")
        show_chart(split_bar(by_region, "region", title), height=300)

    split_csv = pd.concat([
        by_tier.rename(columns={"client_tier": "segment"}).assign(split="client_tier"),
        by_region.rename(columns={"region": "segment"}).assign(split="region"),
    ])
    st.download_button("Download the tier and region split (CSV)",
                       split_csv.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"growth_split_{year}.csv", mime="text/csv")

# --- AUM trend --------------------------------------------------------------------
trend = k.aum_by_month(filtered)
peak = trend.loc[trend["ending_aum"].idxmax()]
first = trend.iloc[0]
fig = go.Figure(go.Scatter(
    x=trend["month"], y=trend["ending_aum"], mode="lines", line=dict(color=ACCENT, width=2.5),
    customdata=trend["ending_aum"].map(k.money), hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>",
))
fig.add_vrect(x0=f"{year}-01-01", x1=f"{year}-12-31", fillcolor=ACCENT, opacity=0.06, line_width=0)
fig.update_layout(title=f"AUM grew from {k.money(first['ending_aum'])} ({first['month']:%b %Y}) to a peak of "
                        f"{k.money(peak['ending_aum'])} ({peak['month']:%b %Y}); {year} is shaded")
fig.update_yaxes(rangemode="tozero", tickprefix="$")
show_chart(fig, height=320)

st.caption(
    "**Market Change caveat:** Market Change is the part of the year's AUM change not explained "
    "by net new money. It includes investment performance plus fees and other cash effects, and the "
    "AUM of clients who left without a recorded withdrawal (about \\$354M in 2023: 162 clients held "
    "\\$358.7M at their last snapshot but had \\$4.8M of net flows that year), so it is not a pure "
    "market return. AUM snapshots are dated the 1st of each month, so December "
    "flows fall after the last snapshot."
)

# =================================================================================
# Segment detail (Assignment 7 Page 2, the drill-through page)
# =================================================================================
st.divider()
tier_options = [t for t in TIER_ORDER if t in tiers]
# Open on the largest tier (UHNW with all filters), as the Power BI drill-through screenshot does.
if st.session_state.get("segment_tier") not in tier_options:
    st.session_state["segment_tier"] = max(
        tier_options, key=lambda t: k.ending_aum(this_year[this_year["client_tier"] == t]))
segment = remembered_selectbox("Segment detail — client tier", tier_options, key="segment_tier")
seg_monthly = filtered[filtered["client_tier"] == segment]
seg_year = seg_monthly[seg_monthly["year"] == year]
stop_if_empty(seg_year, f"No {segment} data for {year} in the selected regions.")

seg_clients = k.ending_clients(seg_year)
region_text = "" if set(regions) == set(monthly["region"].unique()) else " · " + ", ".join(regions)
st.subheader(f"{segment} · {year}{region_text} · {seg_clients:,.0f} clients")

alpha = k.weighted_alpha(seg_year)
s1, s2, s3, s4, s5 = st.columns(5)
s1.metric("Ending AUM", k.money(k.ending_aum(seg_year)), border=True)
s2.metric("Ending Clients", f"{seg_clients:,.0f}", border=True)
s3.metric("Avg AUM per Client", k.money(k.avg_aum_per_client(seg_year)), border=True)
s4.metric("Fee Yield", k.bps(k.fee_yield_bps(seg_year)), border=True,
          help="Fees × 12 × 10,000 ÷ sum of monthly AUM.")
s5.metric("AUM-Weighted Alpha", k.pct(alpha), border=True,
          help="At the last month, suspect returns excluded. ±2% thresholds.")
s5.caption(f"Alpha Signal: **{k.alpha_signal(alpha)}**")

left, right = st.columns([1, 1.35])
with left:
    seg_trend = k.aum_by_month(seg_year)
    start, end = seg_trend.iloc[0], seg_trend.iloc[-1]
    change = k.pct_change(end["ending_aum"], start["ending_aum"])
    fig = go.Figure(go.Scatter(
        x=seg_trend["month"], y=seg_trend["ending_aum"], mode="lines+markers",
        line=dict(color=ACCENT, width=2.5), customdata=seg_trend["ending_aum"].map(k.money),
        hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>",
    ))
    fig.update_layout(title=f"{segment} AUM went from {k.money(start['ending_aum'])} to "
                            f"{k.money(end['ending_aum'])} ({k.pct(change, 1)}) between "
                            f"{start['month']:%b} and {end['month']:%b %Y}")
    fig.update_yaxes(rangemode="tozero", tickprefix="$")
    show_chart(fig)

with right:
    seg_client_rows = apply_sidebar(clients)
    top10 = k.top_clients(seg_client_rows[seg_client_rows["client_tier"] == segment], year)
    st.markdown(f"**Top 10 {segment} clients by ending AUM — they hold "
                f"{k.share_of(k.clients_ending_aum(top10), k.ending_aum(seg_year)):.0%} of the tier**")
    table = top10[["client_id", "client", "advisor", "ending_aum", "aum_yoy"]].copy()
    table["ending_aum"] = table["ending_aum"] / 1e6        # display in $M
    table["aum_yoy"] = table["aum_yoy"] * 100
    event = st.dataframe(
        table, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row",
        key="top10_table",
        column_order=["client", "advisor", "ending_aum", "aum_yoy"],
        column_config={
            "client": "Client",
            "advisor": "Advisor",
            "ending_aum": st.column_config.ProgressColumn(
                "Ending AUM ($M)", format="%.1f", min_value=0, max_value=float(table["ending_aum"].max())),
            "aum_yoy": st.column_config.NumberColumn("AUM YoY %", format="%+.1f%%"),
        },
    )
    st.caption("Select a row to open the client in the Client Explorer.")
    if event and event.selection.rows:
        st.session_state["client_id"] = int(table.iloc[event.selection.rows[0]]["client_id"])
        st.switch_page("app_pages/client_explorer.py")
    st.download_button("Download top 10 (CSV)", top10.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"top10_{segment}_{year}.csv", mime="text/csv")
