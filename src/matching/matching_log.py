"""
Matching log writer.
Produces the per-cycle matching log to output/matching_logs/.
Team AI-048 | PS-099
"""
from __future__ import annotations

import os
from datetime import datetime
from decimal import Decimal

from src.core.constants import OUTPUT_DIR_MATCHING_LOGS
from src.core.models import EligibilityResult, Match, Offer, RankedTruck


class MatchingLog:
    """Accumulates log lines for one matching cycle and writes to file."""

    def __init__(self, cycle_number: int, cycle_time: datetime) -> None:
        self.cycle_number = cycle_number
        self.cycle_time = cycle_time
        self._lines: list[str] = []
        self._header()

    def _header(self) -> None:
        self._lines.append(
            f"{'='*72}\n"
            f"MATCHING CYCLE {self.cycle_number:04d}  |  {self.cycle_time.isoformat()}\n"
            f"{'='*72}"
        )

    def log_load(self, load_id: str, origin: str, destination: str,
                 recommended_price: Decimal) -> None:
        self._lines.append(
            f"\n  LOAD {load_id}  {origin} → {destination}  "
            f"Recommended ₹{recommended_price:,.2f}"
        )

    def log_eligibility(self, results: list[EligibilityResult]) -> None:
        eligible = [r for r in results if r.eligible]
        rejected = [r for r in results if not r.eligible]
        self._lines.append(f"  Eligible trucks: {len(eligible)}  Rejected: {len(rejected)}")
        for r in rejected:
            self._lines.append(f"    ✗ {r.truck_id}: {r.rejection_reason}")

    def log_ranked(self, ranked: list[RankedTruck]) -> None:
        self._lines.append("  Top ranked trucks offered:")
        for i, rt in enumerate(ranked, 1):
            self._lines.append(
                f"    {i}. {rt.truck_id} (carrier {rt.carrier_id}, "
                f"rating {rt.carrier_rating}, dist {rt.distance_to_origin_km}km)"
            )

    def log_offer(self, offer: Offer, event: str) -> None:
        self._lines.append(
            f"  OFFER {offer.offer_id}: truck={offer.truck_id}  "
            f"status={offer.status.value}  event={event}  "
            f"price=₹{offer.offered_price:,.2f}"
            + (f"  counter=₹{offer.counter_price:,.2f}" if offer.counter_price else "")
        )

    def log_match(self, match: Match) -> None:
        self._lines.append(
            f"  ✓ MATCH {match.match_id}: load={match.load_id}  "
            f"truck={match.truck_id}  agreed=₹{match.agreed_price:,.2f}  "
            f"at={match.matched_at.isoformat()}"
        )

    def log_no_match(self, load_id: str, reason: str) -> None:
        self._lines.append(f"  ✗ NO MATCH for load {load_id}: {reason}")

    def log_line(self, line: str) -> None:
        self._lines.append(f"  {line}")

    def write(self, output_dir: str = OUTPUT_DIR_MATCHING_LOGS) -> str:
        os.makedirs(output_dir, exist_ok=True)
        filename = os.path.join(
            output_dir,
            f"cycle_{self.cycle_number:04d}_{self.cycle_time.strftime('%Y%m%d_%H%M%S')}.log",
        )
        content = "\n".join(self._lines) + "\n"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(content)
        return filename

    def to_string(self) -> str:
        return "\n".join(self._lines)
