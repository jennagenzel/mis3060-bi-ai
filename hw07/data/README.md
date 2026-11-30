# growth_extract.csv

Built by `scripts/00_make_extract.py` with pandas from the Wildcat Capital Clean CSVs (`../hw06/Wildcat Capital Clean/`), the same files the Assignment 6 script reads. Nothing comes from Power BI.

Grain: one row per year × client tier × region: 5 years (2020–2024) × 3 tiers × 5 regions = 75 rows.
Bridge: `ending_aum = ending_aum_ly + net_flows + market_change` holds on every row from 2021 on.

| Column | Type | Meaning |
|---|---|---|
| `year` | key | Calendar year (from `dim_date`) |
| `client_tier` | key | `dim_client[client_tier]`: Retail, HNW, UHNW |
| `region` | key | `dim_advisor[region]` of the advisor on the fact row (same relationship as the Power BI model) |
| `ending_aum` | balance | AUM on the last snapshot in the year for that cell (Power BI's `LASTNONBLANK` logic). In this data that is always the December snapshot dated `YYYY-12-01`. |
| `ending_aum_ly` | balance | `ending_aum` for the same tier × region one year earlier. Blank for 2020 (no prior year). |
| `net_flows` | flow | Deposits − withdrawals, summed over the calendar year by `txn_date` (same as the `Net Flows` measure). Negative means net outflow. |
| `market_change` | flow | `ending_aum − ending_aum_ly − net_flows`: change not explained by new money (performance, plus fees and other cash effects). Negative means a loss. Blank for 2020. |

All amounts are nominal US dollars, rounded to 2 decimals. A cell with no data would be left blank, as in Power BI, not written as $0; today all 75 cells have data.

## How to add these up

- Balances (`ending_aum`, `ending_aum_ly`) are point-in-time snapshots. You can add them across tiers and regions within one year. You cannot add them across years: summing five year-end balances is not "total AUM." To get a period's balance, take the last year in the period.
- Flows (`net_flows`, `market_change`) are amounts that happened during the year. You can add them across tiers, regions and years. For example, 2021–2024 market change totals $4.32B.
- Ratios such as YoY % or organic growth rate must be recalculated from the summed columns, never averaged across rows.

## Caveats

- The "year-end" snapshot is dated the 1st of December, but `net_flows` includes December transactions. That timing gap ends up in `market_change`.
- `net_flows` keeps the 516 deposit and withdrawal rows in 2023 flagged `is_post_departure_txn = 1`, because the Power BI `Net Flows` measure includes them.
- Clients who left before December drop out of `ending_aum` for that year. Their departure shows up in `market_change` unless it was recorded as a withdrawal.

- `client_tier` is each client's current tier, so a client who changed tier over time is counted in today's tier for every year.
- Region is fixed per client: no client changes advisor anywhere in the fact tables.

## Check totals (firm, 2024)

| Column | Total |
|---|---|
| `ending_aum` | $12,729,572,079 |
| `ending_aum_ly` | $10,644,971,737 |
| `net_flows` | $77,513,055 |
| `market_change` | $2,007,087,287 |

These match the Power BI measures for `dim_date[year] = 2024`.

## Review log (Claude Code review of `scripts/00_make_extract.py`)

Reviewer: an independent Claude Code agent with no access to the conversation that wrote the script. It received the script, this README, the source CSVs, my HW06 `measures.md` and the assignment spec.

Verdict: no correctness bugs or spec violations.
- Every cell: The reviewer recomputed all 75 rows × 4 measures from the raw CSVs, using Power BI's per-cell `LASTNONBLANK` logic. The largest difference was 9e-7.
- Spot checks: 2024 Retail/Northeast and 2022 UHNW/West match.
- Firm 2024: The totals match the Power BI values to the cent.
- Data rules confirmed:
  - The join keys are unique.
  - No client changes advisor.
  - Transaction amounts are all positive, so deposits minus withdrawals is correct.
  - The 516 post-departure rows and the $4.32B four-year market change in this README are correct.

What it flagged, and what I changed:

| # | Finding | Severity | Change |
|---|---|---|---|
| 1 | The December check only tests the whole firm. If one tier × region cell had no December rows, Power BI would use that cell's last earlier snapshot, but the script would write $0. | Low (latent) | Script: `ending_aum` now uses each cell's own last snapshot date in the year, exactly like `LASTNONBLANK`, and prints a note if that date isn't December. |
| 2 | Empty cells were filled with 0, but Power BI shows them as blank. | Low (latent) | Script: empty cells now stay blank. |
| 3 | Years came from `dim_date`, so a calendar extended into 2025 would break the run. | Low | Script: years now come from the fact data, with a check that every snapshot date falls inside `dim_date`. |
| 4 | `check()` hard-coded `YYYY-12-01`, which could disagree with `build()`. | Low | Script: `check()` now uses the last snapshot date in each year. |
| 5 | The internal checks aren't independent, and the bridge check can't fail. | Info | Script: added an external assertion that the 2024 totals tie to the four Power BI measure values within $0.01. |
| 6 | `DataFrame.map` needs pandas 2.1 or later. | Low | Script: switched to `to_string(float_format=...)`, which works on all versions. |
| 7 | The output path can't be changed. | Nit | Script: added an `--out` argument. |
| 8 | `Ending AUM` uses `COUNTROWS` in the PBIX but `SUM(aum)` in HW06 `measures.md`. | Nit | No change. With no zero or blank AUM rows, the two pick the same date. Noted here. |
| 9 | The README left out units, sign conventions, the current-tier limitation and fixed regions. | Nit | README: see below. |

The fixed script still produces the same 75 rows to the cent. Only the line endings differ between a Windows run and a Linux run.

What changed in this README because of the review:
- the `ending_aum` definition now describes the per-cell last-snapshot logic (#1)
- the blank-cell rule (#2)
- units and sign conventions for `net_flows` and `market_change` (#9)
- the current-tier and fixed-region caveats (#9)
- this review log
