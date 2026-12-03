
from datetime import timedelta
from decimal import Decimal

import pytest

from src.settlement.detention_cap import (
    calculate_capped_detention,
    calculate_carrier_abort_compensation,
)


def test_six_hours_is_free():
    result = calculate_capped_detention(
        timedelta(hours=6), "LCV"
    )

    assert result.amount == Decimal("0.00")
    assert result.capped_hours == 0
    assert result.abort_eligible is False


def test_six_hours_one_minute():
    result = calculate_capped_detention(
        timedelta(hours=6, minutes=1), "LCV"
    )

    assert result.capped_hours == 1
    assert result.amount == Decimal("300.00")


def test_detention_cap():
    result = calculate_capped_detention(
        timedelta(hours=60), "LCV"
    )

    assert result.chargeable_hours == 54
    assert result.capped_hours == 48
    assert result.amount == Decimal("14400.00")
    assert result.cap_applied is True


def test_abort_eligible_at_48_hours():
    result = calculate_capped_detention(
        timedelta(hours=48), "LCV"
    )

    assert result.abort_eligible is True


def test_abort_not_eligible_before_48_hours():
    with pytest.raises(ValueError):
        calculate_carrier_abort_compensation(
            Decimal("50000"),
            "LCV",
            "pickup",
            pickup_waiting=timedelta(hours=47),
        )


def test_abort_compensation():
    result = calculate_carrier_abort_compensation(
        base_price=Decimal("50000"),
        truck_type="LCV",
        abort_location="pickup",
        pickup_waiting=timedelta(hours=60),
        delivery_waiting=timedelta(hours=8),
    )

    assert result.detention_pickup == Decimal("14400.00")
    assert result.detention_delivery == Decimal("600.00")
    assert result.total_detention == Decimal("15000.00")
    assert result.base_price_compensation == Decimal("25000.00")
    assert result.total_compensation == Decimal("40000.00")


def test_invalid_truck_type():
    with pytest.raises(ValueError):
        calculate_capped_detention(
            timedelta(hours=8), "UNKNOWN"
        )


def test_negative_waiting_time():
    with pytest.raises(ValueError):
        calculate_capped_detention(-1, "LCV")
