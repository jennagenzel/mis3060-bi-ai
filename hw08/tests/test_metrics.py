"""Tests for wildcat/metrics.py against verified values (Assignment 8, Part D).

Run from the hw08 folder:  pytest -q
(conftest.py in hw08/ lets pytest import the wildcat package.)

Where the expected values come from:
  * Firm 2024 Ending AUM and Net Flows, the growth split, the UHNW and Retail cards and the
    region rows: hw07/reports/kpi_reconciliation.csv, where Power BI and an independent pandas
    recomputation agree for all 38 rows (Assignment 6 measures). The Power BI value is used here.
  * Total Fees and Effective Fee Rate: the ICE 13 Checkpoint 2b cards ($48.7M, 45.5 bps,
    ICE13/screenshots/app_2024_all.png), asserted at the precision shown on those cards.
Tolerances follow Assignment 6: $0.01 for dollars and client counts, 0.0001 for ratios.
"""

import math

import pytest

from wildcat import data, metrics

DOLLARS = 0.01
RATIO = 0.0001


@pytest.fixture(scope="module")
def monthly():
    """The month x tier x advisor table, built once for all tests."""
    return data.build_monthly(data.load_tables())


@pytest.fixture(scope="module")
def firm_2024(monthly):
    return monthly[monthly["year"] == 2024]


def test_monthly_table_grain(monthly):
    """60 months x 3 tiers x 25 advisors, one row each."""
    assert len(monthly) == 4_500
    assert not monthly.duplicated(["month", "client_tier", "advisor_id"]).any()


def test_firm_2024_checkpoint_2b(firm_2024):
    """ICE 13 Checkpoint 2b: Ending AUM, Total Fees, Net Flows, Effective Fee Rate at the firm level."""
    assert metrics.ending_aum(firm_2024) == pytest.approx(12_729_572_078.86, abs=DOLLARS)
    assert metrics.net_flows(firm_2024) == pytest.approx(77_513_055.26, abs=DOLLARS)
    # Checkpoint 2b cards show $48.7M and 45.5 bps: assert to that precision.
    assert round(metrics.total_fees(firm_2024) / 1e6, 1) == 48.7
    assert round(metrics.effective_fee_rate_bps(firm_2024), 1) == 45.5
    assert metrics.money(metrics.total_fees(firm_2024)) == "$48.7M"


def test_growth_split_2024(monthly):
    """2024 growth bridge: Market Change and Organic Growth (plus the balances they are built from)."""
    g = metrics.growth_split(monthly, 2024)
    assert g["ending_aum_ly"] == pytest.approx(10_644_971_737.00, abs=DOLLARS)
    assert g["market_change"] == pytest.approx(2_007_087_286.60, abs=DOLLARS)
    assert g["organic_growth"] == pytest.approx(0.007281659095, abs=RATIO)
    assert g["aum_yoy"] == pytest.approx(0.195829579764, abs=RATIO)
    # The bridge must close: LY + net flows + market change = ending AUM.
    assert g["ending_aum_ly"] + g["net_flows"] + g["market_change"] == pytest.approx(g["ending_aum"], abs=DOLLARS)


def test_segment_uhnw_2024(firm_2024):
    """One client tier (UHNW): the Assignment 7 Page 2 cards."""
    uhnw = firm_2024[firm_2024["client_tier"] == "UHNW"]
    assert metrics.ending_aum(uhnw) == pytest.approx(9_647_598_426.64, abs=DOLLARS)
    assert metrics.ending_clients(uhnw) == 244
    assert metrics.avg_aum_per_client(uhnw) == pytest.approx(39_539_337.81, abs=DOLLARS)
    assert metrics.fee_yield_bps(uhnw) == pytest.approx(36.142212849272, abs=RATIO)
    assert metrics.weighted_alpha(uhnw) == pytest.approx(0.014096625253, abs=RATIO)
    assert metrics.alpha_signal(uhnw) == "In line"


def test_segment_northeast_region_2024(monthly):
    """One region (Northeast): the largest bar on the Assignment 7 region chart."""
    northeast = monthly[monthly["region"] == "Northeast"]
    g = metrics.growth_split(northeast, 2024)
    assert g["aum_change"] == pytest.approx(735_281_889.54, abs=DOLLARS)
    assert g["net_flows"] == pytest.approx(32_200_393.44, abs=DOLLARS)
    assert g["market_change"] == pytest.approx(703_081_496.10, abs=DOLLARS)


def test_alpha_excludes_suspect_returns(firm_2024):
    """Retail is the tier with suspect returns in 2024: 2.40% with the filter, 7.62% without it."""
    retail = firm_2024[firm_2024["client_tier"] == "Retail"]
    alpha = metrics.weighted_alpha(retail)
    assert alpha == pytest.approx(0.024041008924, abs=RATIO)
    assert metrics.alpha_signal(alpha) == "Outperforming"
    assert abs(alpha - 0.0762) > 0.01          # the unfiltered (wrong) value


