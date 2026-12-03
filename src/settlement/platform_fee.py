
from decimal import Decimal, ROUND_HALF_UP

PLATFORM_FEE_RATE = Decimal("0.06")


def calculate_platform_fee(base_price: Decimal) -> Decimal:
    """
    Calculate the 6% platform fee charged to the carrier.
    """
    base_price = Decimal(str(base_price))

    if base_price < Decimal("0"):
        raise ValueError("Base price cannot be negative")

    platform_fee = base_price * PLATFORM_FEE_RATE

    return platform_fee.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )
