# HW06 – Wildcat Capital Measures

All measures live in the `_Measures` table.
Assumes `dim_date` is marked as a date table and related to `fact_portfolio_snapshot[snapshot_date]`, `fact_fees[fee_date]` and `fact_transactions[txn_date]`.

Additivity patterns:
- SUM – fully additive; summing across any dimension (including time) is valid.
- Last balance – semi-additive; additive across clients/advisors, but across time take the value at the last snapshot.
- Recompute-and-weight – a ratio or weighted average; recomputed from its components in every filter context, never summed.

---

## Base measures (from the ICEs)

```DAX
Total Fees = SUM ( fact_fees[amount] )
```
- Pattern: SUM
- Meaning: Total advisory revenue Wildcat billed in the selected period.
- Format: Currency, 0 decimals

```DAX
Deposit   = CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Deposit" )
Withdraws = CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Withdrawal" )
Net Flows = [Deposit] - [Withdraws]
```
- Pattern: SUM
- Meaning: Net new money clients brought in (deposits minus withdrawals), separate from market performance.
- Format: Currency, 0 decimals

---

## 0. AUM (naive SUM)

```DAX
AUM (naive SUM) = SUM ( fact_portfolio_snapshot[aum] )
```
- Pattern: SUM (applied incorrectly to a balance)
- Meaning: Shows the trap: it adds monthly balances across dates (about 11× Ending AUM within a year and about 44× over all 5 years), so it never goes on a report.
- Labeled in the model: its Description in `hw06.pbix` reads "WRONG – sums a balance across dates (≈44× Ending AUM over 5 years). For demonstration only; never put on a report."
- Format: Currency, 0 decimals

## 1. Ending AUM

```DAX
Ending AUM =
CALCULATE (
    SUM ( fact_portfolio_snapshot[aum] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )
)
```
- Pattern: Last balance
- Meaning: The assets Wildcat actually manages at the end of the selected period, which is the firm's headline size number.
- Format: Currency, 0 decimals

## 2. Ending Clients

```DAX
Ending Clients =
CALCULATE (
    DISTINCTCOUNT ( fact_portfolio_snapshot[client_id] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )
)
```
- Pattern: Last balance
- Meaning: How many clients hold assets with Wildcat at the end of the period.
- Format: Whole number

## 3. Avg AUM per Client

```DAX
Avg AUM per Client = DIVIDE ( [Ending AUM], [Ending Clients] )
```
- Pattern: Recompute-and-weight
- Meaning: The typical relationship size, used to tell whether a book is built on a few large clients or many small ones.
- Format: Currency, 0 decimals

## 4. Ending AUM LY and AUM YoY %

```DAX
Ending AUM LY = CALCULATE ( [Ending AUM], SAMEPERIODLASTYEAR ( dim_date[date] ) )

AUM YoY % = DIVIDE ( [Ending AUM] - [Ending AUM LY], [Ending AUM LY] )
```
- Pattern: Last balance (LY); Recompute-and-weight (YoY %)
- Meaning: How much the managed asset base grew compared with the same point a year ago.
- Format: Currency, 0 decimals (LY); Percentage, 1 decimal (YoY %)

## 5. Ending AUM PM and AUM MoM %

```DAX
Ending AUM PM = CALCULATE ( [Ending AUM], DATEADD ( dim_date[date], -1, MONTH ) )

AUM MoM % = DIVIDE ( [Ending AUM] - [Ending AUM PM], [Ending AUM PM] )
```
- Pattern: Last balance (PM); Recompute-and-weight (MoM %)
- Meaning: Short-term month-over-month change in assets, which shows market swings or large inflows and outflows quickly.
- Format: Currency, 0 decimals (PM); Percentage, 1 decimal (MoM %)

## 6. Avg Monthly AUM

```DAX
Avg Monthly AUM =
DIVIDE (
    SUM ( fact_portfolio_snapshot[aum] ),
    DISTINCTCOUNT ( fact_portfolio_snapshot[snapshot_date] )
)
```
- Pattern: Recompute-and-weight
- Meaning: The average assets managed across the period, which is the fairer base for revenue because fees are earned every month, not only at period end.
- Format: Currency, 0 decimals

## 7. Fee Yield (bps)

```DAX
Fee Yield (bps) =
DIVIDE (
    [Total Fees] * 12 * 10000,
    SUM ( fact_portfolio_snapshot[aum] )
)
```
- Pattern: Recompute-and-weight (across two fact tables)
- Meaning: The annualized price Wildcat effectively charges per dollar managed, in basis points; a falling yield signals fee compression or discounting.
- Format: Decimal number, 1 decimal

## 8. Organic Growth Rate

```DAX
Organic Growth Rate = DIVIDE ( [Net Flows], [Ending AUM LY] )
```
- Pattern: Recompute-and-weight
- Meaning: Growth from winning new money rather than from market gains, which is the purest measure of the sales and retention engine.
- Format: Percentage, 1 decimal

## 9. AUM-Weighted Alpha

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
- Pattern: Recompute-and-weight (at the last balance date)
- Meaning: How much the average dollar Wildcat manages beat or trailed its benchmark year to date, with suspect returns excluded so bad data doesn't distort the result.
- Format: Percentage, 2 decimals

