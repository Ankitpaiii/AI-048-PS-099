
from decimal import Decimal, ROUND_HALF_UP

GST_RATE = Decimal("0.05")


def calculate_gst(applicable_freight: Decimal) -> Decimal:
    """
    Calculate 5% GST on the applicable freight amount.
    """
    applicable_freight = Decimal(str(applicable_freight))

    if applicable_freight < Decimal("0"):
        raise ValueError("Freight amount cannot be negative")

    gst = applicable_freight * GST_RATE

    return gst.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def get_rcm_flag(gst_registered: bool) -> bool:
    """
    Return True when the shipper is GST registered.
    This is a project-specific RCM reporting flag.
    """
    return bool(gst_registered)

from dataclasses import dataclass

TDS_RATE = Decimal("0.01")
TRIP_TDS_THRESHOLD = Decimal("30000")
ANNUAL_TDS_THRESHOLD = Decimal("100000")


@dataclass
class TDSResult:
    trip_payout: Decimal
    annual_payout: Decimal
    taxable_amount: Decimal
    tds_amount: Decimal
    threshold_crossed: bool


def calculate_tds(
    carrier_payout: Decimal,
    annual_payout_before_trip: Decimal,
    threshold_policy: str = "entire"
) -> TDSResult:
    """
    Calculate 1% TDS using per-trip and annual thresholds.

    threshold_policy:
        'entire' - TDS on the entire current payout.
        'excess' - TDS only on the amount above the threshold.

    Policy remains configurable pending project confirmation.
    """
    carrier_payout = Decimal(str(carrier_payout))
    annual_payout_before_trip = Decimal(str(annual_payout_before_trip))

    if carrier_payout < 0 or annual_payout_before_trip < 0:
        raise ValueError("Payout amounts cannot be negative")

    if threshold_policy not in ("entire", "excess"):
        raise ValueError("Policy must be 'entire' or 'excess'")

    annual_payout = annual_payout_before_trip + carrier_payout

    trip_threshold_crossed = carrier_payout > TRIP_TDS_THRESHOLD
    annual_threshold_crossed = annual_payout > ANNUAL_TDS_THRESHOLD

    threshold_crossed = (
        trip_threshold_crossed or annual_threshold_crossed
    )

    taxable_amount = Decimal("0")

    if threshold_crossed:
        if threshold_policy == "entire":
            taxable_amount = carrier_payout
        else:
            trip_excess = max(
                Decimal("0"),
                carrier_payout - TRIP_TDS_THRESHOLD
            )

            annual_excess = min(
                carrier_payout,
                max(
                    Decimal("0"),
                    annual_payout - ANNUAL_TDS_THRESHOLD
                )
            )

            taxable_amount = max(trip_excess, annual_excess)

    tds_amount = (taxable_amount * TDS_RATE).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    return TDSResult(
        trip_payout=carrier_payout,
        annual_payout=annual_payout,
        taxable_amount=taxable_amount,
        tds_amount=tds_amount,
        threshold_crossed=threshold_crossed
    )
