# Design critique — Claude review of the HW07 report

## What Claude was given

- Screenshots: both pages, saved with the year slicer on 2024: `page1_review.png` (Growth Drivers) and `page2_review.png` (Segment Detail, opened directly rather than through a drill).
- Audience: the Wildcat Capital managing director.
- Question: "Where did 2024 growth come from — markets or new money — and which client segments and regions drove it?"
- The request: critique both pages against the Week 11 checklist (sorting, one accent color, bars from zero, accessible color, insight titles, alt text) and name the top three changes.

![Page 1 as reviewed](page1_review.png)

![Page 2 as reviewed](page2_review.png)

## Claude's checklist assessment

| Week 11 item | Page 1 — Growth Drivers | Page 2 — Segment Detail |
|---|---|---|
| Sorting | ✅ Tier and region bars sorted by AUM change, descending | ✅ Top 10 table sorted by Ending AUM |
| One accent | ⚠️ Blue means "market change" in the bars, but the waterfall also uses it for the 2023 starting balance | ✅ Blue line, light-blue data bars |
| Bars from zero | ✅ All bar and column axes start at 0 | n/a (the line chart needs no zero baseline) |
| Accessible color | ⚠️ The orange/blue pair is colorblind-safe, but the caveat is small, light-gray italic text | ⚠️ Green/red YoY font relies on color alone |
| Insight titles | ✅ Every chart title states a finding | ❌ "Segment AUM by month" and "Top 10 clients by ending AUM" only describe the chart |
| Alt text | ✅ On every visual (dynamic on charts and cards) | ✅ On every visual |
| Number formats (added) | ⚠️ Cards show "12.73bn", "77.51M", "2.01bn" with no $ sign | ❌ Alpha shows 0.01 instead of 1.41–1.45%; Ending Clients shows 2K instead of 2,325; the table shows dollars to the cent |

## Suggestions and decisions

| # | Claude's suggestion | Decision | Reason |
|---|---|---|---|
| 1 | Fix the AUM-Weighted Alpha card format. It shows "0.01", which hides the real value (1.45% firm-wide) and makes 1.41% (UHNW) and 2.40% (Retail) look identical. Use Percentage, 2 decimals. | Accept | It is a real readability bug. The Alpha Signal thresholds are ±2%, so the reader has to see the percentage to judge the signal. This is the before/after change below. |
| 2 | Show Ending Clients as a whole number (2,325, not "2K"), and add `$` to every currency card on both pages. | Adapt | I accepted the currency part: Ending AUM, Net Flows, Market Change and Avg AUM per Client are now formatted as Currency. I rejected the "2K" part. The new card visual in my Power BI version has no display-units setting, and the workaround (a FORMAT text measure) would replace a numeric measure with text on the card. The subtitle card already shows the exact count, for example "All tiers · 2024 · 2,325 clients", and the reconciliation checks the exact value (244 for UHNW). |
| 3 | Make the Retail new-money insight visible. The V3 title says Retail is the only tier where new money matters, but the orange Net Flows slivers are too small to read at UHNW/HNW scale. Claude suggested a 100% stacked bar. | Adapt | A 100% stacked bar breaks in years when market change is negative (2022; see design_plan §5, Option C). Instead I added `[Organic Growth Rate]` to the tooltips of the tier and region bars. Hovering over Retail now shows 9.9% organic growth, against roughly 0.1% for UHNW, so the tooltip carries the evidence behind the title. I also turned on data labels for Net Flows, but Power BI hides labels that don't fit, and the orange segments are too narrow, so the tooltip is what actually delivers the number. |
| 4 | Reclaim space from the year slicer. Six tiles, including "(Blank)", take about a sixth of Page 1. Switch to a dropdown or a single row of tiles, and filter out the blank. | Reject | Tile-style slicers have no orientation setting in my Power BI version, so a single row would mean redesigning the slicer. The "(Blank)" tile comes from the inactive `client_since` relationship and changes no number (README §D.4). The slicer is saved on 2024, synced to Page 2 and audited, so I kept it as built rather than re-check the sync and interactions. |
| 5 | Equalize the KPI cards. Organic Growth Rate sits alone in an oversized card. Put all four cards in one row, the same size, above the charts. | Reject | The page already leads with Ending AUM, the headline number, top-left, with YoY as its comparison. The cards meet Part B as they are. Rearranging them would mean re-checking every interaction and alt-text setting I just audited (README §D.4), and the risk isn't worth a cosmetic gain. |
| 6 | Give Page 2 insight titles. For example: "AUM was flat Jan–May, then rose ~20% Jun–Dec" for the line chart, and "Top 10 clients hold $784M (6.2% of AUM)" for the table. | Reject | Part C's required context is already on the page: the dynamic `Segment Subtitle` names the tier, region, year and client count after every drill-through. A second dynamic title would repeat that, and it would be one more measure to verify. |
| 7 | Turn off the waterfall legend ("Increase / Decrease / Total"). It adds no information, because the category labels already name each bar. | Accept | Removes clutter; the legend doesn't match the Net Flows / Market Change legend used in the other charts. |
| 8 | Make the caveat readable: 10–11 pt, not italic, dark gray. | Accept | Part B requires the caveat to be visible, and it is the key interpretation note for the page. Done: italics removed and the font enlarged. I used 20 pt rather than 10–11 pt so it reads clearly at the page's zoom level (see `dashboard/page1.png`). |
| 9 | Hide Page 2's copy of the year slicer. Sync keeps it working, and it takes a fifth of the page. | Reject | When someone opens Page 2 directly, the visible slicer is the only on-page cue that the numbers are 2024. The subtitle shows the year too, but I prefer an explicit control. |
| 10 | Make the back button obvious: add the text "Back". | Reject | The arrow is Power BI's standard drill-through back button, which Power BI adds automatically. It works with Ctrl+click in Desktop and a plain click in the Service, and its alt text says "Back to Growth Drivers page". Part C requires the button to work, and it does. |
| 11 | Show all 10 rows of the table without scrolling. Only 6 are visible now. | Reject | The Top N filter already limits the table to exactly 10 clients, so scrolling reveals all of them, and the Total row sums all 10. Making the table taller would shrink the AUM trend chart, which shows the flat-then-rising pattern. |
| 12 | Don't rely on color alone for the green/red YoY font. | Reject | Every top-10 client's YoY is positive in 2024, and the numbers carry their own sign. The color is redundant, not the only cue. |

