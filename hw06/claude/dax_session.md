# Claude-assisted measure – session log

Measure chosen: #9 `AUM-Weighted Alpha`
Tool: Claude Desktop (new chat)
Workflow: Draft → Test → Debug → Review

> Note on the metadata: Prompt 1 was sent with an earlier export: `INFO.VIEW.TABLES()`, `INFO.VIEW.COLUMNS()` and `INFO.VIEW.RELATIONSHIPS()`, as quoted below. `model_metadata.md` was later re-exported with the three queries in guide §2 (columns, relationships and measures). The prompt is kept exactly as it was sent. Claude's measure uses only base columns, so the missing measures list did not affect its output.

---

## Prompt 1

> I'm building a DAX measure in Power BI Desktop for a wealth-management  model (Wildcat Capital). My model metadata, exported with INFO.VIEW.TABLES(), INFO.VIEW.COLUMNS() and INFO.VIEW.RELATIONSHIPS(), is pasted below.
>
> Things the metadata cannot tell you:
> - Grain of `fact_portfolio_snapshot`: one row per client per month. `snapshot_date` is always the 1st of the month (60 months, Jan 2020 – Dec 2024). Each client has one account, and no client/date pair appears twice. Clients who leave simply stop having rows, so not every client has a row on every date.
> - `aum` is a balance (semi-additive): it can be summed across clients on one date, but never across dates.
> - `active_alpha_ytd` is year-to-date: the portfolio's return minus its benchmark return from Jan 1 to that snapshot date, stored as a decimal (0.02 = 2%). The December value already contains the whole year.
> - `is_return_suspect` is 1 when the return data for that row is flagged as unreliable, and 0 otherwise.
> - `dim_date` is marked as the date table and related to `fact_portfolio_snapshot[snapshot_date]`. All measures live in a `_Measures` table.
>
> Business definition: `AUM-Weighted Alpha` = `active_alpha_ytd` weighted by `aum`, at the last snapshot in the current filter context, excluding rows where `is_return_suspect = 1`. It must work in a card with no filters, in a table by `dim_date[year]`, and in a table by `dim_client[client_tier]` filtered to 2024.
>
> Please give me:
> 1. The DAX for the measure.
> 2. An explanation of its filter context: how the "last snapshot" date is chosen, what happens on the grand total, in a single year, and for one client tier, and why the suspect filter is placed where it is.
> 3. A DAX test query I can run in DAX query view that returns the measure for the grand total, for each year, and for each client tier in 2024.
>
> Metadata:
>
> ### 1. Tables (11)
> ```DAX
> EVALUATE INFO.VIEW.TABLES()
> ```
> | Table | DataCategory | IsHidden | StorageMode | Expression (calculated tables) |
> |---|---|---|---|---|
> | fact_transactions | Regular | false | Import |   |
> | DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | Regular | true | Import | `Calendar(Date(2015,1,1), Date(2015,1,1))` |
> | fact_portfolio_snapshot | Regular | false | Import |   |
> | fact_fees | Regular | false | Import |   |
> | dim_advisor | Regular | false | Import |   |
> | dim_benchmark | Regular | false | Import |   |
> | dim_client | Regular | false | Import |   |
> | LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | Regular | true | Import | `Calendar(Date(Year(MIN('dim_client'[client_since])), 1, 1), Date(Year(MAX('dim_client'[client_since])), 12, 31))` |
> | dim_date | Time | false | Import |   |
> | dim_security | Regular | false | Import |   |
> | _Measures | Regular | false | Import | `Row("Column", BLANK())` |
>
> > `DateTableTemplate_…` and `LocalDateTable_…` are Power BI's automatic date tables (Auto date/time). `dim_date` has DataCategory Time, so it is marked as the date table.
>
> ### 2. Columns (93)
> ```DAX
> EVALUATE INFO.VIEW.COLUMNS()
> ```
> | Table | Column | DataType | Type | DataCategory | IsHidden | SummarizeBy | FormatString | Expression |
> |---|---|---|---|---|---|---|---|---|
> | fact_transactions | txn_id | Integer | Data | Regular | false | Sum | 0 |   |
> | fact_transactions | client_id | Integer | Data | Regular | false | None | 0 |   |
> | fact_transactions | advisor_id | Integer | Data | Regular | false | None | 0 |   |
> | fact_transactions | security_id | Integer | Data | Regular | false | None | 0 |   |
> | fact_transactions | txn_date | Date | Data | Regular | false | None | Long Date |   |
> | fact_transactions | txn_type | Text | Data | Regular | false | None |   |   |
> | fact_transactions | shares | Number | Data | Regular | false | Sum |   |   |
> | fact_transactions | price | Number | Data | Regular | false | Sum |   |   |
> | fact_transactions | amount | Number | Data | Regular | false | Sum |   |   |
> | fact_transactions | is_post_departure_txn | Integer | Data | Regular | false | Sum | 0 |   |
> | DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | Date | Date | CalculatedTableColumn | PaddedDateTableDates | true | None | General Date |   |
> | DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | Year | Integer | Calculated | Years | true | None | 0 | `YEAR([Date])` |
> | DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | MonthNo | Integer | Calculated | MonthOfYear | true | None | 0 | `MONTH([Date])` |
> | DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | Month | Text | Calculated | Months | true | None |   | `FORMAT([Date], "MMMM")` |
> | DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | QuarterNo | Integer | Calculated | QuarterOfYear | true | None | 0 | `INT(([MonthNo] + 2) / 3)` |
> | DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | Quarter | Text | Calculated | Quarters | true | None |   | `"Qtr " & [QuarterNo]` |
> | DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | Day | Integer | Calculated | DayOfMonth | true | None | 0 | `DAY([Date])` |
> | fact_portfolio_snapshot | snapshot_id | Integer | Data | Regular | false | Sum | 0 |   |
> | fact_portfolio_snapshot | client_id | Integer | Data | Regular | false | None | 0 |   |
> | fact_portfolio_snapshot | advisor_id | Integer | Data | Regular | false | None | 0 |   |
> | fact_portfolio_snapshot | benchmark_id | Integer | Data | Regular | false | None | 0 |   |
> | fact_portfolio_snapshot | snapshot_date | Date | Data | Regular | false | None | Long Date |   |
> | fact_portfolio_snapshot | Year | Integer | Data | Regular | false | Sum | 0 |   |
> | fact_portfolio_snapshot | Month | Integer | Data | Regular | false | Sum | 0 |   |
> | fact_portfolio_snapshot | aum | Number | Data | Regular | false | Sum |   |   |
> | fact_portfolio_snapshot | return_ytd | Number | Data | Regular | false | Sum |   |   |
> | fact_portfolio_snapshot | benchmark_return_ytd | Number | Data | Regular | false | Sum |   |   |
> | fact_portfolio_snapshot | active_alpha_ytd | Number | Data | Regular | false | Sum |   |   |
> | fact_portfolio_snapshot | cash_pct | Number | Data | Regular | false | Sum |   |   |
> | fact_portfolio_snapshot | account_type | Text | Data | Regular | false | None |   |   |
> | fact_portfolio_snapshot | is_return_suspect | Integer | Data | Regular | false | Sum | 0 |   |
> | fact_fees | fee_id | Integer | Data | Regular | false | Sum | 0 |   |
> | fact_fees | client_id | Integer | Data | Regular | false | None | 0 |   |
> | fact_fees | advisor_id | Integer | Data | Regular | false | None | 0 |   |
> | fact_fees | fee_date | Date | Data | Regular | false | None | Long Date |   |
> | fact_fees | fee_type | Text | Data | Regular | false | None |   |   |
> | fact_fees | aum_basis | Number | Data | Regular | false | Sum |   |   |
> | fact_fees | bps_charged | Number | Data | Regular | false | Sum |   |   |
> | fact_fees | amount | Number | Data | Regular | false | Sum |   |   |
> | dim_advisor | advisor_id | Integer | Data | Regular | false | None | 0 |   |
> | dim_advisor | first_name | Text | Data | Regular | false | None |   |   |
> | dim_advisor | last_name | Text | Data | Regular | false | None |   |   |
> | dim_advisor | region | Text | Data | Regular | false | None |   |   |
> | dim_advisor | years_experience | Integer | Data | Regular | false | Sum | 0 |   |
> | dim_advisor | aum_target_mm | Integer | Data | Regular | false | Sum | 0 |   |
> | dim_advisor | certifications | Text | Data | Regular | false | None |   |   |
> | dim_advisor | Advisor | Text | Calculated | Regular | false | None |   | `[first_name] & " " & [last_name]` |
> | dim_benchmark | benchmark_id | Integer | Data | Regular | false | None | 0 |   |
> | dim_benchmark | name | Text | Data | Regular | false | None |   |   |
> | dim_benchmark | asset_class | Text | Data | Regular | false | None |   |   |
> | dim_benchmark | ticker_proxy | Text | Data | Regular | false | None |   |   |
> | dim_client | client_id | Integer | Data | Regular | false | None | 0 |   |
> | dim_client | first_name | Text | Data | Regular | false | None |   |   |
> | dim_client | last_name | Text | Data | Regular | false | None |   |   |
> | dim_client | age | Integer | Data | Regular | false | Sum | 0 |   |
> | dim_client | city | Text | Data | Regular | false | None |   |   |
> | dim_client | state | Text | Data | Regular | false | None |   |   |
> | dim_client | zip_code | Text | Data | Regular | false | None |   |   |
> | dim_client | risk_profile | Text | Data | Regular | false | None |   |   |
> | dim_client | client_tier | Text | Data | Regular | false | None |   |   |
> | dim_client | primary_account_type | Text | Data | Regular | false | None |   |   |
> | dim_client | initial_aum | Number | Data | Regular | false | Sum |   |   |
> | dim_client | client_since | Date | Data | Regular | false | None | Long Date |   |
> | dim_client | advisor_id | Integer | Data | Regular | false | Sum | 0 |   |
> | dim_client | is_active | True/False | Data | Regular | false | None | "TRUE";"TRUE";"FALSE" |   |
> | LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | Date | Date | CalculatedTableColumn | PaddedDateTableDates | true | None | General Date |   |
> | LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | Year | Integer | Calculated | Years | true | None | 0 | `YEAR([Date])` |
> | LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | MonthNo | Integer | Calculated | MonthOfYear | true | None | 0 | `MONTH([Date])` |
> | LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | Month | Text | Calculated | Months | true | None |   | `FORMAT([Date], "MMMM")` |
> | LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | QuarterNo | Integer | Calculated | QuarterOfYear | true | None | 0 | `INT(([MonthNo] + 2) / 3)` |
> | LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | Quarter | Text | Calculated | Quarters | true | None |   | `"Qtr " & [QuarterNo]` |
> | LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | Day | Integer | Calculated | DayOfMonth | true | None | 0 | `DAY([Date])` |
> | dim_date | date_id | Integer | Data | Regular | false | Sum | 0 |   |
> | dim_date | Date | Date | Data | Regular | false | None | Long Date |   |
> | dim_date | Year | Integer | Data | Regular | false | Sum | 0 |   |
> | dim_date | Quarter | Integer | Data | Regular | false | Sum | 0 |   |
> | dim_date | Month | Integer | Data | Regular | false | Sum | 0 |   |
> | dim_date | month_name | Text | Data | Regular | false | None |   |   |
> | dim_date | week_of_year | Integer | Data | Regular | false | Sum | 0 |   |
> | dim_date | day_of_week | Text | Data | Regular | false | None |   |   |
> | dim_date | is_month_end | Integer | Data | Regular | false | Sum | 0 |   |
> | dim_date | is_quarter_end | Integer | Data | Regular | false | Sum | 0 |   |
> | dim_date | is_year_end | Integer | Data | Regular | false | Sum | 0 |   |
> | dim_date | is_trading_day | Integer | Data | Regular | false | Sum | 0 |   |
> | dim_security | security_id | Integer | Data | Regular | false | None | 0 |   |
> | dim_security | ticker | Text | Data | Regular | false | None |   |   |
> | dim_security | name | Text | Data | Regular | false | None |   |   |
> | dim_security | asset_class | Text | Data | Regular | false | None |   |   |
> | dim_security | sector | Text | Data | Regular | false | None |   |   |
> | dim_security | benchmark_id | Integer | Data | Regular | false | None | 0 |   |
> | dim_security | is_etf | True/False | Data | Regular | false | None | "TRUE";"TRUE";"FALSE" |   |
> | dim_security | expense_ratio_bps | Integer | Data | Regular | false | Sum | 0 |   |
> | _Measures | Column | Integer | CalculatedTableColumn | Regular | true | Sum | 0 |   |
>
> ### 3. Relationships (13)
> ```DAX
> EVALUATE INFO.VIEW.RELATIONSHIPS()
> ```
> | Relationship | IsActive | CrossFilteringBehavior | FromCardinality | ToCardinality |
> |---|---|---|---|---|
> | `'fact_transactions'[advisor_id] *[<-]1 'dim_advisor'[advisor_id]` | true | OneDirection | Many | One |
> | `'fact_transactions'[client_id] *[<-]1 'dim_client'[client_id]` | true | OneDirection | Many | One |
> | `'fact_transactions'[security_id] *[<-]1 'dim_security'[security_id]` | true | OneDirection | Many | One |
> | `'fact_transactions'[txn_date] *[<-]1 'dim_date'[date]` | true | OneDirection | Many | One |
> | `'fact_portfolio_snapshot'[advisor_id] *[<-]1 'dim_advisor'[advisor_id]` | true | OneDirection | Many | One |
> | `'fact_portfolio_snapshot'[benchmark_id] *[<-]1 'dim_benchmark'[benchmark_id]` | true | OneDirection | Many | One |
> | `'fact_portfolio_snapshot'[client_id] *[<-]1 'dim_client'[client_id]` | true | OneDirection | Many | One |
> | `'fact_portfolio_snapshot'[snapshot_date] *[<-]1 'dim_date'[date]` | true | OneDirection | Many | One |
> | `'fact_fees'[advisor_id] *[<-]1 'dim_advisor'[advisor_id]` | true | OneDirection | Many | One |
> | `'fact_fees'[client_id] *[<-]1 'dim_client'[client_id]` | true | OneDirection | Many | One |
> | `'fact_fees'[fee_date] *[<-]1 'dim_date'[date]` | true | OneDirection | Many | One |
> | `'dim_client'[client_since] *[<-]1 'LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8'[Date]` | true | OneDirection | Many | One |
> | `'dim_security'[benchmark_id] *[<-]1 'dim_benchmark'[benchmark_id]` | true | OneDirection | Many | One |

