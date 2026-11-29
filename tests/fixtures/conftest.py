"""
Shared pytest fixtures for Ankit's matching and bidding tests.
tests/fixtures/conftest.py
Team AI-048 | PS-099
"""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from src.core.models import Carrier, Load, Shipper, Truck
from src.core.repository import Repository

CYCLE_TIME = datetime(2024, 1, 15, 8, 0, 0)
WINDOW_START = CYCLE_TIME
WINDOW_END = CYCLE_TIME + timedelta(hours=12)


@pytest.fixture
def repo() -> Repository:
    r = Repository()
    # Cities / distances
    r.add_distance("Mumbai", "Pune", 148)       # 148 km — below 150
    r.add_distance("Mumbai", "Nashik", 165)
    r.add_distance("Mumbai", "Aurangabad", 340)
    r.add_distance("Pune", "Nashik", 210)
    r.add_distance("Pune", "Kolhapur", 230)
    r.add_distance("Nashik", "Aurangabad", 100)
    return r


@pytest.fixture
def carrier_good(repo) -> Carrier:
    c = Carrier(carrier_id="CAR-001", name="FastFreight", rating=Decimal("4.5"))
    repo.add_carrier(c)
    return c


@pytest.fixture
def carrier_low_rating(repo) -> Carrier:
    c = Carrier(carrier_id="CAR-002", name="SlowFreight", rating=Decimal("2.9"))
    repo.add_carrier(c)
    return c


@pytest.fixture
def truck_std(repo, carrier_good) -> Truck:
    """Standard LCV truck 100 km from Mumbai origin."""
    t = Truck(
        truck_id="TRK-001",
        carrier_id="CAR-001",
        truck_type="LCV",
        capacity_tonnes=Decimal("3"),
        length_ft=Decimal("20"),
        current_city="Nashik",           # 165 km from Mumbai
        available_from=WINDOW_START,
        driver_hours_used=Decimal("0"),
        haz_certified=False,
        second_driver=False,
    )
    repo.add_truck(t)
    return t


@pytest.fixture
def truck_nearby(repo, carrier_good) -> Truck:
    """LCV truck only 148 km from Mumbai — exactly at boundary."""
    t = Truck(
        truck_id="TRK-002",
        carrier_id="CAR-001",
        truck_type="LCV",
        capacity_tonnes=Decimal("5"),
        length_ft=Decimal("20"),
        current_city="Pune",             # 148 km from Mumbai
        available_from=WINDOW_START,
        driver_hours_used=Decimal("2"),
        haz_certified=False,
        second_driver=False,
    )
    repo.add_truck(t)
    return t


@pytest.fixture
def load_basic(repo) -> Load:
    shipper = Shipper(shipper_id="SHP-001", name="BigShop")
    repo.add_shipper(shipper)
    load = Load(
        load_id="LD-001",
        shipper_id="SHP-001",
        origin="Mumbai",
        destination="Aurangabad",
        weight_tonnes=Decimal("2"),
        truck_type="LCV",
        pickup_window_start=WINDOW_START,
        pickup_window_end=WINDOW_END,
        material_class="general",
        length_ft=Decimal("15"),
        recommended_price=Decimal("15300"),   # 340 km × ₹18 × (pre-surge)
        status="OPEN",
    )
    repo.add_load(load)
    return load
