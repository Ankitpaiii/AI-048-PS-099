
from decimal import Decimal
import pytest

from src.settlement.taxation import calculate_gst, get_rcm_flag


def test_gst_calculation():
    assert calculate_gst(Decimal("10000")) == Decimal("500.00")


def test_gst_for_small_amount():
    assert calculate_gst(Decimal("100")) == Decimal("5.00")


def test_gst_rounding():
    assert calculate_gst(Decimal("100.50")) == Decimal("5.03")


def test_zero_freight():
    assert calculate_gst(Decimal("0")) == Decimal("0.00")


def test_negative_freight():
    with pytest.raises(ValueError):
        calculate_gst(Decimal("-1000"))


def test_registered_shipper_rcm_flag():
    assert get_rcm_flag(True) is True


def test_unregistered_shipper_rcm_flag():
    assert get_rcm_flag(False) is False

from src.settlement.taxation import calculate_tds


def test_tds_entire_payout_above_trip_threshold():
    result = calculate_tds(40000, 0)

    assert result.threshold_crossed is True
    assert result.taxable_amount == Decimal("40000")
    assert result.tds_amount == Decimal("400.00")


def test_tds_below_both_thresholds():
    result = calculate_tds(20000, 0)

    assert result.threshold_crossed is False
    assert result.tds_amount == Decimal("0.00")


def test_tds_annual_threshold_crossing():
    result = calculate_tds(20000, 90000)

    assert result.annual_payout == Decimal("110000")
    assert result.threshold_crossed is True
    assert result.tds_amount == Decimal("200.00")


def test_tds_excess_only_trip_policy():
    result = calculate_tds(40000, 0, "excess")

    assert result.taxable_amount == Decimal("10000")
    assert result.tds_amount == Decimal("100.00")


def test_tds_excess_only_annual_policy():
    result = calculate_tds(20000, 90000, "excess")

    assert result.taxable_amount == Decimal("10000")
    assert result.tds_amount == Decimal("100.00")


def test_tds_exact_trip_threshold():
    result = calculate_tds(30000, 0)

    assert result.threshold_crossed is False


def test_tds_invalid_policy():
    with pytest.raises(ValueError):
        calculate_tds(40000, 0, "invalid")


def test_tds_negative_payout():
    with pytest.raises(ValueError):
        calculate_tds(-1000, 0)
