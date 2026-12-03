
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP


MIN_RATING = Decimal("1.0")
MAX_RATING = Decimal("5.0")

ON_TIME_BONUS = Decimal("0.05")
LATE_PENALTY = Decimal("0.10")
CANCELLATION_PENALTY = Decimal("0.20")

LATE_THRESHOLD_HOURS = 4


def _clamp_rating(rating):
    """Keep carrier rating between 1.0 and 5.0."""

    rating = max(MIN_RATING, min(MAX_RATING, rating))

    return rating.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


def update_delivery_rating(
    carrier,
    expected_delivery_at: datetime,
    actual_delivery_at: datetime,
):
    """
    Update carrier rating after delivery.

    On-time delivery:
        +0.05

    More than 4 hours late:
        -0.10

    Delay of 4 hours or less:
        No rating change.
    """

    if actual_delivery_at < expected_delivery_at:
        carrier.rating = _clamp_rating(
            Decimal(str(carrier.rating)) + ON_TIME_BONUS
        )

    else:
        delay = actual_delivery_at - expected_delivery_at

        if delay.total_seconds() > LATE_THRESHOLD_HOURS * 3600:
            carrier.rating = _clamp_rating(
                Decimal(str(carrier.rating)) - LATE_PENALTY
            )

    return carrier.rating


def apply_carrier_cancellation_penalty(carrier):
    """
    Deduct 0.20 rating points when the carrier cancels a trip.
    """

    carrier.rating = _clamp_rating(
        Decimal(str(carrier.rating)) - CANCELLATION_PENALTY
    )

    return carrier.rating


def is_carrier_eligible(carrier):
    """
    Carriers with ratings below 3.0 are not eligible
    for load matching.
    """

    return Decimal(str(carrier.rating)) >= Decimal("3.0")