def test_trap_ending_aum_is_not_sum_of_months(firm_2024):
    """TRAP: AUM is a balance. Adding the 12 monthly balances gives ~$135B, not the $12.73B year-end AUM."""
    summed_over_months = firm_2024["ending_aum"].sum()
    december = firm_2024.loc[firm_2024["month"] == firm_2024["month"].max(), "ending_aum"].sum()
    assert metrics.ending_aum(firm_2024) == pytest.approx(december, abs=DOLLARS)
    assert metrics.ending_aum(firm_2024) != pytest.approx(summed_over_months, rel=0.01)
    assert summed_over_months > 10 * metrics.ending_aum(firm_2024)


def test_first_year_has_no_prior_year(monthly):
    """2020 is the first year: everything built on last year's AUM is NaN (shown as n/a), never 0."""
    g = metrics.growth_split(monthly, 2020)
    assert g["ending_aum"] == pytest.approx(8_130_190_789.37, abs=DOLLARS)
    for key in ["ending_aum_ly", "aum_change", "aum_yoy", "market_change", "organic_growth"]:
        assert math.isnan(g[key]), key
    assert metrics.money(g["market_change"]) == "n/a"


def test_money_format_negatives_and_missing(monthly):
    """money(): sign first for negatives (2022 Market Change), "n/a" for missing values."""
    assert metrics.money(metrics.growth_split(monthly, 2022)["market_change"]) == "-$777.7M"
    assert metrics.money(-1_200_000) == "-$1.2M"
    assert metrics.money(float("nan")) == "n/a"
    assert metrics.money(12_729_572_078.86) == "$12.73B"


# ---------------------------------------------------------------------------
# Added after the Claude Code review (finding 8): every reconciliation row, and
# the client- and advisor-level code paths the first tests never touched.
# ---------------------------------------------------------------------------
import csv
from pathlib import Path

RECONCILIATION = Path(__file__).resolve().parent / "kpi_reconciliation.csv"   # copy of hw07/reports/
GROWTH_KEYS = {"Ending AUM LY": "ending_aum_ly", "AUM YoY %": "aum_yoy", "Market Change": "market_change",
               "AUM Change": "aum_change", "Organic Growth Rate": "organic_growth", "Net Flows": "net_flows"}
CARD_FUNCTIONS = {"Ending AUM": metrics.ending_aum, "Ending Clients": metrics.ending_clients,
                  "Avg AUM per Client": metrics.avg_aum_per_client, "Fee Yield (bps)": metrics.fee_yield_bps,
                  "AUM-Weighted Alpha": metrics.weighted_alpha, "Alpha Signal": metrics.alpha_signal}
DOLLAR_MEASURES = {"Ending AUM", "Ending AUM LY", "Net Flows", "Market Change", "AUM Change",
                   "Ending Clients", "Avg AUM per Client"}

with open(RECONCILIATION, newline="") as f:
    RECONCILED_ROWS = [(r["measure"], r["slice"], r["powerbi_value"]) for r in csv.DictReader(f)]


@pytest.fixture(scope="module")
def client_rows():
    """The client x month table, built once."""
    return data.client_snapshots(data.load_tables())


@pytest.mark.parametrize("measure,slice_,expected", RECONCILED_ROWS,
                         ids=[f"{m} | {s}" for m, s, _ in RECONCILED_ROWS])
def test_all_38_reconciliation_rows(monthly, measure, slice_, expected):
    """Every row of the Assignment 7 reconciliation (Power BI value) is reproduced by metrics.py."""
    parts = slice_.split()                      # "2024", "2024 tier HNW", "2024 region West", "2024 detail UHNW"
    year, df = int(parts[0]), monthly
    if len(parts) == 3:
        column = "region" if parts[1] == "region" else "client_tier"
        df = monthly[monthly[column] == parts[2]]
    if measure == "Ending AUM" and parts[1:2] != ["detail"]:
        actual = metrics.growth_split(df, year)["ending_aum"]
    elif measure in GROWTH_KEYS:
        actual = metrics.growth_split(df, year)[GROWTH_KEYS[measure]]
    else:
        actual = CARD_FUNCTIONS[measure](df[df["year"] == year])
    if measure == "Alpha Signal":
        assert actual == expected
    else:
        tol = DOLLARS if measure in DOLLAR_MEASURES else RATIO
        assert actual == pytest.approx(float(expected), abs=tol)


def test_client_ending_aum_adds_up_to_firm_in_2023(client_rows):
    """Balances at the year's last month: 162 clients left during 2023, and their mid-year AUM must not be added in."""
    year_rows = client_rows[client_rows["year"] == 2023]
    summary = metrics.client_summary(client_rows, 2023)
    assert metrics.clients_ending_aum(summary) == pytest.approx(10_644_971_737.00, abs=DOLLARS)
    assert metrics.clients_ending_aum(summary) == pytest.approx(metrics.ending_aum(year_rows), abs=DOLLARS)
    assert summary["left_month"].notna().sum() == 162