## Response 1
Claude Desktop, new chat. Full response:

"the measure:
AUM-Weighted Alpha =
VAR LastSnapshot =
    MAX ( fact_portfolio_snapshot[snapshot_date] )   -- last date that actually has rows in context
RETURN
    CALCULATE (
        DIVIDE (
            SUMX (
                fact_portfolio_snapshot,
                fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd]
            ),
            SUM ( fact_portfolio_snapshot[aum] )
        ),
        dim_date[Date] = LastSnapshot,
        fact_portfolio_snapshot[is_return_suspect] = 0
    )

Set the format string to 0.00%. Put it in _Measures.

2. How the filter context works

How the “last snapshot” date is chosen

LastSnapshot is the latest snapshot_date among the fact rows visible in the current context. It is evaluated before CALCULATE changes anything.

It deliberately does not use LASTDATE(dim_date[Date]) or MAX(dim_date[Date]). Those return the last calendar day, for example 31 Dec 2024. Snapshots only exist on the 1st of each month, so that date would have no rows and the measure would return blank.

Reading the date from the fact table also means it respects every other filter. For a client tier, it is the last date on which that tier had rows.

How CALCULATE applies the date

dim_date[Date] = LastSnapshot filters the date dimension rather than the fact column, which is the usual best practice.

Because dim_date is marked as the date table, filtering its date column makes DAX also remove other filters on dim_date, such as Year. That causes no problem here. The single date was already chosen inside the original context, so the result is identical.

