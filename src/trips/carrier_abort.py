
"""Carrier abort handling for detention limit."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from src.core.enums import TripState
from src.trips.state_machine import transition_trip

from src.settlement.detention_cap import (
    calculate_carrier_abort_compensation,
    CarrierAbortCompensation,
)


@dataclass(frozen=True)
class CarrierAbortRecord:
    """Persisted financial record for a carrier-initiated abort."""

    trip_id: str
    carrier_id: str
    truck_id: str
    timestamp: datetime
    abort_location: str
    compensation: CarrierAbortCompensation
    reason: str


@dataclass(frozen=True)
class CarrierAbortResult:
    trip_id: str
    previous_state: TripState
    new_state: TripState
    compensation: CarrierAbortCompensation
    reason: str


def abort_trip_for_detention(
    trip,
    timestamp: datetime,
    truck_type: str,
    base_price: Decimal,
    abort_location: str,
    pickup_waiting,
    delivery_waiting,
    repository=None,
):
    """Abort a trip, record compensation and release its truck."""

    allowed_states = {
        TripState.AT_PICKUP,
        TripState.LOADED,
        TripState.IN_TRANSIT,
    }

    # Prevent duplicate compensation records.
    if repository is not None:
        existing = repository.get_carrier_abort_record(trip.trip_id)

        if existing is not None:
            raise ValueError(
                f"Carrier abort compensation already recorded "
                f"for trip {trip.trip_id}."
            )

    if trip.state not in allowed_states:
        raise ValueError(
            f"Trip cannot be aborted from state {trip.state}"
        )

    truck_type_value = str(
        getattr(truck_type, "value", truck_type)
    )

    compensation = calculate_carrier_abort_compensation(
        base_price=base_price,
        truck_type=truck_type_value,
        abort_location=abort_location,
        pickup_waiting=pickup_waiting,
        delivery_waiting=delivery_waiting,
    )

    previous_state = trip.state

    reason = (
        f"Carrier aborted due to detention limit "
        f"at {abort_location}"
    )

    truck = None

    if repository is not None:
        truck = repository.get_truck(trip.match.truck_id)

        if truck is None:
            raise ValueError(
                f"Truck {trip.match.truck_id!r} not found."
            )

    # Change state only after all validations and calculations succeed.
    transition_trip(
        trip,
        TripState.ABORTED,
        timestamp,
        reason=reason,
    )

    if repository is not None:
        record = CarrierAbortRecord(
            trip_id=trip.trip_id,
            carrier_id=trip.match.carrier_id,
            truck_id=trip.match.truck_id,
            timestamp=timestamp,
            abort_location=abort_location,
            compensation=compensation,
            reason=reason,
        )

        repository.add_carrier_abort_record(record)

        # Release the truck for future matching.
        truck.active_load_id = None

    return CarrierAbortResult(
        trip_id=trip.trip_id,
        previous_state=previous_state,
        new_state=trip.state,
        compensation=compensation,
        reason=reason,
    )
