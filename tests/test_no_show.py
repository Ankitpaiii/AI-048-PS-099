
from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from src.core.models import (
    Match,
    Shipper,
    Carrier,
    Truck,
    Load,
)
from src.core.repository import Repository
from src.core.enums import TripState
from src.trips.trip_manager import TripManager
from src.trips.no_show import process_carrier_no_show


@pytest.fixture
def trip_fixture():

    repo = Repository()
    manager = TripManager(repo)

    pickup_start = datetime(2026, 12, 1, 10, 0)
    pickup_end = datetime(2026, 12, 1, 12, 0)

    shipper = Shipper(
        shipper_id="S001",
        name="Test Shipper",
    )

    carrier = Carrier(
        carrier_id="C001",
        name="Test Carrier",
        rating=Decimal("4.00"),
    )

    truck = Truck(
        truck_id="T001",
        carrier_id="C001",
        truck_type="LCV",
        capacity_tonnes=5,
        length_ft=14,
        current_city="Bangalore",
        available_from=pickup_start,
        driver_hours_used=0,
        haz_certified=False,
        second_driver=False,
        active_load_id="L001",
    )

    load = Load(
        load_id="L001",
        shipper_id="S001",
        origin="Bangalore",
        destination="Mysore",
        weight_tonnes=2,
        truck_type="LCV",
        pickup_window_start=pickup_start,
        pickup_window_end=pickup_end,
    )

    repo.add_shipper(shipper)
    repo.add_carrier(carrier)
    repo.add_truck(truck)
    repo.add_load(load)

    match = Match(
        match_id="M001",
        load_id="L001",
        truck_id="T001",
        carrier_id="C001",
        shipper_id="S001",
        agreed_price=Decimal("25000"),
        matched_at=pickup_start,
        cycle_number=1,
    )

    trip = manager.create_trip(match)

    return trip, repo, pickup_end


def test_no_show_before_pickup_window_end_is_not_detected(trip_fixture):

    trip, repository, pickup_end = trip_fixture

    result = process_carrier_no_show(
        trip,
        repository,
        pickup_end - timedelta(minutes=1),
    )

    assert result.detected is False
    assert trip.state == TripState.MATCHED


def test_no_show_after_pickup_window_end(trip_fixture):

    trip, repository, pickup_end = trip_fixture

    result = process_carrier_no_show(
        trip,
        repository,
        pickup_end + timedelta(seconds=1),
    )

    assert result.detected is True
    assert result.penalty == Decimal("2000.00")
    assert trip.state == TripState.CANCELLED


def test_no_show_reduces_carrier_rating(trip_fixture):

    trip, repository, pickup_end = trip_fixture

    carrier = repository.get_carrier(trip.match.carrier_id)
    original_rating = Decimal(str(carrier.rating))

    result = process_carrier_no_show(
        trip,
        repository,
        pickup_end + timedelta(seconds=1),
    )

    assert result.rating_after == original_rating - Decimal("0.20")


def test_no_show_releases_truck(trip_fixture):

    trip, repository, pickup_end = trip_fixture

    truck = repository.get_truck(trip.match.truck_id)
    truck.active_load_id = trip.match.load_id

    result = process_carrier_no_show(
        trip,
        repository,
        pickup_end + timedelta(seconds=1),
    )

    assert result.truck_released is True
    assert truck.active_load_id is None


def test_duplicate_no_show_does_not_apply_penalty_twice(trip_fixture):

    trip, repository, pickup_end = trip_fixture

    first = process_carrier_no_show(
        trip,
        repository,
        pickup_end + timedelta(seconds=1),
    )

    carrier = repository.get_carrier(trip.match.carrier_id)
    rating_after_first = Decimal(str(carrier.rating))

    second = process_carrier_no_show(
        trip,
        repository,
        pickup_end + timedelta(minutes=5),
    )

    assert first.detected is True
    assert second.detected is False
    assert second.penalty == Decimal("0.00")
    assert Decimal(str(carrier.rating)) == rating_after_first


def test_no_show_does_not_apply_if_carrier_arrived(trip_fixture):

    trip, repository, pickup_end = trip_fixture

    trip.pickup_arrived_at = pickup_end - timedelta(minutes=10)

    result = process_carrier_no_show(
        trip,
        repository,
        pickup_end + timedelta(minutes=1),
    )

    assert result.detected is False
    assert trip.state == TripState.MATCHED
