# Power BI → Streamlit map (Assignment 7 → Assignment 8)

This is a copy of section 2 of [`../spec.md`](../spec.md), kept next to the Assignment 7 screenshots it maps. If the two ever differ, `spec.md` is the current version.

Assignment 7 screenshots in `design/`:
- `a7_page1_growth_drivers.png`: Page 1, Growth Drivers (year = 2024, all tiers)
- `a7_page2_segment_detail.png`: Page 2, Segment Detail, reached by drill-through on UHNW

**Assignment 7, Page 1: Growth Drivers**

![Assignment 7 Page 1: Growth Drivers](a7_page1_growth_drivers.png)

**Assignment 7, Page 2: Segment Detail (drill-through on UHNW)**

![Assignment 7 Page 2: Segment Detail](a7_page2_segment_detail.png)

Legend: **Same** = same visual, same numbers. **Change** = built differently, with the reason given. **Add** = not in the Power BI report.

### Page 1 → Growth Overview (`app_pages/growth_overview.py`)

| Power BI visual | Streamlit element | Status |
|---|---|---|
| Report page "Growth Drivers" | App page "Growth Overview" in `st.navigation` | Same |
| Year slicer (single select, 2024) | Sidebar `st.selectbox("Year", key="year")`, default = latest year | Same |
| Client tier slicer (dropdown) | Sidebar `st.multiselect("Client tier", key="tiers")` | **Change:** multi-select, because "Retail + HNW" is a useful question and the same widget serves every page. |
| *(Region slicer S3, planned but not built)* | Sidebar `st.multiselect("Region", key="regions")` | **Add:** the region filter I planned for Assignment 7 but didn't build. |
| Card: Ending AUM + "vs last year 19.58%" | `st.metric` with `delta` = AUM YoY % | Same |
| Card: Net Flows | `st.metric` | Same |
| Card: Market Change | `st.metric` | Same |
| Card: Organic Growth Rate | `st.metric` | Same |
| Waterfall: Ending AUM 2023 → Net Flows → Market Change → Total, with dynamic title | Plotly `go.Waterfall`; title text built in Python from `growth_split()` | Same. The title wording follows the same cases as the DAX `Title Bridge`: falling year, first year, no prior year. |
| Stacked column: Net Flows + Market Change by year (2021–2024), not filtered by the year slicer | Plotly stacked bar (`barmode="relative"`). It ignores the year filter and follows the tier and region filters. | Same. In Power BI the year slicer → V2 interaction was set to None, and this keeps that behavior. |
| Stacked bar by client tier, sorted by AUM change, insight title | Plotly horizontal stacked bar, AUM Change label at the end of each bar | Same |
| Stacked bar by region, dynamic title `Title Region` | Plotly horizontal stacked bar; title built in Python | **Change:** the Power BI title always said "almost all of it from markets", which is false for Retail (48% from net flows, Assignment 7 limitation 6b). The Python title picks its wording from the top region's actual market share. |
| Drill-through: right-click a tier or region bar → Page 2 | Click a tier bar (Plotly `on_select`) → sets the segment selectbox in the Segment detail section below. | **Change:** Streamlit has no right-click menu, so a left click selects the bar. Region keeps its sidebar filter instead of a click. |
| Text box: Market Change caveat | `st.caption` under the charts, same wording | Same |
| Dynamic alt text (fx) on every visual | Insight titles that carry the numbers (e.g. "2024: 96% of the $2.08B AUM gain came from markets, 4% from net new money"), built from the same metric values | **Change:** Plotly has no alt-text field, so the title itself states the finding in text a screen reader can read. |
| Colors: Net Flows orange, Market Change blue, balances grey | One accent: Market Change and the selected item in blue (#118DFF); Net Flows dark grey; balances light grey. Set once in `app_pages/common.py`. | **Change:** Part C asks for one accent color, so Net Flows is grey instead of orange. |
| — | Active-filter caption under the page title (Year · Tier · Region), as in ICE 13 | **Add:** every number on the page shows the filters behind it. |
| — | `st.download_button`: the tier and region split as CSV | **Add** |
| — | AUM trend by month, all years, with the selected year shaded (required by Part C) | **Add** |

### Page 2 → Segment detail section of the Growth Overview (`app_pages/growth_overview.py`, bottom)

| Power BI visual | Streamlit element | Status |
|---|---|---|
| Drill-through page, filtered by `client_tier` (and `region`) | A section below the Growth Overview charts with a "Segment detail — client tier" selectbox (`segment_tier`). It opens on the largest tier (UHNW, as in the screenshot), and clicking a tier bar above sets it. | **Change:** Part C has no separate segment page, so the drill-through target moved onto the same page. The drill-through filter, hidden in Power BI's Filters pane, is now a visible widget. |
| Subtitle card "UHNW · 2024 · 244 clients" | `st.subheader` text built from the same metrics | Same |
| Synced year slicer | The shared sidebar year (`key="year"`) | Same: one year selection serves every page. |
| Card: Ending AUM | `st.metric` | Same |
| Card: Ending Clients | `st.metric` | Same |
| Card: Avg AUM per Client | `st.metric` | Same |
| Card: Fee Yield (bps) | `st.metric` | Same |
| Card: AUM-Weighted Alpha + "Alpha Signal In line" | `st.metric`, with the signal as its caption | Same |
| Line: Segment AUM by month | Plotly line, y-axis from 0 | **Change:** the Power BI axis started at $8.0bn, which made 2024's growth look steeper than it was. Here the axis starts at 0, following the Week 11 bars-and-axes-from-zero rule. |
| Table: Top 10 clients by ending AUM, data bars, YoY % colors | `st.dataframe` with `ProgressColumn` (data bar) for Ending AUM and a YoY % column | Same, except the font colors become a ▲/▼ prefix on YoY %. `st.dataframe` can't color single cells without Styler, and the arrow also works without color. |
| Back button | Not needed: the section is on the same page as the charts. | **Change** |
| — | Click a client row (`st.dataframe` `on_select`) → Client Explorer for that client | **Add:** the drill-down to clients. |
| — | `st.download_button`: Top 10 table as CSV | **Add** |

### New pages (no Power BI equivalent)

| Page | Elements | Why |
|---|---|---|
| **Advisor Explorer** (`app_pages/advisor_explorer.py`) | Insight headline naming the flagged advisors; **scorecard** `st.dataframe` for all advisors (Ending AUM as a `ProgressColumn` data bar, AUM YoY %, clients, net flows, fee yield, **gap vs firm** in bps, **flag**) formatted with `st.column_config`; CSV download; an "Advisor" selectbox (`advisor_id`) that drills into one advisor: 5 `st.metric` cards (Ending AUM + YoY, clients, net flows + organic growth, fee yield + gap, alpha + signal), a Plotly AUM trend, and a **top 10 clients** table whose row click opens the Client Explorer | **Add:** "each advisor". Gap vs firm = advisor fee yield − firm fee yield (the firm = every advisor in the current tier and region filters). Flag at ±3 bps: in 2024 the gaps run from −3.5 to +8.1 bps, so ±3 picks out the 4 clear outliers. |
| **Advisor Explorer → Compare advisors** (enhancement, added after the build) | Two selectboxes (`compare_x`, `compare_y`) pick any two rate measures: organic growth, AUM YoY %, fee yield, AUM-weighted alpha. A Plotly scatter shows one dot per advisor (size = Ending AUM; the selected advisor in the accent blue, the rest grey) with dashed lines at the **firm's own value** of each measure. The insight title counts advisors at or above the firm on both. **Clicking a dot opens that advisor** in the drill-down below. Built from `advisor_comparison()`, `firm_reference()` and `quadrant_counts()` in `metrics.py` (tested). | **Add:** an interactive way to answer "which advisors grow from new money *and* price above the firm?" Only rates are offered, so books of different sizes compare fairly. The firm line is recomputed from sums, never an average of the advisors' rates. |
| **Client Explorer** (`app_pages/client_explorer.py`) | Page filters: advisor, risk profile, ending AUM range ($0–$100M slider), "Exclude suspect returns" (on by default); a client list `st.dataframe` with a headline (clients, AUM, how many beat their benchmark) and a CSV `st.download_button`; a client selectbox (`client_id`) opening the detail view: cards (Ending AUM + YoY, return YTD, benchmark YTD with its name from `dim_benchmark`, active alpha + signal, net flows and fees), a Plotly **return vs benchmark** line (suspect months marked ✕), and an AUM trend | **Add:** "each client". |
| **About** (`app_pages/about.py`) | KPI definitions table (read from the `metrics.py` docstrings, so it can't drift from the code), the balance/flow/rate rules, data limitations (synthetic data, Market Change caveat, suspect returns, December snapshot, current tier, advisor targets, flows without a snapshot), and the audited AI-assisted summary (Part F) | Required by Part C. |

Left out on purpose: **AUM vs advisor target** (`dim_advisor.aum_target_mm`). I checked it against the data: at Dec 2024 every advisor is at 1.6×–13.1× their target, so the target column doesn't fit the AUM data, probably because of its units or its age. Showing it would put a number on screen that I can't trust. The Advisor Explorer's "gap vs firm" compares each advisor with the firm instead.

### Added beyond Power BI (whole app)
- **Tests:** `tests/test_metrics.py` asserts the verified 2024 values, plus a trap test and a first-year test (Part D).
- **Downloads:** CSV of the tier and region split, the top 10 clients, the advisor scorecard and the filtered client list.
- **Empty-selection guard:** if the filters leave no data, a warning appears and the page stops (`st.stop()`), as in ICE 13, so no cards show $0.
- **Drill-down chain:** tier bar → Segment detail → Client Explorer (top 10 row), and Advisor Explorer → one advisor → Client Explorer (top 10 row).
