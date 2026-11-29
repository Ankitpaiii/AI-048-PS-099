"""
tests/test_bidding.py
BR-07 Bid validation and counter-offer flow tests.
Team AI-048 | PS-099
"""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from src.bidding.bid_validator import BidValidator
from src.core.enums import BidDecision, OfferStatus
from src.core.models import Offer

CYCLE_TIME = datetime(2024, 1, 15, 8, 0, 0)


def _offer(recommended: Decimal = Decimal("10000")) -> Offer:
    return Offer(
        offer_id="OFR-001",
        load_id="LD-001",
        truck_id="TRK-001",
        carrier_id="CAR-001",
        recommended_price=recommended,
        offered_price=recommended,
        status=OfferStatus.PENDING,
        sent_at=CYCLE_TIME,
    )


# ── Auto-accept band (≤ 5%) ───────────────────────────────────────────────

def test_counter_at_recommended_auto_accept():
    offer = _offer()
    decision, _ = BidValidator.evaluate_bid(offer, Decimal("10000"), CYCLE_TIME)
    assert decision == BidDecision.AUTO_ACCEPT


def test_counter_exactly_5_pct_auto_accept():
    """₹10,000 + 5% = ₹10,500 → AUTO_ACCEPT (boundary inclusive)."""
    offer = _offer(Decimal("10000"))
    decision, _ = BidValidator.evaluate_bid(offer, Decimal("10500"), CYCLE_TIME)
    assert decision == BidDecision.AUTO_ACCEPT


def test_counter_just_above_5_pct_shipper_review():
    """₹10,000 + 5.01% ≈ ₹10,501 → SHIPPER_REVIEW."""
    offer = _offer(Decimal("10000"))
    decision, updated = BidValidator.evaluate_bid(offer, Decimal("10501"), CYCLE_TIME)
    assert decision == BidDecision.SHIPPER_REVIEW
    assert updated.shipper_deadline is not None


# ── Shipper-review band (>5% to ≤15%) ────────────────────────────────────

def test_counter_10_pct_shipper_review():
    offer = _offer(Decimal("10000"))
    decision, updated = BidValidator.evaluate_bid(offer, Decimal("11000"), CYCLE_TIME)
    assert decision == BidDecision.SHIPPER_REVIEW
    # Deadline should be 60 minutes after cycle_time
    expected_deadline = CYCLE_TIME + timedelta(minutes=60)
    assert updated.shipper_deadline == expected_deadline


def test_counter_exactly_15_pct_shipper_review():
    """₹10,000 + 15% = ₹11,500 → SHIPPER_REVIEW (boundary inclusive)."""
    offer = _offer(Decimal("10000"))
    decision, _ = BidValidator.evaluate_bid(offer, Decimal("11500"), CYCLE_TIME)
    assert decision == BidDecision.SHIPPER_REVIEW


# ── Reject band (>15%) ───────────────────────────────────────────────────

def test_counter_above_15_pct_rejected():
    """₹10,000 + 15.01% ≈ ₹11,501 → REJECT."""
    offer = _offer(Decimal("10000"))
    decision, _ = BidValidator.evaluate_bid(offer, Decimal("11501"), CYCLE_TIME)
    assert decision == BidDecision.REJECT


def test_counter_far_above_recommended_rejected():
    offer = _offer(Decimal("10000"))
    decision, _ = BidValidator.evaluate_bid(offer, Decimal("20000"), CYCLE_TIME)
    assert decision == BidDecision.REJECT


# ── Pct calculation helper ────────────────────────────────────────────────

def test_pct_above_recommended_zero():
    offer = _offer(Decimal("10000"))
    pct = BidValidator.pct_above_recommended(offer, Decimal("10000"))
    assert pct == Decimal("0")


def test_pct_above_recommended_10():
    offer = _offer(Decimal("10000"))
    pct = BidValidator.pct_above_recommended(offer, Decimal("11000"))
    assert pct == Decimal("0.1")
