
from datetime import datetime
from decimal import Decimal

import pytest

from src.core.models import (
    Carrier,
    Match,
    Shipper,
    Trip,
    Truck,
)
from src.core.enums import TripState
from src.core.repository import Repository
from src.settlement.settlement_engine import SettlementEngine


@pytest.fixture
def setup_settlement():
    repo = Repository()

    shipper = Shipper(
        shipper_id="S001",
        name="Test Shipper",
        gst_registered=True,
    )

    carrier = Carrier(
        carrier_id="C001",
        name="Test Carrier",
    )

    truck = Truck(
        truck_id="T001",
        carrier_id="C001",
        truck_type="LCV",
        capacity_tonnes=5,
        length_ft=10,
        current_city="Bangalore",
        available_from=datetime(2026, 11, 30, 9, 0),
        driver_hours_used=0,
        haz_certified=False,
        second_driver=False,
        active_load_id="L001",
    )

    repo.add_shipper(shipper)
    repo.add_carrier(carrier)
    repo.add_truck(truck)

    match = Match(
        match_id="M001",
        load_id="L001",
        truck_id="T001",
        carrier_id="C001",
        shipper_id="S001",
        agreed_price=Decimal("40000"),
        matched_at=datetime(2026, 11, 30, 10, 0),
        cycle_number=1,
    )

    trip = Trip(
        trip_id="TRIP-M001",
        match=match,
        state=TripState.DELIVERED,
        delivered_at=datetime(2026, 11, 30, 18, 0),
    )

    repo.add_trip(trip)

    engine = SettlementEngine(repo)

    return repo, trip, engine


# Existing tests


def test_successful_settlement(setup_settlement):
    repo, trip, engine = setup_settlement

    result = engine.calculate_settlement(trip)

    assert result.trip_id == trip.trip_id
    assert result.agreed_price == Decimal("40000")
    assert result.platform_fee == Decimal("2400.00")
    assert result.gst == Decimal("2000.00")
    assert result.tds == Decimal("376.00")
    assert result.carrier_payout == Decimal("37224.00")
    assert result.shipper_invoice == Decimal("42000.00")


def test_settlement_saved_in_repository(setup_settlement):
    repo, trip, engine = setup_settlement

    result = engine.calculate_settlement(trip)

    saved = repo.get_settlement(result.settlement_id)

    assert saved is result


def test_registered_shipper_rcm_flag(setup_settlement):
    repo, trip, engine = setup_settlement

    result = engine.calculate_settlement(trip)

    assert result.rcm_flag is True


def test_non_delivered_trip_rejected(setup_settlement):
    repo, trip, engine = setup_settlement

    trip.state = TripState.IN_TRANSIT

    with pytest.raises(ValueError):
        engine.calculate_settlement(trip)


def test_duplicate_settlement_rejected(setup_settlement):
    repo, trip, engine = setup_settlement

    engine.calculate_settlement(trip)

    with pytest.raises(ValueError):
        engine.calculate_settlement(trip)


def test_annual_payout_updated(setup_settlement):
    repo, trip, engine = setup_settlement

    engine.calculate_settlement(trip)

    annual = repo.get_carrier_annual_payout("C001")

    assert annual == Decimal("37600.00")


def test_missing_shipper_rejected(setup_settlement):
    repo, trip, engine = setup_settlement

    repo._shippers.clear()

    with pytest.raises(ValueError):
        engine.calculate_settlement(trip)


def test_missing_carrier_rejected(setup_settlement):
    repo, trip, engine = setup_settlement

    repo._carriers.clear()

    with pytest.raises(ValueError):
        engine.calculate_settlement(trip)


# New trip lifecycle and truck release tests


def test_successful_settlement_completes_trip(setup_settlement):
    repo, trip, engine = setup_settlement

    engine.calculate_settlement(trip)

    assert trip.state == TripState.SETTLED


def test_settlement_timestamp_recorded(setup_settlement):
    repo, trip, engine = setup_settlement

    engine.calculate_settlement(trip)

    assert trip.settled_at is not None
    assert trip.settled_at == trip.delivered_at


def test_truck_released_after_settlement(setup_settlement):
    repo, trip, engine = setup_settlement

    engine.calculate_settlement(trip)

    truck = repo.get_truck("T001")

    assert truck.active_load_id is None


def test_failed_settlement_does_not_release_truck(setup_settlement):
    repo, trip, engine = setup_settlement

    trip.state = TripState.IN_TRANSIT

    with pytest.raises(ValueError):
        engine.calculate_settlement(trip)

    truck = repo.get_truck("T001")

    assert truck.active_load_id == "L001"
    assert trip.state == TripState.IN_TRANSIT
