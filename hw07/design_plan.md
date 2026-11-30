# Design Plan — Wildcat Capital 2024 AUM Growth Report

## 1. Audience and question

- Audience: The Wildcat Capital managing director, who needs a quick, defensible read on 2024 performance to discuss with partners.
- Question: "Where did 2024 growth come from — markets or new money — and which client segments and regions drove it?"
-10-second conclusion: AUM grew 19.6% (+$2.08B to $12.73B). About 96% of that came from markets (Market Change ≈ $2.01B), and only $78M (0.7% organic growth) came from net new money. Growth was broad across regions (all 19–20%). In dollars it was concentrated in UHNW, and Retail is the only segment where new money mattered.

## 2. Wireframes

Wireframe images are saved in `design/` (built before opening Power BI).

### Page 1 — Growth Drivers (Part B)

![Page 1 wireframe](design/page1_wireframe.png)

| ID | Visual | Fields / measures | Question it answers |
|---|---|---|---|
| S1 | Slicer (single select, saved with 2024 selected) | `dim_date[year]` | Which year are we analyzing? |
| S2 | Slicer (dropdown), the required second slicer | `dim_client[client_tier]` | Filter to a segment |
| S3 | Slicer (dropdown), optional | `dim_advisor[region]` | Filter to a region |
| K1 | Card (new) | `[Ending AUM]`, reference label `[AUM YoY %]` | How big are we, and how fast did we grow? |
| K2 | Card | `[Net Flows]` | How much new money came in? |
| K3 | Card | `[Market Change]` | How much came from markets? |
| K4 | Card | `[Organic Growth Rate]` | New money as a % of starting AUM |
| V1 | Waterfall | Category `Bridge Step[Step]`, Y `[Bridge Value]`; title = `[Title Bridge]` | Where did the dollar change come from? (main answer) |
| V2 | Stacked column | X `dim_date[year]` (2021–2024); Y `[Net Flows]` + `[Market Change]` stacked | Is 2024 unusual compared with other years? |
| V3 | Stacked bar, sorted by AUM change | Y `dim_client[client_tier]`; X `[Net Flows]` + `[Market Change]` | The split by client tier: which segments drove the dollars? (drill-through source) |
| V7 | Stacked bar, sorted by AUM change | Y `dim_advisor[region]`; X `[Net Flows]` + `[Market Change]`; title = `[Title Region]` | The split by region: which regions drove the dollars? (drill-through source) |
| T1 | Text box | Required Market Change caveat | What Market Change does and does not mean |

Week 11 formatting on Page 1:
- One accent: Market Change uses the same shade of blue everywhere, and Net Flows is the same shade of orange. Balances in the waterfall are neutral gray.
- Bars from zero: every axis starts at 0.
- Sorting: V3 and V7 are sorted descending by AUM change.
- Insight titles: every visual's title states the finding, not the field names.
- Alt text: every visual gets dynamic alt text through fx (section 6).

Helper for V1: an Enter Data table `Bridge Step` with columns `Step` and `Sort`: (Ending AUM 2023, 1), (Net Flows, 2), (Market Change, 3). Sort `Step` by `Sort`. The waterfall's automatic Total column equals Ending AUM 2024.

```DAX
Bridge Value =
SWITCH ( SELECTEDVALUE ( 'Bridge Step'[Step] ),
    "Ending AUM 2023", [Ending AUM LY],
    "Net Flows",       [Net Flows],
    "Market Change",   [Market Change] )
```

Caveat text (T1): "Market Change is the part of the year's AUM change not explained by net new money. It includes investment performance plus fees and other cash effects, so it is not a pure market return. Note: AUM snapshots are dated the 1st of each month, so December flows fall after the last snapshot."

### Page 2 — Which segments and regions drove it?

Note added after the build: this Page 2 plan was written before Part C was released. Part C then specified the page: a client-tier drill-through with five cards, an AUM trend and a top-10 client table. So the built Segment Detail page follows Part C, not the cards V4–V6 below.

As built, Segment Detail has:
- Drill-through on `dim_client[client_tier]` (and optionally `dim_advisor[region]`), with Keep all filters on
- Cards: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), and AUM-Weighted Alpha with Alpha Signal
- A line chart of Ending AUM by month
- A Top 10 clients table with data bars and YoY font rules
- The dynamic `Segment Subtitle` card and the back button

