# Model metadata – hw06.pbix

Exported from Power BI DAX query view with the three queries in `powerbi_dax_guide.md` §2: columns, relationships and measures. The result grids were copied and laid out as tables. For relationships, internal ID, name and model GUID fields are left out.

What the metadata does not include (supplied in the prompt in `dax_session.md`):
- `fact_portfolio_snapshot` has one row per client per month; snapshot and fee dates are the 1st of the month.
- `aum` is a balance (semi-additive).
- `bps_charged` and `active_alpha_ytd` are rates; `active_alpha_ytd` is year-to-date.

## 1. Columns (93)
```DAX
EVALUATE
SELECTCOLUMNS (
    FILTER ( INFO.VIEW.COLUMNS (), [DataCategory] <> "RowNumber" ),
    [Table], "Column", [Name], [DataType], "DAX formula", [Expression], [IsHidden]
)
ORDER BY [Table]
```
| Table | Column | DataType | DAX formula | IsHidden |
|---|---|---|---|---|
| _Measures | Column | Integer |   | true |
| DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | Date | Date |   | true |
| DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | Day | Integer | `DAY([Date])` | true |
| DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | Quarter | Text | `"Qtr " & [QuarterNo]` | true |
| DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | QuarterNo | Integer | `INT(([MonthNo] + 2) / 3)` | true |
| DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | Month | Text | `FORMAT([Date], "MMMM")` | true |
| DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | MonthNo | Integer | `MONTH([Date])` | true |
| DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa | Year | Integer | `YEAR([Date])` | true |
| dim_advisor | first_name | Text |   | false |
| dim_advisor | Advisor | Text | `[first_name] & " " & [last_name]` | false |
| dim_advisor | certifications | Text |   | false |
| dim_advisor | aum_target_mm | Integer |   | false |
| dim_advisor | years_experience | Integer |   | false |
| dim_advisor | region | Text |   | false |
| dim_advisor | last_name | Text |   | false |
| dim_advisor | advisor_id | Integer |   | false |
| dim_benchmark | benchmark_id | Integer |   | false |
| dim_benchmark | ticker_proxy | Text |   | false |
| dim_benchmark | asset_class | Text |   | false |
| dim_benchmark | name | Text |   | false |
| dim_client | last_name | Text |   | false |
| dim_client | first_name | Text |   | false |
| dim_client | client_id | Integer |   | false |
| dim_client | zip_code | Text |   | false |
| dim_client | risk_profile | Text |   | false |
| dim_client | client_tier | Text |   | false |
| dim_client | primary_account_type | Text |   | false |
| dim_client | initial_aum | Number |   | false |
| dim_client | client_since | Date |   | false |
| dim_client | advisor_id | Integer |   | false |
| dim_client | is_active | True/False |   | false |
| dim_client | state | Text |   | false |
| dim_client | city | Text |   | false |
| dim_client | age | Integer |   | false |
| dim_date | is_quarter_end | Integer |   | false |
| dim_date | date_id | Integer |   | false |
| dim_date | Date | Date |   | false |
| dim_date | Year | Integer |   | false |
| dim_date | Quarter | Integer |   | false |
| dim_date | Month | Integer |   | false |
| dim_date | month_name | Text |   | false |
| dim_date | week_of_year | Integer |   | false |
| dim_date | day_of_week | Text |   | false |
| dim_date | is_month_end | Integer |   | false |
| dim_date | is_year_end | Integer |   | false |
| dim_date | is_trading_day | Integer |   | false |
| dim_security | ticker | Text |   | false |
| dim_security | security_id | Integer |   | false |
| dim_security | expense_ratio_bps | Integer |   | false |
| dim_security | is_etf | True/False |   | false |
| dim_security | benchmark_id | Integer |   | false |
| dim_security | sector | Text |   | false |
| dim_security | asset_class | Text |   | false |
| dim_security | name | Text |   | false |
| fact_fees | bps_charged | Number |   | false |
| fact_fees | aum_basis | Number |   | false |
| fact_fees | fee_type | Text |   | false |
| fact_fees | fee_id | Integer |   | false |
| fact_fees | client_id | Integer |   | false |
| fact_fees | advisor_id | Integer |   | false |
| fact_fees | fee_date | Date |   | false |
| fact_fees | amount | Number |   | false |
| fact_portfolio_snapshot | Year | Integer |   | false |
| fact_portfolio_snapshot | benchmark_return_ytd | Number |   | false |
| fact_portfolio_snapshot | return_ytd | Number |   | false |
| fact_portfolio_snapshot | aum | Number |   | false |
| fact_portfolio_snapshot | Month | Integer |   | false |
| fact_portfolio_snapshot | active_alpha_ytd | Number |   | false |
| fact_portfolio_snapshot | snapshot_date | Date |   | false |
| fact_portfolio_snapshot | benchmark_id | Integer |   | false |
| fact_portfolio_snapshot | advisor_id | Integer |   | false |
| fact_portfolio_snapshot | client_id | Integer |   | false |
| fact_portfolio_snapshot | snapshot_id | Integer |   | false |
| fact_portfolio_snapshot | is_return_suspect | Integer |   | false |
| fact_portfolio_snapshot | account_type | Text |   | false |
| fact_portfolio_snapshot | cash_pct | Number |   | false |
| fact_transactions | txn_id | Integer |   | false |
| fact_transactions | price | Number |   | false |
| fact_transactions | amount | Number |   | false |
| fact_transactions | is_post_departure_txn | Integer |   | false |
| fact_transactions | client_id | Integer |   | false |
| fact_transactions | shares | Number |   | false |
| fact_transactions | advisor_id | Integer |   | false |
| fact_transactions | security_id | Integer |   | false |
| fact_transactions | txn_date | Date |   | false |
| fact_transactions | txn_type | Text |   | false |
| LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | QuarterNo | Integer | `INT(([MonthNo] + 2) / 3)` | true |
| LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | Month | Text | `FORMAT([Date], "MMMM")` | true |
| LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | MonthNo | Integer | `MONTH([Date])` | true |
| LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | Year | Integer | `YEAR([Date])` | true |
| LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | Date | Date |   | true |
| LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | Day | Integer | `DAY([Date])` | true |
| LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8 | Quarter | Text | `"Qtr " & [QuarterNo]` | true |

