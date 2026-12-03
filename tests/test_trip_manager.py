
import pytest
from datetime import datetime
from decimal import Decimal

from src.core.models import Match
from src.core.repository import Repository
from src.core.enums import TripState
from src.trips.trip_manager import TripManager


def create_match():

    return Match(
        match_id="M001",
        load_id="L001",
        truck_id="T001",
        carrier_id="C001",
        shipper_id="S001",
        agreed_price=Decimal("25000"),
        matched_at=datetime(2026, 12, 1, 10, 0),
        cycle_number=1,
    )


def test_create_trip():

    repo = Repository()
    manager = TripManager(repo)

    trip = manager.create_trip(create_match())

    assert trip.state == TripState.MATCHED
    assert repo.get_trip(trip.trip_id) is trip


def test_duplicate_trip_rejected():

    repo = Repository()
    manager = TripManager(repo)

    match = create_match()

    manager.create_trip(match)

    with pytest.raises(ValueError):
        manager.create_trip(match)


def test_get_trip():

    repo = Repository()
    manager = TripManager(repo)

    trip = manager.create_trip(create_match())

    assert manager.get_trip(trip.trip_id) == trip


def test_unknown_trip():

    manager = TripManager(Repository())

    with pytest.raises(ValueError):
        manager.get_trip("UNKNOWN")


def test_update_trip():

    repo = Repository()
    manager = TripManager(repo)

    trip = manager.create_trip(create_match())

    manager.update_trip(
        trip.trip_id,
        TripState.AT_PICKUP,
        datetime(2026, 12, 1, 11, 0),
    )

    assert trip.state == TripState.AT_PICKUP
