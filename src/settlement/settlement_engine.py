
from datetime import datetime, timedelta
from decimal import Decimal

from src.core.enums import TripState
from src.core.models import Settlement
from src.trips.state_machine import transition_trip

from src.settlement.detention import calculate_detention
from src.settlement.tolls import calculate_toll
from src.settlement.platform_fee import calculate_platform_fee
from src.settlement.taxation import (
    calculate_gst,
    calculate_tds,
    get_rcm_flag,
)


class SettlementError(ValueError):
    """Raised when settlement calculation fails."""
    pass


class SettlementEngine:

    def __init__(self, repository, tds_policy="entire"):
        self.repository = repository
        self.tds_policy = tds_policy

    @staticmethod
    def _to_decimal(value):
        return Decimal(str(value))

    @staticmethod
    def _get_detention_amount(result):

        if isinstance(result, Decimal):
            return result

        if isinstance(result, (int, float)):
            return Decimal(str(result))

        for attribute in ("amount", "total", "detention_amount"):
            if hasattr(result, attribute):
                return Decimal(str(getattr(result, attribute)))

        raise SettlementError(
            "Could not identify the detention amount returned."
        )

    def calculate_settlement(
        self,
        trip,
        pickup_waiting=timedelta(0),
        delivery_waiting=timedelta(0),
        lane_toll=Decimal("0"),
        actual_toll=Decimal("0"),
    ):
        """Calculate settlement, complete the trip and release its truck."""

        # 1. Validate trip state
        if trip.state != TripState.DELIVERED:
            raise SettlementError(
                "Settlement can only be calculated for delivered trips."
            )

        # 2. Prevent duplicate settlement
        settlement_id = f"SET-{trip.trip_id}"

        if self.repository.get_settlement(settlement_id) is not None:
            raise SettlementError(
                f"Settlement already exists for trip {trip.trip_id}."
            )

        # 3. Retrieve related records
        match = trip.match

        shipper = self.repository.get_shipper(match.shipper_id)
        carrier = self.repository.get_carrier(match.carrier_id)
        truck = self.repository.get_truck(match.truck_id)

        if shipper is None:
            raise SettlementError("Shipper not found.")

        if carrier is None:
            raise SettlementError("Carrier not found.")

        # 4. Validate financial inputs
        agreed_price = self._to_decimal(match.agreed_price)
        lane_toll = self._to_decimal(lane_toll)
        actual_toll = self._to_decimal(actual_toll)

        if agreed_price < 0:
            raise SettlementError("Agreed price cannot be negative.")

        if pickup_waiting < timedelta(0):
            raise SettlementError("Pickup waiting time cannot be negative.")

        if delivery_waiting < timedelta(0):
            raise SettlementError("Delivery waiting time cannot be negative.")

        if lane_toll < 0 or actual_toll < 0:
            raise SettlementError("Toll amounts cannot be negative.")

        # 5. Calculate detention
        detention_pickup = Decimal("0")
        detention_delivery = Decimal("0")

        if (
            pickup_waiting > timedelta(0)
            or delivery_waiting > timedelta(0)
        ):
            if truck is None:
                raise SettlementError(
                    "Truck not found; cannot calculate detention."
                )

            if pickup_waiting > timedelta(0):
                pickup_result = calculate_detention(
                    pickup_waiting,
                    truck.truck_type,
                )
                detention_pickup = self._get_detention_amount(
                    pickup_result
                )

            if delivery_waiting > timedelta(0):
                delivery_result = calculate_detention(
                    delivery_waiting,
                    truck.truck_type,
                )
                detention_delivery = self._get_detention_amount(
                    delivery_result
                )

        # 6. Calculate accepted tolls
        toll_result = calculate_toll(lane_toll, actual_toll)
        accepted_tolls = self._to_decimal(
            toll_result.accepted_toll
        )

        # 7. Calculate platform fee
        platform_fee = calculate_platform_fee(agreed_price)

        # 8. Calculate GST
        gst = calculate_gst(agreed_price)

        # 9. Calculate carrier amount before TDS
        carrier_amount_before_tds = (
            agreed_price
            - platform_fee
            + detention_pickup
            + detention_delivery
            + accepted_tolls
        )

        if carrier_amount_before_tds < 0:
            raise SettlementError("Carrier amount cannot be negative.")

        # 10. Calculate TDS
        annual_payout_before_trip = (
            self.repository.get_carrier_annual_payout(
                match.carrier_id
            )
        )

        tds_result = calculate_tds(
            carrier_amount_before_tds,
            annual_payout_before_trip,
            threshold_policy=self.tds_policy,
        )

        tds = self._to_decimal(tds_result.tds_amount)

        # 11. Calculate carrier payout
        carrier_payout = carrier_amount_before_tds - tds

        # 12. Calculate shipper invoice
        shipper_invoice = (
            agreed_price
            + gst
            + detention_pickup
            + detention_delivery
            + accepted_tolls
        )

        # 13. Determine RCM flag
        rcm_flag = get_rcm_flag(shipper.gst_registered)

        # 14. Prepare settlement record
        settlement = Settlement(
            settlement_id=settlement_id,
            trip_id=trip.trip_id,
            base_price=agreed_price,
            agreed_price=agreed_price,
            detention_pickup=detention_pickup,
            detention_delivery=detention_delivery,
            tolls=accepted_tolls,
            platform_fee=platform_fee,
            gst=gst,
            tds=tds,
            cancellation_penalty=Decimal("0"),
            carrier_payout=carrier_payout,
            shipper_invoice=shipper_invoice,
            rcm_flag=rcm_flag,
        )

        # 15. Save settlement and update carrier payout
        self.repository.add_settlement(settlement)

        self.repository.add_carrier_payout(
            match.carrier_id,
            carrier_amount_before_tds,
        )

        # 16. Complete trip lifecycle
        settlement_time = trip.delivered_at or datetime.now()

        transition_trip(
            trip,
            TripState.SETTLED,
            settlement_time,
        )

        trip.settled_at = settlement_time

        # 17. Release truck for future assignments
        if truck is not None:
            truck.active_load_id = None

        return settlement