## 2. Relationships (13)
```DAX
EVALUATE INFO.VIEW.RELATIONSHIPS ()
```
| Relationship | IsActive | CrossFilteringBehavior | FromCardinality | ToCardinality | State |
|---|---|---|---|---|---|
| `'fact_transactions'[advisor_id] *[<-]1 'dim_advisor'[advisor_id]` | true | OneDirection | Many | One | Ready |
| `'fact_transactions'[client_id] *[<-]1 'dim_client'[client_id]` | true | OneDirection | Many | One | Ready |
| `'fact_transactions'[security_id] *[<-]1 'dim_security'[security_id]` | true | OneDirection | Many | One | Ready |
| `'fact_transactions'[txn_date] *[<-]1 'dim_date'[date]` | true | OneDirection | Many | One | Ready |
| `'fact_portfolio_snapshot'[advisor_id] *[<-]1 'dim_advisor'[advisor_id]` | true | OneDirection | Many | One | Ready |
| `'fact_portfolio_snapshot'[benchmark_id] *[<-]1 'dim_benchmark'[benchmark_id]` | true | OneDirection | Many | One | Ready |
| `'fact_portfolio_snapshot'[client_id] *[<-]1 'dim_client'[client_id]` | true | OneDirection | Many | One | Ready |
| `'fact_portfolio_snapshot'[snapshot_date] *[<-]1 'dim_date'[date]` | true | OneDirection | Many | One | Ready |
| `'fact_fees'[advisor_id] *[<-]1 'dim_advisor'[advisor_id]` | true | OneDirection | Many | One | Ready |
| `'fact_fees'[client_id] *[<-]1 'dim_client'[client_id]` | true | OneDirection | Many | One | Ready |
| `'fact_fees'[fee_date] *[<-]1 'dim_date'[date]` | true | OneDirection | Many | One | Ready |
| `'dim_client'[client_since] *[<-]1 'LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8'[Date]` | true | OneDirection | Many | One | Ready |
| `'dim_security'[benchmark_id] *[<-]1 'dim_benchmark'[benchmark_id]` | true | OneDirection | Many | One | Ready |

