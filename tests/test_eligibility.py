"""
tests/test_eligibility.py
BR-05 eligibility constraint tests.
Team AI-048 | PS-099
"""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from src.core.models import Carrier, Load, Shipper, Truck
from src.core.repository import Repository
from src.matching.eligibility import check_eligibility

CYCLE_TIME = datetime(2024, 1, 15, 8, 0, 0)
WIN_END = CYCLE_TIME + timedelta(hours=12)


def _repo_with_city(city_a: str, city_b: str, km: int) -> Repository:
    r = Repository()
    r.add_distance(city_a, city_b, km)
    r.add_distance("OriginCity", "DestCity", 300)
    return r


def _std_load(
    weight=Decimal("2"),
    truck_type="LCV",
    material="general",
    pickup_end=None,
    length_ft=None,
    repo=None,
) -> tuple[Load, Repository]:
    r = repo or Repository()
    if not r._distances:
        r.add_distance("NearCity", "OriginCity", 50)
        r.add_distance("OriginCity", "DestCity", 300)
    shp = Shipper("SHP-T", "Test")
    r.add_shipper(shp)
    load = Load(
        load_id="LD-T",
        shipper_id="SHP-T",
        origin="OriginCity",
        destination="DestCity",
        weight_tonnes=weight,
        truck_type=truck_type,
        pickup_window_start=CYCLE_TIME,
        pickup_window_end=pickup_end or WIN_END,
        material_class=material,
        length_ft=length_ft,
        recommended_price=Decimal("5000"),
        status="OPEN",
    )
    r.add_load(load)
    return load, r


def _std_truck(
    truck_id="TRK-T",
    carrier_id="CAR-T",
    truck_type="LCV",
    capacity=Decimal("5"),
    length_ft=Decimal("22"),
    city="NearCity",
    haz=False,
    hours_used=Decimal("0"),
    second_driver=False,
    avail_from=None,
    repo=None,
) -> tuple[Truck, Repository]:
    r = repo or Repository()
    carr = Carrier(carrier_id=carrier_id, name="Test", rating=Decimal("4.0"))
    r.add_carrier(carr)
    truck = Truck(
        truck_id=truck_id,
        carrier_id=carrier_id,
        truck_type=truck_type,
        capacity_tonnes=capacity,
        length_ft=length_ft,
        current_city=city,
        available_from=avail_from or CYCLE_TIME,
        driver_hours_used=hours_used,
        haz_certified=haz,
        second_driver=second_driver,
    )
    r.add_truck(truck)
    return truck, r


# ─────────────────────────────────────────────────────────────────────────────
# Weight constraint
# ─────────────────────────────────────────────────────────────────────────────

def test_weight_eligible():
    load, r = _std_load(weight=Decimal("5"))
    truck, r = _std_truck(capacity=Decimal("5"), repo=r)
    res = check_eligibility(truck, load, Decimal("4.0"), r, CYCLE_TIME)
    assert res.eligible, res.rejection_reason


def test_weight_too_heavy():
    load, r = _std_load(weight=Decimal("6"))
    truck, r = _std_truck(capacity=Decimal("5"), repo=r)
    res = check_eligibility(truck, load, Decimal("4.0"), r, CYCLE_TIME)
    assert not res.eligible
    assert "capacity" in res.rejection_reason.lower()


# ─────────────────────────────────────────────────────────────────────────────
# Truck type constraint
# ─────────────────────────────────────────────────────────────────────────────

def test_exact_type_match():
    load, r = _std_load(truck_type="LCV")
    truck, r = _std_truck(truck_type="LCV", repo=r)
    res = check_eligibility(truck, load, Decimal("4.0"), r, CYCLE_TIME)
    assert res.eligible
    assert res.effective_truck_type == "LCV"


def test_one_size_larger_eligible():
    """17-ft truck for LCV load → eligible at LCV price."""
    load, r = _std_load(truck_type="LCV")
    truck, r = _std_truck(truck_type="17-ft", repo=r)
    res = check_eligibility(truck, load, Decimal("4.0"), r, CYCLE_TIME)
    assert res.eligible
    assert res.effective_truck_type == "LCV"   # price at smaller type


def test_two_sizes_larger_rejected():
    """22-ft for LCV load → rejected (two sizes larger)."""
    load, r = _std_load(truck_type="LCV")
    truck, r = _std_truck(truck_type="22-ft", repo=r)
    res = check_eligibility(truck, load, Decimal("4.0"), r, CYCLE_TIME)
    assert not res.eligible


