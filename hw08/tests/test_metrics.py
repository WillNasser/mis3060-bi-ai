"""Tests for wildcat/metrics.py.

Expected values are the verified numbers from Assignment 6 and 7.
Run from the hw08 folder:  pytest -q
"""

import math

import pytest

from wildcat.data import build_monthly, load_tables
from wildcat.metrics import (
    effective_fee_rate_bps,
    ending_aum,
    growth_split,
    money,
    net_flows,
    total_fees,
)


@pytest.fixture(scope="module")
def monthly():
    """Build the monthly table once for all tests."""
    return build_monthly(load_tables())


@pytest.fixture(scope="module")
def year_2024(monthly):
    return monthly[monthly["year"] == 2024]


def test_firm_kpis_2024(year_2024):
    assert ending_aum(year_2024) == pytest.approx(12_729_572_078.86, abs=0.01)
    assert total_fees(year_2024) == pytest.approx(48_714_005.93, abs=0.01)
    assert net_flows(year_2024) == pytest.approx(77_513_055.26, abs=0.01)
    assert effective_fee_rate_bps(year_2024) == pytest.approx(45.53, abs=0.01)


def test_growth_split_2024(monthly):
    split = growth_split(monthly, 2024)
    assert split["market_change"] == pytest.approx(2_007_087_286.60, abs=0.01)
    assert split["organic_growth_rate"] == pytest.approx(0.0072816591, abs=0.0001)


def test_uhnw_segment_2024(monthly):
    uhnw = monthly[monthly["client_tier"] == "UHNW"]
    split = growth_split(uhnw, 2024)
    assert split["ending_aum"] == pytest.approx(9_647_598_426.64, abs=0.01)
    assert split["net_flows"] == pytest.approx(8_101_601.39, abs=0.01)
    assert split["market_change"] == pytest.approx(1_572_474_887.34, abs=0.01)


def test_trap_ending_aum_is_not_sum_of_months(year_2024):
    summed = year_2024["ending_aum"].sum()
    assert summed == pytest.approx(135_459_843_783.73, abs=0.01)
    assert ending_aum(year_2024) < summed / 10


def test_first_year_has_no_prior_year(monthly):
    split = growth_split(monthly, 2020)
    assert math.isnan(split["ending_aum_ly"])
    assert math.isnan(split["market_change"])
    assert math.isnan(split["organic_growth_rate"])


def test_money_negative_and_missing():
    assert money(-1_200_000) == "-$1.2M"
    assert money(float("nan")) == "n/a"