Inside that one date, the numerator is Σ(aum × alpha) and the denominator is Σ aum. Both are summed across clients on one date only, which is the only valid way to add a semi-additive balance.

Grand total (card with no filters)

LastSnapshot = 1 Dec 2024.
The result is the AUM-weighted Dec-2024 YTD alpha. That covers the full 2024 year, across every client who still has a row on that date.

A single year (table by dim_date[Year])

Each row’s LastSnapshot is 1 Dec of that year.
Because active_alpha_ytd is year-to-date, the December value already represents the whole year.
Nothing is summed across months. Summing YTD returns over months would be wrong in two ways: it would double count, and it would add balances across dates.

One client tier in 2024

The context is tier = X and Year = 2024.
LastSnapshot is the latest 2024 date with rows for that tier, normally 1 Dec 2024.
Clients in that tier who left mid-year have no December row, so they drop out. That is correct for a point-in-time balance weighting, because they hold no AUM at year end.
If you instead wanted each client’s own last snapshot, you would be mixing balances from different dates. That does not match your definition.

Why the suspect filter is where it is

It is inside CALCULATE, not in the MAX. The last snapshot is defined by which rows exist, not by data quality. Suppose every row on 1 Dec 2024 were flagged. Filtering before the MAX would silently fall back to November, showing an 11-month YTD figure under a “2024” label. With the current placement you get a blank instead, which is honest.
It applies to both the numerator and the denominator. Because it is a CALCULATE filter argument, it filters everything inside, including SUM(aum). If it applied only to the numerator, the suspect rows’ AUM would still be in the denominator. The weights would no longer sum to 1, and alpha would be biased toward zero.
It is a simple column predicate. It filters one column rather than using FILTER(fact_portfolio_snapshot, …) over the whole table. That keeps it efficient, and it intersects cleanly with any outside filters.

