from decimal import Decimal
import pytest

from src.settlement.tolls import calculate_toll


def test_actual_toll_below_cap():
    result = calculate_toll(
        Decimal("100"),
        Decimal("90")
    )

    assert result.accepted_toll == Decimal("90.00")


def test_actual_toll_exactly_at_cap():
    result = calculate_toll(
        Decimal("100"),
        Decimal("110")
    )

    assert result.accepted_toll == Decimal("110.00")


def test_actual_toll_above_cap():
    result = calculate_toll(
        Decimal("100"),
        Decimal("150")
    )

    assert result.accepted_toll == Decimal("110.00")


def test_zero_toll():
    result = calculate_toll(
        Decimal("0"),
        Decimal("0")
    )

    assert result.accepted_toll == Decimal("0.00")


def test_negative_lane_toll():
    with pytest.raises(ValueError):
        calculate_toll(
            Decimal("-100"),
            Decimal("50")
        )


def test_negative_actual_toll():
    with pytest.raises(ValueError):
        calculate_toll(
            Decimal("100"),
            Decimal("-50")
        )


def test_toll_result_contains_maximum_allowed():
    result = calculate_toll(
        Decimal("200"),
        Decimal("250")
    )

    assert result.maximum_allowed == Decimal("220.00")
    assert result.accepted_toll == Decimal("220.00")