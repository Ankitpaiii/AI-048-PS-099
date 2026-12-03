
import pytest
from datetime import datetime, timedelta
from decimal import Decimal

from src.core.enums import TripState
from src.core.models import Match, Trip
from src.trips.state_machine import (
    transition_trip,
    InvalidTransitionError,
)


def create_test_trip():

    match_time = datetime(2026, 12, 1, 10, 0)

    match = Match(
        match_id="M001",
        load_id="L001",
        truck_id="T001",
        carrier_id="C001",
        shipper_id="S001",
        agreed_price=Decimal("25000"),
        matched_at=match_time,
        cycle_number=1,
    )

    return Trip(
        trip_id="TRIP001",
        match=match,
    )


def test_valid_transition():

    trip = create_test_trip()

    transition_trip(
        trip,
        TripState.AT_PICKUP,
        datetime(2026, 12, 1, 11, 0)
    )

    assert trip.state == TripState.AT_PICKUP


def test_invalid_transition():

    trip = create_test_trip()

    with pytest.raises(InvalidTransitionError):

        transition_trip(
            trip,
            TripState.DELIVERED,
            datetime(2026, 12, 1, 12, 0)
        )


def test_delivery_timestamp():

    trip = create_test_trip()

    transition_trip(
        trip,
        TripState.AT_PICKUP,
        datetime(2026, 12, 1, 11, 0)
    )

    transition_trip(
        trip,
        TripState.LOADED,
        datetime(2026, 12, 1, 11, 30)
    )

    transition_trip(
        trip,
        TripState.IN_TRANSIT,
        datetime(2026, 12, 1, 12, 0)
    )

    delivery_time = datetime(2026, 12, 1, 15, 0)

    transition_trip(
        trip,
        TripState.DELIVERED,
        delivery_time
    )

    assert trip.delivered_at == delivery_time


def test_timestamp_cannot_go_backwards():

    trip = create_test_trip()

    with pytest.raises(ValueError):

        transition_trip(
            trip,
            TripState.AT_PICKUP,
            datetime(2026, 12, 1, 9, 0)
        )


def test_cancellation():

    trip = create_test_trip()

    transition_trip(
        trip,
        TripState.CANCELLED,
        datetime(2026, 12, 1, 10, 30),
        reason="Shipper cancelled"
    )

    assert trip.state == TripState.CANCELLED
    assert trip.cancel_reason == "Shipper cancelled"
