
from datetime import datetime
from decimal import Decimal

import pytest

from src.core.enums import TripState
from src.core.models import (
    Carrier,
    Load,
    Match,
    Settlement,
    Shipper,
    Trip,
)
from src.core.repository import Repository
from src.settlement.reports import SettlementReports
from src.settlement.detention_cap import CarrierAbortCompensation
from src.trips.carrier_abort import CarrierAbortRecord


@pytest.fixture
def setup_reports():
    repo = Repository()

    shipper = Shipper("S1", "ABC Logistics", True)
    carrier = Carrier("C1", "Fast Transport")

    load = Load(
        load_id="L1",
        shipper_id="S1",
        origin="Bangalore",
        destination="Chennai",
        weight_tonnes=Decimal("10"),
        truck_type="LCV",
        pickup_window_start=datetime(2026, 12, 1, 9, 0),
        pickup_window_end=datetime(2026, 12, 1, 12, 0),
    )

    match = Match(
        match_id="M1",
        load_id="L1",
        truck_id="T1",
        carrier_id="C1",
        shipper_id="S1",
        agreed_price=Decimal("50000"),
        matched_at=datetime(2026, 12, 1, 8, 0),
        cycle_number=1,
    )

    trip = Trip(
        trip_id="TRIP-M1",
        match=match,
        state=TripState.DELIVERED,
    )

    settlement = Settlement(
        settlement_id="SET-TRIP-M1",
        trip_id="TRIP-M1",
        base_price=Decimal("50000"),
        agreed_price=Decimal("50000"),
        detention_pickup=Decimal("600"),
        detention_delivery=Decimal("300"),
        tolls=Decimal("500"),
        platform_fee=Decimal("3000"),
        gst=Decimal("2500"),
        tds=Decimal("500"),
        carrier_payout=Decimal("47100"),
        shipper_invoice=Decimal("53900"),
        rcm_flag=True,
    )

    repo.add_shipper(shipper)
    repo.add_carrier(carrier)
    repo.add_load(load)
    repo.add_match(match)
    repo.add_trip(trip)
    repo.add_settlement(settlement)

    return repo


def test_generate_shipper_invoice(setup_reports):
    reports = SettlementReports(setup_reports)

    invoice = reports.generate_shipper_invoice("SET-TRIP-M1")

    assert invoice["report_type"] == "SHIPPER INVOICE"
    assert invoice["shipper_name"] == "ABC Logistics"
    assert invoice["origin"] == "Bangalore"
    assert invoice["destination"] == "Chennai"
    assert invoice["total_invoice"] == "Rs. 53900.00"
    assert invoice["rcm_applicable"] is True


def test_generate_carrier_payout_statement(setup_reports):
    reports = SettlementReports(setup_reports)

    statement = reports.generate_carrier_payout_statement("C1")

    assert statement["carrier_name"] == "Fast Transport"
    assert statement["number_of_trips"] == 1
    assert statement["total_payout"] == "Rs. 47100.00"
    assert len(statement["trips"]) == 1


def test_missing_settlement_raises_error(setup_reports):
    reports = SettlementReports(setup_reports)

    with pytest.raises(ValueError, match="not found"):
        reports.generate_shipper_invoice("UNKNOWN")


def test_missing_carrier_raises_error(setup_reports):
    reports = SettlementReports(setup_reports)

    with pytest.raises(ValueError, match="not found"):
        reports.generate_carrier_payout_statement("UNKNOWN")


def test_cancellation_report(setup_reports):
    repo = setup_reports
    trip = repo.get_trip("TRIP-M1")

    trip.state = TripState.CANCELLED
    trip.cancel_reason = "Shipper cancelled the trip"

    reports = SettlementReports(repo)
    result = reports.generate_cancellation_report()

    assert result["total_cases"] == 1
    assert result["cancelled_trips"] == 1
    assert result["aborted_trips"] == 0
    assert result["records"][0]["reason"] == (
        "Shipper cancelled the trip"
    )


def test_carrier_abort_compensation_in_report(setup_reports):
    repo = setup_reports
    trip = repo.get_trip("TRIP-M1")
    trip.state = TripState.ABORTED

    compensation = CarrierAbortCompensation(
        detention_pickup=Decimal("15000"),
        detention_delivery=Decimal("0"),
        total_detention=Decimal("15000"),
        base_price_compensation=Decimal("25000"),
        total_compensation=Decimal("40000"),
        abort_location="pickup",
    )

    record = CarrierAbortRecord(
        trip_id="TRIP-M1",
        carrier_id="C1",
        truck_id="T1",
        timestamp=datetime(2026, 12, 1, 10, 0),
        abort_location="pickup",
        compensation=compensation,
        reason="Carrier aborted due to detention limit at pickup",
    )

    repo.add_carrier_abort_record(record)

    reports = SettlementReports(repo)
    result = reports.generate_cancellation_report()

    assert result["total_cases"] == 1
    assert result["aborted_trips"] == 1
    assert result["cancelled_trips"] == 0
    assert result["records"][0]["compensation"] == "Rs. 40000.00"
