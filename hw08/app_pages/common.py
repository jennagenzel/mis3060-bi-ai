"""Shared page helpers: colors, the active-filter caption, the empty-state guard,
and a selectbox that remembers its choice across pages. Imported by every page;
not a page itself. No KPI is calculated here."""

import streamlit as st

ACCENT = "#118DFF"     # the one accent color: Market Change, the selected item, the client line
NEUTRAL = "#6B7280"    # Net Flows, benchmark line, everything that is not the point
LIGHT = "#C9CED6"      # balances in the waterfall, non-selected bars
DOWN = "#9CA3AF"       # decreases in the waterfall (no second hue)

TIER_ORDER = ["Retail", "HNW", "UHNW"]


def get_tables():
    """The cached monthly and client-month tables loaded by streamlit_app.py."""
    return st.session_state["monthly"], st.session_state["clients"]


def selection():
    """The shared sidebar filters: (year, tiers, regions)."""
    return st.session_state["year"], st.session_state["tiers"], st.session_state["regions"]


def _describe(selected, everything):
    if set(selected) == set(everything):
        return "All"
    return ", ".join(selected) if selected else "None"


def filter_caption(*extra):
    """Caption under the page title naming every filter that changes a number on the page."""
    monthly, _ = get_tables()
    year, tiers, regions = selection()
    parts = [f"Year: {year}",
             f"Client tier: {_describe(tiers, sorted(monthly['client_tier'].unique()))}",
             f"Region: {_describe(regions, sorted(monthly['region'].unique()))}"]
    st.caption("  ·  ".join(parts + [e for e in extra if e]))


def apply_sidebar(df):
    """Rows of df in the sidebar tiers and regions (all years), stopping with a warning if none."""
    _, tiers, regions = selection()
    if not tiers or not regions:
        st.warning("Pick at least one client tier and one region in the sidebar.")
        st.stop()
    return df[df["client_tier"].isin(tiers) & df["region"].isin(regions)]


def stop_if_empty(df, message="No data for this selection. Try another year, tier or region."):
    """Show a warning and stop the page when df is empty (never an empty chart or a traceback)."""
    if df is None or len(df) == 0:
        st.warning(message)
        st.stop()


def _remember(key):
    st.session_state[key] = st.session_state["_" + key]


def remembered_selectbox(label, options, key, format_func=str, **kwargs):
    """A selectbox whose choice survives page switches and can be preset by a drill-down.

    Streamlit deletes a widget's state when its page isn't shown, so the choice is
    also kept under `key` (a plain session-state value). A drill-down sets
    st.session_state[key] and then switches page.
    """
    options = list(options)
    if st.session_state.get(key) not in options:
        st.session_state[key] = options[0]
    st.session_state["_" + key] = st.session_state[key]
    return st.selectbox(label, options, key="_" + key, format_func=format_func,
                        on_change=_remember, args=(key,), **kwargs)


def style_chart(fig, height=340):
    """Common Plotly layout: legend on top, $B/$M money axes, light gridlines, no title (see show_chart)."""
    # Money axes: Plotly's default SI format writes billions as "G"; exponentformat "B" writes $14B.
    for axis in (fig.layout.xaxis, fig.layout.yaxis):
        if axis.tickprefix == "$":
            axis.update(tickformat="", exponentformat="B")
    has_legend = any(trace.showlegend is not False and trace.name for trace in fig.data) and len(fig.data) > 1
    fig.update_layout(
        title_text=None, height=height, margin=dict(l=12, r=16, t=36 if has_legend else 12, b=12),
        plot_bgcolor="white", paper_bgcolor="white",
        font=dict(family="'Source Sans 3', 'Source Sans Pro', sans-serif", size=13, color="#374151"),
        barcornerradius=4,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title=None),
        hoverlabel=dict(bgcolor="white", bordercolor="#E3E6EB", font=dict(color="#111827")),
    )
    fig.update_xaxes(showgrid=False, linecolor="#E3E6EB", tickfont=dict(color="#6B7280"))
    fig.update_yaxes(gridcolor="#F0F2F5", tickfont=dict(color="#6B7280"))
    return fig


def show_chart(fig, height=340, **plotly_kwargs):
    """Draw a chart in a bordered box with its insight title as page text above it.

    The title is taken out of the Plotly figure because Plotly can't re-wrap a title
    when the window gets narrow; Streamlit text wraps at any width. Returns what
    st.plotly_chart returns (the selection event when on_select is used).
    """
    title = fig.layout.title.text
    style_chart(fig, height)
    with st.container(border=True):
        if title:
            st.markdown(f"**{title.replace('$', chr(92) + '$')}**")   # escape $ so it isn't read as math
        return st.plotly_chart(fig, width="stretch", **plotly_kwargs)
