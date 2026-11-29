"""
Matching Engine — orchestrates eligibility, ranking, offer dispatch and
confirmation within one matching cycle (BR-05, BR-06, BR-07).
Team AI-048 | PS-099
"""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from src.core.constants import (
    TOP_OFFERS_COUNT,
)
from src.core.enums import OfferStatus
from src.core.models import Load, Offer, RankedTruck
from src.core.repository import Repository
from src.matching.eligibility import filter_eligible_trucks
from src.matching.matching_log import MatchingLog
from src.matching.ranking import rank_eligible_trucks


class MatchingEngine:
    """
    Per-cycle matching engine.

    Usage:
        engine = MatchingEngine(repo)
        log = engine.run_cycle(cycle_number, cycle_time, pending_offers)
        log.write()
    """

    def __init__(self, repo: Repository) -> None:
        self._repo = repo
        self._cycle = 0

    # ─────────────────────────────────────────────────────────────────────────
    def run_cycle(
        self,
        cycle_number: int,
        cycle_time: datetime,
        event_responses: dict[str, dict],      # offer_id → {action, counter_price?}
    ) -> MatchingLog:
        """
        One matching cycle:
        1. Process pending offer responses (accept / counter / reject / timeout).
        2. For each OPEN load, find eligible trucks, rank, dispatch new offers.
        Returns a MatchingLog that the caller can write to disk.
        """
        self._cycle = cycle_number
        mlog = MatchingLog(cycle_number, cycle_time)

        # Step 1 — process responses to previously sent offers
        self._process_responses(event_responses, cycle_time, mlog)

        # Step 2 — dispatch new offers for unmatched open loads
        for load in self._repo.open_loads():
            if load.load_id in self._already_has_pending_offer():
                continue   # already waiting for a response
            self._match_load(load, cycle_time, mlog)

        return mlog

    # ─────────────────────────────────────────────────────────────────────────
    def _already_has_pending_offer(self) -> set[str]:
        return {
            o.load_id
            for o in self._repo._offers.values()
            if o.status == OfferStatus.PENDING
        }

    # ─────────────────────────────────────────────────────────────────────────
    def _match_load(
        self, load: Load, cycle_time: datetime, mlog: MatchingLog
    ) -> None:
        mlog.log_load(
            load.load_id, load.origin, load.destination,
            load.recommended_price or Decimal("0"),
        )

        eligibility_results = filter_eligible_trucks(load, self._repo, cycle_time)
        mlog.log_eligibility(eligibility_results)

        ranked = rank_eligible_trucks(eligibility_results, self._repo, TOP_OFFERS_COUNT)
        if not ranked:
            mlog.log_no_match(load.load_id, "No eligible trucks found.")
            return

        mlog.log_ranked(ranked)
        self._dispatch_offers(load, ranked, cycle_time, mlog)

    # ─────────────────────────────────────────────────────────────────────────
    def _dispatch_offers(
        self,
        load: Load,
        ranked: list[RankedTruck],
        cycle_time: datetime,
        mlog: MatchingLog,
    ) -> None:
        """
        Dispatch offer to the first truck in the ranked list.
        (Offers are sequential; next truck gets an offer only after timeout/reject.)
        """
        recommended = load.recommended_price or Decimal("0")
        rt = ranked[0]

        offer = Offer(
            offer_id=f"OFR-{uuid.uuid4().hex[:8].upper()}",
            load_id=load.load_id,
            truck_id=rt.truck_id,
            carrier_id=rt.carrier_id,
            recommended_price=recommended,
            offered_price=recommended,
            status=OfferStatus.PENDING,
            sent_at=cycle_time,
        )
        self._repo.add_offer(offer)
        mlog.log_offer(offer, "DISPATCHED")

    # ─────────────────────────────────────────────────────────────────────────
    def _process_responses(
        self,
        event_responses: dict[str, dict],
        cycle_time: datetime,
        mlog: MatchingLog,
    ) -> None:
        """
        Process each pending offer against incoming event_responses.
        event_responses maps offer_id → {action: "ACCEPT"|"COUNTER"|"REJECT",
                                          counter_price: Decimal (if COUNTER),
                                          shipper_decision: "ACCEPT"|"REJECT" (if SHIPPER_REVIEW)}
        """
        from src.bidding.negotiation import finalize_match

        for offer_id, response in event_responses.items():
            offer = self._repo.get_offer(offer_id)
            if offer is None or offer.status != OfferStatus.PENDING:
                continue

            action = response.get("action", "").upper()
            offer.responded_at = cycle_time

            if action == "ACCEPT":
                offer.status = OfferStatus.ACCEPTED
                match = finalize_match(offer, offer.offered_price, cycle_time,
                                       self._cycle, self._repo)
                mlog.log_offer(offer, "CARRIER_ACCEPTED")
                mlog.log_match(match)

            elif action == "COUNTER":
                counter = Decimal(str(response.get("counter_price", offer.offered_price)))
                from src.bidding.bid_validator import BidValidator
                decision, counter_offer = BidValidator.evaluate_bid(
                    offer, counter, cycle_time
                )
                offer.counter_price = counter
                offer.bid_decision = decision

                from src.core.enums import BidDecision
                if decision == BidDecision.AUTO_ACCEPT:
                    offer.status = OfferStatus.ACCEPTED
                    match = finalize_match(offer, counter, cycle_time,
                                           self._cycle, self._repo)
                    mlog.log_offer(offer, f"COUNTER_AUTO_ACCEPT ₹{counter:,.2f}")
                    mlog.log_match(match)

                elif decision == BidDecision.SHIPPER_REVIEW:
                    offer.status = OfferStatus.COUNTERED
                    from datetime import timedelta

                    from src.core.constants import SHIPPER_RESPONSE_MINUTES
                    offer.shipper_deadline = cycle_time + timedelta(
                        minutes=SHIPPER_RESPONSE_MINUTES
                    )
                    mlog.log_offer(
                        offer,
                        f"COUNTER_SHIPPER_REVIEW ₹{counter:,.2f} "
                        f"deadline={offer.shipper_deadline.isoformat()}",
                    )

                else:  # REJECT
                    offer.status = OfferStatus.REJECTED
                    mlog.log_offer(offer, f"COUNTER_REJECTED ₹{counter:,.2f} (> 15%)")
                    self._try_next_truck(offer, cycle_time, mlog)

            elif action == "REJECT":
                offer.status = OfferStatus.REJECTED
                mlog.log_offer(offer, "CARRIER_REJECTED")
                self._try_next_truck(offer, cycle_time, mlog)

            elif action == "TIMEOUT":
                offer.status = OfferStatus.TIMED_OUT
                mlog.log_offer(offer, "CARRIER_TIMEOUT")
                self._try_next_truck(offer, cycle_time, mlog)

            elif action == "SHIPPER_ACCEPT":
                # Shipper approved a >5%-≤15% counter
                offer.status = OfferStatus.ACCEPTED
                match = finalize_match(offer, offer.counter_price, cycle_time,
                                       self._cycle, self._repo)
                mlog.log_offer(offer, "SHIPPER_ACCEPTED_COUNTER")
                mlog.log_match(match)

            elif action == "SHIPPER_REJECT" or action == "SHIPPER_TIMEOUT":
                offer.status = OfferStatus.LAPSED
                mlog.log_offer(offer, f"COUNTER_LAPSED ({action})")
                self._try_next_truck(offer, cycle_time, mlog)

    # ─────────────────────────────────────────────────────────────────────────
    def _try_next_truck(
        self, failed_offer: Offer, cycle_time: datetime, mlog: MatchingLog
    ) -> None:
        """
        Find the next eligible truck for this load (excluding already-tried trucks)
        and dispatch a new offer.
        """
        load = self._repo.get_load(failed_offer.load_id)
        if load is None or load.status != "OPEN":
            return

        tried_trucks = {
            o.truck_id
            for o in self._repo.offers_for_load(load.load_id)
        }

        eligibility_results = filter_eligible_trucks(load, self._repo, cycle_time)
        eligible_new = [
            er for er in eligibility_results
            if er.eligible and er.truck_id not in tried_trucks
        ]

        if not eligible_new:
            mlog.log_no_match(load.load_id, "No more eligible trucks after fallback.")
            return

        ranked = rank_eligible_trucks(eligible_new, self._repo, top_n=1)
        if not ranked:
            return

        recommended = load.recommended_price or Decimal("0")
        rt = ranked[0]
        offer = Offer(
            offer_id=f"OFR-{uuid.uuid4().hex[:8].upper()}",
            load_id=load.load_id,
            truck_id=rt.truck_id,
            carrier_id=rt.carrier_id,
            recommended_price=recommended,
            offered_price=recommended,
            status=OfferStatus.PENDING,
            sent_at=cycle_time,
        )
        self._repo.add_offer(offer)
        mlog.log_offer(offer, f"FALLBACK_DISPATCH (after {failed_offer.truck_id})")
