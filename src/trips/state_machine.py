
from datetime import datetime

from src.core.enums import TripState
from src.core.models import Trip


# Define all permitted trip state transitions
VALID_TRANSITIONS = {
    TripState.MATCHED: {
        TripState.AT_PICKUP,
        TripState.CANCELLED,
    },

    TripState.AT_PICKUP: {
        TripState.LOADED,
        TripState.CANCELLED,
    },

    TripState.LOADED: {
        TripState.IN_TRANSIT,
    },

    TripState.IN_TRANSIT: {
        TripState.DELIVERED,
    },

    TripState.DELIVERED: {
        TripState.SETTLED,
    },

    TripState.SETTLED: set(),
    TripState.CANCELLED: set(),
    TripState.ABORTED: set(),
}


class InvalidTransitionError(Exception):
    """Raised when an invalid trip transition is attempted."""
    pass


def validate_transition(current_state, new_state):
    """Check whether a transition is permitted."""

    allowed_states = VALID_TRANSITIONS.get(current_state, set())

    if new_state not in allowed_states:
        raise InvalidTransitionError(
            f"Invalid transition: {current_state.value} "
            f"-> {new_state.value}"
        )

    return True


def transition_trip(trip: Trip, new_state: TripState,
                    timestamp: datetime, reason=None):
    """Validate and update a trip's state and timestamp history."""

    validate_transition(trip.state, new_state)

    if trip.state_history:
        last_timestamp = trip.state_history[-1][1]
    else:
        last_timestamp = trip.match.matched_at

    if timestamp < last_timestamp:
        raise ValueError("Trip event timestamp cannot go backwards")

    # Record initial state if this is the first transition
    if not trip.state_history:
        trip.state_history.append(
            (trip.state, trip.match.matched_at)
        )

    trip.state = new_state
    trip.state_history.append((new_state, timestamp))

    # Update the corresponding timestamp
    if new_state == TripState.AT_PICKUP:
        trip.pickup_arrived_at = timestamp

    elif new_state == TripState.LOADED:
        trip.loaded_at = timestamp

    elif new_state == TripState.IN_TRANSIT:
        trip.in_transit_at = timestamp

    elif new_state == TripState.DELIVERED:
        trip.delivered_at = timestamp

    elif new_state == TripState.SETTLED:
        trip.settled_at = timestamp

    elif new_state == TripState.CANCELLED:
        trip.cancelled_at = timestamp
        trip.cancel_reason = reason

    return trip
