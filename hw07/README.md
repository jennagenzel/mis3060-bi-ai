# HW07 – Wildcat Capital: Where did 2024 AUM growth come from?

Two-page Power BI report answering "Where did 2024 growth come from — markets or new money — and which client segments and regions drove it?", with every number reconciled against an independent pandas recomputation from the raw CSVs.

## Structure

```
hw07/
├── README.md                     this file (Part D: verification, review log, extract check, filter audit)
├── dashboard/
│   ├── hw07.pbix                 the report: Page 1 "Growth Drivers", Page 2 "Segment Detail" (drill-through)
│   ├── page1.png                 Page 1, year slicer = 2024, client tier = All
│   └── page2.png                 Page 2 after a drill-through from the UHNW bar on Page 1
├── design_plan.md                Part A design plan (audience, wireframes, visual choices, interactions,
│                                 prototypes, formatting measures)
├── executive_summary.md          Part F: audited 150–200-word executive summary + audit table
├── claude/                       Part E: design_critique.md, before.png / after.png, page screenshots
├── design/                       wireframes + prototypes/
├── data/
│   ├── growth_extract.csv        75 rows: year × client tier × region growth bridge
│   └── README.md                 column dictionary (balance vs flow) + Claude Code review log for 00_make_extract.py
├── scripts/
│   ├── 00_make_extract.py        builds data/growth_extract.csv from the raw CSVs
│   ├── 01_reconcile_kpis.py      Power BI vs pandas KPI reconciliation + extract check
│   └── powerbi_kpi_query.dax     DAX query-view export of the Power BI values (written by the script)
└── reports/
    ├── powerbi_values.csv        Power BI values (measure, slice, value), same format as Assignment 6
    ├── kpi_reconciliation.csv    measure, slice, powerbi_value, pandas_value, abs_diff, match
    └── extract_check.csv         growth_extract.csv sums vs the tier/region reconciliation rows
```

Raw data: `../hw06/Wildcat Capital Clean/*.csv`, the same files Assignment 6 used.

## Claude Code review — `scripts/00_make_extract.py`

The full log is in `data/README.md` → Review log.

Reviewer: an independent Claude Code agent with no access to the conversation that wrote the script.

Verdict: no correctness bugs or spec violations.
- It recomputed all 75 rows × 4 measures from the raw CSVs, using per-cell `LASTNONBLANK` logic. The largest difference was 9e-7.
- The firm totals for 2024 match the Power BI values to the cent.

| # | Finding | Severity | Change |
|---|---|---|---|
| 1 | The December check only tested the whole firm. One tier × region cell without a December snapshot would have been written as $0, where Power BI uses that cell's last earlier snapshot. | Low (latent) | `ending_aum` now uses each cell's own last snapshot date, like `LASTNONBLANK`. |
| 2 | Empty cells were filled with 0, but Power BI shows them as blank. | Low (latent) | Empty cells stay blank. |
| 3 | Years came from `dim_date`, not from the fact data. | Low | Years now come from the fact data, with a check that every date falls inside `dim_date`. |
| 4 | `check()` hard-coded the `YYYY-12-01` date. | Low | It now uses the last snapshot date in each year. |
| 5 | The internal checks weren't independent. | Info | Added an assertion that the 2024 totals tie to the four Power BI measure values within $0.01. |
| 6 | `DataFrame.map` needs pandas 2.1 or later. | Low | Replaced with `to_string(float_format=…)`. |
| 7 | The output path couldn't be changed. | Nit | Added `--out`. |
| 8 | `COUNTROWS` vs `SUM(aum)` in the two `Ending AUM` definitions. | Nit | No change: they pick the same date in this data. |
| 9 | The data README left out units, sign conventions and the current-tier limitation. | Nit | Added to `data/README.md`. |

The fixed script produces the same 75 rows to the cent.

The Claude Code review of `scripts/01_reconcile_kpis.py` is under Part D.1–2 below.

## How to run

From the `hw07` folder with the course venv active (`..\.venv\Scripts\Activate.ps1`):

