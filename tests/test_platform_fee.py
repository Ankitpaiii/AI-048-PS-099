
from decimal import Decimal
import pytest

from src.settlement.platform_fee import calculate_platform_fee


def test_standard_platform_fee():
    assert calculate_platform_fee(Decimal("10000")) == Decimal("600.00")


def test_platform_fee_for_small_amount():
    assert calculate_platform_fee(Decimal("100")) == Decimal("6.00")


def test_platform_fee_rounding():
    assert calculate_platform_fee(Decimal("100.50")) == Decimal("6.03")


def test_zero_base_price():
    assert calculate_platform_fee(Decimal("0")) == Decimal("0.00")


def test_negative_base_price():
    with pytest.raises(ValueError):
        calculate_platform_fee(Decimal("-1000"))


def test_platform_fee_is_six_percent():
    base_price = Decimal("25000")
    fee = calculate_platform_fee(base_price)

    assert fee == Decimal("1500.00")
