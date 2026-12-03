
from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from src.core.models import Carrier
from src.trips.carrier_rating import (
    update_delivery_rating,
    apply_carrier_cancellation_penalty,
    is_carrier_eligible,
)


@pytest.fixture
def carrier():
    return Carrier(
        carrier_id="C001",
        name="Test Carrier",
        rating=Decimal("4.00"),
    )


def test_on_time_delivery_increases_rating(carrier):
    expected = datetime(2026, 12, 1, 10, 0)
    actual = datetime(2026, 12, 1, 9, 30)

    result = update_delivery_rating(carrier, expected, actual)

    assert result == Decimal("4.05")


def test_late_delivery_over_four_hours_decreases_rating(carrier):
    expected = datetime(2026, 12, 1, 10, 0)
    actual = expected + timedelta(hours=5)

    result = update_delivery_rating(carrier, expected, actual)

    assert result == Decimal("3.90")


def test_delay_within_four_hours_does_not_change_rating(carrier):
    expected = datetime(2026, 12, 1, 10, 0)
    actual = expected + timedelta(hours=3)

    result = update_delivery_rating(carrier, expected, actual)

    assert result == Decimal("4.00")


def test_exactly_four_hours_late_does_not_reduce_rating(carrier):
    expected = datetime(2026, 12, 1, 10, 0)
    actual = expected + timedelta(hours=4)

    result = update_delivery_rating(carrier, expected, actual)

    assert result == Decimal("4.00")


def test_carrier_cancellation_penalty(carrier):
    result = apply_carrier_cancellation_penalty(carrier)

    assert result == Decimal("3.80")


def test_rating_never_exceeds_five(carrier):
    carrier.rating = Decimal("4.99")

    expected = datetime(2026, 12, 1, 10, 0)
    actual = datetime(2026, 12, 1, 9, 0)

    result = update_delivery_rating(carrier, expected, actual)

    assert result == Decimal("5.00")


def test_rating_never_falls_below_one(carrier):
    carrier.rating = Decimal("1.05")

    result = apply_carrier_cancellation_penalty(carrier)

    assert result == Decimal("1.00")


def test_carrier_with_rating_three_is_eligible(carrier):
    carrier.rating = Decimal("3.00")

    assert is_carrier_eligible(carrier) is True


def test_carrier_below_three_is_not_eligible(carrier):
    carrier.rating = Decimal("2.99")

    assert is_carrier_eligible(carrier) is False
