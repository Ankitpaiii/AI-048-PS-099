"""
Negotiation helpers — final match creation after a bid is accepted.
Team AI-048 | PS-099
"""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from src.core.models import Match, Offer
from src.core.repository import Repository


def finalize_match(
    offer: Offer,
    agreed_price: Decimal,
    matched_at: datetime,
    cycle_number: int,
    repo: Repository,
) -> Match:
    """
    Create and persist a Match, mark the load MATCHED and lock the truck.
    """
    match = Match(
        match_id=f"MTC-{uuid.uuid4().hex[:8].upper()}",
        load_id=offer.load_id,
        truck_id=offer.truck_id,
        carrier_id=offer.carrier_id,
        shipper_id=_get_shipper_id(offer.load_id, repo),
        agreed_price=agreed_price,
        matched_at=matched_at,
        cycle_number=cycle_number,
    )
    repo.add_match(match)

    # Update load status
    load = repo.get_load(offer.load_id)
    if load:
        load.status = "MATCHED"

    # Lock truck
    truck = repo.get_truck(offer.truck_id)
    if truck:
        truck.active_load_id = offer.load_id

    return match


def _get_shipper_id(load_id: str, repo: Repository) -> str:
    load = repo.get_load(load_id)
    return load.shipper_id if load else "UNKNOWN"


def evaluate_counter(
    offer: Offer,
    counter_price: Decimal,
    cycle_time: datetime,
) -> str:
    """
    Returns 'AUTO_ACCEPT', 'SHIPPER_REVIEW', or 'REJECT'.
    Delegates to BidValidator.
    """
    from src.bidding.bid_validator import BidValidator

    decision, _ = BidValidator.evaluate_bid(offer, counter_price, cycle_time)
    return decision.value
