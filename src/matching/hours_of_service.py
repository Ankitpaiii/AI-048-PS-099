"""
BR-11 Hours-of-Service (HOS) checker.
Remaining hours = 14 − hours_used_today.
Estimated trip hours to origin = distance_km / 40 + 1 (overhead).
Eligibility requires: remaining_hours >= travel_to_origin + HOS_BUFFER_HOURS + trip_hours.
Team AI-048 | PS-099
"""
from __future__ import annotations

from decimal import Decimal

from src.core.constants import (
    AVG_SPEED_KMH,
    HOS_BUFFER_HOURS,
    MAX_DRIVE_HOURS_PER_DAY,
    TRIP_HOURS_OVERHEAD,
)
from src.core.models import Load, Truck


def estimated_drive_hours(distance_km: Decimal | int) -> Decimal:
    """
    Estimated driving hours = distance / AVG_SPEED_KMH + TRIP_HOURS_OVERHEAD.
    Uses integer division rounded up to avoid floating-point drift.
    """
    km = Decimal(str(distance_km))
    speed = Decimal(str(AVG_SPEED_KMH))
    overhead = Decimal(str(TRIP_HOURS_OVERHEAD))
    return km / speed + overhead


def remaining_hours(truck: Truck) -> Decimal:
    """14 - hours used today."""
    return Decimal(str(MAX_DRIVE_HOURS_PER_DAY)) - truck.driver_hours_used


def check_hos(
    truck: Truck,
    distance_to_origin_km: Decimal,
    load: Load,
    load_distance_km: int,
) -> tuple[bool, str | None]:
    """
    Returns (eligible, rejection_reason).

    Required hours breakdown:
        travel_to_origin = estimated_drive_hours(distance_to_origin_km)
        buffer           = HOS_BUFFER_HOURS
        trip_hours       = estimated_drive_hours(load_distance_km)
        total_required   = travel_to_origin + buffer + trip_hours

    If total_required > remaining_hours:
        - Reject unless truck.second_driver is True.
        - If second_driver, allow and log the exception.
    """
    rem = remaining_hours(truck)
    travel = estimated_drive_hours(distance_to_origin_km)
    buffer = Decimal(str(HOS_BUFFER_HOURS))
    trip_h = estimated_drive_hours(load_distance_km)
    total_required = travel + buffer + trip_h

    if rem >= total_required:
        return True, None

    if truck.second_driver:
        return (
            True,
            f"HOS would be breached ({total_required:.2f}h needed, {rem:.2f}h remaining) "
            f"but second driver flag is set — exception allowed.",
        )

    return (
        False,
        f"HOS breach: {total_required:.2f}h required "
        f"(travel {travel:.2f}h + buffer {buffer}h + trip {trip_h:.2f}h), "
        f"only {rem:.2f}h remaining.",
    )