The segment and region comparison planned for V4–V6 is on Page 1 instead, in the tier and region bars (V3, V7) and their Organic Growth Rate tooltips.

![Page 2 wireframe](design/page2_wireframe.png)

| ID | Visual | Fields / measures | Question it answers |
|---|---|---|---|
| S1 | Year slicer (synced from Page 1) | `dim_date[year]` | Same year context as Page 1 |
| DT | Drill-through fields | `dim_client[client_tier]`, `dim_advisor[region]` | Arrive filtered to the segment clicked on Page 1 |
| K6 | Card | `[Ending Clients]` | How many clients? |
| K7 | Card | `[Avg AUM per Client]` | How big is a typical client? |
| K8 | Card | `[Top 10 Client Share]` | How concentrated is AUM? |
| K9 | Card | `[Fee Yield (bps)]` | Is the growth earning fees? |
| K10 | Card | `[AUM-Weighted Alpha]`, `[Alpha Signal]` | Did market gains beat the benchmark? |
| V4 | Clustered column | X `dim_client[client_tier]`; Y `[Organic Growth Rate]` | Which segment grows from new money? |
| V5 | Matrix | Rows `dim_advisor[region]`; values `[Ending AUM]`, `[AUM YoY %]`, `[Net Flows]`, `[Organic Growth Rate]`, `[Market Change]` | Which regions drove growth, in $ and %? |
| V6 | Scatter | X `[Organic Growth Rate]`; Y `[AUM YoY %]`; size `[Ending AUM]`; details `dim_advisor[Advisor]`; legend `dim_advisor[region]` | Is any advisor or region growing from new money rather than riding the market? |

## 3. Visual choices (Week 11 reasoning)

| ID | Visual | Data types | # measures | Analysis type | Why this visual |
|---|---|---|---|---|---|
| K1–K4, K6–K10 | Card | Single aggregate | 1 each | Single value / KPI | One number the reader must see first; cards are fastest to read. |
| V1 | Waterfall | Categorical steps + currency | 1 (switched) | Composition of change | Built to show how a start value moves to an end value through additive pieces. This directly answers "markets or new money." |
| V2 | Stacked column | Date (year) + 2 currency flows | 2 | Trend + composition | Few periods, two parts of one total, so stacked columns work. Both measures are flows, so stacking them across years is valid. Replaces the original dual-axis combo (see section 5). |
| V3 | Stacked bar | Categorical (3 tiers) + currency | 2 | Comparison + composition | Compares tiers while showing how each tier's change splits into flows vs. market. Horizontal bars keep labels readable. |
| V7 | Stacked bar | Categorical (5 regions) + currency | 2 | Comparison + composition | Same encoding as V3, so the reader compares regions the same way they compared tiers. Sorted so the biggest contributor (Northeast) is on top. |
| V4 | Clustered column | Categorical (3 tiers) + percent | 1 | Comparison | Few categories and one measure, so a column chart is the simplest comparison. Using a rate, not dollars, makes Retail's 9.9% visible next to UHNW's size. |
| V5 | Matrix | Categorical (5 regions) + 5 mixed measures | 5 | Comparison / lookup | Too many measures with mixed units (%, $) for one chart. A matrix with data bars and conditional color gives exact values and quick scanning. |
| V6 | Scatter | 2 continuous percents + size + category | 3 | Relationship / correlation | Tests whether growth (Y) depends on new money (X) across 25 advisors. A flat cloud near 19–20% shows growth was market-driven. |
| S1–S3 | Slicers | Categorical dimension columns | — | Filtering | Lets the reader re-ask the question for a year, segment or region. |

## 4. Interaction plan

Slicers
- `dim_date[year]`: single select, default 2024, synced across both pages (View → Sync slicers). Ending AUM LY and Market Change need a single-year context.
- `dim_client[client_tier]` and `dim_advisor[region]`: Page 1 only, dropdown style.

Edited interactions (Format → Edit interactions)
- Year slicer (S1) → V2: None, so V2 always shows 2021–2024 for context while the rest of the page shows the selected year.
- V2 → K1–K4 cards and V1 waterfall: None. The year slicer already sets the year, and a cross-filter on a different year would blank the cards.
- V3 (tier bar) and V7 (region bar) → V1 waterfall and K1–K4: Filter. Clicking UHNW or Northeast shows that segment's bridge.
- V3 ↔ V7: Filter, so clicking a tier shows that tier's regional split.
- V3 → V2: Filter, to show that tier's flows vs market by year.
- Page 2, V4 (tier column) → V5 matrix and V6 scatter: Filter.
- Page 2, V5 (matrix) → V6 scatter: Highlight. The selected region's advisors stand out while the others stay visible for context.