1. `python scripts\00_make_extract.py` builds `data/growth_extract.csv`.
2. `python scripts\01_reconcile_kpis.py --write-dax` (re)writes `scripts/powerbi_kpi_query.dax`.
3. Export the Power BI values:
   - In Power BI, open DAX query view, paste `powerbi_kpi_query.dax` and click Run.
   - Copy the result grid into `reports/powerbi_values.csv` using a text editor. Never open it in Excel, because Excel rounds large values (see Part D.1–2).
   - The pasted grid is tab-separated with `[measure]` headers. The script reads that directly, but the saved file was converted to Assignment 6's comma-separated `measure,slice,value` format, with the values unchanged.
4. `python scripts\01_reconcile_kpis.py` writes `reports/kpi_reconciliation.csv` and `reports/extract_check.csv`. It exits with code 1 if any row fails.

## Part D.1–2 — KPI reconciliation (2024)

Tolerance: the same as Assignment 6. That is 0.01 for currency and client counts, and 0.0001 for percentages, bps and ratios. Alpha Signal is compared as exact text.

What is reconciled:

| Slice | Measures | Rows |
|---|---|---|
| `2024` (Page 1 cards, firm level) | Ending AUM, Ending AUM LY, AUM YoY %, Net Flows, Market Change, Organic Growth Rate | 6 |
| `2024 tier <Retail/HNW/UHNW>` | Net Flows, Market Change, AUM Change | 9 |
| `2024 region <5 regions>` | Net Flows, Market Change, AUM Change | 15 |
| `2024 detail UHNW` (Page 2 cards for one tier) | Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha, Alpha Signal | 6 |
| `2024 detail Retail` (added after review) | AUM-Weighted Alpha, Alpha Signal | 2 |
| Total | | 38 |

Ending AUM LY is included because it is the base of AUM YoY % and Organic Growth Rate, which appear on the Page 1 cards. AUM Change (Net Flows + Market Change) is the total bar length of the tier and region charts.

Result: 38/38 rows match (`reports/kpi_reconciliation.csv`). The first 36 rows matched before the Claude Code review; the 2 Retail alpha rows were added after it (see below).

Finding during verification: the first run reported 11 mismatches, all of them on large dollar values, for example Ending AUM 12729572079 vs 12729572078.86.
- Cause: I had pasted the DAX query result into Excel and saved it as CSV. Excel's General format keeps only about 10 significant digits, so the cents were dropped from every value above $100M.
- Proof: every small value (Net Flows, the ratios) matched, and every failure was within $0.40 of the pandas value.
- Fix: I re-exported by pasting the query result straight into a text editor, never opening it in Excel. The values then kept their full 12-decimal FORMAT output, and all 36 rows matched.
- Lesson: the export path itself can create false mismatches, so the reconciliation file must never go through Excel.

pandas values (2024):

| Value | 2024 |
|---|---|
| Ending AUM | $12,729,572,078.86 |
| Ending AUM LY | $10,644,971,737.00 |
| AUM YoY % | 19.58% |
| Net Flows | $77,513,055.26 |
| Market Change | $2,007,087,286.60 |
| Organic Growth Rate | 0.73% |
| UHNW detail: Ending AUM | $9,647,598,426.64 |
| UHNW detail: Ending Clients | 244 |
| UHNW detail: Avg AUM per Client | $39,539,337.81 |
| UHNW detail: Fee Yield (bps) | 36.14 |
| UHNW detail: Alpha | 1.41% (In line) |

### Claude Code review of `scripts/01_reconcile_kpis.py`

Reviewer: an independent Claude Code agent with no access to the conversation that drafted the script. It received the script, the DAX query, the Power BI export, both output files, the extract, the Assignment 6 script, the raw CSVs and the DAX definitions.

Verdict: no correctness bugs that affect the results.
- Same results: it re-ran the script and got 36/36 and 24/24, with byte-identical outputs.
- Independent check: it recomputed the firm cards, all region splits and all six UHNW cards with its own code. Every value matched `powerbi_values.csv` to at least 12 significant digits.
- Confirmed correct: the per-cell `LASTNONBLANK` logic, the `SAMEPERIODLASTYEAR` shift, the `DIVIDE` blank handling, the Fee Yield denominator, the alpha suspect-filter order, and the DAX `CALCULATE` filters matching the pandas contexts.
- Excel explanation: it simulated Excel's ~10-significant-digit rounding and reproduced the false mismatches.

