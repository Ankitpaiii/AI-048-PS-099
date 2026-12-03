
"""Detention cap and carrier-abort calculations."""

from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING

FREE_HOURS = 6
MAX_CHARGEABLE_HOURS = 48
ABORT_AFTER_ELAPSED_HOURS = 48
CARRIER_ABORT_BASE_RATE = Decimal("0.50")

TRUCK_HOURLY_RATES = {
    "LCV": Decimal("300"),
    "17-ft": Decimal("500"),
    "22-ft": Decimal("500"),
    "32-ft MXL": Decimal("800"),
    "MXL": Decimal("800"),
    "trailer": Decimal("800"),
}


@dataclass(frozen=True)
class CappedDetention:
    waiting_hours: Decimal
    chargeable_hours: int
    capped_hours: int
    hourly_rate: Decimal
    amount: Decimal
    cap_applied: bool
    abort_eligible: bool


@dataclass(frozen=True)
class CarrierAbortCompensation:
    detention_pickup: Decimal
    detention_delivery: Decimal
    total_detention: Decimal
    base_price_compensation: Decimal
    total_compensation: Decimal
    abort_location: str


def convert_to_hours(waiting_time):
    if isinstance(waiting_time, timedelta):
        hours = Decimal(str(waiting_time.total_seconds())) / Decimal("3600")
    else:
        hours = Decimal(str(waiting_time))

    if hours < 0:
        raise ValueError("Waiting time cannot be negative")

    return hours


def calculate_capped_detention(waiting_time, truck_type):
    """Calculate detention for one location with a 48-hour cap."""

    if truck_type not in TRUCK_HOURLY_RATES:
        raise ValueError(f"Unsupported truck type: {truck_type}")

    waiting_hours = convert_to_hours(waiting_time)

    chargeable_hours = max(
        0,
        int(
            (waiting_hours - Decimal(FREE_HOURS)).to_integral_value(
                rounding=ROUND_CEILING
            )
        )
    )

    capped_hours = min(chargeable_hours, MAX_CHARGEABLE_HOURS)

    hourly_rate = TRUCK_HOURLY_RATES[truck_type]

    amount = (
        Decimal(capped_hours) * hourly_rate
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return CappedDetention(
        waiting_hours=waiting_hours,
        chargeable_hours=chargeable_hours,
        capped_hours=capped_hours,
        hourly_rate=hourly_rate,
        amount=amount,
        cap_applied=chargeable_hours > MAX_CHARGEABLE_HOURS,
        abort_eligible=waiting_hours >= Decimal(ABORT_AFTER_ELAPSED_HOURS),
    )


def calculate_carrier_abort_compensation(
    base_price,
    truck_type,
    abort_location,
    pickup_waiting=timedelta(0),
    delivery_waiting=timedelta(0),
):
    """Calculate compensation for a carrier abort."""

    base_price = Decimal(str(base_price))

    if base_price < 0:
        raise ValueError("Base price cannot be negative")

    if abort_location not in {"pickup", "delivery"}:
        raise ValueError("abort_location must be pickup or delivery")

    pickup = calculate_capped_detention(
        pickup_waiting, truck_type
    )

    delivery = calculate_capped_detention(
        delivery_waiting, truck_type
    )

    target = pickup if abort_location == "pickup" else delivery

    if not target.abort_eligible:
        raise ValueError(
            f"Carrier abort is not eligible. "
            f"{abort_location} waiting time must reach "
            f"{ABORT_AFTER_ELAPSED_HOURS} hours."
        )

    total_detention = pickup.amount + delivery.amount

    base_compensation = (
        base_price * CARRIER_ABORT_BASE_RATE
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    total_compensation = total_detention + base_compensation

    return CarrierAbortCompensation(
        detention_pickup=pickup.amount,
        detention_delivery=delivery.amount,
        total_detention=total_detention,
        base_price_compensation=base_compensation,
        total_compensation=total_compensation,
        abort_location=abort_location,
    )