Drill-through path
- Source: Page 1, V3 (tier bar) or V7 (region bar) → right-click → Drill through → Page 2.
- Target: Page 2 has `dim_client[client_tier]` and `dim_advisor[region]` in the drill-through well, with Keep all filters = On, so the year slicer carries over. Power BI adds a back button automatically.
- The Page 2 tab stays visible, so opening it directly shows the whole firm.

Tooltip
- V6 scatter: tooltip fields `[Net Flows]`, `[Market Change]`, `[Ending Clients]`, `[Fee Yield (bps)]`, `[Alpha Signal]`. Hovering over an advisor shows whether their growth came from flows or markets.
- V3 tier bar: add `[AUM YoY %]` and `[Organic Growth Rate]` as tooltip fields.

As built (differences from this plan, checked against the saved `dashboard/hw07.pbix`):
- Page 1 layout: it has the same visuals as the wireframe (K1–K4, V1, V2, V3, V7, the caveat and two slicers), arranged differently.
  - The slicers and cards stack in a left column, and the four charts sit in a 2 × 2 grid on the right.
  - The wireframe had a slicer row and a card row across the top.
  - I changed it while building, because the 2 × 2 grid gave each chart enough width for its labels. The final layout is in `dashboard/page1.png`.
- Page 2: it follows Part C, not the wireframe (see the note in §2). The final layout is in `dashboard/page2.png`.
- Slicers: the year slicer is single select, saved on 2024 and synced to Page 2, as planned. The client tier slicer is on Page 1. The optional region slicer (S3) was not built; region is still covered by the V7 bars and the drill-through.
- Year slicer → V2: None. Year slicer → everything else: Filter.
- V2 → every other visual: None. This includes the tier and region bars and both slicers, which goes further than the plan, so clicking a year column changes nothing else on the page.
- V3 (tier bar) → every other visual: Filter.
- V7 (region bar): default interactions, which filter.
- The Page 2 interactions for V4–V6 don't apply. Page 2 follows Part C, see §2.
- Drill-through: as planned. `client_tier` and `region` are in the drill-through well, Keep all filters is on, and the back button works.
- Tooltips: V3 and V7 carry `[AUM Change]` and `[Organic Growth Rate]`, which design_critique.md #3 asked for. There is no scatter, so the V6 tooltip doesn't apply.
- The full list of filters and interactions is in the README filter audit (Part D.4).

## 5. Visual prototypes for the flows-vs-market split

Inputs. `data/growth_extract.csv` (75 rows, year × client tier × region), built by `scripts/00_make_extract.py` from the Wildcat Capital Clean CSVs, and `data/README.md`, which labels each column as a balance or a flow. I gave both to Claude and asked for at least three Power BI options. The images are in `design/prototypes/`.

### Option A — Waterfall: 2024 AUM bridge

![Option A](design/prototypes/optA_waterfall_2024.png)

### Option B — Stacked column: AUM change by year (2021–2024)

![Option B](design/prototypes/optB_stacked_by_year.png)

### Option C — 100% stacked bar: share of 2024 AUM change by client tier

![Option C](design/prototypes/optC_100pct_by_tier_2024.png)

### Option D — Scatter: 2024 tier × region cells, organic growth vs market change

![Option D](design/prototypes/optD_scatter_cells_2024.png)

### Comparison in Week 11 terms

| | A Waterfall | B Stacked column | C 100% stacked bar | D Scatter |
|---|---|---|---|---|
| Data types | Categorical steps + currency | Year + 2 currency flows | Categorical (tier) + 2 flows as % | 2 continuous % + size + category |
| # measures | 1 switched (`[Bridge Value]`) | 2 | 2 | 3 (X, Y, size) |
| Analysis type | Composition of change (start → end) | Trend + composition | Part-to-whole by category | Relationship |
| What it shows | $10.64B → +$78M flows → +$2,007M market → $12.73B | Flows flat (~$46–78M a year), market swings (−$0.78B in 2022, +$2.01B in 2024) | Retail 52% flows; HNW 6%; UHNW 0.5% | HNW/UHNW cells: 17–21% market, 0–2% organic. Retail cells: 5–11% organic. |
| Answers "markets or new money?" | Directly, in one look | Yes, and adds history | By segment only | By segment and region, but needs explaining |
| Weaknesses | The $78M step is almost invisible next to $10B bars, though that also proves the point. Needs a helper table. | Doesn't show the starting balance | Hides dollar size (Retail is only $86M of $2.08B). Breaks when a component is negative, as in 2022. | Hardest for a managing director to read in 10 seconds. Ratios need DIVIDE measures, not the CSV columns. |

