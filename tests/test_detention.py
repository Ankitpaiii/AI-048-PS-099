
from datetime import timedelta
from decimal import Decimal

import pytest

from src.settlement.detention import (
    calculate_detention,
    calculate_total_detention,
)


def test_exactly_six_hours_no_charge():

    result = calculate_detention(
        timedelta(hours=6),
        "LCV",
    )

    assert result.chargeable_hours == 0
    assert result.total_charge == Decimal("0")


def test_six_hours_one_minute():

    result = calculate_detention(
        timedelta(hours=6, minutes=1),
        "LCV",
    )

    assert result.chargeable_hours == 1
    assert result.total_charge == Decimal("300")


def test_eight_hours_lcv():

    result = calculate_detention(
        timedelta(hours=8),
        "LCV",
    )

    assert result.chargeable_hours == 2
    assert result.total_charge == Decimal("600")


def test_17ft_truck_rate():

    result = calculate_detention(
        timedelta(hours=7),
        "17-FT",
    )

    assert result.total_charge == Decimal("500")


def test_22ft_truck_rate():

    result = calculate_detention(
        timedelta(hours=8),
        "22-FT",
    )

    assert result.total_charge == Decimal("1000")


def test_mxl_truck_rate():

    result = calculate_detention(
        timedelta(hours=7),
        "MXL",
    )

    assert result.total_charge == Decimal("800")


def test_trailer_rate():

    result = calculate_detention(
        timedelta(hours=7),
        "TRAILER",
    )

    assert result.total_charge == Decimal("800")


def test_invalid_truck_type():

    with pytest.raises(ValueError):
        calculate_detention(
            timedelta(hours=8),
            "UNKNOWN",
        )


def test_negative_waiting_time():

    with pytest.raises(ValueError):
        calculate_detention(
            timedelta(hours=-1),
            "LCV",
        )


def test_pickup_and_delivery_detention():

    total = calculate_total_detention(
        timedelta(hours=8),
        timedelta(hours=7),
        "LCV",
    )

    assert total == Decimal("900")


def test_waiting_below_six_hours():

    result = calculate_detention(
        timedelta(hours=4),
        "LCV",
    )

    assert result.total_charge == Decimal("0")
