"""
BR-07 Bid Validator.
Classifies a carrier counter into AUTO_ACCEPT / SHIPPER_REVIEW / REJECT.

Boundaries (from the brief and the PDF's example table):
  counter ≤ recommended * 1.05  → AUTO_ACCEPT   (≤ 5%)
  counter ≤ recommended * 1.15  → SHIPPER_REVIEW (> 5% to ≤ 15%)
  counter > recommended * 1.15  → REJECT         (> 15%)

Edge case: counter at exactly 5.0% → AUTO_ACCEPT (≤ 5% band, inclusive).
Team AI-048 | PS-099
"""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from src.core.constants import (
    AUTO_ACCEPT_PCT,
    MAX_COUNTER_PCT,
    SHIPPER_RESPONSE_MINUTES,
)
from src.core.enums import BidDecision
from src.core.models import Offer


class BidValidator:
    """Stateless bid-rule checker."""

    @staticmethod
    def pct_above_recommended(offer: Offer, counter: Decimal) -> Decimal:
        """Returns how many percent above recommended the counter is."""
        if offer.recommended_price == Decimal("0"):
            return Decimal("0")
        return (counter - offer.recommended_price) / offer.recommended_price

    @staticmethod
    def evaluate_bid(
        offer: Offer,
        counter_price: Decimal,
        cycle_time: datetime,
    ) -> tuple[BidDecision, Offer]:
        """
        Returns (BidDecision, the same offer object – mutated with deadline if needed).
        """
        pct = BidValidator.pct_above_recommended(offer, counter_price)

        if pct <= AUTO_ACCEPT_PCT:
            return BidDecision.AUTO_ACCEPT, offer

        if pct <= MAX_COUNTER_PCT:
            offer.shipper_deadline = cycle_time + timedelta(minutes=SHIPPER_RESPONSE_MINUTES)
            return BidDecision.SHIPPER_REVIEW, offer

        # > 15% — REJECT
        return BidDecision.REJECT, offer