Decision: I will build Option A as the main Page 1 visual (V1). It is the only option that answers the managing director's exact question in one look. It starts and ends on balances (Ending AUM LY and Ending AUM) and shows only flows in between, so it respects balance vs flow additivity. Option B becomes V2 on Page 1 to show that 2024 was unusual, replacing my original dual-axis combo. Options C and D answer the segment and region part of the question, so I keep them as alternatives for Page 2. V4 (organic growth rate by tier) and V6 (advisor scatter) already carry the same insight in a form that works for every year.

### What Claude got wrong (and what I changed)

- Dual-axis chart in the first plan. The original V2 put Net Flows and Ending AUM on two y-axes. Dual axes let the scale choice create a visual correlation that isn't there. Replaced with Option B (one axis, flows only).
- Wrong subtitle on Option D. The first draft said "every cell gained ~18–20% from markets." The data shows Retail cells gained only 7–13% from markets. Corrected after checking the 15 cell values.
- Option C used across years. A 100% stacked bar is meaningless when market change is negative (2022: −$0.78B). If built, it needs the year slicer locked to years with positive change, or it should not be used.
- Balances across years. None of the prototypes adds `ending_aum` across years. Option B stacks only `net_flows` and `market_change`, which are flows and can be added across years. The extract script prints yearly sums of the 15 cells only as a check against the firm total, and labels them "not a reportable 5-year total."
- Measure definitions. Claude's first DAX for Fee Yield (bps) (fees ÷ ending AUM, ≈38 bps) and Alpha Signal (±0.5% cutoffs) did not match my HW06 `measures.md`. That file defines Fee Yield as fees × 12 × 10,000 ÷ SUM of snapshot AUM (43.15 bps for 2024) and Alpha Signal as ±2%, built on AUM-Weighted Alpha read at the last snapshot with `is_return_suspect = 0` (1.45% for 2024). I replaced them with the HW06 versions. The `AUM-Weighted Alpha` that came with ICE12.pbix averages all snapshots including suspect rows (0.46%), so I replaced it too.

## 6. Claude-assisted formatting measures (Part B)

Part B needs at least one Claude-assisted formatting measure and dynamic alt text on every visual. Claude drafted the measures below. I added them to the PBIX, wired them to Page 1 through fx, and tested them against the expected values from my pandas extract (`data/growth_extract.csv`).

Where each measure is used on Page 1:

| Measure | Where it is wired |
|---|---|
| `Title Bridge` | Waterfall title (V1) |
| `Title Region` | Region bar title (V7) |
| `Alt V1`, `Alt V2`, `Alt V3`, `Alt V7` | Alt text of the four charts |
| `Alt Cards` | Alt text of all four KPI cards |
| Typed static alt text | The two slicers and two text boxes, which show no numbers |

### 6a. Dynamic insight title for the waterfall (V1): `Title Bridge`

Claude's draft

```DAX
Title Bridge =
VAR yr = SELECTEDVALUE ( dim_date[year] )
VAR ly = [Ending AUM LY]
VAR chg = [Ending AUM] - ly
VAR mktShare = DIVIDE ( [Market Change], chg )
RETURN
    SWITCH ( TRUE (),
        ISBLANK ( yr ), "Select one year to see the AUM bridge",
        ISBLANK ( ly ), yr & ": no prior year to compare",
        chg < 0,
            yr & ": AUM fell " & FORMAT ( -chg / 1e9, "$#,0.00" ) & "B as markets lost "
               & FORMAT ( -[Market Change] / 1e9, "$#,0.00" ) & "B; net flows stayed positive",
        yr & ": " & FORMAT ( mktShare, "0%" ) & " of the " & FORMAT ( chg / 1e9, "$#,0.00" )
           & "B AUM gain came from markets, " & FORMAT ( 1 - mktShare, "0%" ) & " from net new money"
    )
```

