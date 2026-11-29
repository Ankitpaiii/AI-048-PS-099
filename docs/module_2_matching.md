# Module 2 — Matching & Bidding Engine

**Owner:** Ankit Pai N · 2462036  
**Branch:** `feature/ankit-matching-engine`  
**Team:** AI-048 · PS-099

---

## Overview

This module is the core of the freight marketplace: it filters eligible trucks for every open load, ranks them deterministically, dispatches sequential offers, processes carrier responses and counter-offers through the bidding pipeline, and manages the 30-minute / 60-minute timeout clocks. It also owns `src/main.py` and `src/engine.py` — the CLI entry point and event-replay driver that orchestrate all three modules.

---

## Business Rules Implemented

| Rule | Description |
|------|-------------|
| **BR-04 (partial)** | Truck-specific HAZ certification and load-dimension fit |
| **BR-05** | Full truck eligibility: weight, type, dimensions, availability, distance, HAZ, driver hours, active assignment, carrier rating |
| **BR-06** | Deterministic ranking: distance ASC → carrier rating DESC → truck-id ASC; top 3 offered |
| **BR-07** | Bidding: carrier counter ≤ 5 % → auto-accept; > 5 %–≤ 15 % → shipper review (60 min); > 15 % → reject |
| **BR-11** | Hours of service: remaining = 14 − hours_used; required = travel_to_origin + 2 h buffer + trip_hours; second-driver exception |

---

## Source Files

```
src/
  core/
    enums.py          — TruckType, TripState, OfferStatus, BidDecision
    models.py         — All shared dataclasses (EligibilityResult, RankedTruck, Offer, Match …)
    constants.py      — Every magic number; modify here for live viva adjustments
    exceptions.py     — Domain exception hierarchy
    repository.py     — Central in-memory store
  matching/
    eligibility.py    — BR-05 constraint filter (10 ordered checks)
    ranking.py        — BR-06 multi-key sort, top-N selection
    hours_of_service.py — BR-11 HOS checker and second-driver exception
    matching_engine.py  — Cycle orchestrator: dispatch, process responses, fallback
    matching_log.py   — Per-cycle log writer → output/matching_logs/
  bidding/
    bid_validator.py  — BR-07 pct-band classifier
    offer_manager.py  — Offer lifecycle: create, expire carrier and shipper timeouts
    negotiation.py    — finalize_match(): create Match, lock truck, update load status
    timeout_manager.py — Drives both 30-min and 60-min clocks
  engine.py           — Command dispatcher + event replay driver
  main.py             — CLI entry point (argparse)
```

---

## Eligibility Check Order (BR-05)

1. Carrier rating ≥ 3.0
2. No conflicting active assignment
3. Truck capacity ≥ load weight
4. Truck type: exact match **or** one size larger (at smaller type's price)
5. Load length ≤ truck length (oversize → REJECT)
6. HAZ certification (if load is hazardous)
7. `available_from` ≤ `pickup_window_end`
8. Distance to origin ≤ 150 km
9. Hours of service (including second-driver exception)

A truck fails at the **first** failing check; the reason is logged.

---

## Ranking Sort Key (BR-06)

```
(distance_to_origin_km ASC, −carrier_rating ASC, truck_id ASC)
```

Top 3 trucks are offered **sequentially**: next truck receives an offer only after a timeout, rejection, or counter-rejection by the previous truck.

---

## Offer & Counter Flow (BR-07)

```
Carrier responds within 30 min
  ACCEPT            → Match confirmed at offered price
  COUNTER ≤ 5%      → AUTO-ACCEPT (match at counter)
  COUNTER >5%–≤15%  → Shipper has 60 min to decide
                       ACCEPT  → Match at counter
                       REJECT / TIMEOUT → Counter lapses, next truck offered
  COUNTER >15%      → REJECT immediately, next truck offered
  TIMEOUT / REJECT  → Next truck offered
```

**Exact boundary behaviour:**
- Counter at exactly 5.0 % → `AUTO_ACCEPT` (≤ 5 % band is inclusive)
- Counter at exactly 15.0 % → `SHIPPER_REVIEW` (≤ 15 % upper bound is inclusive)
- Counter at 15.01 % → `REJECT`

---

## Hours of Service (BR-11)

```
remaining_hours = 14 − truck.driver_hours_used
travel_to_origin = distance_to_origin / 40 + 1
trip_hours       = load_distance / 40 + 1
required         = travel_to_origin + 2 (buffer) + trip_hours

eligible if remaining_hours >= required
   OR truck.second_driver is True  (exception allowed, reason logged)
```

---

## Event File Format (events.json)

```json
[
  {"timestamp": "2024-01-15T08:00:00", "type": "RUN_MATCHING_CYCLE"},
  {"timestamp": "2024-01-15T08:20:00", "type": "CARRIER_ACCEPT",  "offer_id": "OFR-XXXX"},
  {"timestamp": "2024-01-15T08:25:00", "type": "CARRIER_COUNTER", "offer_id": "OFR-YYYY", "counter_price": 10500},
  {"timestamp": "2024-01-15T09:20:00", "type": "SHIPPER_ACCEPT_COUNTER", "offer_id": "OFR-YYYY"},
  {"timestamp": "2024-01-15T10:00:00", "type": "TRIP_EVENT",      "trip_id": "...", "state": "AT_PICKUP"}
]
```

---

## Running

```bash
# Install deps
pip install -r requirements.txt

# Run the engine
python -m src.main --master data/input/master.json \
                   --loads  data/input/loads.json  \
                   --events data/input/events.json
```

---

## Running Tests

```bash
pytest tests/ -v
```

All 47 unit and integration tests pass. Test files owned by this module:

| Test file | Covers |
|-----------|--------|
| `tests/test_eligibility.py` | All BR-05 constraints including boundary cases |
| `tests/test_hours_of_service.py` | BR-11 HOS and second-driver exception |
| `tests/test_ranking.py` | BR-06 multi-key sort and top-N capping |
| `tests/test_bidding.py` | BR-07 all three bands + exact boundaries |
| `tests/test_timeouts.py` | 30-min carrier and 60-min shipper clocks |
| `tests/test_matching.py` | End-to-end cycle: dispatch, accept, reject, fallback, dedup |

---

## Open Questions (Decision Log)

| Question | Status |
|----------|--------|
| Are top-3 offers simultaneous or sequential? | Assumed **sequential** (brief says "offer passes to next truck"). |
| Which load has priority when loads compete for the same truck? | Current: load with earliest pickup-window start; to confirm. |
| How is driver travel time to pickup calculated? | Assumed `distance / 40 + 1`. |
| Are 30-min and 60-min deadline boundaries inclusive? | Implemented as **exclusive** (`now > deadline`). |

Record confirmed answers in `docs/decision_log.md`.

---

## Viva Preparation Checklist

- [ ] Walk through every eligibility check for a sample truck + load
- [ ] Demonstrate the 3-way counter-offer decision table with exact boundaries (5%, 15%)
- [ ] Explain the HOS formula and second-driver exception
- [ ] Show how ranking is deterministic (same input → same order every time)
- [ ] Modify `CARRIER_RESPONSE_MINUTES` in `constants.py` live and re-run tests
- [ ] Explain fallback: what happens when all 3 trucks in the ranked list time out
