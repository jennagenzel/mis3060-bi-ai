# Verification: AUM-Weighted Alpha (measure 9)

Prompts and responses are in `dax_session.md`. Model metadata is in `model_metadata.md`.

## Did Claude's measure run as written? What did its test query return?

Yes. Claude's measure ran without changes. Its test query defines the measure in a `DEFINE MEASURE` block, which overrides the saved model version, so running the query tested Claude's exact DAX. All three results returned values (alpha shown to 4 decimals; DAX query view rounds to 2):

| Slice | Last snapshot | AUM-Weighted Alpha |
|---|---|---:|
| Grand total | 2024-12-01 | 0.0145 |
| 2020 / 2021 / 2022 / 2023 / 2024 | 1 Dec of each year | −0.0068 / −0.0016 / 0.0285 / 0.0177 / 0.0145 |
| 2024 HNW / Retail / UHNW | 2024-12-01 | 0.0140 / 0.0240 / 0.0141 |

The test query's two diagnostic measures (`_AUM Included` and `_AUM Excluded (suspect)`) did not work as written. See "What I changed" below.

## Which rows of measure_reconciliation.csv prove it?

Lines 13, 25, 34, 43, 52, 61, 69, 78 and 87 of `reports/measure_reconciliation.csv` (the same row numbers in Excel, with the header as row 1): the nine `AUM-Weighted Alpha` slices (Total, 2020–2024, and 2024 HNW, Retail and UHNW). All nine show `match = True`, with Power BI and pandas agreeing to within about 4 × 10⁻¹³. Every value from Claude's test query above equals the `powerbi_value` in the same row.

## Edge cases checked

1. Grand total. With no filters, the measure picks 2024-12-01 and returns 0.01448, the same as the 2024 row (rows 13 and 61). Claude predicted this, and it held. It shows the measure uses only the last snapshot rather than averaging all 60 months.
2. `dim_date[year]` = 2022. The measure returns 0.0285. In pandas, weighting every 2022 month instead of only December gives 0.0106, and keeping suspect rows on 2022-12-01 gives 0.0307. The measure matches neither, which confirms that both the last-snapshot filter and the suspect filter are working.
3. The 2024 tier table. All three tiers pick 2024-12-01. The suspect AUM removed is $15,543,506.10, all of it in Retail; HNW and UHNW show a blank "AUM Excluded" because they have no suspect rows that month. This is the slice where excluding suspect rows changes the result.

## What I changed and why

The measure: nothing. Claude's measure is saved in `hw06.pbix` exactly as written in Response 1, as a separate measure named `AUM-Weighted Alpha (Claude)` in `_Measures`. I kept it next to my own `AUM-Weighted Alpha` rather than replacing mine. The two differ only in how they find the last date: mine uses `LASTNONBLANK(dim_date[date], CALCULATE(SUM(aum)))` and Claude's uses `MAX(fact_portfolio_snapshot[snapshot_date])`. Both pick the last date that has snapshot rows. My version produced the values in `measure_reconciliation.csv`, and Claude's version (run through the test query's `DEFINE` block) returned identical values at all nine slices, so no change was needed.

Evidence for this:
- `alpha_comparison.png` (in this folder) shows both saved measures side by side in a table visual by `dim_date[year]`. They are identical in every year and on the total row: −0.68%, −0.16%, 2.85%, 1.77%, 1.45%, and 1.45% total.
- In DAX query view I also compared the two saved measures at 6 decimals, with a `Diff` column (`[AUM-Weighted Alpha] - [AUM-Weighted Alpha (Claude)]`), for the grand total, each year and each 2024 tier. `Diff` was 0 on all nine rows.

![Mine vs. Claude's AUM-Weighted Alpha by year](alpha_comparison.png)

The test query: I fixed the two diagnostic measures. They used a measure inside the CALCULATE filter (`dim_date[Date] = [_Last Snapshot]`). DAX evaluates that measure once per date, and each date counts as its own "last snapshot", so the filter keeps all 60 months instead of one. At the grand total, AUM Included would be about $566 billion (every month's AUM added together) instead of $12.7 billion. The fix stores the date in a `VAR` first, as the main measure already does (Prompt 2 / Response 2 in `dax_session.md`). After the fix, AUM Included at the grand total is $12,714,028,572.76, which matches pandas.

## One claim confirmed

Claude claimed that for the 2024 tier table, "AUM Included plus AUM Excluded equals that tier's total AUM" on the last date. Confirmed in both tools. In pandas, Retail's total AUM on 2024-12-01 is $533,452,497.89. In Power BI, the fixed test query returned AUM Included of $517,908,991.79 and AUM Excluded of $15,543,506.10 for Retail, which add up to exactly that. HNW ($2,548,521,154.33) and UHNW ($9,647,598,426.64) have no suspect rows, so AUM Included equals their full total.