Use: V1 → Format → General → Title → Text → fx → Field value → `[Title Bridge]`.
Expected:
- 2024: "2024: 96% of the $2.08B AUM gain came from markets, 4% from net new money"
- 2022: "2022: AUM fell $0.70B as markets lost $0.78B; net flows stayed positive"

My final DAX: the same as Claude's draft. The DAX saved in the PBIX matches it line for line, so it is not repeated here.

Test results (year slicer changed, nothing else filtered):

| Year selected | Title shown | Matches pandas extract? |
|---|---|---|
| 2024 | "2024: 96% of the $2.08B AUM gain came from markets, 4% from net new money" | ✅ $2,007M ÷ $2,085M = 96.3% |
| 2023 | "2023: 94% of the $1.34B AUM gain came from markets, 6% from net new money" | ✅ |
| 2022 | "2022: AUM fell $0.70B as markets lost $0.78B; net flows stayed positive" | ✅ net flows +$76M |
| 2021 | "2021: 97% of the $1.88B AUM gain came from markets, 3% from net new money" | ✅ |
| 2020 | "2020: no prior year to compare" | ✅ no 2019 data |

What I changed and why:
- No change to the DAX. Every year matched the pandas extract, and the measure already covers the edge cases: a falling year, the first year and no single year selected.
- Fixed how it was wired. I first typed "Title Bridge" into the Title text box, so the visual showed the literal words. I re-set the title through fx → Field value → Title Bridge, and turned the subtitle off because it was Power BI's automatic "Bridge Value by Step".
- Testing caught a real report bug. While I was editing interactions, the waterfall briefly lost the year filter. The title switched to "Select one year to see the AUM bridge", and the bars showed all-years totals: net flows $0.3B, market change $1.8B. Without that guard the title would have presented a wrong bridge as fact. I restored the slicer → waterfall interaction to Filter.

### 6b. Dynamic insight title for the region split (V7): `Title Region`

Claude's draft

```DAX
Title Region =
VAR topR = TOPN ( 1, VALUES ( dim_advisor[region] ), [Ending AUM] - [Ending AUM LY] )
VAR r = MAXX ( topR, dim_advisor[region] )
VAR v = MAXX ( topR, [Ending AUM] - [Ending AUM LY] )
RETURN
    r & " added the most AUM (" & FORMAT ( v / 1e6, "$#,0" ) & "M), almost all of it from markets"
```

Expected for 2024: "Northeast added the most AUM ($735M), almost all of it from markets". Net flows were $32M of Northeast's $735M.

My final DAX: the same as Claude's draft. The DAX saved in the PBIX matches it line for line.

Test result: with 2024 and all tiers, the title reads "Northeast added the most AUM ($735M), almost all of it from markets". That matches the extract: Northeast's change was +$735M, of which $32M (4%) was net flows.

What I changed and why:
- Fixed how it was wired. In the fx dialog I first picked the `dim_advisor[region]` column instead of the `Title Region` measure, so the title showed a single region name. I re-pointed it to `_Measures → Title Region`.
- Known limitation, not yet changed. The phrase "almost all of it from markets" is fixed text. It is wrong when the client tier slicer is set to Retail: the top Retail region is Northeast (+$34M), and $16M of that (48%) came from net flows. Because the saved report opens with all tiers, the title is accurate as delivered. A user who filters to Retail would see a false claim. The fix is to calculate the market share of the top region and choose the wording from it, for example "mostly from markets" when the share is 75% or more, otherwise "split between new money and markets".

### 6c. Dynamic alt text (fx) for every visual

Set each one in Format → General → Alt text → fx → Field value. Every number in the alt text comes from the same measures the visual uses, so the two always match.

