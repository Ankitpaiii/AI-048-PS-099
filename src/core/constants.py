"""
Business-rule constants for the Freight Exchange system.
Every magic number lives here so live viva modifications are trivial.
Team AI-048 | PS-099
"""
from decimal import Decimal

# ── Truck type ordering (smaller index = smaller type) ──────────────────────
TRUCK_TYPE_ORDER = ["LCV", "17-ft", "22-ft", "32-ft MXL", "trailer"]

# ── Distance constraints ─────────────────────────────────────────────────────
MIN_CHARGE_KM: int = 150          # BR-01: minimum distance charged
TRUCK_RADIUS_KM: int = 150        # BR-05: truck must be within 150 km of origin
SURGE_RADIUS_KM: int = 200        # BR-02: trucks counted within 200 km for surge
RETURN_LOAD_RADIUS_KM: int = 300  # BR-03: return-load qualifying radius

# ── Rate per km by truck type (₹) ───────────────────────────────────────────
RATE_PER_KM: dict[str, Decimal] = {
    "LCV":       Decimal("18"),
    "17-ft":     Decimal("24"),
    "22-ft":     Decimal("32"),
    "32-ft MXL": Decimal("45"),
    "trailer":   Decimal("60"),
}

# ── Demand-supply surge bands (BR-02) ───────────────────────────────────────
# (threshold_exclusive_lower, threshold_inclusive_upper, pct_adjustment)
SURGE_BANDS = [
    (Decimal("4"),   None,            Decimal("0.30")),
    (Decimal("2.5"), Decimal("4"),    Decimal("0.20")),
    (Decimal("1.5"), Decimal("2.5"),  Decimal("0.10")),
    (Decimal("0"),   Decimal("1.5"),  Decimal("0.00")),
    (None,           Decimal("0.5"),  Decimal("-0.10")),
]

# ── Return-load / backhaul (BR-03) ──────────────────────────────────────────
RETURN_LOAD_MIN_COUNT: int = 3
RETURN_LOAD_DISCOUNT: Decimal = Decimal("0.08")
BACKHAUL_POOR_PREMIUM: Decimal = Decimal("0.12")

# ── Material adjustments (BR-04) ────────────────────────────────────────────
HAZ_SURCHARGE: Decimal = Decimal("0.15")
PERISHABLE_SURCHARGE: Decimal = Decimal("0.10")
PERISHABLE_MAX_WINDOW_HOURS: int = 6

# ── Hours of service (BR-11) ────────────────────────────────────────────────
MAX_DRIVE_HOURS_PER_DAY: int = 14
HOS_BUFFER_HOURS: int = 2         # extra buffer beyond travel-to-origin
AVG_SPEED_KMH: int = 40           # estimated trip speed
TRIP_HOURS_OVERHEAD: int = 1      # fixed overhead added to km/speed

# ── Ranking & offers (BR-06) ────────────────────────────────────────────────
TOP_OFFERS_COUNT: int = 3         # top-N trucks offered per load
CARRIER_RESPONSE_MINUTES: int = 30
SHIPPER_RESPONSE_MINUTES: int = 60

# ── Bidding thresholds (BR-07) ──────────────────────────────────────────────
AUTO_ACCEPT_PCT: Decimal = Decimal("0.05")     # ≤ 5% above recommended
MAX_COUNTER_PCT: Decimal = Decimal("0.15")     # > 15% → rejected

# ── Detention (BR-08) ───────────────────────────────────────────────────────
DETENTION_FREE_HOURS: int = 6
DETENTION_RATE: dict[str, Decimal] = {
    "LCV":       Decimal("300"),
    "17-ft":     Decimal("500"),
    "22-ft":     Decimal("500"),
    "32-ft MXL": Decimal("800"),
    "trailer":   Decimal("800"),
}
DETENTION_CAP_HOURS: int = 48
DETENTION_ABORT_BASE_PCT: Decimal = Decimal("0.50")

# ── Cancellation (BR-09) ────────────────────────────────────────────────────
CANCEL_FREE_WINDOW_MINUTES: int = 60   # 1 hour → free
CANCEL_FLAT_PENALTY: Decimal = Decimal("1000")  # 1–6 hours
CANCEL_FLAT_HOURS: int = 6
CANCEL_PCT_PENALTY: Decimal = Decimal("0.10")   # > 6 hours: 10% of base
CARRIER_CANCEL_PENALTY: Decimal = Decimal("2000")
CARRIER_CANCEL_RATING_DELTA: Decimal = Decimal("-0.2")

# ── Settlement (BR-10) ──────────────────────────────────────────────────────
PLATFORM_FEE_PCT: Decimal = Decimal("0.06")     # 6% of base from carrier
GST_PCT: Decimal = Decimal("0.05")              # 5% on freight
TDS_PCT: Decimal = Decimal("0.01")              # 1% on carrier payout
TDS_PER_TRIP_THRESHOLD: Decimal = Decimal("30000")
TDS_ANNUAL_THRESHOLD: Decimal = Decimal("100000")
TOLL_OVERRUN_ALLOWANCE: Decimal = Decimal("0.10")  # actual ≤ lane toll + 10%

# ── Carrier rating (BR-12) ──────────────────────────────────────────────────
CARRIER_INITIAL_RATING: Decimal = Decimal("4.0")
RATING_ONTIME: Decimal = Decimal("0.05")
RATING_LATE: Decimal = Decimal("-0.1")
RATING_CANCEL: Decimal = Decimal("-0.2")
RATING_MIN: Decimal = Decimal("1.0")
RATING_MAX: Decimal = Decimal("5.0")
RATING_EXCLUDE_BELOW: Decimal = Decimal("3.0")
LATE_THRESHOLD_HOURS: int = 4

# ── Platform ─────────────────────────────────────────────────────────────────
OUTPUT_DIR_MATCHING_LOGS = "output/matching_logs"
OUTPUT_DIR_PRICE_BREAKDOWNS = "output/price_breakdowns"
OUTPUT_DIR_SETTLEMENT = "output/settlement_statements"
