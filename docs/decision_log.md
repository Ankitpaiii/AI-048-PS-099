# Decision Log — AI-048 PS-099

Record confirmed answers from the organisers here. Do NOT hardcode unconfirmed assumptions silently.

| # | Question | Owner | Status | Decision |
|---|----------|-------|--------|----------|
| 1 | Are top-3 offers simultaneous or sequential? | Ankit | ⏳ Pending | Assumed sequential (brief says "offer passes to next truck") |
| 2 | Which load has priority when loads compete for the same truck? | Ankit | ⏳ Pending | Assumed earliest pickup-window start |
| 3 | How is driver travel time to pickup calculated? | Ankit | ⏳ Pending | Assumed distance / 40 + 1 hour |
| 4 | Are 30-min and 60-min deadline boundaries inclusive? | Ankit | ⏳ Pending | Implemented as exclusive (now > deadline) |
| 5 | Are surge, return-load and material adjustments additive or compounded? | Allan | ⏳ Pending | — |
| 6 | What surge applies when available trucks = 0? | Allan | ⏳ Pending | — |
| 7 | What if return-load discount and backhaul-poor premium both apply? | Allan | ⏳ Pending | — |
| 8 | Are recommended prices recalculated each matching cycle? | Allan | ⏳ Pending | — |
| 9 | Is detention capped at 48 elapsed or chargeable hours? | Ann | ⏳ Pending | — |
| 10 | Is TDS on entire threshold-crossing payout or only excess? | Ann | ⏳ Pending | — |
| 11 | How are platform fees incorporated into shipper invoices? | Ann | ⏳ Pending | — |
| 12 | Does GST apply to detention, tolls and other charges? | Ann | ⏳ Pending | — |
| 13 | How is expected delivery time determined? | Ann | ⏳ Pending | — |
| 14 | Is shipper cancellation at exactly 1 hour free? | Ann | ⏳ Pending | — |
| 15 | Rounding method, output format, multi-point pricing rules? | All | ⏳ Pending | — |