```DAX
Alt V1 =
"Waterfall chart for " & SELECTEDVALUE ( dim_date[year] ) & ". Ending AUM a year earlier "
    & FORMAT ( [Ending AUM LY] / 1e9, "$#,0.00" ) & "B, plus net flows "
    & FORMAT ( [Net Flows] / 1e6, "$#,0" ) & "M, plus market change "
    & FORMAT ( [Market Change] / 1e6, "$#,0" ) & "M, equals ending AUM "
    & FORMAT ( [Ending AUM] / 1e9, "$#,0.00" ) & "B."

Alt V2 =
"Stacked column chart of AUM change by year. "
    & CONCATENATEX (
        FILTER ( ALL ( dim_date[year] ), dim_date[year] >= 2021 ),
        dim_date[year] & ": net flows " & FORMAT ( [Net Flows] / 1e6, "$#,0" )
            & "M, market change " & FORMAT ( [Market Change] / 1e6, "$#,0" ) & "M",
        "; ", dim_date[year], ASC ) & "."

Alt V3 =
"Stacked bar chart of " & SELECTEDVALUE ( dim_date[year] ) & " AUM change by client tier. "
    & CONCATENATEX ( VALUES ( dim_client[client_tier] ),
        dim_client[client_tier] & ": net flows " & FORMAT ( [Net Flows] / 1e6, "$#,0.00" )
            & "M, market change " & FORMAT ( [Market Change] / 1e6, "$#,0.00" ) & "M",
        "; ", [Ending AUM] - [Ending AUM LY], DESC ) & "."

Alt V7 =
"Stacked bar chart of " & SELECTEDVALUE ( dim_date[year] ) & " AUM change by region. "
    & CONCATENATEX ( VALUES ( dim_advisor[region] ),
        dim_advisor[region] & ": net flows " & FORMAT ( [Net Flows] / 1e6, "$#,0.00" )
            & "M, market change " & FORMAT ( [Market Change] / 1e6, "$#,0.00" ) & "M",
        "; ", [Ending AUM] - [Ending AUM LY], DESC ) & "."

Alt Cards =
"Key figures for " & SELECTEDVALUE ( dim_date[year] ) & ": Ending AUM "
    & FORMAT ( [Ending AUM] / 1e9, "$#,0.00" ) & "bn, " & FORMAT ( [AUM YoY %], "0.00%" ) & " vs last year; Net Flows "
    & FORMAT ( [Net Flows] / 1e6, "$#,0.00" ) & "M; Market Change "
    & FORMAT ( [Market Change] / 1e9, "$#,0.00" ) & "bn; Organic Growth Rate "
    & FORMAT ( [Organic Growth Rate], "0.00%" ) & "."
```

Expected 2024 values to check against the visuals:

| Measure | Expected 2024 values |
|---|---|
| Alt V1 | $10.64B → +$78M net flows → +$2,007M market change → $12.73B |
| Alt V3 | UHNW $8.10M / $1,572.47M; HNW $25.23M / $393.14M; Retail $44.18M / $41.47M |
| Alt V7 | Northeast $32.20M / $703.08M; Mid-Atlantic $22.19M / $598.80M; Southeast $16.77M / $479.27M; West $4.56M / $167.27M; Midwest $1.80M / $58.66M |
| Alt V2 | 2021 $50M / $1,830M; 2022 $76M / −$778M; 2023 $78M / $1,259M; 2024 $78M / $2,007M |
| Alt Cards | $12.73bn, 19.58% vs last year; Net Flows $77.51M; Market Change $2.01bn; Organic Growth Rate 0.73% |

In Alt V3 and Alt V7, each pair is net flows / market change.

For each card, use a short version of Alt Cards, or the same measure on all four cards.

What I changed and why:
- Cards used the wrong measures. I first set the four cards' alt text to the chart measures (`Alt V1`, `Alt V2`, `Alt V3`, `Alt V7`). That would have made a screen reader describe a chart instead of the card, and the numbers wouldn't match the visual. I changed all four cards to `Alt Cards`.
- Static alt text for the rest. The two slicers and two text boxes got typed alt text, because they display no numbers that could go out of date.
- Checked the numbers. Every number in the dynamic alt text comes from the same measures the visual plots.
- Changed the rounding to match the visuals. Part B requires every number in the alt text to match the visual. In my first version, `Alt Cards`, `Alt V3` and `Alt V7` rounded differently from what the visuals display. For example, the alt text said "19.6%" and "$78M" where the cards show 19.58% and $77.51M, and it said "$1,572M" where the bar label shows $1,572.47M.
- The final versions above use the same precision as the cards and data labels. The four KPI cards share `Alt Cards`, which describes the KPI row as a group, and every number in it is shown on one of those cards.
- `Alt V1` gives exact values for the rounded waterfall labels (for example $10.64B for 10.6bn), so its numbers are consistent with the labels. `Alt V2` describes a chart without data labels.

