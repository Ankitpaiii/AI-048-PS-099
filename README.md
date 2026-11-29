# AI-048-PS-099 · Freight Exchange Load Matching & Dynamic Truck Pricing Engine

**Team:** AI-048 · Section 6BTCSAIML B · 10 SECONDS Capstone  
**Problem Statement:** PS-099  
**Language:** Python 3.10+  

| Member | Roll | Module |
|--------|------|--------|
| Allan Prem Varghese | 2462030 | Registration, pricing & price breakdowns |
| **Ankit Pai N** | **2462036** | **Matching, ranking, bidding & main integration** |
| Ann Mary Johnson | 2462039 | Trip lifecycle, settlement, GST & TDS |

---

## Repository Layout

```
AI-048-PS-099/
├── src/
│   ├── core/           # Shared models, enums, constants, exceptions, repository
│   ├── registration/   # Allan — shipper/carrier/truck/load/distance registration
│   ├── pricing/        # Allan — base price, surge, return-load, material pricing
│   ├── matching/       # Ankit — eligibility, ranking, HOS, matching engine & log
│   ├── bidding/        # Ankit — bid validation, offer lifecycle, negotiation, timeouts
│   ├── trips/          # Ann  — trip state machine, event processor, cancellation
│   ├── settlement/     # Ann  — detention, tolls, platform fee, GST, TDS, rating
│   ├── engine.py       # Ankit — command dispatcher + event replay
│   └── main.py         # Ankit — CLI entry point
├── data/
│   ├── input/          # master.json, loads.json, events.json
│   └── expected/       # Expected outputs for verification
├── output/
│   ├── matching_logs/
│   ├── price_breakdowns/
│   └── settlement_statements/
├── tests/              # pytest unit + integration tests
├── docs/
│   ├── module_2_matching.md
│   └── decision_log.md
├── pyproject.toml
└── requirements.txt
```

## Running

```bash
pip install -r requirements.txt
python -m src.main --master data/input/master.json \
                   --loads  data/input/loads.json  \
                   --events data/input/events.json
```

## Tests

```bash
pytest tests/ -v
```

47 tests · 100 % pass rate.
