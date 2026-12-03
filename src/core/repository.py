
"""
In-memory repository that all three modules share.
Provides thread-safe (single-threaded replay) access to entities.
Team AI-048 | PS-099
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from src.core.exceptions import DuplicateIDError, UnknownCityPairError
from src.core.models import (
    Carrier,
    Load,
    Match,
    Offer,
    Settlement,
    Shipper,
    Trip,
    Truck,
)


class Repository:
    """Central in-memory store for all domain objects."""

    def __init__(self) -> None:
        self._shippers: dict[str, Shipper] = {}
        self._carriers: dict[str, Carrier] = {}
        self._trucks: dict[str, Truck] = {}
        self._loads: dict[str, Load] = {}
        self._distances: dict[tuple[str, str], int] = {}
        self._backhaul_poor_cities: set[str] = set()

        self._offers: dict[str, Offer] = {}
        self._matches: dict[str, Match] = {}
        self._trips: dict[str, Trip] = {}
        self._settlements: dict[str, Settlement] = {}

        # Carrier-abort compensation records
        self._carrier_abort_records: dict[str, object] = {}

        # Annual carrier cumulative payouts for TDS tracking
        self._carrier_annual_payout: dict[str, Decimal] = {}

    # ── Shippers ──────────────────────────────────────────────────────

    def add_shipper(self, s: Shipper) -> None:
        if s.shipper_id in self._shippers:
            raise DuplicateIDError(
                f"Shipper ID {s.shipper_id!r} already registered."
            )
        self._shippers[s.shipper_id] = s

    def get_shipper(self, sid: str) -> Optional[Shipper]:
        return self._shippers.get(sid)

    def all_shippers(self) -> list[Shipper]:
        return list(self._shippers.values())

    # ── Carriers ──────────────────────────────────────────────────────

    def add_carrier(self, c: Carrier) -> None:
        if c.carrier_id in self._carriers:
            raise DuplicateIDError(
                f"Carrier ID {c.carrier_id!r} already registered."
            )
        self._carriers[c.carrier_id] = c

    def get_carrier(self, cid: str) -> Optional[Carrier]:
        return self._carriers.get(cid)

    def all_carriers(self) -> list[Carrier]:
        return list(self._carriers.values())

    # ── Trucks ────────────────────────────────────────────────────────

    def add_truck(self, t: Truck) -> None:
        if t.truck_id in self._trucks:
            raise DuplicateIDError(
                f"Truck ID {t.truck_id!r} already registered."
            )
        self._trucks[t.truck_id] = t

    def get_truck(self, tid: str) -> Optional[Truck]:
        return self._trucks.get(tid)

    def all_trucks(self) -> list[Truck]:
        return list(self._trucks.values())

    def available_trucks(self) -> list[Truck]:
        """Return trucks with no active load."""
        return [
            truck
            for truck in self._trucks.values()
            if truck.active_load_id is None
        ]

    # ── Loads ─────────────────────────────────────────────────────────

    def add_load(self, load: Load) -> None:
        if load.load_id in self._loads:
            raise DuplicateIDError(
                f"Load ID {load.load_id!r} already registered."
            )
        self._loads[load.load_id] = load

    def get_load(self, lid: str) -> Optional[Load]:
        return self._loads.get(lid)

    def all_loads(self) -> list[Load]:
        return list(self._loads.values())

    def open_loads(self) -> list[Load]:
        return [
            load
            for load in self._loads.values()
            if load.status == "OPEN"
        ]

    # ── Distances ─────────────────────────────────────────────────────

    def add_distance(self, city_a: str, city_b: str, km: int) -> None:
        key = (min(city_a, city_b), max(city_a, city_b))
        self._distances[key] = km

    def get_distance(self, city_a: str, city_b: str) -> int:
        key = (min(city_a, city_b), max(city_a, city_b))

        if key not in self._distances:
            raise UnknownCityPairError(
                f"Distance between {city_a!r} and {city_b!r} "
                "is unknown — load REJECTED."
            )

        return self._distances[key]

    def add_backhaul_poor_city(self, city: str) -> None:
        self._backhaul_poor_cities.add(city)

    def is_backhaul_poor(self, city: str) -> bool:
        return city in self._backhaul_poor_cities

    # ── Offers ────────────────────────────────────────────────────────

    def add_offer(self, offer: Offer) -> None:
        self._offers[offer.offer_id] = offer

    def get_offer(self, oid: str) -> Optional[Offer]:
        return self._offers.get(oid)

    def offers_for_load(self, load_id: str) -> list[Offer]:
        return [
            offer
            for offer in self._offers.values()
            if offer.load_id == load_id
        ]

    # ── Matches ───────────────────────────────────────────────────────

    def add_match(self, match: Match) -> None:
        self._matches[match.match_id] = match

    def get_match(self, mid: str) -> Optional[Match]:
        return self._matches.get(mid)

    def all_matches(self) -> list[Match]:
        return list(self._matches.values())

    # ── Trips ─────────────────────────────────────────────────────────

    def add_trip(self, trip: Trip) -> None:
        self._trips[trip.trip_id] = trip

    def get_trip(self, tid: str) -> Optional[Trip]:
        return self._trips.get(tid)
    def all_trips(self) -> list[Trip]:
        return list(self._trips.values())

    # ── Settlements ───────────────────────────────────────────────────

    def add_settlement(self, s: Settlement) -> None:
        self._settlements[s.settlement_id] = s

    def get_settlement(self, sid: str) -> Optional[Settlement]:
        return self._settlements.get(sid)
    def all_settlements(self) -> list[Settlement]:
        return list(self._settlements.values())

    # ── Carrier abort records ─────────────────────────────────────────

    def add_carrier_abort_record(self, record) -> None:
        trip_id = record.trip_id

        if trip_id in self._carrier_abort_records:
            raise DuplicateIDError(
                f"Carrier abort record for trip {trip_id!r} "
                "already exists."
            )

        self._carrier_abort_records[trip_id] = record

    def get_carrier_abort_record(self, trip_id: str):
        return self._carrier_abort_records.get(trip_id)

    def all_carrier_abort_records(self) -> list:
        return list(self._carrier_abort_records.values())

    # ── TDS accumulation ──────────────────────────────────────────────

    def get_carrier_annual_payout(self, carrier_id: str) -> Decimal:
        return self._carrier_annual_payout.get(
            carrier_id,
            Decimal("0")
        )

    def add_carrier_payout(
        self,
        carrier_id: str,
        amount: Decimal
    ) -> None:
        self._carrier_annual_payout[carrier_id] = (
            self._carrier_annual_payout.get(
                carrier_id,
                Decimal("0")
            ) + amount
        )
