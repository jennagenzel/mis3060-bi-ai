# HW06 – Wildcat Capital: Semi-Additive Measures

DAX measures for Wildcat Capital's AUM, fees, flows and alpha. Each one is reconciled against an independent pandas recomputation from the raw CSVs, and one is built with Claude using the Draft → Test → Debug → Review workflow.

Result: all 91 / 91 reconciliation rows match within tolerance on the first comparison.

## Structure

```
hw06/
├── README.md                          this file
├── Wildcat Capital Clean/             the 8 source CSVs (5 dim_*, 3 fact_*)
├── powerbi/
│   ├── hw06.pbix                      model + "Measures" report page (saved with that page open)
│   └── measures.md                    DAX, additivity pattern and business meaning for every measure,
│                                      plus the design questions (a)–(d)
├── scripts/
│   ├── 01_reconcile_measures.py       recomputes every measure in pandas and compares it with Power BI
│   ├── powerbi_values_query.dax       DAX query-view export of the Power BI values (written by the script)
│   └── 02_design_questions.py         pandas evidence for design questions (a)–(d)
├── reports/
│   ├── powerbi_values.csv             Power BI values exported from DAX query view (measure, slice, value)
│   └── measure_reconciliation.csv     measure, slice, powerbi_value, pandas_value, abs_diff, match
└── claude/
    ├── model_metadata.md              guide §2 metadata: columns, relationships, measures
    ├── dax_session.md                 prompts and full Claude responses (measure 9, AUM-Weighted Alpha)
    ├── verification.md                verification of Claude's measure
    └── alpha_comparison.png           my measure vs Claude's measure, by year
```

All measures live in the `_Measures` table. `dim_date` is marked as the date table and is related one-to-many, single-direction, to `snapshot_date`, `fee_date` and `txn_date`.

## How to run

From the `hw06` folder, with the course virtual environment (in the parent folder) activated:

```powershell
..\.venv\Scripts\Activate.ps1
```

1. Export the Power BI values
- Open `powerbi/hw06.pbix` and go to DAX query view.
- Paste `scripts/powerbi_values_query.dax` and click Run.
- Copy the result grid and save it as `reports/powerbi_values.csv`. The script accepts comma- or tab-separated files.

To regenerate the query file without running the comparison:
```powershell
python scripts\01_reconcile_measures.py --write-dax
```

2. Reconcile
```powershell
python scripts\01_reconcile_measures.py
```
This reads only the 8 CSVs for the pandas side and `reports/powerbi_values.csv` for the Power BI side. It writes `reports/measure_reconciliation.csv`, prints `91/91 rows match`, and exits with code 1 if any row fails.
- Tolerance: 0.01 for currency and client counts; 0.0001 for percentages, bps and ratios. When both sides are blank (e.g. 2020 YoY, which has no prior year), the row counts as a match.
- Coverage:
  - every measure at the grand total, including `AUM (naive SUM)`, `Total Fees` and `Net Flows`
  - measures 0, 1, 4, 6–10 by year
  - measures 1, 3, 4, 7–11 by client tier for 2024
  - measure 5 (and Ending AUM) for December 2024

3. Design-question evidence
```powershell
python scripts\02_design_questions.py
```

## Claude Code findings

Claude Code reviewed the script, the DAX and the data during the assignment. Its findings:

1. Script didn't use all 8 CSVs. The first draft of `01_reconcile_measures.py` read only the 4 tables the measures need, and had the years, the grand-total date range and the client tiers typed in by hand.
   Fixed: the script now loads all 8 CSVs, fails if any is missing, and takes years and the date range from `dim_date` and tiers from `dim_client`. The pandas results were identical before and after (91 values).
2. DAX variable-name clash. `VAR LastDate` in `AUM-Weighted Alpha` and `Top 10 Client Share` raised "The syntax for 'LastDate' is incorrect". The name collides with the built-in function `LASTDATE`, and DAX names are case-insensitive.
   Fixed: renamed to `LastSnap` in both measures and in `measures.md`.
3. Bug in Claude Desktop's test query. For measure 9, the diagnostic measures `_AUM Included` and `_AUM Excluded` used a measure inside a CALCULATE filter (`dim_date[Date] = [_Last Snapshot]`). That is re-evaluated for every date, so it would keep all 60 months instead of the last one: about $566B instead of $12.7B.
   Fixed: the date is captured in a `VAR` first. The main measure was already correct. Details are in `claude/dax_session.md` (Prompt 2 / Response 2) and `claude/verification.md`.
4. Export formatting. The first `powerbi_values.csv` was copied from DAX query view as tab-separated text and pasted twice, with the second copy fused onto the last line.
   Fixed: the file keeps the first copy (91 unique rows) and is saved as comma-separated. The script also detects tabs and the `[measure]`-style headers automatically.
5. Data checks behind the measures.
   - `fact_portfolio_snapshot` has one row per client per month, dated the 1st, with no duplicate client/date pairs.
   - Withdrawals are stored as positive amounts, so `Net Flows = [Deposit] - [Withdraws]` is correct.
   - `active_alpha_ytd` is a decimal (0.02 = 2%), so the `Alpha Signal` cut-offs are ±0.02.
   - The 148 suspect rows on 2024-12-01 have alpha values up to +7,134%.
   - About 6% of client-months have AUM but no fee row. This explains why Fee Yield (43.2 bps) is below the Effective Fee Rate (45.5 bps); see design question (b).

## Mismatches and fixes

None. All 91 rows of `reports/measure_reconciliation.csv` matched on the first comparison. The largest absolute difference was about 4 × 10⁻¹³, which is floating-point rounding. The `LastDate` fix above happened while the measures were being written, before any values were exported, so it did not cause a reconciliation mismatch.

`AUM (naive SUM)` matches in both tools, at $566,681,084,542.48 for the grand total. That shows Power BI and pandas make the same mistake when a balance is summed across dates: about 44× the true Ending AUM of $12,729,572,078.86 over the full 60 months, and about 11× within a single year (2024: $135.5B naive vs $12.7B ending).
