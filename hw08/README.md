# Wildcat Capital — Streamlit app (Assignment 8)

**App URL:** _add the Streamlit Community Cloud link here after deployment_

> *"Give us one app where we can see how the firm, each advisor and each client is doing — and trust the numbers."* — Wildcat Capital managing director

This app rebuilds my Assignment 7 Power BI report ("Where did 2024 growth come from?") as a multi-page Streamlit web app on the Wildcat Capital Clean data. It adds an advisor and a client drill-down. Every KPI comes from one tested Python module, `wildcat/metrics.py`, and the tests check it against the values verified in Assignments 6 and 7.

## Pages

| Page | The question it answers | Assignment 7 page it replaces or extends |
|---|---|---|
| **Growth Overview** | Where did this year's AUM growth come from (markets or new money), and which client tiers and regions drove it? | **Replaces Page 1, Growth Drivers:** the same four cards, waterfall, by-year flows-vs-market chart, and tier and region splits, plus an AUM trend. Its **Segment detail** section at the bottom **replaces Page 2, Segment Detail**: the same five cards, monthly AUM line and top 10 clients. Clicking a tier bar opens that tier, like the Power BI drill-through. |
| **Advisor Explorer** | How does each advisor's book compare with the firm, and how is one advisor doing? | **Extends** the report (new): a scorecard for all 25 advisors with fee yield, gap vs firm and a flag; an interactive **Compare advisors** chart (enhancement, below); then a drill-down into one advisor with cards, trend and top 10 clients. |
| **Client Explorer** | Which clients match my filters, and how is one client doing against their benchmark? | **Extends** the report (new): a filterable client list with CSV download, and one client's return vs benchmark, AUM trend, flows and fees. |
| **About** | What does each KPI mean, and what are the data's limitations? | **Extends** the report: KPI definitions (read from the `metrics.py` docstrings), data limitations, and the audited AI-assisted summary. |

The sidebar filters (Year, Client tier, Region) apply to every page and keep their values when you switch pages. Every page shows the active filters under its title. A selection with no data shows a warning instead of an empty chart. The full Power BI → Streamlit map is in `spec.md` (section 2) and `design/powerbi_to_streamlit_map.md`.

### Enhancement: interactive advisor comparison

On the Advisor Explorer, **Compare advisors** puts all advisors on one chart:
- **Pick the measures.** Two dropdowns choose any two rates: organic growth, AUM YoY %, fee yield and AUM-weighted alpha.
- **Read the chart.** Each dot is an advisor, sized by Ending AUM. Dashed lines mark the firm's own value on each axis, and the insight title counts how many advisors beat the firm on both. For example, in 2024 10 of 25 advisors are at or above the firm on both organic growth and fee yield, and 7 are below on both.
- **Drill down.** Clicking a dot opens that advisor in the drill-down below.
- **Filters.** The chart follows the sidebar filters. In 2020 it explains that organic growth needs a prior year instead of drawing an empty chart.
- **The firm line is the firm's rate recomputed from sums, not an average of the 25 advisors.** For fee yield the two differ, and a test checks it.
- **Only adds.** No existing content changed. The data comes from `advisor_comparison()`, `firm_reference()` and `quadrant_counts()` in `metrics.py`, with three tests.

## Project structure

```
hw08/
├── streamlit_app.py        entry point: page config, cached data load, shared sidebar, st.navigation
├── app_pages/              growth_overview.py, advisor_explorer.py, client_explorer.py, about.py,
│                           common.py (shared helpers: colors, filter caption, empty state, chart box)
├── wildcat/
│   ├── data.py             load_tables(), build_monthly() (4,500 rows), client_snapshots()
│   └── metrics.py          KPI functions (no Streamlit code)
├── tests/                  test_metrics.py (56 tests) + kpi_reconciliation.csv (verified values)
├── conftest.py             empty: lets pytest import wildcat/
├── data/wildcat/*.csv      the six Wildcat Capital Clean CSVs
├── design/                 Assignment 7 screenshots, Power BI → Streamlit map, side-by-side image
├── screenshots/            one screenshot per app page (2024, default filters)
├── .streamlit/config.toml  theme (also copied to the repo root for Community Cloud)
├── requirements.txt        streamlit, pandas, plotly
├── spec.md                 users, design map, data plan, shared state
└── claude/ai_use_log.md    how I used Claude
```

## Run locally

From the `hw08` folder, with the course venv active:

```powershell
cd C:\MIS3060\mis3060-bi-ai\hw08
..\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run streamlit_app.py
```

The app opens at `http://localhost:8501`. The first load reads the CSVs (a few seconds); after that the data is cached.

## Test