## 3. Measures (29)
```DAX
EVALUATE
SELECTCOLUMNS (
    INFO.VIEW.MEASURES (),
    [Table], "Measure", [Name], "DAX formula", [Expression], [FormatString], [State]
)
```
> `FormatString` came back blank for every measure in this export, although the formats are applied (currency, % and bps show in the report visuals). `State` is Valid for all 29 measures.

| Table | Measure | FormatString | State |
|---|---|---|---|
| _Measures | Total Fees |   | Valid |
| _Measures | Fee Charges |   | Valid |
| _Measures | Fee-Paying Clients |   | Valid |
| _Measures | Largest Fee |   | Valid |
| _Measures | Transaction Count |   | Valid |
| _Measures | Snapshot Rows |   | Valid |
| _Measures | Avg Fee per Charge |   | Valid |
| _Measures | Effective Fee Rate (bps) |   | Valid |
| _Measures | Perf Fee Share |   | Valid |
| _Measures | Avg Fees per Client |   | Valid |
| _Measures | AUM-Weighted Alpha |   | Valid |
| _Measures | Est. ETF Expense on Buys |   | Valid |
| _Measures | Deposit |   | Valid |
| _Measures | Withdraws |   | Valid |
| _Measures | Net Flows |   | Valid |
| _Measures | AUM (naive SUM) |   | Valid |
| _Measures | Ending AUM |   | Valid |
| _Measures | Ending Clients |   | Valid |
| _Measures | Avg AUM per Client |   | Valid |
| _Measures | Ending AUM LY |   | Valid |
| _Measures | AUM YoY % |   | Valid |
| _Measures | Ending AUM PM |   | Valid |
| _Measures | AUM MoM % |   | Valid |
| _Measures | Avg Monthly AUM |   | Valid |
| _Measures | Fee Yield (bps) |   | Valid |
| _Measures | Organic Growth Rate |   | Valid |
| _Measures | Alpha Signal |   | Valid |
| _Measures | Top 10 Client Share |   | Valid |
| _Measures | AUM-Weighted Alpha (Claude) |   | Valid |

### Measure formulas

Total Fees
```DAX
Total Fees =
sum(fact_fees[amount])
```

Fee Charges
```DAX
Fee Charges =
COUNTROWS(fact_fees)
```

Fee-Paying Clients
```DAX
Fee-Paying Clients =
DISTINCTCOUNT(fact_fees[client_id])
```

Largest Fee
```DAX
Largest Fee =
max(fact_fees[amount])
```

Transaction Count
```DAX
Transaction Count =
COUNTROWS(fact_transactions)
```

Snapshot Rows
```DAX
Snapshot Rows =
countrows(fact_portfolio_snapshot)
```

Avg Fee per Charge
```DAX
Avg Fee per Charge =
DIVIDE( [Total Fees], [Fee Charges])
```

Effective Fee Rate (bps)
```DAX
Effective Fee Rate (bps) =
DIVIDE([Total Fees]*12*10000, sum(fact_fees[aum_basis]))
```

Perf Fee Share
```DAX
Perf Fee Share =
DIVIDE(CALCULATE([Total Fees], fact_fees[fee_type] = "Performance"), [Total Fees])
```

