"""
Central Engine — command dispatcher and event replay driver.
Owned by Ankit (main integration responsibility).
Team AI-048 | PS-099
"""
from __future__ import annotations

import json
from datetime import datetime
from decimal import Decimal
from typing import Any

from src.bidding.timeout_manager import TimeoutManager
from src.core.models import Carrier, Load, Shipper, Truck
from src.core.repository import Repository
from src.matching.matching_engine import MatchingEngine


class Engine:
    """
    Reads command files, dispatches commands chronologically,
    runs matching cycles and coordinates all three modules.
    """

    def __init__(self, repo: Repository | None = None) -> None:
        self._repo = repo or Repository()
        self._matching = MatchingEngine(self._repo)
        self._timeout = TimeoutManager(self._repo)
        self._cycle_counter = 0
        self._output_dir = "output"

    # ── Public API ────────────────────────────────────────────────────────────

    def load_master_data(self, master_file: str) -> None:
        """Load shippers, carriers, trucks, cities and distances."""
        with open(master_file, encoding="utf-8") as f:
            data: dict[str, Any] = json.load(f)
        self._register_shippers(data.get("shippers", []))
        self._register_carriers(data.get("carriers", []))
        self._register_trucks(data.get("trucks", []))
        self._register_distances(data.get("distances", []))
        self._register_backhaul_poor(data.get("backhaul_poor_cities", []))

    def load_loads(self, loads_file: str) -> None:
        """Post loads; pricing is computed by Allan's pricing engine."""
        with open(loads_file, encoding="utf-8") as f:
            data: list[dict] = json.load(f)
        for entry in data:
            self._post_load(entry)

    def replay_events(self, events_file: str) -> None:
        """
        Replay all events chronologically.
        Events file: JSON array sorted by timestamp.
        Each event: {"timestamp": "ISO8601", "type": "...", ...payload...}
        """
        with open(events_file, encoding="utf-8") as f:
            events: list[dict] = json.load(f)

        # Group offer responses by cycle timestamp
        pending_responses: dict[str, dict] = {}

        for event in events:
            ts = datetime.fromisoformat(event["timestamp"])
            etype = event.get("type", "").upper()

            # ── Timeout sweeps ───────────────────────────────────────────────
            carrier_touts, shipper_lapses = self._timeout.process_timeouts(ts)

            # ── Explicit events ──────────────────────────────────────────────
            if etype == "RUN_MATCHING_CYCLE":
                self._cycle_counter += 1
                mlog = self._matching.run_cycle(
                    self._cycle_counter, ts, pending_responses
                )
                pending_responses.clear()
                log_path = mlog.write()
                print(f"[Cycle {self._cycle_counter}] Matching log → {log_path}")
                print(mlog.to_string())

            elif etype == "CARRIER_ACCEPT":
                pending_responses[event["offer_id"]] = {"action": "ACCEPT"}

            elif etype == "CARRIER_COUNTER":
                pending_responses[event["offer_id"]] = {
                    "action": "COUNTER",
                    "counter_price": Decimal(str(event["counter_price"])),
                }

            elif etype == "CARRIER_REJECT":
                pending_responses[event["offer_id"]] = {"action": "REJECT"}

            elif etype == "CARRIER_TIMEOUT":
                pending_responses[event["offer_id"]] = {"action": "TIMEOUT"}

            elif etype == "SHIPPER_ACCEPT_COUNTER":
                pending_responses[event["offer_id"]] = {"action": "SHIPPER_ACCEPT"}

            elif etype == "SHIPPER_REJECT_COUNTER":
                pending_responses[event["offer_id"]] = {"action": "SHIPPER_REJECT"}

            elif etype == "SHIPPER_TIMEOUT_COUNTER":
                pending_responses[event["offer_id"]] = {"action": "SHIPPER_TIMEOUT"}

            elif etype == "TRIP_EVENT":
                # Delegate to Ann's TripManager — called via late import to avoid circularity
                self._handle_trip_event(event, ts)

            else:
                print(f"[Engine] Unknown event type {etype!r} at {ts} — skipped.")

    # ── Registration helpers ──────────────────────────────────────────────────

    def _register_shippers(self, shippers: list[dict]) -> None:
        for s in shippers:
            self._repo.add_shipper(
                Shipper(
                    shipper_id=s["shipper_id"],
                    name=s["name"],
                    gst_registered=s.get("gst_registered", False),
                )
            )

    def _register_carriers(self, carriers: list[dict]) -> None:
        from src.core.constants import CARRIER_INITIAL_RATING
        for c in carriers:
            self._repo.add_carrier(
                Carrier(
                    carrier_id=c["carrier_id"],
                    name=c["name"],
                    rating=Decimal(str(c.get("initial_rating", CARRIER_INITIAL_RATING))),
                )
            )

    def _register_trucks(self, trucks: list[dict]) -> None:
        for t in trucks:
            self._repo.add_truck(
                Truck(
                    truck_id=t["truck_id"],
                    carrier_id=t["carrier_id"],
                    truck_type=t["truck_type"],
                    capacity_tonnes=Decimal(str(t["capacity_tonnes"])),
                    length_ft=Decimal(str(t["length_ft"])),
                    current_city=t["current_city"],
                    available_from=datetime.fromisoformat(t["available_from"]),
                    driver_hours_used=Decimal(str(t.get("driver_hours_used", "0"))),
                    haz_certified=t.get("haz_certified", False),
                    second_driver=t.get("second_driver", False),
                )
            )

    def _register_distances(self, distances: list[dict]) -> None:
        for d in distances:
            self._repo.add_distance(d["city_a"], d["city_b"], int(d["distance_km"]))

    def _register_backhaul_poor(self, cities: list[str]) -> None:
        for city in cities:
            self._repo.add_backhaul_poor_city(city)

    def _post_load(self, entry: dict) -> None:
        """
        Post a load. Recommended price is computed by Allan's pricing_engine
        and expected to be pre-populated in the input file OR computed here
        via the pricing module.
        """
        from decimal import Decimal

        # Try to get recommended price from Allan's pricing engine if available
        recommended: Decimal | None = None
        try:
            from src.pricing.pricing_engine import PricingEngine  # Allan's module
            pe = PricingEngine(self._repo)
            recommended = pe.compute_recommended_price(entry)
        except ImportError:
            # Allan's module not yet available; use pre-computed value from file
            raw = entry.get("recommended_price")
            recommended = Decimal(str(raw)) if raw is not None else None

        load = Load(
            load_id=entry["load_id"],
            shipper_id=entry["shipper_id"],
            origin=entry["origin"],
            destination=entry["destination"],
            weight_tonnes=Decimal(str(entry["weight_tonnes"])),
            truck_type=entry["truck_type"],
            pickup_window_start=datetime.fromisoformat(entry["pickup_window_start"]),
            pickup_window_end=datetime.fromisoformat(entry["pickup_window_end"]),
            material_class=entry.get("material_class", "general"),
            length_ft=Decimal(str(entry["length_ft"])) if entry.get("length_ft") else None,
            recommended_price=recommended,
            status="OPEN",
        )
        self._repo.add_load(load)

    def _handle_trip_event(self, event: dict, ts: datetime) -> None:
        """Delegate trip state events to Ann's TripManager."""
        try:
            from src.trips.trip_manager import TripManager  # Ann's module
            tm = TripManager(self._repo)
            tm.process_event(event, ts)
        except ImportError:
            print(f"[Engine] TripManager not available; trip event {event} skipped.")

    @property
    def repo(self) -> Repository:
        return self._repo
