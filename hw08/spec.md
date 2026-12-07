# spec.md — Wildcat Capital Streamlit app (Assignment 8)

Managing director's request: *"Give us one app where we can see how the firm, each advisor and each client is doing — and trust the numbers."*

The app rebuilds my Assignment 7 Power BI report ("Where did 2024 growth come from?") as a multi-page Streamlit app. It adds an advisor page and a client page. Every KPI comes from `wildcat/metrics.py`, and `tests/test_metrics.py` checks those functions against my verified Assignment 6/7 values. The values come from `hw07/reports/kpi_reconciliation.csv`, where all 38 rows match Power BI and pandas.

---

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| **Growth Overview** (Power BI Pages 1 and 2) | Managing director, partners | Where did this year's AUM growth come from (markets or new money), and which client tiers and regions drove it? Its *Segment detail* section answers: how is one client tier doing? |
| **Advisor Explorer** (new) | Managing director, each advisor | How does each advisor's book compare with the firm, and how is one advisor doing? |
| **Client Explorer** (new) | Advisors | Which clients match my filters, and how is one client doing against their benchmark? |
| **About** (new) | Anyone who wants to trust the numbers | What does each KPI mean, and what are the data's limitations? |

The pages run from firm to segment to advisor to client, and each one can drill into the next one down: a tier bar opens its segment detail, and a client row opens the Client Explorer. That follows the managing director's request: the firm, each advisor, each client.

Change from my first draft: Part C asks for Growth Overview, Advisor Explorer, Client Explorer and About. So Assignment 7 Page 2 (Segment Detail) became a section at the bottom of the Growth Overview instead of its own page. Every Power BI visual is still mapped (section 2).

---

## 2. Design from Power BI

Assignment 7 screenshots in `design/`:
- `design/a7_page1_growth_drivers.png`: Page 1, Growth Drivers (year = 2024, all tiers)
- `design/a7_page2_segment_detail.png`: Page 2, Segment Detail, reached by drill-through on UHNW

**Assignment 7, Page 1: Growth Drivers**

![Assignment 7 Page 1: Growth Drivers](design/a7_page1_growth_drivers.png)

**Assignment 7, Page 2: Segment Detail (drill-through on UHNW)**

![Assignment 7 Page 2: Segment Detail](design/a7_page2_segment_detail.png)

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

---

## 3. Data plan

### Tables the app reads (`wildcat/data.py`, cached with `@st.cache_data` in `streamlit_app.py`)

| CSV | Used for |
|---|---|
| `dim_client` | client tier, name, risk profile, client since |
| `dim_advisor` | advisor name and region |
| `dim_benchmark` | benchmark name and asset class (Client Explorer). New in Assignment 8. |
| `fact_portfolio_snapshot` | AUM, clients, YTD return, benchmark return, alpha, `is_return_suspect` |
| `fact_fees` | fees and fee basis |
| `fact_transactions` | Deposits and Withdrawals only, for net flows |

Join rules, the same as Power BI and the Assignment 7 reconciliation:
- Tier comes through `client_id` → `dim_client`.
- Region comes through the **fact row's** `advisor_id` → `dim_advisor`.
- Years come from the fact dates (`snapshot_date`, `fee_date`, `txn_date`). The app doesn't use `dim_date`.

### Two aggregated tables

| Table | Grain | Built by | Columns | Used by |
|---|---|---|---|---|
| `monthly` | month × client_tier × advisor_id | `build_monthly()` (ICE 13 + alpha parts) | month, year, client_tier, advisor_id, advisor, region, ending_aum, clients, fees, fee_basis, net_flows, **alpha_num**, **alpha_den** (4,500 rows) | Growth Overview (cards, charts, segment detail cards), Advisor Explorer |
| `client_snaps` | client × month | `client_snapshots()` (new, Part B) | month, year, client_id, client, client_name, client_tier, risk_profile, client_since, advisor_id, advisor, region, benchmark, benchmark_class, aum, return_ytd, benchmark_return_ytd, active_alpha_ytd, is_return_suspect, fees, net_flows, alpha_num, alpha_den (129,887 rows) | Top 10 tables (segment detail, advisor), Client Explorer |

`alpha_num` = Σ aum × active_alpha_ytd and `alpha_den` = Σ aum, both over snapshot rows with `is_return_suspect = 0` only. `weighted_alpha()` divides them at the last month, so alpha is recomputed from sums and never averaged.

`client_snaps` also keeps the 340 client-months that have fees or flows but no AUM snapshot (516 deposits and withdrawals, $1.56M net). Without them, the clients' net flows would not add up to the firm total. In those rows `aum` is blank.

### Balances and flows