Model housekeeping

Use dim_date[Year] in visuals, not fact_portfolio_snapshot[Year]. Slicing by the fact table’s own Year and Month columns works by accident, but it bypasses the date table.
Set SummarizeBy to None on aum, active_alpha_ytd, return_ytd, benchmark_return_ytd, cash_pct and is_return_suspect. This stops anyone dragging in an implicit sum, which would be wrong across dates.
3. Test query (DAX query view)

The DEFINE MEASURE block uses the definition in the query, overriding the model version, so you can test before committing. It also adds diagnostic columns to verify the date chosen and the AUM excluded.

DEFINE
    MEASURE _Measures[AUM-Weighted Alpha] =
        VAR LastSnapshot = MAX ( fact_portfolio_snapshot[snapshot_date] )
        RETURN
            CALCULATE (
                DIVIDE (
                    SUMX ( fact_portfolio_snapshot,
                        fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd] ),
                    SUM ( fact_portfolio_snapshot[aum] )
                ),
                dim_date[Date] = LastSnapshot,
                fact_portfolio_snapshot[is_return_suspect] = 0
            )
    MEASURE _Measures[_Last Snapshot] =
        MAX ( fact_portfolio_snapshot[snapshot_date] )
    MEASURE _Measures[_AUM Included] =
        CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ),
            dim_date[Date] = [_Last Snapshot],
            fact_portfolio_snapshot[is_return_suspect] = 0 )
    MEASURE _Measures[_AUM Excluded (suspect)] =
        CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ),
            dim_date[Date] = [_Last Snapshot],
            fact_portfolio_snapshot[is_return_suspect] = 1 )

