"""
Offer Manager — creates, tracks and expires offers.
Encapsulates offer lifecycle independent of the matching loop.
Team AI-048 | PS-099
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from decimal import Decimal

from src.core.constants import CARRIER_RESPONSE_MINUTES
from src.core.enums import OfferStatus
from src.core.models import Offer, RankedTruck
from src.core.repository import Repository


class OfferManager:
    def __init__(self, repo: Repository) -> None:
        self._repo = repo

    def create_offer(
        self,
        load_id: str,
        ranked_truck: RankedTruck,
        recommended_price: Decimal,
        sent_at: datetime,
    ) -> Offer:
        offer = Offer(
            offer_id=f"OFR-{uuid.uuid4().hex[:8].upper()}",
            load_id=load_id,
            truck_id=ranked_truck.truck_id,
            carrier_id=ranked_truck.carrier_id,
            recommended_price=recommended_price,
            offered_price=recommended_price,
            status=OfferStatus.PENDING,
            sent_at=sent_at,
        )
        self._repo.add_offer(offer)
        return offer

    def expire_timed_out_offers(self, now: datetime) -> list[Offer]:
        """
        Mark pending offers whose 30-minute carrier window has elapsed.
        Returns the list of newly timed-out offers.
        """
        timed_out: list[Offer] = []
        for offer in self._repo._offers.values():
            if offer.status != OfferStatus.PENDING:
                continue
            if offer.sent_at is None:
                continue
            deadline = offer.sent_at + timedelta(minutes=CARRIER_RESPONSE_MINUTES)
            if now > deadline:
                offer.status = OfferStatus.TIMED_OUT
                timed_out.append(offer)
        return timed_out

    def expire_shipper_timeouts(self, now: datetime) -> list[Offer]:
        """
        Mark countered offers whose 60-minute shipper window has elapsed.
        Returns newly lapsed counters.
        """
        from src.core.enums import OfferStatus
        lapsed: list[Offer] = []
        for offer in self._repo._offers.values():
            if offer.status != OfferStatus.COUNTERED:
                continue
            if offer.shipper_deadline and now > offer.shipper_deadline:
                offer.status = OfferStatus.LAPSED
                lapsed.append(offer)
        return lapsed

    def pending_offers_for_load(self, load_id: str) -> list[Offer]:
        return [
            o for o in self._repo.offers_for_load(load_id)
            if o.status == OfferStatus.PENDING
        ]
