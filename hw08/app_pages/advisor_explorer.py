"""Advisor Explorer — a scorecard for every advisor, then a drill into one advisor."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app_pages.common import (ACCENT, apply_sidebar, filter_caption, get_tables,
                              remembered_selectbox, selection, stop_if_empty, show_chart)
from wildcat import metrics as k

monthly, clients = get_tables()
year, tiers, regions = selection()

st.title("How is each advisor doing?")
filter_caption()

filtered = apply_sidebar(monthly)
this_year = filtered[filtered["year"] == year]
stop_if_empty(this_year)

firm_yield = k.fee_yield_bps(this_year)
scorecard = k.advisor_scorecard(filtered, year)
stop_if_empty(scorecard)

# --- Scorecard --------------------------------------------------------------------
flagged = scorecard[scorecard["flag"] != "In line"]
if flagged.empty:
    headline = f"All {len(scorecard)} advisors charge within ±{k.FEE_GAP_FLAG_BPS:.0f} bps of the firm's fee yield"
else:
    names = ", ".join(f"{r.advisor} ({r.gap_vs_firm_bps:+.1f})" for r in flagged.itertuples())
    headline = (f"{len(flagged)} of {len(scorecard)} advisors charge more than "
                f"±{k.FEE_GAP_FLAG_BPS:.0f} bps away from the firm's fee yield: {names}")
st.subheader("Advisor scorecard")
st.markdown(f"**{headline}**")
st.caption(f"Firm fee yield for this selection: {k.bps(firm_yield)}. Gap vs firm = advisor fee yield − "
           f"firm fee yield. Flag: ≥ +{k.FEE_GAP_FLAG_BPS:.0f} bps Above firm, ≤ −{k.FEE_GAP_FLAG_BPS:.0f} "
           "bps Below firm. Sorted by ending AUM.")

table = scorecard.copy()
table["ending_aum"] = table["ending_aum"] / 1e6     # display in $M
table["net_flows"] = table["net_flows"] / 1e6
table["aum_yoy"] = table["aum_yoy"] * 100
flag_icon = {"Above firm": "▲ Above firm", "Below firm": "▼ Below firm", "In line": "In line", "n/a": "n/a"}
table["flag"] = table["flag"].map(flag_icon)
st.dataframe(
    table, hide_index=True, width="stretch",
    column_order=["advisor", "region", "ending_aum", "aum_yoy", "clients", "net_flows",
                  "fee_yield_bps", "gap_vs_firm_bps", "flag"],
    column_config={
        "advisor": "Advisor",
        "region": "Region",
        "ending_aum": st.column_config.ProgressColumn(
            "Ending AUM ($M)", format="%.1f", min_value=0, max_value=float(table["ending_aum"].max())),
        "aum_yoy": st.column_config.NumberColumn("AUM YoY %", format="%+.1f%%"),
        "clients": st.column_config.NumberColumn("Clients", format="%d"),
        "net_flows": st.column_config.NumberColumn("Net Flows ($M)", format="%+.2f"),
        "fee_yield_bps": st.column_config.NumberColumn("Fee Yield (bps)", format="%.1f"),
        "gap_vs_firm_bps": st.column_config.NumberColumn("Gap vs firm (bps)", format="%+.1f"),
        "flag": "Flag",
    },
)
st.download_button("Download the scorecard (CSV)", scorecard.to_csv(index=False).encode("utf-8-sig"),
                   file_name=f"advisor_scorecard_{year}.csv", mime="text/csv")

# --- Compare advisors (enhancement) -----------------------------------------------------
# Pick any two rate measures; each dot is an advisor (size = Ending AUM), the dashed lines
# are the firm's own value. Clicking a dot opens that advisor in the drill-down below.
st.divider()
st.subheader("Compare advisors")
comparison = k.advisor_comparison(filtered, year)
firm = k.firm_reference(filtered, year)
measure_names = k.COMPARISON_MEASURES
pick_x, pick_y = st.columns(2)
x = pick_x.selectbox("Horizontal axis", list(measure_names), index=0, key="compare_x",
                     format_func=measure_names.get)
y = pick_y.selectbox("Vertical axis", list(measure_names), index=2, key="compare_y",
                     format_func=measure_names.get)


def axis_value(measure, series):
    """Display units for the chart: percentages x 100, basis points as they are."""
    return series if measure == "fee_yield_bps" else series * 100


def axis_text(measure, value):
    return k.bps(value) if measure == "fee_yield_bps" else k.pct(value)


plot = comparison.dropna(subset=[x, y])
if x == y:
    st.info("Pick two different measures to compare.")
elif plot.empty or pd.isna(firm[x]) or pd.isna(firm[y]):
    st.info(f"No comparison for {year}: these measures need a prior year or data for the selection.")
else:
    counts = k.quadrant_counts(comparison, firm, x, y)
    # Same default as the Advisor selectbox below (largest book first), so a dot is always blue.
    selected_id = st.session_state.get("advisor_id")
    if selected_id not in set(scorecard["advisor_id"]):
        selected_id = scorecard["advisor_id"].iloc[0]
    is_selected = plot["advisor_id"] == selected_id
    sizes = (plot["ending_aum"] / plot["ending_aum"].max()).clip(lower=0.05) ** 0.5 * 42
    hover = [f"{a} ({r})<br>{measure_names[x]}: {axis_text(x, xv)}<br>{measure_names[y]}: {axis_text(y, yv)}"
             f"<br>Ending AUM: {k.money(aum)}"
             for a, r, xv, yv, aum in zip(plot["advisor"], plot["region"], plot[x], plot[y], plot["ending_aum"])]
    fig = go.Figure(go.Scatter(
        x=axis_value(x, plot[x]), y=axis_value(y, plot[y]), mode="markers",
        marker=dict(size=sizes, color=[ACCENT if sel else "#9CA3AF" for sel in is_selected],
                    line=dict(color="white", width=1), opacity=0.85),
        customdata=plot["advisor_id"], hovertext=hover, hovertemplate="%{hovertext}<extra></extra>",
    ))
    # Firm lines, labeled INSIDE the plot area so the labels are never clipped.
    fig.add_vline(x=axis_value(x, firm[x]), line_dash="dash", line_color="#6B7280")
    fig.add_hline(y=axis_value(y, firm[y]), line_dash="dash", line_color="#6B7280")
    fig.add_annotation(x=axis_value(x, firm[x]), xref="x", y=1, yref="paper", yanchor="top",
                       xanchor="left", xshift=4, showarrow=False, text=f"Firm {axis_text(x, firm[x])}",
                       font=dict(size=12, color="#4B5563"), bgcolor="rgba(255,255,255,0.85)")
    fig.add_annotation(x=1, xref="paper", y=axis_value(y, firm[y]), yref="y", xanchor="right",
                       yanchor="bottom", yshift=2, showarrow=False, text=f"Firm {axis_text(y, firm[y])}",
                       font=dict(size=12, color="#4B5563"), bgcolor="rgba(255,255,255,0.85)")
    unit = lambda m: " bps" if m == "fee_yield_bps" else "%"
    fig.update_xaxes(title=measure_names[x], ticksuffix=unit(x), showgrid=True, gridcolor="#F0F2F5",
                     zeroline=False)
    fig.update_yaxes(title=measure_names[y], ticksuffix=unit(y), zeroline=False)
    in_words = {"organic_growth": "organic growth", "aum_yoy": "AUM growth",
                "fee_yield_bps": "fee yield", "weighted_alpha": "AUM-weighted alpha"}
    fig.update_layout(title=(f"{counts['both_above']} of {len(plot)} advisors are at or above the firm on both "
                             f"{in_words[x]} and {in_words[y]}; "
                             f"{counts['both_below']} are below on both"), showlegend=False)
    event = show_chart(fig, height=420, on_select="rerun", selection_mode="points", key="advisor_compare")
    st.caption("Each dot is an advisor, sized by ending AUM; the dashed lines are the firm's own value "
               "(recomputed from sums). The selected advisor is blue. Click a dot to open that advisor below.")
    points = event.selection.points if event and event.selection else []
    clicked = points[0].get("customdata") if points else None
    if isinstance(clicked, list):
        clicked = clicked[0]
    # Apply a click once, so a later change in the Advisor selectbox is not undone.
    if clicked is not None and clicked != st.session_state.get("_compare_click_applied"):
        st.session_state["advisor_id"] = int(clicked)
        st.session_state["_compare_click_applied"] = clicked
        st.rerun()
    st.session_state["_compare_click_applied"] = clicked

# --- Drill into one advisor ------------------------------------------------------------
st.divider()
names = dict(zip(scorecard["advisor_id"], scorecard["advisor"] + " — " + scorecard["region"]))
advisor_id = remembered_selectbox("Advisor", scorecard["advisor_id"], key="advisor_id",
                                  format_func=lambda a: names[a])
row = scorecard[scorecard["advisor_id"] == advisor_id].iloc[0]
adv_all = filtered[filtered["advisor_id"] == advisor_id]
adv_year = adv_all[adv_all["year"] == year]
g = k.growth_split(adv_all, year)

st.subheader(f"{row['advisor']} · {row['region']} · {year}")
a1, a2, a3, a4, a5 = st.columns(5)
a1.metric("Ending AUM", k.money(g["ending_aum"]),
          None if pd.isna(g["aum_yoy"]) else f"{k.pct(g['aum_yoy'])} vs {year - 1}", border=True)
a2.metric("Ending Clients", f"{k.ending_clients(adv_year):,.0f}", border=True)
a3.metric("Net Flows", k.money(g["net_flows"]), f"Organic growth {k.pct(g['organic_growth'])}",
          delta_color="off", delta_arrow="off", border=True)
a4.metric("Fee Yield", k.bps(row["fee_yield_bps"]), f"{row['gap_vs_firm_bps']:+.1f} bps vs firm",
          delta_color="off", delta_arrow="off", border=True)
alpha = k.weighted_alpha(adv_year)
a5.metric("AUM-Weighted Alpha", k.pct(alpha), k.alpha_signal(alpha), delta_color="off", delta_arrow="off", border=True)

left, right = st.columns(2)
with left:
    trend = k.aum_by_month(adv_all)
    first, last = trend.iloc[0], trend.iloc[-1]
    fig = go.Figure(go.Scatter(
        x=trend["month"], y=trend["ending_aum"], mode="lines", line=dict(color=ACCENT, width=2.5),
        customdata=trend["ending_aum"].map(k.money), hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>",
    ))
    fig.add_vrect(x0=f"{year}-01-01", x1=f"{year}-12-31", fillcolor=ACCENT, opacity=0.06, line_width=0)
    fig.update_layout(title=f"{row['advisor']}'s book grew from {k.money(first['ending_aum'])} "
                            f"({first['month']:%b %Y}) to {k.money(last['ending_aum'])} ({last['month']:%b %Y})")
    fig.update_yaxes(rangemode="tozero", tickprefix="$")
    show_chart(fig)

with right:
    adv_clients = apply_sidebar(clients)
    top10 = k.top_clients(adv_clients[adv_clients["advisor_id"] == advisor_id], year)
    stop_if_empty(top10, "This advisor has no clients in the selection.")
    share = k.share_of(k.clients_ending_aum(top10), g["ending_aum"])
    st.markdown(f"**Top 10 clients by ending AUM — {share:.0%} of {row['advisor']}'s book**")
    t = top10[["client_id", "client", "client_tier", "ending_aum", "aum_yoy", "net_flows"]].copy()
    t["ending_aum"] = t["ending_aum"] / 1e6     # display in $M
    t["net_flows"] = t["net_flows"] / 1e3       # display in $K
    t["aum_yoy"] = t["aum_yoy"] * 100
    event = st.dataframe(
        t, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row",
        key="advisor_top10",
        column_order=["client", "client_tier", "ending_aum", "aum_yoy", "net_flows"],
        column_config={
            "client": "Client",
            "client_tier": "Tier",
            "ending_aum": st.column_config.ProgressColumn(
                "Ending AUM ($M)", format="%.1f", min_value=0, max_value=float(t["ending_aum"].max())),
            "aum_yoy": st.column_config.NumberColumn("AUM YoY %", format="%+.1f%%"),
            "net_flows": st.column_config.NumberColumn("Net Flows ($K)", format="%+.0f"),
        },
    )
    st.caption("Select a row to open the client in the Client Explorer.")
    if event and event.selection.rows:
        st.session_state["client_id"] = int(t.iloc[event.selection.rows[0]]["client_id"])
        st.session_state["client_advisor"] = advisor_id
        st.switch_page("app_pages/client_explorer.py")
