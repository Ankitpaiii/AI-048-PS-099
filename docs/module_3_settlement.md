# Module 3 — Trip Lifecycle & Financial Settlement

**Project:** AI-048 | PS-099 — Freight Exchange Load Matching and Dynamic Truck Pricing Engine  
**Module Owner:** Ann Mary Johnson

## 1. Introduction

Module 3 is responsible for managing the lifecycle of a trip from the time a match is confirmed until delivery, cancellation, or carrier abort. It also handles financial settlement calculations, detention charges, carrier ratings, and settlement report generation.

The module ensures that trip events are processed in the correct sequence and that financial records are generated consistently.

## 2. Trip Lifecycle Management

The trip lifecycle is implemented using a state machine.

The supported states are:

- MATCHED
- AT_PICKUP
- LOADED
- IN_TRANSIT
- DELIVERED
- SETTLED
- CANCELLED
- ABORTED

The state machine validates transitions and prevents invalid state changes. It also records timestamps and maintains trip history.

## 3. Event Processing

The event processor handles the following events:

- PICKUP_ARRIVED
- LOADED
- DEPARTED
- DELIVERED

Each event updates the trip state and records its timestamp. Invalid transitions and backwards timestamps are rejected.

## 4. Cancellation and No-Show Handling

The cancellation module handles shipper and carrier cancellations.

Shipper cancellation penalties are calculated according to the cancellation time:

- Within one hour: ₹0
- After one hour and up to six hours: ₹1,000
- After six hours: 10% of the agreed price

Carrier cancellation after acceptance attracts a ₹2,000 penalty and a 0.2 reduction in carrier rating.

Carrier no-show is detected when the pickup window ends without the carrier arriving. The trip is cancelled, the carrier rating is reduced, and the truck is released.

## 5. Carrier-Triggered Abort

The carrier-abort module handles situations where detention reaches the specified eligibility limit.

The implementation calculates:

- Pickup detention
- Delivery detention
- 50% of the base price
- Total carrier-abort compensation

The compensation record is stored separately from normal delivery settlements. The trip transitions to ABORTED and the associated truck is released.

## 6. Detention Calculation

The detention calculation uses six free hours at each location.

| Truck category | Hourly detention rate |
|---|---:|
| LCV | ₹300 |
| 17-ft | ₹500 |
| 22-ft | ₹500 |
| 32-ft MXL | ₹800 |
| Trailer | ₹800 |

Chargeable hours are calculated using the ceiling function after deducting the free waiting period.

The implementation applies a maximum of 48 chargeable hours per location. Carrier-abort eligibility is evaluated separately using the 48-hour elapsed waiting-time threshold.

## 7. Financial Settlement

The settlement engine calculates the financial components for delivered trips.

The implementation includes:

- Platform fee: 6% of base price
- GST: 5%
- TDS: 1%, subject to the configured threshold policy
- Toll validation with a maximum of 110% of the lane toll
- Pickup and delivery detention charges
- Carrier payout
- Shipper invoice
- Reverse Charge Mechanism (RCM) flag

Financial calculations use Python Decimal to reduce floating-point rounding errors.

Duplicate settlements are prevented, and the truck is released after successful settlement.

## 8. Carrier Rating

Carrier ratings are updated according to trip performance.

| Event | Rating adjustment |
|---|---:|
| Initial rating | 4.0 |
| On-time delivery | +0.05 |
| Delivery more than 4 hours late | -0.10 |
| Carrier cancellation | -0.20 |

Ratings are restricted to the range of 1.0 to 5.0. Carriers with ratings below 3.0 are excluded from ranking.

## 9. Settlement Reports

The reporting module generates three types of reports.

**Shipper Invoice**

Contains the shipper details, trip information, freight amount, detention, tolls, GST, total invoice, and RCM status.

**Carrier Payout Statement**

Contains carrier details, completed trip entries, platform fee, TDS, detention, tolls, and total carrier payout.

**Cancellation Report**

Contains cancelled and aborted trips, carrier information, reasons, and available abort compensation details.

## 10. Repository Integration

The module uses the shared in-memory Repository to access and store:

- Shippers
- Carriers
- Trucks
- Loads
- Matches
- Trips
- Settlements
- Carrier-abort compensation records

This enables communication with the other project modules through shared data models.

## 11. Testing and Validation

The module is validated using automated pytest test cases.

The test coverage includes:

- Trip state transitions
- Trip management
- Event processing
- Cancellation and no-show handling
- Carrier-abort calculations
- Detention calculations
- Financial settlement
- Settlement report generation

**Latest complete project test result: 154 passed.**

## 12. Conclusion

Module 3 provides the trip lifecycle and financial settlement functionality required by the freight exchange platform. It manages trip events, cancellation, carrier no-shows, carrier aborts, detention, taxation, carrier ratings, and financial reports.

The implementation has been integrated with the shared repository and validated through automated tests.