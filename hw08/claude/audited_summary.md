# Audited AI-assisted summary (Part F.3)

## Claude Prompt

> Who I am: an analyst at Wildcat Capital, writing for the managing director.
> Goal: a 120–150-word summary of where 2024 AUM growth came from, in plain business language.
> Data: use ONLY these verified 2024 values (Assignment 6 measures):
> Ending AUM $12,729,572,078.86; Ending AUM 2023 $10,644,971,737.00; AUM YoY 19.58%; Net Flows $77,513,055.26;
> Market Change $2,007,087,286.60; Organic Growth 0.73%. By tier (AUM change / net flows): UHNW $1,580,576,488.73 / $8,101,601.39;
> HNW $418,367,003.91 / $25,227,406.26; Retail $85,656,849.22 / $44,184,047.61. By region (AUM change / net flows / market change):
> Northeast $735,281,889.54 / $32,200,393.44 / $703,081,496.10; Mid-Atlantic $620,983,194.54 / $22,187,226.96 / $598,795,967.58;
> Southeast $496,043,396.47 / $16,770,096.18 / $479,273,300.29; West $171,831,010.00 / $4,556,108.98 / $167,274,901.02;
> Midwest $60,460,851.31 / $1,799,229.70 / $58,661,621.61. AUM-weighted alpha: UHNW 1.41% (In line), Retail 2.40% (Outperforming).
> Business rules: Market Change is a residual (includes fees and other cash effects), not a pure market return. Do not add any number I did not give you.
> How to work with me: one paragraph, no bullet points; round to the precision a managing director would read.


<!-- app:start -->
###  Final Draft: Summary for the managing director (2024)

Wildcat Capital's assets under management grew 19.6% in 2024, from $10.64 billion to $12.73 billion, and markets did almost all of the work. Market Change added $2.01 billion, 96% of the $2.08 billion increase, while net new money added only $77.5 million, an organic growth rate of 0.7%. UHNW clients drove the dollars: they added $1.58 billion, about three-quarters of the firm's gain, almost entirely from markets. Retail is the only tier where new money mattered, supplying $44.2 million of its $85.7 million increase. The Northeast added the most of any region ($735.3 million), and Market Change outweighed net flows in every region. Retail portfolios beat their benchmarks (2.40% AUM-weighted alpha), while UHNW was in line (1.41%). Market Change is a residual that also includes fees and other cash effects, so it is not a pure market return.

### Audit table

Every number traces to a function in `wildcat/metrics.py` and to a test in `tests/test_metrics.py` or a row of the Assignment 7 reconciliation (`hw07/reports/kpi_reconciliation.csv`, Power BI = pandas). All 2024, all tiers and regions unless stated.

| # | Number in the summary | Metric function | Test / reconciliation row | Check |
|---|---|---|---|---|
| 1 | AUM grew 19.6% | `growth_split(df, 2024)["aum_yoy"]` | `test_growth_split_2024`; row `AUM YoY %, 2024` = 0.195830 | 19.58% → 19.6% ✅ |
| 2 | from $10.64 billion | `growth_split(...)["ending_aum_ly"]` | `test_growth_split_2024`; row `Ending AUM LY, 2024` = 10,644,971,737.00 | ✅ |
| 3 | to $12.73 billion | `ending_aum()` | `test_firm_2024_checkpoint_2b`; row `Ending AUM, 2024` = 12,729,572,078.86 | ✅ |
| 4 | Market Change $2.01 billion | `growth_split(...)["market_change"]` | `test_growth_split_2024`; row `Market Change, 2024` = 2,007,087,286.60 | ✅ |
| 5 | 96% of the $2.08 billion increase | `market_change` ÷ `aum_change` | rows #3 − #2 = 2,084,600,341.86; 2,007.09 ÷ 2,084.60 = 96.3% | ✅ |
| 6 | net new money $77.5 million | `net_flows()` | `test_firm_2024_checkpoint_2b`; row `Net Flows, 2024` = 77,513,055.26 | ✅ |
| 7 | organic growth 0.7% | `growth_split(...)["organic_growth"]` | `test_growth_split_2024`; row `Organic Growth Rate, 2024` = 0.007282 | 0.73% → 0.7% ✅ |
| 8 | UHNW added $1.58 billion | `growth_by(df, 2024, "client_tier")["aum_change"]` | row `AUM Change, 2024 tier UHNW` = 1,580,576,488.73 | ✅ |
| 9 | about three-quarters of the gain | UHNW `aum_change` ÷ firm `aum_change` | rows #8 and #5: 1,580.58 ÷ 2,084.60 = 75.8% | ✅ |
| 10 | almost entirely from markets (UHNW) | `growth_by(...)["market_change"]` | row `Market Change, 2024 tier UHNW` = 1,572,474,887.34 (99.5%) | ✅ |
| 11 | Retail: $44.2 million of its $85.7 million | `growth_by(...)` `net_flows`, `aum_change` | rows `Net Flows, 2024 tier Retail` = 44,184,047.61; `AUM Change, 2024 tier Retail` = 85,656,849.22 | 51.6% from flows ✅ |
| 12 | "the only tier where new money mattered" | `net_flows` ÷ `aum_change` by tier | HNW 25.23 ÷ 418.37 = 6.0%; UHNW 8.10 ÷ 1,580.58 = 0.5%; Retail 51.6% | ✅ |
| 13 | Northeast added the most ($735.3 million) | `growth_by(df, 2024, "region")` | `test_segment_northeast_region_2024`; row `AUM Change, 2024 region Northeast` = 735,281,889.54 (largest of 5) | ✅ |
| 14 | Market Change outweighed net flows in every region | `growth_by(... "region")` | all 10 region rows; smallest ratio Northeast 703.08 vs 32.20 (22×) | ✅ |
| 15 | Retail alpha 2.40%, beat benchmarks | `weighted_alpha()`, `alpha_signal()` | `test_alpha_excludes_suspect_returns`; row `AUM-Weighted Alpha, 2024 detail Retail` = 0.024041, `Outperforming` | ✅ |
| 16 | UHNW in line (1.41%) | `weighted_alpha()`, `alpha_signal()` | `test_segment_uhnw_2024`; row `AUM-Weighted Alpha, 2024 detail UHNW` = 0.014097, `In line` | ✅ |
| 17 | Market Change is a residual (caveat) | definition in `growth_split()` | About page → Data limitations; Growth Overview caveat | ✅ |
<!-- app:end -->