-- 1. Grand total
EVALUATE
ROW (
    "Last Snapshot", [_Last Snapshot],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "AUM Included", [_AUM Included],
    "AUM Excluded", [_AUM Excluded (suspect)]
)

-- 2. By year
EVALUATE
SUMMARIZECOLUMNS (
    dim_date[Year],
    "Last Snapshot", [_Last Snapshot],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "AUM Included", [_AUM Included],
    "AUM Excluded", [_AUM Excluded (suspect)]
)
ORDER BY dim_date[Year]

-- 3. By client tier, 2024
EVALUATE
SUMMARIZECOLUMNS (
    dim_client[client_tier],
    TREATAS ( { 2024 }, dim_date[Year] ),
    "Last Snapshot", [_Last Snapshot],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "AUM Included", [_AUM Included],
    "AUM Excluded", [_AUM Excluded (suspect)]
)
ORDER BY dim_client[client_tier]


What to expect from each result

Grand total: the row should show 1 Dec 2024. Its alpha should equal the 2024 row in result 2.
By year: you should get 2020–2024, each with a 1 Dec last snapshot. Years in dim_date with no snapshots drop out automatically, because all their measures are blank.
By client tier, 2024: each tier should normally show 1 Dec 2024. Within each date, AUM Included plus AUM Excluded equals that tier’s total AUM, so you can see how much the suspect filter removed.

If you delete the DEFINE block, the query tests the measure as it is saved in the model.
---

## Prompt 2

> Is this test query right?

```dax
DEFINE
    MEASURE _Measures[AUM-Weighted Alpha] =
        VAR LastSnapshot = MAX ( fact_portfolio_snapshot[snapshot_date] )
        RETURN
            CALCULATE (
                DIVIDE (
                    SUMX ( fact_portfolio_snapshot,
                        fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd] ),
                    SUM ( fact_portfolio_snapshot[aum] )
                ),
                dim_date[Date] = LastSnapshot,
                fact_portfolio_snapshot[is_return_suspect] = 0
            )
    MEASURE _Measures[_Last Snapshot] =
        MAX ( fact_portfolio_snapshot[snapshot_date] )
    MEASURE _Measures[_AUM Included] =
        CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ),
            dim_date[Date] = [_Last Snapshot],
            fact_portfolio_snapshot[is_return_suspect] = 0 )
    MEASURE _Measures[_AUM Excluded (suspect)] =
        CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ),
            dim_date[Date] = [_Last Snapshot],
            fact_portfolio_snapshot[is_return_suspect] = 1 )

-- 1. Grand total
EVALUATE
ROW (
    "Last Snapshot", [_Last Snapshot],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "AUM Included", [_AUM Included],
    "AUM Excluded", [_AUM Excluded (suspect)]
)

-- 2. By year
EVALUATE
SUMMARIZECOLUMNS (
    dim_date[Year],
    "Last Snapshot", [_Last Snapshot],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "AUM Included", [_AUM Included],
    "AUM Excluded", [_AUM Excluded (suspect)]
)
ORDER BY dim_date[Year]

-- 3. By client tier, 2024
EVALUATE
SUMMARIZECOLUMNS (
    dim_client[client_tier],
    TREATAS ( { 2024 }, dim_date[Year] ),
    "Last Snapshot", [_Last Snapshot],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "AUM Included", [_AUM Included],
    "AUM Excluded", [_AUM Excluded (suspect)]
)
ORDER BY dim_client[client_tier]
```