## 10. Alpha Signal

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
- Pattern: Recompute-and-weight (derived from #9)
- Meaning: A plain-English flag a manager can scan to see which advisors or segments are adding value and which need attention.
- Format: Text

## 11. Top 10 Client Share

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
- Pattern: Last balance, then recompute-and-weight
- Meaning: Concentration risk: the share of the current book that leaves if the ten biggest clients in this slice walk away.
- Format: Percentage, 1 decimal

---

# Design questions

Evidence for every number below comes from `scripts/02_design_questions.py`, which reads only the Wildcat Capital Clean CSVs.

## (a) Ending AUM vs. SUMX over clients

| Calculation (no filters) | Value |
|---|---|
| `Ending AUM` | $12,729,572,078.86 |
| `SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] )` | $13,149,297,713.80 |
| Difference | $419,725,634.94 |

`Ending AUM` finds one last date for the whole firm (Dec 1, 2024) and sums every balance on that date.
`SUMX` iterates client by client, and the context transition gives each client their own last snapshot. For the 2,325 clients still with Wildcat that is Dec 2024, but for the 175 clients who left (13 last seen in 2022, 162 in 2023; all `is_active = False`) it picks up their final balance from before they left. The $419.7M difference is exactly the sum of those departed clients' last balances. That money is no longer managed by Wildcat; it is double-counted history.

"How much do we manage today?" → `Ending AUM` = $12.73B. The SUMX version breaks the semi-additive rule: the "last date" must be decided once for the filter context, not separately per client.

## (b) 2024 Fee Yield (43.2 bps) vs. Effective Fee Rate (45.5 bps)

| 2024 | Formula | Value |
|---|---|---|
| `Fee Yield (bps)` | fees × 12 × 10,000 ÷ Σ snapshot `aum` | 43.15 bps |
| `Effective Fee Rate (bps)` (ICE 9) | fees × 12 × 10,000 ÷ Σ `fact_fees[aum_basis]` | 45.53 bps |

Both use the same $48.7M of 2024 fees; only the denominator differs. The fee rows themselves are internally consistent (amount = aum_basis × bps_charged ÷ 12 on every row), so the gap is not a pricing error. Matching each 2024 snapshot client-month to `fact_fees` shows:

- 27,900 client-months hold AUM, but 1,684 (6.0%) have no fee row at all: 1,082 different clients, spread across every tier, account type and month.
- AUM with a fee row = $128.39B, exactly Σ `aum_basis`. AUM with no fee row = $7.07B (5.2% of the denominator).
- 45.53 bps × 94.78% billed share = 43.15 bps. The missing fee rows explain the entire gap.

Data limitation: `fact_fees` is incomplete relative to `fact_portfolio_snapshot`. About 6% of client-months carry assets but no billing record, and the data cannot tell us whether those months were genuinely waived or the fee records are simply missing. Effective Fee Rate measures the price on billed assets; Fee Yield measures revenue on all managed assets. If the gaps are missing records, Fee Yield understates revenue; if they are real waivers, the 2.4 bps gap is about $3.4M a year of leakage worth investigating.

## (c) Why last snapshot only, and why exclude suspects

Last snapshot only: `active_alpha_ytd` is a year-to-date running number. The December value already includes January through November, so it is a balance-like (semi-additive) value, not a flow. Averaging all twelve 2024 snapshots mixes January's one-month alpha with December's full-year alpha. The result is 0.32% instead of the true 1.45%, because 2024's weighted YTD alpha built from −0.01% in January to 1.45% in December. Like AUM, it must be read at the last date in the filter.

Exclude `is_return_suspect = 1`: 148 of 2,325 Dec 2024 rows are flagged. Their alpha ranges from −120.9% to +7,133.8%, values that are impossible for real portfolios and almost certainly data errors. One such row can dominate an average.

| Dec 1, 2024 snapshot | Suspects excluded (2,177 rows) | Suspects included (2,325 rows) |
|---|---|---|
| AUM-weighted alpha | 1.45% ← the measure | 1.67% |
| Simple mean of `active_alpha_ytd` | 0.88% | 15.56% |

The simple mean of the clean rows (0.88%) is below the weighted value because large accounts outperformed small ones. The weighted figure answers "how did the average dollar do?", which is what matters to the firm. Including suspects inflates the weighted figure modestly (the flagged accounts are mostly small) but makes the simple mean meaningless (15.6%).

## (d) Organic growth by client tier, 2024

| Tier | Organic Growth Rate | AUM YoY % | Net flows | Market & other change | Share of net flows | Share of AUM |
|---|---|---|---|---|---|---|
| HNW | 1.2% | 19.6% | $25.2M | $393.1M | 32.6% | 20.0% |
| Retail | 9.9% | 19.1% | $44.2M | $41.5M | 57.0% | 4.2% |
| UHNW | 0.1% | 19.6% | $8.1M | $1,572.5M | 10.5% | 75.8% |
| Total | 0.7% | 19.6% | $77.5M | $2,007.1M | 100% | 100% |

What it says: Wildcat's 19.6% AUM growth in 2024 was almost entirely market-driven. Net new money added only 0.7 points, and the other ~18.9 points came from investment returns. Every tier grew about 19–20%, but for very different reasons. Retail is the only tier where new money matters: 9.9% organic, and 57% of the firm's net flows from a tier holding just 4% of the assets. UHNW, three-quarters of AUM, grew 0.1% organically. Its growth was nearly all market performance, so the biggest book is essentially flat on new business.

What it does not tell you:
- Where the money came from. Client counts are identical in Dec 2023 and Dec 2024, and no client has `client_since` in 2024. All 2024 flows are top-ups from existing clients, not new client acquisition, and the rate cannot separate the two anyway.
- Profitability. A dollar of Retail flow earns about 83 bps against about 36 bps for UHNW, but the rate treats every dollar equally. Retail's $44M is also small next to a 1% swing in UHNW's $9.6B.
- Retention or gross activity. Net flows hide large gross movements; Retail deposited $245M and withdrew $201M. A small net number can mask heavy churn.
- The true market effect. AUM change minus flows lumps together returns, fees and any data gaps. `client_tier` is the client's current tier, so movement between tiers isn't captured either.
- Persistence. It is one year with a strong market, and says nothing about whether the pattern will repeat.