What it flagged, and what I changed:

| # | Finding | Severity | Change |
|---|---|---|---|
| 1 | A tier or region row missing from `powerbi_values.csv` crashed the extract check with a numpy type error, so no report was written. | Medium | `compare()` now returns NaN plus a note for a missing value. `extract_check()` converts with `pd.to_numeric(errors="coerce")`, so a missing row is reported as a mismatch. |
| 2 | The UHNW alpha row never tests the `is_return_suspect = 0` filter, because UHNW has no suspect rows in 2024. A measure that forgot the filter would still have matched. | Medium (weak test) | Added `AUM-Weighted Alpha` and `Alpha Signal` for Retail (148 suspect rows: 2.40% with the filter, 7.62% without). The DAX query was regenerated, so there are now 38 rows. |
| 3 | When this year's Ending AUM is blank, DAX treats BLANK − LY as −LY, but pandas returned NaN for AUM Change, Market Change and YoY. | Low (not triggered) | Added a `dax_sub()` helper: blank only when both sides are blank, otherwise blank counts as 0. It is used in all three measures, and `aum_yoy` now reuses `aum_change`. |
| 4 | `net_flows` returned 0 where DAX returns BLANK, when there are transactions but no deposits or withdrawals. | Low (not triggered) | Deposits and withdrawals are each blank when they have no rows, combined through `dax_sub()`. |
| 5 | The extract check could skip a whole tier or region that was missing from the extract. `groupby().sum()` also turned a blank into 0. | Low | The check is now built from the 8 expected slices, so a missing slice counts as a mismatch. It uses `sum(min_count=1)` and asserts exactly 24 rows. |
| 6 | `FORMAT` follows the model's number format, so a comma-decimal locale would turn values into numbers 10¹² too large. | Low | The DAX query now uses `FORMAT(…, "0.000000000000", "en-US")`, and `parse_number` rejects ambiguous number formats. |
| 7 | A slice that was blank on both sides counted as a match, so a typo in a tier name would pass. | Low | Blank on both sides is now a mismatch, because every reconciled 2024 card should have a value. Text measures must also be non-blank. |
| 8 | Every run overwrote the DAX file; extra rows in the Power BI file were ignored without a warning; an unparseable value stopped the script. | Nit | The DAX file is written only with `--write-dax`, or when it doesn't exist. Unused Power BI rows are listed. An unparseable value becomes a mismatch with a note. |

Also noted, no change:
- The 0.0001 absolute tolerance on alpha is loose, about 0.7% of 1.41%. It is the Assignment 6 tolerance the spec requires.
- The region join choice can't be tested with this data, because the fact `advisor_id` always equals `dim_client.advisor_id`.

## Part D.3 — Extract check

`01_reconcile_kpis.py` sums the 2024 rows of `data/growth_extract.csv` by client tier (3 rows) and by region (5 rows), for Net Flows, Market Change and AUM Change. It compares each sum with the matching row of `kpi_reconciliation.csv`, against both the pandas value and the Power BI value, within $0.01. The result is written to `reports/extract_check.csv`.

Result:
- Against pandas: all 24 rows match. The largest difference is $0.000001, which is float rounding.
- Against Power BI: all 24 rows match within $0.01.

The script prints `24/24 extract rows match`.

The extract and the KPI script are written separately. They agree because both:
- assign region through the fact row's advisor, the same relationship the Power BI model uses;
- read ending AUM from the last snapshot in each cell (Dec 1, 2024);
- define net flows as deposits minus withdrawals.

## Part D.4 — Filter audit

Read from the saved report definition (`dashboard/hw07.pbix`, Report/definition). There are no bookmarks and no hidden visuals.

### Report level
- Filters on all pages: none.

### Page 1 — Growth Drivers
- Page-level filters: none.

Visual-level filters and slicers:

