
"""Settlement reports for Module 3 — AI-048 | PS-099."""

from decimal import Decimal


class SettlementReports:
    """Generate shipper invoices, carrier statements and cancellation reports."""

    def __init__(self, repository):
        self.repository = repository

    @staticmethod
    def _money(value):
        return f"Rs. {Decimal(str(value)):.2f}"

    def generate_shipper_invoice(self, settlement_id: str) -> dict:
        """Generate an invoice from a stored settlement."""

        settlement = self.repository.get_settlement(settlement_id)

        if settlement is None:
            raise ValueError(
                f"Settlement {settlement_id!r} not found."
            )

        trip = self.repository.get_trip(settlement.trip_id)

        if trip is None:
            raise ValueError(
                f"Trip {settlement.trip_id!r} not found."
            )

        shipper = self.repository.get_shipper(
            trip.match.shipper_id
        )

        return {
            "report_type": "SHIPPER INVOICE",
            "invoice_id": settlement.settlement_id,
            "trip_id": settlement.trip_id,
            "shipper_id": trip.match.shipper_id,
            "shipper_name": shipper.name if shipper else "Unknown",
            "origin": self.repository.get_load(
                trip.match.load_id
            ).origin if self.repository.get_load(
                trip.match.load_id
            ) else None,
            "destination": self.repository.get_load(
                trip.match.load_id
            ).destination if self.repository.get_load(
                trip.match.load_id
            ) else None,
            "base_price": self._money(settlement.base_price),
            "agreed_price": self._money(settlement.agreed_price),
            "pickup_detention": self._money(
                settlement.detention_pickup
            ),
            "delivery_detention": self._money(
                settlement.detention_delivery
            ),
            "tolls": self._money(settlement.tolls),
            "gst": self._money(settlement.gst),
            "total_invoice": self._money(
                settlement.shipper_invoice
            ),
            "rcm_applicable": settlement.rcm_flag,
        }

    def generate_carrier_payout_statement(
        self, carrier_id: str
    ) -> dict:
        """Generate a payout statement for a carrier."""

        carrier = self.repository.get_carrier(carrier_id)

        if carrier is None:
            raise ValueError(
                f"Carrier {carrier_id!r} not found."
            )

        entries = []

        for settlement in self.repository.all_settlements():
            trip = self.repository.get_trip(settlement.trip_id)

            if trip is None:
                continue

            if trip.match.carrier_id != carrier_id:
                continue

            entries.append({
                "trip_id": settlement.trip_id,
                "base_price": self._money(
                    settlement.base_price
                ),
                "pickup_detention": self._money(
                    settlement.detention_pickup
                ),
                "delivery_detention": self._money(
                    settlement.detention_delivery
                ),
                "tolls": self._money(settlement.tolls),
                "platform_fee": self._money(
                    settlement.platform_fee
                ),
                "tds": self._money(settlement.tds),
                "carrier_payout": self._money(
                    settlement.carrier_payout
                ),
            })

        total_payout = sum(
            (
                Decimal(str(s.carrier_payout))
                for s in self.repository.all_settlements()
                if (
                    (trip := self.repository.get_trip(s.trip_id))
                    is not None
                    and trip.match.carrier_id == carrier_id
                )
            ),
            Decimal("0"),
        )

        return {
            "report_type": "CARRIER PAYOUT STATEMENT",
            "carrier_id": carrier.carrier_id,
            "carrier_name": carrier.name,
            "number_of_trips": len(entries),
            "trips": entries,
            "total_payout": self._money(total_payout),
        }

    def generate_cancellation_report(self) -> dict:
        """Report cancelled trips and carrier-aborted trips."""

        entries = []

        for trip in self.repository.all_trips():
            if trip.state.value not in ("CANCELLED", "ABORTED"):
                continue

            carrier = self.repository.get_carrier(
                trip.match.carrier_id
            )

            entry = {
                "trip_id": trip.trip_id,
                "match_id": trip.match.match_id,
                "carrier_id": trip.match.carrier_id,
                "carrier_name": (
                    carrier.name if carrier else "Unknown"
                ),
                "shipper_id": trip.match.shipper_id,
                "status": trip.state.value,
                "reason": trip.cancel_reason,
                "cancelled_at": trip.cancelled_at,
                "penalty": self._money(0),
            }

            abort_record = (
                self.repository.get_carrier_abort_record(
                    trip.trip_id
                )
            )

            if abort_record is not None:
                entry["reason"] = abort_record.reason
                entry["abort_location"] = (
                    abort_record.abort_location
                )
                entry["compensation"] = self._money(
                    abort_record.compensation.total_compensation
                )

            entries.append(entry)

        return {
            "report_type": "CANCELLATION REPORT",
            "total_cases": len(entries),
            "cancelled_trips": sum(
                1 for e in entries
                if e["status"] == "CANCELLED"
            ),
            "aborted_trips": sum(
                1 for e in entries
                if e["status"] == "ABORTED"
            ),
            "records": entries,
        }