| Measure | Type | Rule in `metrics.py` |
|---|---|---|
| Ending AUM | **Balance** | Last month in the selection that has AUM, summed across tiers and advisors **within that month only**. Never summed across months. |
| Ending Clients | **Balance** | Distinct clients in the last month. |
| AUM-Weighted Alpha (`alpha_num`, `alpha_den`) | **Balance** (point in time, YTD) | Read at the last month: `alpha_num` ÷ `alpha_den`, excluding suspect returns. Alpha Signal: ≥ +2% Outperforming, ≤ −2% Lagging, otherwise In line. |
| Client YTD return, benchmark return, active alpha | **Balance** (point in time, YTD) | Read at the client's last month. Never summed or averaged across months. |
| Net Flows | **Flow** | Summed. Deposits − Withdrawals only (dividends, buys and sells are excluded). |
| Fees | **Flow** | Summed. |
| Market Change | **Flow** (derived) | Ending AUM − Ending AUM LY − Net Flows, for one year at a time. |
| AUM Change | **Flow** (derived) | Ending AUM − Ending AUM LY. |
| AUM YoY %, Organic Growth Rate | **Rate** | Recomputed from the dollars above, ÷ Ending AUM LY. |
| Avg AUM per Client | **Rate** | Ending AUM ÷ Ending Clients. |
| Fee Yield (bps) | **Rate** | Σ fees × 12 × 10,000 ÷ Σ monthly snapshot AUM in the selection (the Assignment 6 definition). AUM is added across months here only as the denominator of a rate, where it equals 12 × average monthly AUM. It is never shown as a total. |

One fee rate: ICE 13's `effective_fee_rate_bps` (÷ `fee_basis`) is kept in `metrics.py`, but the pages show only **Fee Yield (bps)**, because Fee Yield is the verified Assignment 6/7 measure (UHNW 2024 = 36.14). Two different "fee rates" on screen would contradict each other.

First year (2020): there's no prior year, so Ending AUM LY, AUM Change, Market Change, YoY % and Organic Growth Rate are NaN. `money()` and the other formatters show NaN as "n/a" and negatives with the sign first (`-$777.7M` for 2022 Market Change). The cards show "n/a" and the waterfall title says "no prior year to compare", the same as the DAX. They are never shown as 0, and Market Change is never shown as equal to Ending AUM.

Values the tests must reproduce (2024, from `hw07/reports/kpi_reconciliation.csv`):

| Measure | Firm | UHNW |
|---|---|---|
| Ending AUM | $12,729,572,078.86 | $9,647,598,426.64 |
| Ending AUM LY | $10,644,971,737.00 | — |
| AUM YoY % | 19.58% | — |
| Net Flows | $77,513,055.26 | $8.10M |
| Market Change | $2,007,087,286.60 | $1,572,474,887.34 |
| Organic Growth Rate | 0.73% | — |
| Ending Clients | — | 244 |
| Avg AUM per Client | — | $39,539,337.81 |
| Fee Yield (bps) | — | 36.14 |
| AUM-Weighted Alpha / Signal | — | 1.41% / In line (Retail: 2.40% / Outperforming) |

The full list of tier and region values is in the reconciliation file.

---

## 4. Shared state

Streamlit reruns the script on every click. The shared sidebar is drawn in `streamlit_app.py` before `st.navigation(...).run()`, so its widgets exist on every page and their `key=` values in `st.session_state` persist when you switch pages.

### Sidebar: shared by all pages (drawn once in `streamlit_app.py`)

| Filter | Widget | Key | Default | Note |
|---|---|---|---|---|
| Year | `st.selectbox` | `year` | latest year (2024) | Single select, because Market Change and YoY need one year. |
| Client tier | `st.multiselect` | `tiers` | all three | Empty → warning + `st.stop()`. |
| Region | `st.multiselect` | `regions` | all five | Empty → warning + `st.stop()`. |

Every page has a caption under its title naming the active filters, plus any page filters (the Client Explorer adds advisor, risk profile, AUM range and suspect returns). The About page's caption says the filters don't change anything there.

### Page-specific (drawn on the page)

| Page | Filter | Widget | Key | How a drill-down sets it |
|---|---|---|---|---|
| Growth Overview | Segment detail tier | `st.selectbox` | `segment_tier` | A click on a tier bar sets it. Opens on the largest tier. |
| Advisor Explorer | Advisor | `st.selectbox` | `advisor_id` | A click on a dot in the *Compare advisors* chart sets it. |
| Advisor Explorer | Compare: horizontal / vertical measure | `st.selectbox` | `compare_x`, `compare_y` | — (reset to organic growth vs fee yield when you leave the page) |
| Client Explorer | Advisor | `st.selectbox` | `client_advisor` | A top-10 row click on the Advisor Explorer sets it to that advisor. |
| Client Explorer | Risk profile, AUM range, exclude suspect | `st.multiselect`, `st.select_slider`, `st.checkbox` | `client_risks`, `client_aum`, `client_no_suspect` | — |
| Client Explorer | Client | `st.selectbox` | `client_id` | A top-10 row click on the Growth Overview or the Advisor Explorer sets it, then `st.switch_page`. |

Rules:
- The sidebar filters apply to every page. The segment detail applies its own tier inside the sidebar's region and year selection, which matches Power BI's "Keep all filters" on the drill-through.
- Streamlit deletes a widget's state when its page isn't shown. So the page selectboxes (`segment_tier`, `advisor_id`, `client_advisor`, `client_id`) are drawn by `remembered_selectbox()` in `app_pages/common.py`, which keeps the choice under the plain key and the widget under `_<key>`. Choices survive a page switch, and a drill-down only has to set the plain key.
- If a remembered choice no longer fits the filters, the page falls back to the first option and never shows a blank page. Only the Client Explorer says so in a caption (when a drilled-to client is hidden by its filters). The Advisor Explorer and the segment selector fall back silently, because the new choice is visible in the selectbox itself (Claude Code review finding 7).
- No filter changes a number silently: each page's caption lists every filter that applies to it. This is the Streamlit version of my Assignment 7 filter audit.