| Visual | Filter | Changes a number? |
|---|---|---|
| Year slicer | `dim_date[year] = 2024` (single select, synced with Page 2 via sync group `year`) | Yes, by design. The selection is visible on the slicer, and the titles and alt text name the year. |
| Client tier slicer | No selection (all tiers) | No. When used, the selection is visible on the slicer. |
| By-year stacked column (V2) | `dim_date[year] >= 2021` | Hides 2020, which has no prior year and so no Market Change. Not silent: the axis shows 2021–2024, and `Alt V2` uses the same ≥ 2021 rule. |
| All other visuals | No visual-level filters (only field-well cards with no condition) | No |

Edited interactions (read from the saved file after the final fix):

| Source | Target | Setting | Why it's safe |
|---|---|---|---|
| Year slicer | By-year chart (V2) | None | V2 is meant to show 2021–2024 as context. Its axis shows all four years, so it is visibly not filtered to 2024. |
| Year slicer | Waterfall, all 4 cards, tier bar, region bar, client tier slicer | Filter (saved explicitly; same as the default) | Every 2024 number on the page follows the slicer. |
| By-year chart (V2) | Waterfall, all 4 cards, tier bar, region bar, both slicers | None | Clicking a year column only highlights that column. It can't change or blank any 2024 number on the page. |
| Tier bar (V3) | Waterfall, all 4 cards, region bar, by-year chart, both slicers | Filter (saved explicitly) | Clicking a tier filters the whole page to that tier. The selected bar is highlighted, so the filter is visible. |
| Client tier slicer | Region bar | Filter (same as the default) | The slicer selection is visible. |

All remaining interactions are Power BI defaults: a click filters the other visuals. For example, clicking a region bar filters the cards and the waterfall to that region. The selected bar is highlighted and the others fade, so the change is visible.

Problem found and fixed during the audit:
- While I was editing interactions, the year slicer was set to None on the Ending AUM and Net Flows cards.
- The Net Flows card silently showed $327.44M, the all-years total, next to cards showing 2024 values. The waterfall also lost its year and showed "Select one year to see the AUM bridge".
- The reconciliation still passed, because the DAX export query sets `year = 2024` itself. That means reconciliation alone could not catch a filter-context bug on the page. Only reading the saved interactions caught it.
- Fix: all year-slicer interactions were reset to Filter, except V2. The card now shows $77.51M, matching the reconciled value.

`(Blank)` in the year slicer:
- Cause: the inactive relationship `dim_client[client_since] → dim_date[date]`. 1,532 of 2,500 clients joined before 2020, outside `dim_date` (2020–2024), so Power BI adds a blank date member.
- Impact: none. No fact row is outside `dim_date`; I checked fees, transactions and snapshots. The slicer is saved on 2024, so the blank value is never selected.

### Page 2 — Segment Detail (drill-through)
- Page-level filters: the drill-through filters `dim_client[client_tier]` and `dim_advisor[region]`, set by the drill. Keep all filters is on, so Page 1's year and tier slicer selections carry over.
  - Not silent: the `Segment Subtitle` card prints the tier, the region (when one is selected), the year and the client count, for example "UHNW · 2024 · 244 clients".

Visual-level filters and slicers:

| Visual | Filter | Changes a number? |
|---|---|---|
| Year slicer | Synced copy of Page 1's slicer (same sync group), 2024 | It can't disagree with Page 1, because sync keeps a single selection. |
| Top 10 clients table | Top N = 10 on `dim_client[Client]` by `[Ending AUM]` | Limits rows only. The title says "Top 10 clients by ending AUM", and `Client` includes the client ID so clients with the same name are not merged. |
| All other visuals | No visual-level filters | No |

Edited interactions: none.

Conclusion:
- Every filter that changes a number is shown on the page: the slicers, the V2 axis, the drill-through subtitle and the Top 10 title.
- Every edited interaction keeps all numbers visible: the None settings only stop the context chart (V2) from being filtered or from filtering other visuals. The Filter settings match the defaults.
- The one silent change found during the audit was fixed: the Net Flows card was showing the all-years total.
- No filter changes a reconciled number silently. The reconciled values in `kpi_reconciliation.csv` use only `year = 2024` plus the tier or region being tested, which matches what the cards show with the saved slicer state.