def test_departed_client_not_in_top_10(client_rows):
    """Brian Paul (#1052) left Danielle Johnson's book in Sep 2023: he has no Ending AUM and is not in her top 10."""
    summary = metrics.client_summary(client_rows, 2023).set_index("client_id")
    assert summary.loc[1052, "left_month"].strftime("%Y-%m") == "2023-09"
    assert math.isnan(summary.loc[1052, "ending_aum"])
    book = client_rows[client_rows["advisor"] == "Danielle Johnson"]
    assert 1052 not in set(metrics.top_clients(book, 2023)["client_id"])


def test_client_level_matches_client_tables(client_rows, firm_2024):
    """The client table gives the same 2024 firm KPIs as the monthly table."""
    rows = client_rows[client_rows["year"] == 2024]
    for kpi in (metrics.ending_aum, metrics.net_flows, metrics.total_fees, metrics.weighted_alpha):
        assert kpi(rows) == pytest.approx(kpi(firm_2024), abs=DOLLARS), kpi.__name__


def test_advisor_scorecard_row(monthly):
    """Jeffery Wagner 2024 (independently recomputed by the reviewer): $903.5M, 95 clients, 39.7 bps, -3.5 bps, Below firm."""
    row = metrics.advisor_scorecard(monthly, 2024).set_index("advisor").loc["Jeffery Wagner"]
    assert row["ending_aum"] == pytest.approx(903_536_242.97, abs=DOLLARS)
    assert row["clients"] == 95
    assert round(row["fee_yield_bps"], 1) == 39.7
    assert round(row["gap_vs_firm_bps"], 1) == -3.5
    assert row["flag"] == "Below firm"


def test_empty_selection_returns_nan_not_zero(monthly):
    """An empty selection has no value: NaN (shown as n/a), never 0."""
    empty = monthly.iloc[0:0]
    for kpi in (metrics.ending_aum, metrics.ending_clients, metrics.fee_yield_bps, metrics.weighted_alpha):
        assert math.isnan(kpi(empty)), kpi.__name__
    assert metrics.alpha_signal(empty) == "n/a"
    assert metrics.client_summary(empty.assign(aum=[]), 2024).empty


def test_titles_are_honest_in_falling_and_mixed_years(monthly):
    """Insight titles never claim a negative or >100% share, or that a falling tier 'drove the most'."""
    assert metrics.split_title(metrics.growth_by(monthly, 2022, "client_tier"), "client_tier") == \
        "Every tier lost AUM; Retail lost the least (-$23.9M)"
    retail_2023 = metrics.bridge_title(metrics.growth_split(monthly[monthly["client_tier"] == "Retail"], 2023), 2023)
    assert retail_2023 == "2023: AUM rose $43.6M as net new money ($51.9M) more than offset a $8.3M market loss"
    assert metrics.bridge_title(metrics.growth_split(monthly, 2024), 2024) == \
        "2024: 96% of the $2.08B AUM gain came from markets, 4% from net new money"
    assert metrics.bridge_title(metrics.growth_split(monthly, 2020), 2020) == "2020: no prior year to compare"


# ---------------------------------------------------------------------------
# Enhancement: advisor comparison chart (Advisor Explorer)
# ---------------------------------------------------------------------------

def test_firm_reference_is_the_firm_rate_not_an_average(monthly):
    """The dashed firm lines are the firm's own rates (verified values), not averages of the 25 advisors."""
    firm = metrics.firm_reference(monthly, 2024)
    assert firm["organic_growth"] == pytest.approx(0.007281659095, abs=RATIO)
    assert firm["aum_yoy"] == pytest.approx(0.195829579764, abs=RATIO)
    comparison = metrics.advisor_comparison(monthly, 2024)
    assert firm["fee_yield_bps"] != pytest.approx(comparison["fee_yield_bps"].mean(), abs=0.01)


def test_advisor_comparison_matches_advisor_cards(monthly):
    """Jeffery Wagner 2024 in the chart = his Advisor Explorer cards: organic growth 0.32%, alpha 1.41%, 39.7 bps."""
    row = metrics.advisor_comparison(monthly, 2024).set_index("advisor").loc["Jeffery Wagner"]
    assert metrics.pct(row["organic_growth"]) == "0.32%"
    assert metrics.pct(row["weighted_alpha"]) == "1.41%"
    assert round(row["fee_yield_bps"], 1) == 39.7


def test_quadrant_counts_cover_every_advisor(monthly):
    """Every advisor lands in exactly one quadrant; in 2020 (no prior year) organic growth is n/a for all."""
    counts = metrics.quadrant_counts(metrics.advisor_comparison(monthly, 2024),
                                     metrics.firm_reference(monthly, 2024), "organic_growth", "fee_yield_bps")
    assert sum(counts.values()) == 25 and counts["n/a"] == 0
    first_year = metrics.quadrant_counts(metrics.advisor_comparison(monthly, 2020),
                                         metrics.firm_reference(monthly, 2020), "organic_growth", "fee_yield_bps")
    assert first_year["n/a"] == 25
