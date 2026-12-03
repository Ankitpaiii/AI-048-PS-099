
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from src.core.enums import TripState
from src.trips.trip_manager import TripManager
from src.trips.carrier_rating import apply_carrier_cancellation_penalty


@dataclass
class CancellationResult:
    trip_id: str
    cancelled_by: str
    penalty: Decimal
    cancelled_at: datetime
    reason: str


def calculate_shipper_penalty(
    matched_at: datetime,
    cancelled_at: datetime,
    agreed_price: Decimal,
) -> Decimal:

    elapsed_time = cancelled_at - matched_at

    if elapsed_time.total_seconds() < 0:
        raise ValueError("Cancellation cannot occur before matching")

    elapsed_hours = elapsed_time.total_seconds() / 3600

    if elapsed_hours <= 1:
        return Decimal("0.00")

    elif elapsed_hours <= 6:
        return Decimal("1000.00")

    else:
        return (agreed_price * Decimal("0.10")).quantize(
            Decimal("0.01")
        )


def cancel_trip(
    trip_manager: TripManager,
    trip_id: str,
    cancelled_by: str,
    timestamp: datetime,
    reason: str = "Cancellation requested",
) -> CancellationResult:

    trip = trip_manager.get_trip(trip_id)

    cancelled_by = cancelled_by.upper()

    if cancelled_by not in {"SHIPPER", "CARRIER"}:
        raise ValueError("Cancelled_by must be SHIPPER or CARRIER")

    if trip.state not in {TripState.MATCHED, TripState.AT_PICKUP}:
        raise ValueError(
            f"Trip cannot be cancelled in state {trip.state.value}"
        )

    if cancelled_by == "SHIPPER":

        if trip.state != TripState.MATCHED:
            raise ValueError(
                "Shipper cancellation is allowed only before pickup"
            )

        penalty = calculate_shipper_penalty(
            trip.match.matched_at,
            timestamp,
            trip.match.agreed_price,
        )

    else:
        penalty = Decimal("2000.00")

    # Update trip state first.
    trip_manager.update_trip(
        trip_id=trip_id,
        new_state=TripState.CANCELLED,
        timestamp=timestamp,
        reason=reason,
    )

    # Apply carrier rating penalty only for carrier cancellation.
    if cancelled_by == "CARRIER":

        repository = getattr(trip_manager, "repository", None)

        if repository is not None:
            carrier = repository.get_carrier(
                trip.match.carrier_id
            )

            if carrier is not None:
                apply_carrier_cancellation_penalty(carrier)

    return CancellationResult(
        trip_id=trip_id,
        cancelled_by=cancelled_by,
        penalty=penalty,
        cancelled_at=timestamp,
        reason=reason,
    )