## Top three changes (Claude's ranking)

1. Fix number formats on both pages (#1, #2). The alpha card hid the measure's meaning, and "2K" clients lost precision. Outcome: I fixed the alpha percentage and the currency formats, and kept "2K" (see #2).
2. Make the tier/region new-money split readable (#3). This is the second half of the MD's question. Outcome: adapted, with Organic Growth Rate in the tooltips.
3. Tidy the layout (#4, #5, #8): one row of equal cards, a compact year slicer, and a readable caveat. Outcome: I made the caveat readable and rejected the card and slicer rearrangement (see #4 and #5).

## A claim Claude made that was wrong

While reviewing my saved report during the build, Claude told me:

> "The file on your disk is fine … in it the year slicer is on Page 1 (Growth Drivers) with 2024 selected, as a normal list of years. Whatever you're seeing is unsaved changes."

It also guessed that if the slicer showed only "2024", I had probably clicked the 2024 column in the by-year chart.

Why it was wrong:
- The slicer wasn't visible. I reopened the saved file as instructed, and the slicer was still not on Growth Drivers. When I pushed back, Claude re-read the report definition and found the year slicer saved with `isHidden: true`. Syncing the slicers had unticked "visible" for Growth Drivers.
- What Claude got right, and what it missed: it was correct that the slicer was on that page and saved on 2024. It was wrong to tell me it would appear as a normal list, because it had checked the slicer's page and filter but not its visibility flag.
- The fix: View → Selection pane → click the crossed-out eye.

Lesson: "it's in the file" is not the same as "it's on the page". Visibility is a separate setting, and I verified it in Power BI myself, not by Claude's claim.

Claims in this critique I checked against the data:
- top 10 total $784,005,019.49, with group YoY 21.98%;
- monthly AUM: 10.74bn in January, 10.64bn in May, 12.73bn in December;
- Retail Net Flows $44.2M of the $85.7M change;
- alpha 1.45% firm-wide, 1.41% for UHNW and 2.40% for Retail;
- the line chart's lowest gridline is labeled 11bn.

All of them are correct.

## Before / after — accepted change #1 (AUM-Weighted Alpha card format)

Before: the alpha card shows "0.01".

![Before](before.png)

After: the alpha card shows "1.45%" (Percentage, 2 decimals).

![After](after.png)
