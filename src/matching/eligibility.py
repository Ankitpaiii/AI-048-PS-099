"""
BR-05 Truck Eligibility Filter.
Checks all constraints and returns a list of EligibilityResult objects.
Team AI-048 | PS-099
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from src.core.constants import RATING_EXCLUDE_BELOW, TRUCK_RADIUS_KM, TRUCK_TYPE_ORDER
from src.core.models import EligibilityResult, Load, Truck
from src.core.repository import Repository
from src.matching.hours_of_service import check_hos


def _truck_type_index(t: str) -> int:
    try:
        return TRUCK_TYPE_ORDER.index(t)
    except ValueError:
        return -1


def _is_type_eligible(load_type: str, truck_type: str) -> tuple[bool, str | None]:
    """
    Exact match OR one size larger.
    Returns (eligible, effective_type).
    Two or more sizes larger is NOT allowed.
    """
    li = _truck_type_index(load_type)
    ti = _truck_type_index(truck_type)
    if li == -1 or ti == -1:
        return False, None
    diff = ti - li
    if diff == 0:
        return True, truck_type         # exact match
    if diff == 1:
        return True, load_type          # one size larger → price at smaller type
    return False, None                  # two+ sizes larger or smaller


def check_eligibility(
    truck: Truck,
    load: Load,
    carrier_rating: Decimal,
    repo: Repository,
    cycle_time: datetime,
) -> EligibilityResult:
    """
    Runs every BR-05 constraint in order.
    Returns EligibilityResult with eligible=True or eligible=False + reason.
    """
    tid = truck.truck_id

    # ── 1. Carrier rating ────────────────────────────────────────────────────
    if carrier_rating < RATING_EXCLUDE_BELOW:
        return EligibilityResult(tid, False,
            f"Carrier rating {carrier_rating} < {RATING_EXCLUDE_BELOW} (excluded from ranking).")

    # ── 2. No conflicting active assignment ──────────────────────────────────
    if truck.active_load_id is not None:
        return EligibilityResult(tid, False,
            f"Truck already assigned to load {truck.active_load_id!r}.")

    # ── 3. Weight capacity ───────────────────────────────────────────────────
    if truck.capacity_tonnes < load.weight_tonnes:
        return EligibilityResult(tid, False,
            f"Capacity {truck.capacity_tonnes}t < load weight {load.weight_tonnes}t.")

    # ── 4. Truck type (exact or one size larger) ─────────────────────────────
    type_ok, effective_type = _is_type_eligible(load.truck_type, truck.truck_type)
    if not type_ok:
        return EligibilityResult(tid, False,
            f"Truck type {truck.truck_type!r} not compatible with load type {load.truck_type!r}.")

    # ── 5. Dimensions: load length ≤ truck length ────────────────────────────
    if load.length_ft is not None and load.length_ft > truck.length_ft:
        return EligibilityResult(
            tid,
            False,
            f"Load length {load.length_ft}ft exceeds truck length "
            f"{truck.length_ft}ft (oversize — REJECTED).",
        )

    # ── 6. HAZ certification ─────────────────────────────────────────────────
    if load.material_class == "hazardous" and not truck.haz_certified:
        return EligibilityResult(
            tid, False, "Load is hazardous but truck lacks HAZ certification."
        )

    # ── 7. Availability: available_from ≤ pickup_window_end ──────────────────
    if truck.available_from > load.pickup_window_end:
        return EligibilityResult(
            tid,
            False,
            f"Truck available from {truck.available_from} after pickup window "
            f"end {load.pickup_window_end}.",
        )

    # ── 8. Distance to origin ≤ 150 km ──────────────────────────────────────
    try:
        dist_to_origin = Decimal(str(repo.get_distance(truck.current_city, load.origin)))
    except Exception as e:
        return EligibilityResult(tid, False, str(e))

    if dist_to_origin > Decimal(str(TRUCK_RADIUS_KM)):
        return EligibilityResult(
            tid,
            False,
            f"Truck is {dist_to_origin}km from origin {load.origin!r}; "
            f"limit is {TRUCK_RADIUS_KM}km.",
        )

    # ── 9. Hours of service ──────────────────────────────────────────────────
    try:
        load_dist = repo.get_distance(load.origin, load.destination)
    except Exception as e:
        return EligibilityResult(tid, False, str(e))

    hos_ok, hos_reason = check_hos(truck, dist_to_origin, load, load_dist)
    if not hos_ok:
        return EligibilityResult(tid, False, hos_reason)

    return EligibilityResult(
        truck_id=tid,
        eligible=True,
        distance_to_origin_km=dist_to_origin,
        effective_truck_type=effective_type,
    )


def filter_eligible_trucks(
    load: Load,
    repo: Repository,
    cycle_time: datetime,
) -> list[EligibilityResult]:
    """
    Returns EligibilityResult for all trucks (eligible and not).
    Caller can filter on result.eligible.
    """
    results: list[EligibilityResult] = []
    for truck in repo.all_trucks():
        carrier = repo.get_carrier(truck.carrier_id)
        rating = carrier.rating if carrier else Decimal("0")
        results.append(check_eligibility(truck, load, rating, repo, cycle_time))
    return results
