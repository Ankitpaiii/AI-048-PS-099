
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal
from math import ceil


FREE_HOURS = 6

DETENTION_RATES = {
    "LCV": Decimal("300"),
    "17-FT": Decimal("500"),
    "17FT": Decimal("500"),
    "22-FT": Decimal("500"),
    "22FT": Decimal("500"),
    "MXL": Decimal("800"),
    "32-FT MXL": Decimal("800"),
    "TRAILER": Decimal("800"),
}


@dataclass
class DetentionResult:
    truck_type: str
    waiting_hours: float
    chargeable_hours: int
    hourly_rate: Decimal
    total_charge: Decimal


def calculate_detention(
    waiting_time: timedelta,
    truck_type: str,
) -> DetentionResult:

    if waiting_time.total_seconds() < 0:
        raise ValueError("Waiting time cannot be negative")

    truck_type = truck_type.strip().upper()

    if truck_type not in DETENTION_RATES:
        raise ValueError(f"Unsupported truck type: {truck_type}")

    waiting_hours = waiting_time.total_seconds() / 3600

    chargeable_hours = ceil(
        max(0, waiting_hours - FREE_HOURS)
    )

    hourly_rate = DETENTION_RATES[truck_type]

    total_charge = (
        hourly_rate * Decimal(chargeable_hours)
    )

    return DetentionResult(
        truck_type=truck_type,
        waiting_hours=waiting_hours,
        chargeable_hours=chargeable_hours,
        hourly_rate=hourly_rate,
        total_charge=total_charge,
    )


def calculate_total_detention(
    pickup_waiting: timedelta,
    delivery_waiting: timedelta,
    truck_type: str,
) -> Decimal:

    pickup_charge = calculate_detention(
        pickup_waiting, truck_type
    )

    delivery_charge = calculate_detention(
        delivery_waiting, truck_type
    )

    return pickup_charge.total_charge + delivery_charge.total_charge
