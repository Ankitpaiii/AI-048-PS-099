"""
BR-06 Truck Ranking.
Sort key: (distance_to_origin ASC, carrier_rating DESC, truck_id ASC).
Returns the top-N ranked trucks as RankedTruck objects.
Team AI-048 | PS-099
"""
from __future__ import annotations

from src.core.constants import TOP_OFFERS_COUNT
from src.core.models import EligibilityResult, RankedTruck
from src.core.repository import Repository


def rank_eligible_trucks(
    eligible_results: list[EligibilityResult],
    repo: Repository,
    top_n: int = TOP_OFFERS_COUNT,
) -> list[RankedTruck]:
    """
    Accepts only eligible results.
    Returns the top-N deterministically ranked trucks.
    """
    ranked: list[RankedTruck] = []
    for er in eligible_results:
        if not er.eligible:
            continue
        truck = repo.get_truck(er.truck_id)
        carrier = repo.get_carrier(truck.carrier_id) if truck else None
        if truck is None or carrier is None:
            continue
        ranked.append(
            RankedTruck(
                truck_id=truck.truck_id,
                carrier_id=truck.carrier_id,
                carrier_rating=carrier.rating,
                distance_to_origin_km=er.distance_to_origin_km,
                effective_truck_type=er.effective_truck_type,
            )
        )

    # Deterministic multi-key sort
    ranked.sort(
        key=lambda r: (
            r.distance_to_origin_km,          # ASC
            -r.carrier_rating,                 # DESC (negate for ascending sort)
            r.truck_id,                        # ASC (lexicographic)
        )
    )
    return ranked[:top_n]
