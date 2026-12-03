
"""
Core enumerations for the Freight Exchange system.
Team AI-048 | PS-099
"""

from enum import Enum


class TruckType(str, Enum):
    LCV = "LCV"
    FT17 = "17-ft"
    FT22 = "22-ft"
    MXL = "32-ft MXL"
    TRAILER = "trailer"


class MaterialClass(str, Enum):
    GENERAL = "general"
    HAZARDOUS = "hazardous"
    PERISHABLE = "perishable"
    OVERSIZE = "oversize"


class TripState(str, Enum):
    MATCHED = "MATCHED"
    AT_PICKUP = "AT_PICKUP"
    LOADED = "LOADED"
    IN_TRANSIT = "IN_TRANSIT"
    DELIVERED = "DELIVERED"
    SETTLED = "SETTLED"
    CANCELLED = "CANCELLED"
    ABORTED = "ABORTED"


class OfferStatus(str, Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    COUNTERED = "COUNTERED"
    REJECTED = "REJECTED"
    TIMED_OUT = "TIMED_OUT"
    LAPSED = "LAPSED"


class BidDecision(str, Enum):
    AUTO_ACCEPT = "AUTO_ACCEPT"
    SHIPPER_REVIEW = "SHIPPER_REVIEW"
    REJECT = "REJECT"