## Response 2

The main measure, AUM-Weighted Alpha, is correct. The bug is in the two diagnostic measures, _AUM Included and _AUM Excluded (suspect).

What is wrong

Both measures use a measure reference directly inside a CALCULATE filter:

    dim_date[Date] = [_Last Snapshot]

A boolean filter like this is evaluated once for every date in dim_date. For each date, [_Last Snapshot] is computed with that single date as the filter, so it returns that same date whenever a snapshot exists. The filter therefore keeps all 60 snapshot months instead of only the last one. Depending on the Power BI version, the query either errors or AUM Included shows about $566 billion (every month added together) instead of about $12.7 billion.

AUM-Weighted Alpha does not have this problem, because it captures the date in a VAR before CALCULATE runs.

The fix

Capture the last snapshot date in a VAR first, the same way the main measure does:

```dax
    MEASURE _Measures[_AUM Included] =
        VAR LastSnapshot = [_Last Snapshot]
        RETURN
            CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ),
                dim_date[Date] = LastSnapshot,
                fact_portfolio_snapshot[is_return_suspect] = 0 )
    MEASURE _Measures[_AUM Excluded (suspect)] =
        VAR LastSnapshot = [_Last Snapshot]
        RETURN
            CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ),
                dim_date[Date] = LastSnapshot,
                fact_portfolio_snapshot[is_return_suspect] = 1 )
```

The rest of the test query (the AUM-Weighted Alpha and _Last Snapshot measures and the three EVALUATE blocks) is unchanged.

Test results after the fix (DAX query view)

The results match values calculated independently from the CSV files in Python. DAX query view rounds alpha to 2 decimals; the full values are shown here.

1. Grand total

| Last Snapshot | AUM-Weighted Alpha | AUM Included | AUM Excluded |
|---|---:|---:|---:|
| 2024-12-01 | 0.0145 | 12,714,028,572.76 | 15,543,506.10 |

2. By year

| Year | Last Snapshot | AUM-Weighted Alpha | AUM Included | AUM Excluded |
|---|---|---:|---:|---:|
| 2020 | 2020-12-01 | −0.0068 | 8,120,077,423.96 | 10,113,365.41 |
| 2021 | 2021-12-01 | −0.0016 | 10,003,159,502.72 | 7,142,446.39 |
| 2022 | 2022-12-01 | 0.0285 | 9,302,568,019.09 | 5,591,267.44 |
| 2023 | 2023-12-01 | 0.0177 | 10,627,010,218.78 | 17,961,518.22 |
| 2024 | 2024-12-01 | 0.0145 | 12,714,028,572.76 | 15,543,506.10 |

3. By client tier, 2024

| Client tier | Last Snapshot | AUM-Weighted Alpha | AUM Included | AUM Excluded |
|---|---|---:|---:|---:|
| HNW | 2024-12-01 | 0.0140 | 2,548,521,154.33 | (blank) |
| Retail | 2024-12-01 | 0.0240 | 517,908,991.79 | 15,543,506.10 |
| UHNW | 2024-12-01 | 0.0141 | 9,647,598,426.64 | (blank) |

What the results confirm

- AUM Included is about $12.7 billion at the grand total, not about $566 billion, so only the last snapshot is counted.
- The grand total equals the 2024 row, as Response 1 predicted.
- AUM Excluded is blank for HNW and UHNW because no suspect rows exist for those tiers in December 2024; all suspect AUM that month belongs to Retail clients.
- The AUM-Weighted Alpha values match reports/powerbi_values.csv, so the saved measure was already correct. Only the diagnostic test measures needed the fix.

---