Avg Fees per Client
```DAX
Avg Fees per Client =
DIVIDE([Total Fees], [Fee-Paying Clients])
```

AUM-Weighted Alpha
```DAX
AUM-Weighted Alpha =
VAR LastSnap =
    LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )
RETURN
    CALCULATE (
        DIVIDE (
            SUMX (
                fact_portfolio_snapshot,
                fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd]
            ),
            SUM ( fact_portfolio_snapshot[aum] )
        ),
        LastSnap,
        fact_portfolio_snapshot[is_return_suspect] = 0
    )
```

Est. ETF Expense on Buys
```DAX
Est. ETF Expense on Buys =
CALCULATE(sumx(fact_transactions, fact_transactions[amount]*RELATED(dim_security[expense_ratio_bps])/10000), fact_transactions[txn_type]="Buy")
```

Deposit
```DAX
Deposit =
CALCULATE(sum(fact_transactions[amount]), fact_transactions[txn_type]="Deposit")
```

Withdraws
```DAX
Withdraws =
CALCULATE(sum(fact_transactions[amount]), fact_transactions[txn_type]="Withdrawal")
```

Net Flows
```DAX
Net Flows =
[Deposit] - [Withdraws]
```

AUM (naive SUM)
```DAX
AUM (naive SUM) =
SUM ( fact_portfolio_snapshot[aum] )
```

Ending AUM
```DAX
Ending AUM =
CALCULATE (
    SUM ( fact_portfolio_snapshot[aum] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )
)
```

Ending Clients
```DAX
Ending Clients =
CALCULATE (
    DISTINCTCOUNT ( fact_portfolio_snapshot[client_id] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )
)
```

Avg AUM per Client
```DAX
Avg AUM per Client =
DIVIDE ( [Ending AUM], [Ending Clients] )
```

Ending AUM LY
```DAX
Ending AUM LY =
CALCULATE ( [Ending AUM], SAMEPERIODLASTYEAR ( dim_date[date] ) )
```

AUM YoY %
```DAX
AUM YoY % =
DIVIDE ( [Ending AUM] - [Ending AUM LY], [Ending AUM LY] )
```

Ending AUM PM
```DAX
Ending AUM PM =
CALCULATE ( [Ending AUM], DATEADD ( dim_date[date], -1, MONTH ) )
```

AUM MoM %
```DAX
AUM MoM % =
DIVIDE ( [Ending AUM] - [Ending AUM PM], [Ending AUM PM] )
```

Avg Monthly AUM
```DAX
Avg Monthly AUM =
DIVIDE (
    SUM ( fact_portfolio_snapshot[aum] ),
    DISTINCTCOUNT ( fact_portfolio_snapshot[snapshot_date] )
)
```

Fee Yield (bps)
```DAX
Fee Yield (bps) =
DIVIDE (
    [Total Fees] * 12 * 10000,
    SUM ( fact_portfolio_snapshot[aum] )
)
```

Organic Growth Rate
```DAX
Organic Growth Rate =
DIVIDE ( [Net Flows], [Ending AUM LY] )
```

Alpha Signal
```DAX
Alpha Signal =
VAR a = [AUM-Weighted Alpha]
RETURN
    IF (
        ISBLANK ( a ),
        BLANK (),
        SWITCH (
            TRUE (),
            a >= 0.02,  "Outperforming",
            a <= -0.02, "Lagging",
            "In line"
        )
    )
```

Top 10 Client Share
```DAX
Top 10 Client Share =
VAR LastSnap =
    LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )
VAR Top10 =
    CALCULATETABLE (
        TOPN ( 10, VALUES ( dim_client[client_id] ), CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) ),
        LastSnap
    )
RETURN
    DIVIDE (
        CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), Top10, LastSnap ),
        CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), LastSnap )
    )
```

AUM-Weighted Alpha (Claude)
```DAX
AUM-Weighted Alpha (Claude) =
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
```
