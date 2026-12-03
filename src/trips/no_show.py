
"""Automatic carrier no-show detection and penalty handling."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from src.core.enums import TripState
from src.trips.state_machine import transition_trip
from src.trips.carrier_rating import apply_carrier_cancellation_penalty


CARRIER_NO_SHOW_PENALTY = Decimal("2000.00")


@dataclass(frozen=True)
class NoShowResult:
    trip_id: str
    detected: bool
    penalty: Decimal
    rating_before: Decimal
    rating_after: Decimal
    truck_released: bool
    reason: str


def process_carrier_no_show(trip, repository, timestamp: datetime):
    """
    Detect a carrier no-show after the pickup window ends.

    A no-show is recorded only when:
    - The trip is still MATCHED.
    - The pickup window has ended.
    - The carrier has not arrived at pickup.
    """

    # Prevent duplicate penalties.
    if trip.state != TripState.MATCHED:
        return NoShowResult(
            trip_id=trip.trip_id,
            detected=False,
            penalty=Decimal("0.00"),
            rating_before=Decimal("0.00"),
            rating_after=Decimal("0.00"),
            truck_released=False,
            reason="Trip is no longer in MATCHED state.",
        )

    match = trip.match

    load = repository.get_load(match.load_id)

    if load is None:
        raise ValueError("Load not found for this trip.")

    if timestamp < load.pickup_window_end:
        return NoShowResult(
            trip_id=trip.trip_id,
            detected=False,
            penalty=Decimal("0.00"),
            rating_before=Decimal("0.00"),
            rating_after=Decimal("0.00"),
            truck_released=False,
            reason="Pickup window has not ended.",
        )

    # A pickup arrival timestamp means the carrier did arrive.
    if trip.pickup_arrived_at is not None:
        return NoShowResult(
            trip_id=trip.trip_id,
            detected=False,
            penalty=Decimal("0.00"),
            rating_before=Decimal("0.00"),
            rating_after=Decimal("0.00"),
            truck_released=False,
            reason="Carrier has already arrived at pickup.",
        )

    carrier = repository.get_carrier(match.carrier_id)
    truck = repository.get_truck(match.truck_id)

    if carrier is None:
        raise ValueError("Carrier not found.")

    rating_before = Decimal(str(carrier.rating))

    # Apply the carrier cancellation rating reduction.
    apply_carrier_cancellation_penalty(carrier)

    rating_after = Decimal(str(carrier.rating))

    reason = "Carrier no-show: pickup window ended without arrival."

    # Change trip state.
    transition_trip(
        trip,
        TripState.CANCELLED,
        timestamp,
        reason=reason,
    )

    # Release the truck.
    truck_released = False

    if truck is not None:
        truck.active_load_id = None
        truck_released = True

    return NoShowResult(
        trip_id=trip.trip_id,
        detected=True,
        penalty=CARRIER_NO_SHOW_PENALTY,
        rating_before=rating_before,
        rating_after=rating_after,
        truck_released=truck_released,
        reason=reason,
    )
