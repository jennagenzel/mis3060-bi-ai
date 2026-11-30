# Executive Summary — Where did Wildcat Capital's 2024 AUM growth come from?

## Summary

Wildcat Capital's assets under management grew 19.6% in 2024, from $10.64 billion to $12.73 billion; that growth came from markets, not new funds. Of the $2.08 billion increase, Market Change contributed $2.01 billion (96%). Net new money added only $77.5 million (4%), an organic growth rate of 0.7%.

UHNW clients drove the increase: they added $1.58 billion, about three-quarters of the firm's increase, and $1.57 billion of that was Market Change. Retail is the only tier where new money mattered: $44.2 million of its $85.7 million increase, about half, came from net flows. By region, the Northeast added the most ($735 million), followed by the Mid-Atlantic ($621 million). In every region Market Change far outweighed net flows. Retail portfolios also beat their benchmarks (2.40% AUM-weighted alpha, "Outperforming"), while UHNW was in line (1.41%).

Limitation: Market Change is a residual. It includes investment performance plus fees and other cash effects, so it is not a pure measure of market return. Year-end AUM is also the December 1 snapshot, so December's flows fall outside it.

## Audit table

Every number and claim in the summary traces to a measure and a row of `reports/kpi_reconciliation.csv`. All 38 rows match Power BI and pandas within tolerance. 

| # | Number or claim in the summary | Measure | Reconciliation row(s) (`measure`, `slice`) | Check | Status |
|---|---|---|---|---|---|
| 1 | AUM grew 19.6% | AUM YoY % | `AUM YoY %`, `2024` = 0.195830 | 19.58% → 19.6% | Correct |
| 2 | From $10.64 billion | Ending AUM LY | `Ending AUM LY`, `2024` = 10,644,971,737.00 | → $10.64B | Correct |
| 3 | To $12.73 billion | Ending AUM | `Ending AUM`, `2024` = 12,729,572,078.86 | → $12.73B | Correct |
| 4 | A $2.08 billion increase | Ending AUM − Ending AUM LY (= AUM Change) | Rows #2 and #3 | 12,729.57M − 10,644.97M = 2,084.60M → $2.08B | Correct |
| 5 | Market Change contributed $2.01 billion (96%) | Market Change | `Market Change`, `2024` = 2,007,087,286.60 | 2,007.09 ÷ 2,084.60 = 96.3% | Correct |
| 6 | Net new money added $77.5 million (4%) | Net Flows | `Net Flows`, `2024` = 77,513,055.26 | 77.51 ÷ 2,084.60 = 3.7% → 4% | Correct |
| 7 | Organic growth rate 0.7% | Organic Growth Rate | `Organic Growth Rate`, `2024` = 0.007282 | 0.73% → 0.7% | Correct |
| 8 | "that growth came from markets, not new funds" | Market Change vs Net Flows | Rows #5 and #6 | 2,007M vs 78M | Correct |
| 9 | UHNW added $1.58 billion | AUM Change | `AUM Change`, `2024 tier UHNW` = 1,580,576,488.73 | → $1.58B | Correct |
| 10 | About three-quarters of the firm's increase | AUM Change (UHNW ÷ firm) | `2024 tier UHNW` and row #4 | 1,580.58 ÷ 2,084.60 = 75.8% | Correct |
| 11 | $1.57 billion of UHNW's gain was Market Change | Market Change | `Market Change`, `2024 tier UHNW` = 1,572,474,887.34 | → $1.57B | Correct |
| 12 | Retail $44.2 million from net flows | Net Flows | `Net Flows`, `2024 tier Retail` = 44,184,047.61 | → $44.2M | Correct |
| 13 | Retail $85.7 million increase | AUM Change | `AUM Change`, `2024 tier Retail` = 85,656,849.22 | → $85.7M | Correct |
| 14 | About half of Retail's increase came from net flows | Net Flows ÷ AUM Change | Rows #12 and #13 | 44.18 ÷ 85.66 = 51.6% | Correct |
| 15 | "Retail is the only tier where new money mattered" | Net Flows ÷ AUM Change, by tier | `2024 tier HNW` and `2024 tier UHNW` rows for both measures | HNW 25.23 ÷ 418.37 = 6.0%; UHNW 8.10 ÷ 1,580.58 = 0.5%; Retail 51.6% | Correct |
| 16 | Northeast added the most, $735 million | AUM Change | `AUM Change`, `2024 region Northeast` = 735,281,889.54 | Largest of the 5 regions | Correct |
| 17 | Followed by the Mid-Atlantic, $621 million | AUM Change | `AUM Change`, `2024 region Mid-Atlantic` = 620,983,194.54 | 2nd largest; Southeast is 496M | Correct |
| 18 | "In every region Market Change far outweighed net flows" | Market Change vs Net Flows | All 10 `2024 region …` rows for the two measures | Smallest ratio: Northeast 703.1M vs 32.2M (22×) | Correct |
| 19 | Retail alpha 2.40%, "Outperforming" | AUM-Weighted Alpha; Alpha Signal | `AUM-Weighted Alpha`, `2024 detail Retail` = 0.024041; `Alpha Signal`, `2024 detail Retail` = Outperforming | 2.40% ≥ 2% threshold | Correct |
| 20 | UHNW in line (1.41%) | AUM-Weighted Alpha; Alpha Signal | `AUM-Weighted Alpha`, `2024 detail UHNW` = 0.014097; `Alpha Signal`, `2024 detail UHNW` = In line | Between −2% and +2% | Correct |
| 21 | Limitation: Market Change includes "investment performance plus fees and other cash effects" | Market Change definition | n/a: assignment caveat (Starting point); README D.4; Page 1 caveat text box | Matches the required caveat | Corrected (see below) |
| 22 | Limitation: year-end AUM is the December 1 snapshot; December flows fall outside it | Ending AUM (LASTNONBLANK) | n/a: data property. Verified in `data/README.md`: every year's last snapshot is `YYYY-12-01`, and `net_flows` sums `txn_date` through Dec 31. | | Correct |

### Corrections from Claude's draft

Claude's first draft, written from the pasted verified values, got every number right. One claim was wrong, and I corrected it (row 21):

- Draft: "Market Change … overstates pure market return."
- Problem: Market Change is a residual that includes fees and other cash effects. Advisory fees reduce AUM, so they push Market Change below pure investment performance. The residual can be off in either direction, so "overstates" is not supported.
- Corrected to: "so it is not a pure measure of market return". This matches the assignment's caveat and the Page 1 text box.

I also left out a claim I considered adding, "every region grew 19–20%", because regional YoY % is not a reconciled row.

