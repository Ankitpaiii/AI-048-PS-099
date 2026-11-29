"""
tests/test_hours_of_service.py
BR-11 Hours-of-Service tests.
Team AI-048 | PS-099
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from src.core.models import Load, Truck
from src.matching.hours_of_service import (
    check_hos,
    estimated_drive_hours,
    remaining_hours,
)

CYCLE_TIME = datetime(2024, 1, 15, 8, 0, 0)


def _truck(hours_used: Decimal, second_driver: bool = False) -> Truck:
    return Truck(
        truck_id="T1",
        carrier_id="C1",
        truck_type="LCV",
        capacity_tonnes=Decimal("5"),
        length_ft=Decimal("20"),
        current_city="A",
        available_from=CYCLE_TIME,
        driver_hours_used=hours_used,
        second_driver=second_driver,
    )


def _load() -> Load:
    from datetime import timedelta

    return Load(
        load_id="L1",
        shipper_id="S1",
        origin="A",
        destination="B",
        weight_tonnes=Decimal("2"),
        truck_type="LCV",
        pickup_window_start=CYCLE_TIME,
        pickup_window_end=CYCLE_TIME + timedelta(hours=12),
        recommended_price=Decimal("5000"),
    )


def test_estimated_hours_basic():
    # 400 km / 40 + 1 = 11h
    assert estimated_drive_hours(400) == Decimal("11")


def test_remaining_hours_zero_used():
    t = _truck(Decimal("0"))
    assert remaining_hours(t) == Decimal("14")


def test_remaining_hours_partial():
    t = _truck(Decimal("6"))
    assert remaining_hours(t) == Decimal("8")


def test_exactly_enough_hours_eligible():
    """
    dist_to_origin=50km → 50/40+1=2.25h
    load_dist=200km → 200/40+1=6h
    buffer=2h
    total=10.25h, remaining=14h → eligible
    """
    truck = _truck(Decimal("0"))
    load = _load()
    eligible, reason = check_hos(truck, Decimal("50"), load, 200)
    assert eligible, reason


def test_exactly_insufficient_hours_rejected():
    """Driver used 10h: remaining=4h, but need 10.25h."""
    truck = _truck(Decimal("10"))
    load = _load()
    eligible, reason = check_hos(truck, Decimal("50"), load, 200)
    assert not eligible
    assert "breach" in reason.lower()


def test_second_driver_exception_allows():
    """With second driver, HOS breach is still allowed."""
    truck = _truck(Decimal("13"), second_driver=True)
    load = _load()
    eligible, reason = check_hos(truck, Decimal("100"), load, 300)
    assert eligible
    assert "second driver" in reason.lower()


def test_driver_with_exactly_enough_hours_including_buffer():
    """
    Edge case: exactly enough hours.
    dist_to_origin=0km → travel=0/40+1=1h
    load_dist=40km → 40/40+1=2h
    buffer=2h
    total=5h, driver used=9h → remaining=5h → exactly enough.
    """
    truck = _truck(Decimal("9"))
    load = _load()
    eligible, reason = check_hos(truck, Decimal("0"), load, 40)
    assert eligible, reason
