
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from src.core.enums import TripState
from src.trips.trip_manager import TripManager
from src.trips.carrier_rating import update_delivery_rating


@dataclass
class TripEvent:
    trip_id: str
    event_type: str
    timestamp: datetime
    reason: str = None
    expected_delivery_at: Optional[datetime] = None


# Maps incoming event names to trip states
EVENT_STATE_MAP = {
    "PICKUP_ARRIVED": TripState.AT_PICKUP,
    "LOADED": TripState.LOADED,
    "DEPARTED": TripState.IN_TRANSIT,
    "DELIVERED": TripState.DELIVERED,
}


class EventProcessor:

    def __init__(self, trip_manager: TripManager):
        self.trip_manager = trip_manager

    def process_trip_event(self, event: TripEvent):

        if not isinstance(event, TripEvent):
            raise TypeError("Event must be a TripEvent object")

        event_type = event.event_type.upper()

        new_state = EVENT_STATE_MAP.get(event_type)

        if new_state is None:
            raise ValueError(
                f"Unknown trip event: {event.event_type}"
            )

        # Retrieve the trip before updating its state.
        trip = self.trip_manager.get_trip(event.trip_id)

        # Process the state transition.
        updated_trip = self.trip_manager.update_trip(
            trip_id=event.trip_id,
            new_state=new_state,
            timestamp=event.timestamp,
            reason=event.reason,
        )

        # Update carrier rating after successful delivery.
        if (
            event_type == "DELIVERED"
            and event.expected_delivery_at is not None
        ):

            repository = getattr(
                self.trip_manager,
                "repository",
                None,
            )

            if repository is not None:

                carrier = repository.get_carrier(
                    trip.match.carrier_id
                )

                if carrier is not None:
                    update_delivery_rating(
                        carrier=carrier,
                        expected_delivery_at=event.expected_delivery_at,
                        actual_delivery_at=event.timestamp,
                    )

        return updated_trip
