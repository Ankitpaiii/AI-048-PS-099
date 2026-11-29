"""
tests/test_ranking.py
BR-06 Ranking tests — deterministic multi-key sort.
Team AI-048 | PS-099
"""
from __future__ import annotations

from decimal import Decimal

from src.core.models import Carrier, EligibilityResult, Truck
from src.core.repository import Repository
from src.matching.ranking import rank_eligible_trucks


def _repo_with_trucks(*truck_specs) -> Repository:
    """
    truck_specs: list of (truck_id, carrier_id, rating, dist_km)
    """
    r = Repository()
    for tid, cid, rating, dist in truck_specs:
        r.add_carrier(Carrier(carrier_id=cid, name=cid, rating=Decimal(str(rating))))
        r.add_truck(Truck(
            truck_id=tid,
            carrier_id=cid,
            truck_type="LCV",
            capacity_tonnes=Decimal("5"),
            length_ft=Decimal("20"),
            current_city="City",
            available_from=__import__("datetime").datetime(2024, 1, 1),
            driver_hours_used=Decimal("0"),
        ))
    return r


def _eligible_result(truck_id: str, dist: Decimal) -> EligibilityResult:
    return EligibilityResult(
        truck_id=truck_id,
        eligible=True,
        distance_to_origin_km=dist,
        effective_truck_type="LCV",
    )


def test_sorted_by_distance_ascending():
    r = _repo_with_trucks(
        ("T1", "C1", 4.5, 100),
        ("T2", "C2", 4.5, 50),
        ("T3", "C3", 4.5, 80),
    )
    results = [
        _eligible_result("T1", Decimal("100")),
        _eligible_result("T2", Decimal("50")),
        _eligible_result("T3", Decimal("80")),
    ]
    ranked = rank_eligible_trucks(results, r, top_n=3)
    assert [rt.truck_id for rt in ranked] == ["T2", "T3", "T1"]


def test_tie_broken_by_carrier_rating_desc():
    r = _repo_with_trucks(
        ("T1", "C1", 3.5, 50),
        ("T2", "C2", 4.5, 50),
    )
    results = [
        _eligible_result("T1", Decimal("50")),
        _eligible_result("T2", Decimal("50")),
    ]
    ranked = rank_eligible_trucks(results, r, top_n=2)
    assert ranked[0].truck_id == "T2"   # higher rating wins


def test_tie_broken_by_truck_id_asc():
    """Same distance and rating → lower truck-id string wins."""
    r = _repo_with_trucks(
        ("T-B", "C1", 4.0, 50),
        ("T-A", "C2", 4.0, 50),
    )
    results = [
        _eligible_result("T-B", Decimal("50")),
        _eligible_result("T-A", Decimal("50")),
    ]
    ranked = rank_eligible_trucks(results, r, top_n=2)
    assert ranked[0].truck_id == "T-A"


def test_top_n_capped():
    r = _repo_with_trucks(
        ("T1", "C1", 4.0, 10),
        ("T2", "C2", 4.0, 20),
        ("T3", "C3", 4.0, 30),
        ("T4", "C4", 4.0, 40),
    )
    results = [_eligible_result(f"T{i}", Decimal(str(10*i))) for i in range(1, 5)]
    ranked = rank_eligible_trucks(results, r, top_n=3)
    assert len(ranked) == 3
    assert ranked[-1].truck_id == "T3"


def test_ineligible_trucks_excluded():
    r = _repo_with_trucks(
        ("T1", "C1", 4.0, 50),
        ("T2", "C2", 4.0, 60),
    )
    results = [
        EligibilityResult("T1", False, "some reason"),
        _eligible_result("T2", Decimal("60")),
    ]
    ranked = rank_eligible_trucks(results, r, top_n=3)
    assert len(ranked) == 1
    assert ranked[0].truck_id == "T2"
