
from dataclasses import dataclass
from decimal import Decimal


TOLL_CAP_PERCENT = Decimal("1.10")


@dataclass
class TollResult:
    lane_toll: Decimal
    actual_toll: Decimal
    maximum_allowed: Decimal
    accepted_toll: Decimal


def calculate_toll(
    lane_toll: Decimal,
    actual_toll: Decimal,
) -> TollResult:

    lane_toll = Decimal(str(lane_toll))
    actual_toll = Decimal(str(actual_toll))

    if lane_toll < Decimal("0"):
        raise ValueError("Lane toll cannot be negative")

    if actual_toll < Decimal("0"):
        raise ValueError("Actual toll cannot be negative")

    maximum_allowed = (
        lane_toll * TOLL_CAP_PERCENT
    ).quantize(Decimal("0.01"))

    accepted_toll = min(
        actual_toll,
        maximum_allowed,
    ).quantize(Decimal("0.01"))

    return TollResult(
        lane_toll=lane_toll,
        actual_toll=actual_toll,
        maximum_allowed=maximum_allowed,
        accepted_toll=accepted_toll,
    )
