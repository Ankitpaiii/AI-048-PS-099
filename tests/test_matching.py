"""
tests/test_matching.py
Integration-level matching cycle tests (eligibility → ranking → offer dispatch).
Team AI-048 | PS-099
"""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from src.core.models import Carrier, Load, Shipper, Truck
from src.core.repository import Repository
from src.matching.matching_engine import MatchingEngine

CYCLE_TIME = datetime(2024, 1, 15, 8, 0, 0)
WIN_END = CYCLE_TIME + timedelta(hours=12)


def _base_repo() -> Repository:
    r = Repository()
    # Short distances so HOS (14h limit) is not a blocker for most tests.
    # Mumbai→Pune: 148 km (truck-to-origin) | Pune→Nashik: 210 km (load trip)
    r.add_distance("Mumbai", "Pune", 148)
    r.add_distance("Pune", "Nashik", 210)
    r.add_distance("Mumbai", "Nashik", 165)
    return r


def _add_shipper(r: Repository, sid="SHP-1") -> None:
    r.add_shipper(Shipper(sid, "TestShipper"))


def _add_carrier(r: Repository, cid="CAR-1", rating="4.0") -> None:
    r.add_carrier(Carrier(cid, "TestCarrier", Decimal(rating)))


def _add_truck(r: Repository, tid="TRK-1", cid="CAR-1",
               city="Pune", capacity="5", ttype="LCV",
               hours_used="0", haz=False, active=None,
               second_driver=True) -> None:
    r.add_truck(Truck(
        truck_id=tid,
        carrier_id=cid,
        truck_type=ttype,
        capacity_tonnes=Decimal(capacity),
        length_ft=Decimal("20"),
        current_city=city,
        available_from=CYCLE_TIME,
        driver_hours_used=Decimal(hours_used),
        haz_certified=haz,
        active_load_id=active,
        second_driver=second_driver,   # avoids HOS rejection in short tests
    ))


def _add_load(r: Repository, lid="LD-1", origin="Mumbai", dest="Nashik",
              weight="2", ttype="LCV") -> None:
    _add_shipper(r)
    r.add_load(Load(
        load_id=lid,
        shipper_id="SHP-1",
        origin=origin,
        destination=dest,
        weight_tonnes=Decimal(weight),
        truck_type=ttype,
        pickup_window_start=CYCLE_TIME,
        pickup_window_end=WIN_END,
        recommended_price=Decimal("2970"),  # 165 km × ₹18
        status="OPEN",
    ))


# ─────────────────────────────────────────────────────────────────────────────

def test_matching_cycle_produces_offer():
    r = _base_repo()
    _add_carrier(r)
    _add_truck(r)
    _add_load(r)

    engine = MatchingEngine(r)
    mlog = engine.run_cycle(1, CYCLE_TIME, {})

    # One offer should be in the repo and logged
    assert len(r._offers) == 1
    assert "DISPATCHED" in mlog.to_string()
    offer = list(r._offers.values())[0]
    assert offer.load_id == "LD-1"
    assert offer.truck_id == "TRK-1"


def test_no_eligible_trucks_no_offer():
    r = _base_repo()
    _add_carrier(r)
    # Truck too far away (Pune is 148km from Mumbai but load origin is Mumbai,
    # and 148 ≤ 150 → actually eligible; use a city not in table)
    r.add_distance("FarCity", "Mumbai", 300)
    _add_truck(r, city="FarCity")
    _add_load(r)

    engine = MatchingEngine(r)
    mlog = engine.run_cycle(1, CYCLE_TIME, {})
    assert len(r._offers) == 0
    assert "NO MATCH" in mlog.to_string()


def test_carrier_accept_creates_match():
    r = _base_repo()
    _add_carrier(r)
    _add_truck(r)
    _add_load(r)

    engine = MatchingEngine(r)
    # Cycle 1: dispatch offer
    engine.run_cycle(1, CYCLE_TIME, {})
    offer_id = list(r._offers.keys())[0]

    # Cycle 2: carrier accepts
    engine.run_cycle(2, CYCLE_TIME + timedelta(minutes=10),
                     {offer_id: {"action": "ACCEPT"}})

    assert len(r._matches) == 1
    match = list(r._matches.values())[0]
    assert match.load_id == "LD-1"
    # Load should be MATCHED
    assert r.get_load("LD-1").status == "MATCHED"
    # Truck should be locked
    assert r.get_truck("TRK-1").active_load_id == "LD-1"


def test_carrier_reject_falls_back_to_next_truck():
    r = _base_repo()
    _add_carrier(r)
    # Two trucks both in Mumbai (0 km from origin) — need Mumbai→Mumbai distance
    r.add_distance("Mumbai", "Mumbai", 0)
    _add_truck(r, tid="TRK-1", city="Mumbai")
    _add_truck(r, tid="TRK-2", city="Pune")  # 148 km from Mumbai — still ≤150
    _add_load(r)

    engine = MatchingEngine(r)
    # Cycle 1: offer goes to best-ranked truck
    engine.run_cycle(1, CYCLE_TIME, {})
    first_offer_id = list(r._offers.keys())[0]
    first_truck = r.get_offer(first_offer_id).truck_id

    # Cycle 2: reject → fallback
    engine.run_cycle(2, CYCLE_TIME + timedelta(minutes=5),
                     {first_offer_id: {"action": "REJECT"}})

    # Should now have a second offer to the other truck
    all_offers = list(r._offers.values())
    assert len(all_offers) == 2
    second_offer = [o for o in all_offers if o.offer_id != first_offer_id][0]
    assert second_offer.truck_id != first_truck


def test_load_not_re_offered_while_pending():
    """A load with a PENDING offer should NOT get a second offer in the same cycle."""
    r = _base_repo()
    _add_carrier(r)
    _add_truck(r, tid="TRK-1")
    _add_truck(r, tid="TRK-2")
    _add_load(r)

    engine = MatchingEngine(r)
    engine.run_cycle(1, CYCLE_TIME, {})
    # Only 1 offer should exist even though 2 trucks are eligible
    assert len(r._offers) == 1


def test_overlapping_load_on_same_truck_prevented():
    """A truck with active_load_id cannot be matched to another load."""
    r = _base_repo()
    _add_carrier(r)
    _add_truck(r, active="LD-OTHER")
    _add_load(r)

    engine = MatchingEngine(r)
    engine.run_cycle(1, CYCLE_TIME, {})
    assert len(r._offers) == 0
