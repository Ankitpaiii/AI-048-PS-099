"""
Shared dataclass models consumed by all three modules.
Allan owns Shipper / Carrier / Truck / Load / Distance.
Ankit owns Offer / Match.
Ann owns Trip / Settlement.
Team AI-048 | PS-099
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional

from src.core.enums import (
    BidDecision,
    OfferStatus,
    TripState,
)

# ── Allan's models (stubs here; real impl in src/registration/) ─────────────

@dataclass
class Shipper:
    shipper_id: str
    name: str
    gst_registered: bool = False


@dataclass
class Carrier:
    carrier_id: str
    name: str
    rating: Decimal = Decimal("4.0")


@dataclass
class Truck:
    truck_id: str
    carrier_id: str
    truck_type: str                      # TruckType value
    capacity_tonnes: Decimal
    length_ft: Decimal
    current_city: str
    available_from: datetime
    driver_hours_used: Decimal = Decimal("0")
    haz_certified: bool = False
    second_driver: bool = False
    active_load_id: Optional[str] = None  # None → available


@dataclass
class Load:
    load_id: str
    shipper_id: str
    origin: str
    destination: str
    weight_tonnes: Decimal
    truck_type: str                      # TruckType value
    pickup_window_start: datetime
    pickup_window_end: datetime
    material_class: str = "general"      # MaterialClass value
    length_ft: Optional[Decimal] = None  # for oversize check
    recommended_price: Optional[Decimal] = None
    status: str = "OPEN"                 # OPEN | MATCHED | CLOSED


@dataclass
class CityDistance:
    city_a: str
    city_b: str
    distance_km: int


# ── Ankit's models ───────────────────────────────────────────────────────────

@dataclass
class EligibilityResult:
    truck_id: str
    eligible: bool
    rejection_reason: Optional[str] = None
    distance_to_origin_km: Optional[Decimal] = None
    effective_truck_type: Optional[str] = None  # actual or upsized type


@dataclass
class RankedTruck:
    """A truck that passed eligibility, with its sort keys."""
    truck_id: str
    carrier_id: str
    carrier_rating: Decimal
    distance_to_origin_km: Decimal
    effective_truck_type: str


@dataclass
class Offer:
    offer_id: str
    load_id: str
    truck_id: str
    carrier_id: str
    recommended_price: Decimal
    offered_price: Decimal               # = recommended_price at dispatch
    status: OfferStatus = OfferStatus.PENDING
    sent_at: Optional[datetime] = None
    responded_at: Optional[datetime] = None
    counter_price: Optional[Decimal] = None
    bid_decision: Optional[BidDecision] = None
    shipper_deadline: Optional[datetime] = None  # set when SHIPPER_REVIEW


@dataclass
class Match:
    match_id: str
    load_id: str
    truck_id: str
    carrier_id: str
    shipper_id: str
    agreed_price: Decimal
    matched_at: datetime
    cycle_number: int


# ── Ann's models (stubs; real impl in src/trips/ and src/settlement/) ────────

@dataclass
class Trip:
    trip_id: str
    match: Match
    state: TripState = TripState.MATCHED
    state_history: list[tuple[TripState, datetime]] = field(default_factory=list)
    pickup_arrived_at: Optional[datetime] = None
    loaded_at: Optional[datetime] = None
    in_transit_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    settled_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    cancel_reason: Optional[str] = None


@dataclass
class Settlement:
    settlement_id: str
    trip_id: str
    base_price: Decimal
    agreed_price: Decimal
    detention_pickup: Decimal = Decimal("0")
    detention_delivery: Decimal = Decimal("0")
    tolls: Decimal = Decimal("0")
    platform_fee: Decimal = Decimal("0")
    gst: Decimal = Decimal("0")
    tds: Decimal = Decimal("0")
    cancellation_penalty: Decimal = Decimal("0")
    carrier_payout: Decimal = Decimal("0")
    shipper_invoice: Decimal = Decimal("0")
    rcm_flag: bool = False
