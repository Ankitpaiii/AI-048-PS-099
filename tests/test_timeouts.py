"""
tests/test_timeouts.py
Carrier (30-min) and shipper (60-min) timeout tests.
Team AI-048 | PS-099
"""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from src.bidding.timeout_manager import TimeoutManager
from src.core.enums import OfferStatus
from src.core.models import Offer
from src.core.repository import Repository

SENT = datetime(2024, 1, 15, 8, 0, 0)


def _repo_with_offer(status=OfferStatus.PENDING, shipper_deadline=None) -> tuple[Repository, Offer]:
    r = Repository()
    offer = Offer(
        offer_id="OFR-X",
        load_id="LD-X",
        truck_id="TRK-X",
        carrier_id="CAR-X",
        recommended_price=Decimal("5000"),
        offered_price=Decimal("5000"),
        status=status,
        sent_at=SENT,
        shipper_deadline=shipper_deadline,
    )
    r.add_offer(offer)
    return r, offer


def test_carrier_timeout_after_30_minutes():
    r, offer = _repo_with_offer()
    tm = TimeoutManager(r)
    now = SENT + timedelta(minutes=31)
    carrier_touts, _ = tm.process_timeouts(now)
    assert len(carrier_touts) == 1
    assert carrier_touts[0].offer_id == "OFR-X"
    assert carrier_touts[0].status == OfferStatus.TIMED_OUT


def test_carrier_no_timeout_before_30_minutes():
    r, offer = _repo_with_offer()
    tm = TimeoutManager(r)
    now = SENT + timedelta(minutes=29)
    carrier_touts, _ = tm.process_timeouts(now)
    assert len(carrier_touts) == 0


def test_carrier_timeout_exactly_at_30_minutes_no_timeout():
    """Exactly 30 minutes → still within window (not strictly greater)."""
    r, offer = _repo_with_offer()
    tm = TimeoutManager(r)
    now = SENT + timedelta(minutes=30)
    carrier_touts, _ = tm.process_timeouts(now)
    assert len(carrier_touts) == 0


def test_shipper_counter_lapse_after_60_minutes():
    deadline = SENT + timedelta(minutes=60)
    r, offer = _repo_with_offer(status=OfferStatus.COUNTERED, shipper_deadline=deadline)
    tm = TimeoutManager(r)
    now = deadline + timedelta(seconds=1)
    _, lapses = tm.process_timeouts(now)
    assert len(lapses) == 1
    assert lapses[0].status == OfferStatus.LAPSED


def test_shipper_counter_no_lapse_before_deadline():
    deadline = SENT + timedelta(minutes=60)
    r, offer = _repo_with_offer(status=OfferStatus.COUNTERED, shipper_deadline=deadline)
    tm = TimeoutManager(r)
    now = deadline - timedelta(seconds=1)
    _, lapses = tm.process_timeouts(now)
    assert len(lapses) == 0
