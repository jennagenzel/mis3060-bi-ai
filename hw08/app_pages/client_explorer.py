"""Client Explorer — filter the client list, download it, and open one client's detail."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app_pages.common import (ACCENT, NEUTRAL, apply_sidebar, filter_caption, get_tables,
                              remembered_selectbox, selection, stop_if_empty, show_chart)
from wildcat import metrics as k

monthly, clients = get_tables()
year, tiers, regions = selection()

st.title("How is each client doing?")

in_sidebar = apply_sidebar(clients)                    # sidebar tiers + regions, all years
summary = k.client_summary(in_sidebar, year)            # one row per client for the year
stop_if_empty(summary)

# --- Page filters ----------------------------------------------------------------------
ALL = 0
AUM_STEPS = [0, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 25, 50, 100]   # $M; client AUM runs from $1K to ~$82M
advisor_names = dict(summary[["advisor_id", "advisor"]].drop_duplicates().sort_values("advisor").values)
risk_options = sorted(summary["risk_profile"].dropna().unique())

f1, f2, f3, f4 = st.columns([1.1, 1.5, 1.5, 1.3])
with f1:
    advisor_id = remembered_selectbox("Advisor", [ALL] + list(advisor_names), key="client_advisor",
                                      format_func=lambda a: "All advisors" if a == ALL else advisor_names[a])
with f2:
    risks = st.multiselect("Risk profile", risk_options, default=risk_options, key="client_risks")
with f3:
    low, high = st.select_slider("Ending AUM range ($M)", AUM_STEPS, value=(0, 100), key="client_aum",
                                 format_func=lambda v: f"${v:g}M")
with f4:
    st.write("")
    exclude_suspect = st.checkbox("Exclude suspect returns", value=True, key="client_no_suspect",
                                  help="Hide clients with any return flagged is_return_suspect in the year.")

shown = summary[summary["risk_profile"].isin(risks)]
if advisor_id != ALL:
    shown = shown[shown["advisor_id"] == advisor_id]
if (low, high) != (0, 100):   # a narrowed range also drops clients with no AUM at year end
    shown = shown[shown["ending_aum"].between(low * 1e6, high * 1e6)]
if exclude_suspect:
    shown = shown[shown["is_return_suspect"] == 0]

filter_caption(
    f"Advisor: {'All' if advisor_id == ALL else advisor_names[advisor_id]}",
    f"Risk profile: {'All' if set(risks) == set(risk_options) else ', '.join(risks) or 'None'}",
    f"Ending AUM: ${low:g}M–${high:g}M" if (low, high) != (0, 100) else "",
    "Suspect returns excluded" if exclude_suspect else "Suspect returns included",
)
stop_if_empty(shown, "No clients match these filters. Widen the AUM range or add risk profiles.")

# --- Client list -------------------------------------------------------------------------
beat, with_returns = k.beat_benchmark(shown)          # suspect returns left out
left_count = int(shown["left_month"].notna().sum())
st.subheader(f"{len(shown):,} clients · {k.money(k.clients_ending_aum(shown))} ending AUM · "
             f"{beat:,} of {with_returns:,} beat their benchmark in {year}")
if left_count:
    st.caption(f"{left_count:,} of these clients left during {year}: their Ending AUM is blank "
               "(AUM is read at the year's last month), and the Left column shows when.")

listing = shown.copy()
listing["ending_aum"] = listing["ending_aum"] / 1e6    # display in $M
listing["net_flows"] = listing["net_flows"] / 1e3      # display in $K
for col in ["aum_yoy", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd"]:
    listing[col] = listing[col] * 100
st.dataframe(
    listing, hide_index=True, width="stretch", height=320,
    column_order=["client", "client_tier", "risk_profile", "advisor", "ending_aum", "left_month", "aum_yoy",
                  "net_flows", "return_ytd", "benchmark", "benchmark_return_ytd", "active_alpha_ytd",
                  "is_return_suspect"],
    column_config={
        "client": "Client",
        "client_tier": "Tier",
        "risk_profile": "Risk profile",
        "advisor": "Advisor",
        "ending_aum": st.column_config.NumberColumn("Ending AUM ($M)", format="%.2f"),
        "left_month": st.column_config.DateColumn("Left", format="MMM YYYY"),
        "aum_yoy": st.column_config.NumberColumn("AUM YoY %", format="%+.1f%%"),
        "net_flows": st.column_config.NumberColumn("Net Flows ($K)", format="%+.0f"),
        "return_ytd": st.column_config.NumberColumn("Return YTD", format="%.2f%%"),
        "benchmark": "Benchmark",
        "benchmark_return_ytd": st.column_config.NumberColumn("Benchmark YTD", format="%.2f%%"),
        "active_alpha_ytd": st.column_config.NumberColumn("Active alpha", format="%+.2f%%"),
        "is_return_suspect": st.column_config.CheckboxColumn("Suspect return"),
    },
)
st.download_button("Download this client list (CSV)", shown.to_csv(index=False).encode("utf-8-sig"),
                   file_name=f"clients_{year}.csv", mime="text/csv")

# --- One client --------------------------------------------------------------------------
st.divider()
wanted = st.session_state.get("client_id")
labels = dict(zip(shown["client_id"], shown["client"] + " — " + shown["client_tier"]))
client_id = remembered_selectbox("Client (largest first)", shown["client_id"], key="client_id",
                                 format_func=lambda c: labels[c])
if wanted is not None and wanted != client_id:
    st.caption("The client you opened is hidden by the current filters, so the largest client is shown.")

info = shown[shown["client_id"] == client_id].iloc[0]
rows = in_sidebar[in_sidebar["client_id"] == client_id]
rows_year = rows[rows["year"] == year]

st.subheader(f"{info['client_name']} · {info['client_tier']} · {info['risk_profile']}")
st.caption(f"Advisor: {info['advisor']} ({info['region']})  ·  Benchmark: {info['benchmark']} "
           f"({info['benchmark_class']})  ·  Client since {pd.Timestamp(info['client_since']):%b %Y}  ·  "
           f"Last snapshot in {year}: {'n/a' if pd.isna(info['last_month']) else f'{info.last_month:%b %Y}'}"
           + ("" if pd.isna(info["left_month"]) else f"  ·  **Left in {info.left_month:%b %Y}**"))

alpha = k.weighted_alpha(rows_year)   # suspect months excluded, as for the firm
c1, c2, c3, c4, c5 = st.columns(5)
if pd.isna(info["left_month"]):
    c1.metric("Ending AUM", k.money(info["ending_aum"]),
              None if pd.isna(info["aum_yoy"]) else f"{k.pct(info['aum_yoy'])} vs {year - 1}", border=True)
else:
    c1.metric("Ending AUM", "n/a", f"Left {info['left_month']:%b %Y}", delta_color="off",
              delta_arrow="off", border=True)
c2.metric("Return YTD", k.pct(info["return_ytd"]), border=True)
c3.metric(f"Benchmark YTD", k.pct(info["benchmark_return_ytd"]), info["benchmark"],
          delta_color="off", delta_arrow="off", border=True)
c4.metric("Active alpha", k.pct(alpha), k.alpha_signal(alpha), delta_color="off", delta_arrow="off", border=True,
          help="Return − benchmark at the last month; n/a when that return is flagged suspect.")
c5.metric("Net Flows / Fees", k.money(info["net_flows"]), f"Fees {k.money(info['fees'])}",
          delta_color="off", delta_arrow="off", border=True)
if info["is_return_suspect"]:
    st.warning("This client has at least one return flagged as suspect in the year: treat the "
               "return figures with care. Suspect months are marked ✕ on the chart.")

left, right = st.columns(2)
with left:
    perf = rows_year[rows_year["aum"].notna()].sort_values("month")
    if perf.empty:
        st.info(f"No return data for this client in {year}.")
    else:
        diff = (info["return_ytd"] - info["benchmark_return_ytd"]) * 100
        verb = "beat" if diff > 0 else "trailed"
        fig = go.Figure()
        fig.add_scatter(x=perf["month"], y=perf["benchmark_return_ytd"], name=info["benchmark"],
                        mode="lines", line=dict(color=NEUTRAL, width=2, dash="dash"),
                        hovertemplate="%{x|%b %Y}: %{y:.2%}<extra>Benchmark</extra>")
        fig.add_scatter(x=perf["month"], y=perf["return_ytd"], name="Client", mode="lines+markers",
                        line=dict(color=ACCENT, width=2.5),
                        marker=dict(symbol=["x" if s else "circle" for s in perf["is_return_suspect"]], size=7),
                        hovertemplate="%{x|%b %Y}: %{y:.2%}<extra>Client</extra>")
        flagged = " — last return flagged suspect, treat with care" if info["last_return_suspect"] else ""
        fig.update_layout(title=f"{info['client_name']} {verb} the {info['benchmark']} by "
                                f"{abs(diff):.1f} pts YTD ({k.pct(info['return_ytd'])} vs "
                                f"{k.pct(info['benchmark_return_ytd'])}){flagged}")
        fig.update_yaxes(tickformat=".0%", zeroline=True, zerolinecolor="#9CA3AF")
        show_chart(fig)
with right:
    trend = rows[rows["aum"].notna()].sort_values("month")
    fig = go.Figure(go.Scatter(
        x=trend["month"], y=trend["aum"], mode="lines", line=dict(color=ACCENT, width=2.5),
        customdata=trend["aum"].map(k.money), hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>",
    ))
    fig.add_vrect(x0=f"{year}-01-01", x1=f"{year}-12-31", fillcolor=ACCENT, opacity=0.06, line_width=0)
    first, last = trend.iloc[0], trend.iloc[-1]
    fig.update_layout(title=f"AUM went from {k.money(first['aum'])} ({first['month']:%b %Y}) to "
                            f"{k.money(last['aum'])} ({last['month']:%b %Y})")
    fig.update_yaxes(rangemode="tozero", tickprefix="$")
    show_chart(fig)