def test_smaller_type_rejected():
    """LCV for 17-ft load → rejected."""
    load, r = _std_load(truck_type="17-ft")
    truck, r = _std_truck(truck_type="LCV", repo=r)
    res = check_eligibility(truck, load, Decimal("4.0"), r, CYCLE_TIME)
    assert not res.eligible


# ─────────────────────────────────────────────────────────────────────────────
# Distance constraint (exactly 150 km → eligible, 151 km → rejected)
# ─────────────────────────────────────────────────────────────────────────────

def test_truck_exactly_150km_eligible():
    """
    Edge case: truck is exactly 150 km from origin → eligible (≤ 150 km).
    Use a short load distance and a second driver so HOS is not the blocker.
    """
    r = Repository()
    r.add_distance("FarCity", "OriginCity", 150)
    r.add_distance("OriginCity", "DestCity", 50)  # short load
    load, r = _std_load(repo=r)
    # second_driver=True ensures HOS cannot cause a spurious rejection
    truck, r = _std_truck(city="FarCity", second_driver=True, repo=r)
    res = check_eligibility(truck, load, Decimal("4.0"), r, CYCLE_TIME)
    assert res.eligible, res.rejection_reason


def test_truck_151km_rejected():
    r = Repository()
    r.add_distance("FarCity", "OriginCity", 151)
    r.add_distance("OriginCity", "DestCity", 300)
    load, r = _std_load(repo=r)
    truck, r = _std_truck(city="FarCity", repo=r)
    res = check_eligibility(truck, load, Decimal("4.0"), r, CYCLE_TIME)
    assert not res.eligible
    assert "150" in res.rejection_reason


# ─────────────────────────────────────────────────────────────────────────────
# HAZ certification
# ─────────────────────────────────────────────────────────────────────────────

def test_haz_load_requires_certification():
    load, r = _std_load(material="hazardous")
    truck, r = _std_truck(haz=False, repo=r)
    res = check_eligibility(truck, load, Decimal("4.0"), r, CYCLE_TIME)
    assert not res.eligible
    assert "HAZ" in res.rejection_reason


def test_haz_load_with_certification():
    load, r = _std_load(material="hazardous")
    truck, r = _std_truck(haz=True, repo=r)
    res = check_eligibility(truck, load, Decimal("4.0"), r, CYCLE_TIME)
    assert res.eligible


# ─────────────────────────────────────────────────────────────────────────────
# Availability constraint
# ─────────────────────────────────────────────────────────────────────────────

def test_truck_available_before_window_end():
    load, r = _std_load(pickup_end=CYCLE_TIME + timedelta(hours=6))
    truck, r = _std_truck(avail_from=CYCLE_TIME + timedelta(hours=5), repo=r)
    res = check_eligibility(truck, load, Decimal("4.0"), r, CYCLE_TIME)
    assert res.eligible, res.rejection_reason


def test_truck_available_after_window_end_rejected():
    win_end = CYCLE_TIME + timedelta(hours=6)
    load, r = _std_load(pickup_end=win_end)
    truck, r = _std_truck(avail_from=win_end + timedelta(hours=1), repo=r)
    res = check_eligibility(truck, load, Decimal("4.0"), r, CYCLE_TIME)
    assert not res.eligible


# ─────────────────────────────────────────────────────────────────────────────
# Carrier rating
# ─────────────────────────────────────────────────────────────────────────────

def test_rating_exactly_3_eligible():
    load, r = _std_load()
    truck, r = _std_truck(repo=r)
    res = check_eligibility(truck, load, Decimal("3.0"), r, CYCLE_TIME)
    assert res.eligible, res.rejection_reason


def test_rating_below_3_rejected():
    load, r = _std_load()
    truck, r = _std_truck(repo=r)
    res = check_eligibility(truck, load, Decimal("2.99"), r, CYCLE_TIME)
    assert not res.eligible
    assert "rating" in res.rejection_reason.lower()


# ─────────────────────────────────────────────────────────────────────────────
# Active assignment
# ─────────────────────────────────────────────────────────────────────────────

def test_active_load_rejected():
    load, r = _std_load()
    truck, r = _std_truck(repo=r)
    truck.active_load_id = "LD-OTHER"
    res = check_eligibility(truck, load, Decimal("4.0"), r, CYCLE_TIME)
    assert not res.eligible
    assert "assigned" in res.rejection_reason.lower()
