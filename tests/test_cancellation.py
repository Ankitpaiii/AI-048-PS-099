
from datetime import datetime
from decimal import Decimal

import pytest

from src.core.models import Match
from src.core.repository import Repository
from src.core.enums import TripState
from src.trips.trip_manager import TripManager
from src.trips.cancellation import (
    calculate_shipper_penalty,
    cancel_trip,
)


def create_trip():

    repo = Repository()
    manager = TripManager(repo)

    match = Match(
        match_id="M001",
        load_id="L001",
        truck_id="T001",
        carrier_id="C001",
        shipper_id="S001",
        agreed_price=Decimal("25000"),
        matched_at=datetime(2026, 12, 1, 10, 0),
        cycle_number=1,
    )

    trip = manager.create_trip(match)

    return manager, trip


def test_shipper_cancels_within_one_hour():

    penalty = calculate_shipper_penalty(
        datetime(2026, 12, 1, 10, 0),
        datetime(2026, 12, 1, 10, 30),
        Decimal("25000"),
    )

    assert penalty == Decimal("0.00")


def test_shipper_cancels_after_one_hour():

    penalty = calculate_shipper_penalty(
        datetime(2026, 12, 1, 10, 0),
        datetime(2026, 12, 1, 13, 0),
        Decimal("25000"),
    )

    assert penalty == Decimal("1000.00")


def test_shipper_cancels_after_six_hours():

    penalty = calculate_shipper_penalty(
        datetime(2026, 12, 1, 10, 0),
        datetime(2026, 12, 1, 18, 0),
        Decimal("25000"),
    )

    assert penalty == Decimal("2500.00")


def test_carrier_cancellation():

    manager, trip = create_trip()

    result = cancel_trip(
        manager,
        trip.trip_id,
        "CARRIER",
        datetime(2026, 12, 1, 11, 0),
        "Carrier cancelled",
    )

    assert result.penalty == Decimal("2000.00")
    assert trip.state == TripState.CANCELLED


def test_shipper_cancellation_updates_trip():

    manager, trip = create_trip()

    result = cancel_trip(
        manager,
        trip.trip_id,
        "SHIPPER",
        datetime(2026, 12, 1, 10, 30),
    )

    assert result.penalty == Decimal("0.00")
    assert trip.state == TripState.CANCELLED
    assert trip.cancel_reason == "Cancellation requested"


def test_invalid_cancellation_party():

    manager, trip = create_trip()

    with pytest.raises(ValueError):
        cancel_trip(
            manager,
            trip.trip_id,
            "DRIVER",
            datetime(2026, 12, 1, 11, 0),
        )


def test_cancellation_after_delivery_rejected():

    manager, trip = create_trip()

    trip.state = TripState.DELIVERED

    with pytest.raises(ValueError):
        cancel_trip(
            manager,
            trip.trip_id,
            "SHIPPER",
            datetime(2026, 12, 1, 18, 0),
        )


def test_cancellation_before_matching_rejected():

    with pytest.raises(ValueError):
        calculate_shipper_penalty(
            datetime(2026, 12, 1, 10, 0),
            datetime(2026, 12, 1, 9, 0),
            Decimal("25000"),
        )
