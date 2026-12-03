
from datetime import datetime

from src.core.enums import TripState
from src.core.models import Match, Trip
from src.core.repository import Repository
from src.trips.state_machine import transition_trip


class TripManager:

    def __init__(self, repository: Repository):
        self.repository = repository

    def create_trip(self, match: Match) -> Trip:

        trip_id = f"TRIP-{match.match_id}"

        # Prevent duplicate trips
        if self.repository.get_trip(trip_id) is not None:
            raise ValueError(f"Trip already exists for match {match.match_id}")

        trip = Trip(
            trip_id=trip_id,
            match=match,
            state=TripState.MATCHED,
            state_history=[
                (TripState.MATCHED, match.matched_at)
            ],
        )

        self.repository.add_trip(trip)

        return trip

    def get_trip(self, trip_id: str) -> Trip:

        trip = self.repository.get_trip(trip_id)

        if trip is None:
            raise ValueError(f"Trip not found: {trip_id}")

        return trip

    def update_trip(
        self,
        trip_id: str,
        new_state: TripState,
        timestamp: datetime,
        reason=None,
    ) -> Trip:

        trip = self.get_trip(trip_id)

        return transition_trip(
            trip,
            new_state,
            timestamp,
            reason,
        )