```powershell
pip install pytest        # once; pytest is for local testing only, so it isn't in requirements.txt
pytest -q
```

Run it from `hw08/`. The empty `conftest.py` there is what lets the tests import `wildcat`. `python -m pytest -q` also works.

## Deployment

Deployed on Streamlit Community Cloud from this repository, with main file `hw08/streamlit_app.py`.
- Community Cloud installs `hw08/requirements.txt` (the requirements file next to the main file).
- It reads the theme only from the repository root, so `hw08/.streamlit/config.toml` is copied to `.streamlit/config.toml` at the root.
- Every file path in the code is relative to the code file, for example `Path(__file__).resolve().parent.parent / "data" / "wildcat"` in `wildcat/data.py`. So the app finds its data on any machine.
- `.gitignore` keeps `.venv/`, `__pycache__/` and `.pytest_cache/` out of the repository.

## Tests and reconciliation (Part D)

### Tests (`tests/test_metrics.py`)

**56 `pytest` tests** (18 test functions, one of them parametrized over all 38 reconciliation rows) call `wildcat/metrics.py` directly (not the app) and assert values verified in Assignments 6 and 7:

| Test | What it checks | Source of the expected value |
|---|---|---|
| `test_monthly_table_grain` | `build_monthly()` has 4,500 rows (60 months × 3 tiers × 25 advisors), no duplicates | Part B spec |
| `test_firm_2024_checkpoint_2b` | 2024 firm Ending AUM $12,729,572,078.86, Net Flows $77,513,055.26, Total Fees $48.7M, Effective Fee Rate 45.5 bps | Reconciliation file; ICE 13 Checkpoint 2b cards for Fees and Fee Rate |
| `test_growth_split_2024` | Ending AUM LY, **Market Change** $2,007,087,286.60, **Organic Growth** 0.73%, YoY 19.58%, and that the bridge closes | Reconciliation file |
| `test_segment_uhnw_2024` | One tier (UHNW): Ending AUM, 244 clients, Avg AUM per Client, Fee Yield 36.14 bps, alpha 1.41% "In line" | Reconciliation file (Assignment 7 Page 2) |
| `test_segment_northeast_region_2024` | One region (Northeast): AUM Change $735.28M = Net Flows $32.20M + Market Change $703.08M | Reconciliation file |
| `test_alpha_excludes_suspect_returns` | Retail alpha 2.40% "Outperforming" (7.62% if suspect returns were wrongly included) | Reconciliation file |
| `test_trap_ending_aum_is_not_sum_of_months` | **Trap:** Ending AUM equals the December balance; adding the 12 monthly balances gives $135.46B, not $12.73B | Business rule: AUM is a balance |
| `test_first_year_has_no_prior_year` | 2020: Ending AUM LY, AUM Change, YoY, Market Change and Organic Growth are NaN (shown "n/a"), not 0 | Business rule |
| `test_money_format_negatives_and_missing` | `money()` gives `-$777.7M` for 2022 Market Change, `n/a` for NaN | Part B spec |
| `test_all_38_reconciliation_rows` (38 cases) | Every row of the Assignment 7 reconciliation: firm cards, all 3 tiers, all 5 regions, UHNW and Retail detail cards | Reconciliation file (copied to `tests/kpi_reconciliation.csv`) |
| `test_client_ending_aum_adds_up_to_firm_in_2023` | Client-level Ending AUM adds up to the firm's $10.64B in 2023, when 162 clients left mid-year | Reconciliation file; balance rule |
| `test_departed_client_not_in_top_10` | Brian Paul (#1052), who left in Sep 2023, has no Ending AUM and is not in his advisor's top 10 | Review finding 1 |
| `test_client_level_matches_client_tables` | The client table gives the same 2024 Ending AUM, Net Flows, Fees and alpha as the monthly table | Monthly table (tested above) |
| `test_advisor_scorecard_row` | Jeffery Wagner 2024: $903.5M, 95 clients, 39.7 bps, −3.5 bps gap, "Below firm" | Independent recomputation by the reviewer |
| `test_empty_selection_returns_nan_not_zero` | An empty selection gives NaN / "n/a", never 0 | Business rule |
| `test_titles_are_honest_in_falling_and_mixed_years` | Insight titles for 2022 tiers, Retail 2023, firm 2024 and 2020 | Review finding 2 |
| `test_firm_reference_is_the_firm_rate_not_an_average` | The comparison chart's firm lines equal the verified firm rates (organic growth 0.73%, YoY 19.58%), not advisor averages | Reconciliation file |
| `test_advisor_comparison_matches_advisor_cards` | Jeffery Wagner's dot = his cards: organic growth 0.32%, alpha 1.41%, 39.7 bps | Advisor Explorer cards |
| `test_quadrant_counts_cover_every_advisor` | Every advisor lands in one quadrant; in 2020 all are n/a | Business rule |

The reconciliation file is `hw07/reports/kpi_reconciliation.csv`: 38 rows where Power BI and an independent pandas recomputation agree. The tests use the Power BI values. Tolerances follow Assignment 6: $0.01 for dollars and client counts, 0.0001 for ratios.

**Checking the tests can fail:**
- I temporarily changed `ending_aum()` to add AUM across all months (the classic balance mistake): 7 of the first 9 tests failed.
- After the review, I put the client-level bug back for a moment (each client's AUM read at their own last month): the two new client tests failed.
- With the code restored, all tests pass.

### Test output

Run from the `hw08/` folder (the empty `conftest.py` lets pytest import `wildcat`):

```
> pytest -q
56 passed in 11.92s
```

### App check (2024, all tiers, all regions)

Screenshots of each page with the default filters (2024, all tiers, all regions) are in `screenshots/`:

| Page | Screenshot(s) |
|---|---|
| Growth Overview | `01_growth_overview1.png` (cards, waterfall, by-year), `01_growth_overview2.png` (tier and region split, AUM trend), `01_growth_overview3.png` (segment detail: UHNW) |
| Advisor Explorer | `02_advisor_explorer.png` (scorecard, one advisor), `02_advisor_explorer2.png` (Compare advisors chart) |
| Client Explorer | `03_client_explorer.png` |
| About | `04_about.png` |

| On-screen number (Streamlit) | Page | Assignment 6 verified value | Assignment 7 Power BI (same filters) | Match |
|---|---|---|---|---|
| Ending AUM **$12.73B**, +19.58% vs 2023 | Growth Overview card | $12,729,572,078.86; YoY 0.1958 | Ending AUM card $12.73bn, "vs last year 19.58%" | ✅ |
| Market Change **$2.01B** | Growth Overview card | $2,007,087,286.60 | Market Change card $2.01bn | ✅ |
| UHNW Fee Yield **36.1 bps** | Growth Overview → Segment detail (UHNW) | 36.142 bps | Page 2 Fee Yield (bps) card 36.14 | ✅ |

Side by side: `design/side_by_side_page1.png` puts the Assignment 7 Power BI Page 1 next to the Streamlit Growth Overview (both 2024, all tiers). The four cards, the waterfall and the by-year chart show the same numbers.

![Power BI Page 1 vs Streamlit Growth Overview](design/side_by_side_page1.png)

## Claude Code review (Part F.2)

**How it was run:** an independent Claude agent that had not seen how the app was built reviewed a copy of the whole `hw08/` folder. It had the raw CSVs and the 38-row reconciliation file, and focused on four areas: balances vs flows, caching, empty states and deployment readiness. It did not change any files. It ran:
- the tests on the current versions and on the minimum versions (streamlit 1.52, pandas 2.2.3, plotly 5.20)
- an independent pandas recomputation from the raw CSVs
- 525 filter combinations through Streamlit's `AppTest`

**Clean areas:**
- The monthly KPIs follow the balance / flow / rate rules, and 38/38 reconciliation rows match.
- No tracebacks in all 525 combinations, and every empty selection shows a warning.
- All paths are relative, and the app runs on the minimum versions in `requirements.txt`.
- `metrics.py` has no Streamlit code.

| # | Finding (severity) | Decision | What I did / why |
|---|---|---|---|
| 1 | **Client Explorer added balances from different months** (High). Each client's AUM was read at their *own* last snapshot, so clients who left mid-2023 were added in at earlier balances: the headline showed $11.00B vs the firm's $10.64B, and 7 advisors' 2023 top-10s included departed clients. | **Fix** | `client_summary()` now reads Ending AUM at the selection's last month, like `ending_aum()`. A departed client has a blank Ending AUM and a *Left* month (list column, card and caption) and is excluded from top-10 tables. The headline uses the new `clients_ending_aum()`. New tests: 2023 client total = $10,644,971,737.00, and #1052 is not in the top 10. |
| 2 | **Insight titles wrong in falling or mixed years** (Medium): "−19% … came from markets, 119% from net new money" (Retail 2023), "Retail drove the most dollars (−$23.9M)" (2022). | **Fix** | Titles are now built by `bridge_title()`, `split_title()` and `growth_source()` in `metrics.py`. Shares are only stated when both parts are positive; otherwise the wording names the offset ("net new money ($51.9M) more than offset a $8.3M market loss") or says "Every tier lost AUM; Retail lost the least". Tested. |
| 3 | **Market Change silently includes departed clients' AUM** (Medium): ~$354M of 2023 departures (162 clients held $358.7M at their last snapshot, $4.8M of net flows). | **Fix (documentation)** | The definition matches the Power BI model, so the numbers stay. The caveat on the Growth Overview, the About page and the README limitations now name client departures and the 2023 amount. |
| 4 | **The "516 flows without a snapshot" are flagged `is_post_departure_txn`** (Low). | **Fix (documentation); keep in Net Flows** | Kept in Net Flows on purpose, because that is how the Power BI model and the reconciliation count them, and dropping them would break the firm totals. The limitation text now names the flag and says they are all in 2023. |
| 5 | **Client card says alpha "n/a" but the chart title quotes a suspect return** (Low); the "beat their benchmark" count included suspect returns. | **Fix** | The chart title now says "last return flagged suspect, treat with care". The beat count (`beat_benchmark()`) leaves suspect returns out. |
| 6 | **Some ratios computed in pages, not `metrics.py`** (Low). | **Fix (mostly)** | Shares, title wording, the client total and the beat count moved to `metrics.py` (`share_of`, `bridge_title`, `split_title`, `clients_ending_aum`, `beat_benchmark`). **Won't fix:** the client chart's "beat by X pts" (return − benchmark) stays in the page. It is a one-line display subtraction of two values already in `client_summary()`. |
| 7 | **Spec says every fallback is captioned; only the Client Explorer does** (Low). | **Won't fix the behavior; fixed the spec** | On the Advisor Explorer and the segment selector, the new choice is visible in the selectbox itself, so a caption adds little. `spec.md` now describes what actually happens. |
| 8 | **Tests didn't cover the code paths that were wrong** (Medium): no client, advisor, empty-input or 2023 tests, and only ~15 of 38 reconciliation rows. | **Fix** | 9 → 53 tests: all 38 reconciliation rows, 2023 client total, departed client, client vs monthly tables, Wagner scorecard row, empty input, and title wording. The reconciliation CSV is copied into `tests/`. |
| 9 | **README/spec reference missing files; placeholders** (Medium for grading). | **Partly not applicable; fix the rest** | The Assignment 7 screenshots and `claude/ai_use_log.md` exist in `hw08/`. They were missing only from the copy the reviewer received. The About placeholder was replaced by the audited summary (Part F.3) while the review ran. The app URL is added after deployment. |
| 10 | **Client Explorer's risk, AUM range and suspect filters reset when you switch pages** (Nit). | **Won't fix** | These are page-level filters, and the spec only promises that the sidebar filters and the advisor and client choices persist. Resetting them avoids a hidden filter shrinking the list on a later visit. |


## Known limitations

- **Synthetic data.** Wildcat Capital is a fictional firm. The numbers are realistic in shape but describe no real clients.
- **Market Change is a residual.** It is the AUM change not explained by net flows, so it includes investment performance, fees, other cash effects and the AUM of clients who left (see below). It is not a pure market return.
- **Monthly snapshots dated the 1st.** Year-end AUM is the December 1 snapshot, so December's flows fall after it. 2020 is the first year, so it has no Market Change, YoY or Organic Growth (shown as "n/a").
- **Suspect returns.** Snapshot rows flagged `is_return_suspect` are excluded from AUM-Weighted Alpha. The Client Explorer hides clients with any suspect return by default. Their AUM still counts everywhere.
- **Current tier only.** Each client has one tier in `dim_client`, so a client who changed tier is reported under today's tier for every year.
- **Advisor AUM targets are not used.** `dim_advisor.aum_target_mm` puts every advisor at 1.6×–13× their target in 2024, so it doesn't fit the AUM data. The Advisor Explorer compares each advisor with the firm's fee yield instead.
- **Post-departure flows.** 516 deposits and withdrawals ($1.56M net, all in 2023) are flagged `is_post_departure_txn = 1`. They count in Net Flows, as in the Power BI model, so the firm totals reconcile.
- **Clients who left.** About $354M of AUM held by clients who left in 2023 without a recorded withdrawal ends up inside Market Change. In the Client Explorer these clients show a blank Ending AUM and a *Left* month.
- **Client region.** Client-level rows take the advisor from `dim_client`, not each fact row. It is identical in this data (0 mismatches), but would differ if a client changed advisor.
- **"Firm" follows the filters.** On the Advisor Explorer, "gap vs firm" compares each advisor with all advisors in the current tier and region selection, not always the whole firm.
- **Interactive drill-downs are checked by hand.** Clicks on a tier bar, a top-10 row and a dot in the Compare advisors chart can't be covered by the automated tests. I checked all three in the browser, and each opens the right segment, client or advisor.
- **The app sleeps.** Community Cloud puts the app to sleep after inactivity. The first visit after that takes a short moment to wake it.
