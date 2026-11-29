"""
Timeout Manager — drives the carrier-response and shipper-review clocks.
Used by the Engine when replaying event files chronologically.
Team AI-048 | PS-099
"""
from __future__ import annotations

from datetime import datetime

from src.bidding.offer_manager import OfferManager
from src.core.models import Offer
from src.core.repository import Repository


class TimeoutManager:
    def __init__(self, repo: Repository) -> None:
        self._repo = repo
        self._offer_mgr = OfferManager(repo)

    def process_timeouts(self, now: datetime) -> tuple[list[Offer], list[Offer]]:
        """
        Expire carrier offer timeouts and shipper counter timeouts.
        Returns (carrier_timeouts, shipper_lapses).
        """
        carrier_timeouts = self._offer_mgr.expire_timed_out_offers(now)
        shipper_lapses = self._offer_mgr.expire_shipper_timeouts(now)
        return carrier_timeouts, shipper_lapses
