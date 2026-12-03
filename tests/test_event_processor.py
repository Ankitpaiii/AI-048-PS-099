
from datetime import datetime
from decimal import Decimal

import pytest

from src.core.enums import TripState
from src.core.models import Match, Carrier
from src.core.repository import Repository
from src.trips.trip_manager import TripManager
from src.trips.event_processor import EventProcessor, TripEvent
from src.trips.state_machine import InvalidTransitionError


def create_processor():

    repo = Repository()
    manager = TripManager(repo)

    carrier = Carrier(
        carrier_id="C001",
        name="Test Carrier",
        rating=Decimal("4.00"),
    )
    repo.add_carrier(carrier)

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
    processor = EventProcessor(manager)

    return processor, trip


def process_delivery(processor, trip, actual_time, expected_time=None):

    events = [
        ("PICKUP_ARRIVED", datetime(2026, 12, 1, 11, 0)),
        ("LOADED", datetime(2026, 12, 1, 12, 0)),
        ("DEPARTED", datetime(2026, 12, 1, 12, 30)),
    ]

    for event_type, timestamp in events:
        processor.process_trip_event(
            TripEvent(trip.trip_id, event_type, timestamp)
        )

    return processor.process_trip_event(
        TripEvent(
            trip_id=trip.trip_id,
            event_type="DELIVERED",
            timestamp=actual_time,
            expected_delivery_at=expected_time,
        )
    )


# Existing event processor tests


def test_pickup_event():

    processor, trip = create_processor()

    event = TripEvent(
        trip_id=trip.trip_id,
        event_type="PICKUP_ARRIVED",
        timestamp=datetime(2026, 12, 1, 11, 0),
    )

    updated_trip = processor.process_trip_event(event)

    assert updated_trip.state == TripState.AT_PICKUP


def test_loading_event():

    processor, trip = create_processor()

    processor.process_trip_event(
        TripEvent(
            trip.trip_id,
            "PICKUP_ARRIVED",
            datetime(2026, 12, 1, 11, 0),
        )
    )

    updated_trip = processor.process_trip_event(
        TripEvent(
            trip.trip_id,
            "LOADED",
            datetime(2026, 12, 1, 12, 0),
        )
    )

    assert updated_trip.state == TripState.LOADED


def test_departure_event():

    processor, trip = create_processor()

    events = [
        ("PICKUP_ARRIVED", datetime(2026, 12, 1, 11, 0)),
        ("LOADED", datetime(2026, 12, 1, 12, 0)),
    ]

    for event_type, timestamp in events:
        processor.process_trip_event(
            TripEvent(trip.trip_id, event_type, timestamp)
        )

    updated_trip = processor.process_trip_event(
        TripEvent(
            trip.trip_id,
            "DEPARTED",
            datetime(2026, 12, 1, 12, 30),
        )
    )

    assert updated_trip.state == TripState.IN_TRANSIT


def test_delivery_event():

    processor, trip = create_processor()

    updated_trip = process_delivery(
        processor,
        trip,
        datetime(2026, 12, 1, 16, 0),
    )

    assert updated_trip.state == TripState.DELIVERED


def test_unknown_event():

    processor, trip = create_processor()

    event = TripEvent(
        trip.trip_id,
        "UNKNOWN_EVENT",
        datetime(2026, 12, 1, 11, 0),
    )

    with pytest.raises(ValueError):
        processor.process_trip_event(event)


def test_invalid_transition():

    processor, trip = create_processor()

    event = TripEvent(
        trip.trip_id,
        "DELIVERED",
        datetime(2026, 12, 1, 11, 0),
    )

    with pytest.raises(InvalidTransitionError):
        processor.process_trip_event(event)


# New carrier rating integration tests


def test_on_time_delivery_updates_carrier_rating():

    processor, trip = create_processor()

    process_delivery(
        processor,
        trip,
        actual_time=datetime(2026, 12, 1, 15, 30),
        expected_time=datetime(2026, 12, 1, 16, 0),
    )

    carrier = processor.trip_manager.repository.get_carrier("C001")

    assert carrier.rating == Decimal("4.05")


def test_late_delivery_updates_carrier_rating():

    processor, trip = create_processor()

    process_delivery(
        processor,
        trip,
        actual_time=datetime(2026, 12, 1, 20, 1),
        expected_time=datetime(2026, 12, 1, 16, 0),
    )

    carrier = processor.trip_manager.repository.get_carrier("C001")

    assert carrier.rating == Decimal("3.90")


def test_delivery_without_expected_time_does_not_change_rating():

    processor, trip = create_processor()

    process_delivery(
        processor,
        trip,
        actual_time=datetime(2026, 12, 1, 16, 0),
    )

    carrier = processor.trip_manager.repository.get_carrier("C001")

    assert carrier.rating == Decimal("4.00")
