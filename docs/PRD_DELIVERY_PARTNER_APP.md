# Product Requirements Document (PRD)
# India Delivery Partner - Delivery Partner App (Logistics)

## Table of Contents
1. [Overview](#1-overview)
2. [System Architecture](#2-system-architecture)
3. [Data Models](#3-data-models)
4. [Partner Lifecycle & Flows](#4-partner-lifecycle--flows)
5. [Order Matching & Fulfillment](#5-order-matching--fulfillment)
6. [API Endpoints](#6-api-endpoints)
7. [Business Logic & Edge Cases](#7-business-logic--edge-cases)
8. [Security Considerations](#8-security-considerations)
9. [Error Handling](#9-error-handling)
10. [Integration Points](#10-integration-points)
11. [Future Enhancements](#11-future-enhancements)
12. [Appendix A: Request/Response Examples](#appendix-a-requestresponse-examples)
13. [Appendix B: Order Status Reference](#appendix-b-order-status-reference)

---

## 1. Overview

### 1.1 Purpose
The **Delivery Partner App** (backed by the `delivery_partner` Django app and the **`api`** logistics routes) enables agents to:

- Register as a **Logistics Partner**, submit **KYC**, and await **admin approval**
- Toggle **online / offline**, track **working hours**, and stay **available** for new offers
- Send **GPS location** updates for matching and live tracking
- View **available orders** (broadcast offers), **accept** one order at a time, and drive the **order status** machine through delivery
- View **wallet**, **earnings summaries**, and **payout** history

Customer **order creation**, **fare estimate**, **cancellation**, and **tracking** are implemented in the same `api` app but are documented here only where they affect partner behaviour. For full customer and accounts flows, see [PRD_ACCOUNTS_APP.md](./PRD_ACCOUNTS_APP.md).

### 1.2 Personas
| Persona | Description |
|---------|-------------|
| **Delivery Partner** | Authenticated user with a linked `LogisticsPartner` profile; fulfils `LogisticsOrder` instances |
| **Operations / Admin** | Staff using admin APIs or Django Admin to approve partners, manage orders, and configure fares |
| **Customer** | Creates orders that become offers to nearby partners (see §5) |

### 1.3 Key Features (Product)
| Feature | Description |
|---------|-------------|
| Partner onboarding | `LogisticsPartner` linked to `accounts.User`; vehicle and KYC capture |
| Admin gate | Partner cannot go **online** until `approved_by_admin` is true |
| Real-time availability | `online` + `available` flags; `available` becomes false while on an active trip |
| Geo matching | Offers sent to up to **5** nearest partners within **5 km** of **pickup**, same **vehicle type** |
| Broadcast window | Live offers expire after **5 minutes** (`expires_at`) for listing purposes |
| Order state machine | Strict progression from accepted through delivered, with **OTP** at pickup and delivery |
| Earnings & wallet | Fare-based earnings, commission, wallet credit on delivery, payout records |

### 1.4 Out of Scope (Current Codebase)
| Item | Notes |
|------|--------|
| Scheduled / deferred pickups | No `scheduled_pickup_*` fields; orders are **on-demand** at creation time |
| Celery / background workers | No in-repo task queue for expiry, retries, or async notifications |
| WebSockets | Partner discovers offers via **polling** `available-orders` |
| Production push/SMS/email | Notification helpers are **stubs** (FCM / email / SMS TODO) |

---

## 2. System Architecture

### 2.1 App Structure
```
delivery_partner/
├── models.py              # LogisticsPartner, LogisticsOrder, LiveOrderAssignment, FareSettings, wallet, payouts, etc.
├── services/
│   ├── matching_engine.py # haversine_distance, find_nearby_agents
│   ├── notification_service.py  # Push/user notification stubs
│   ├── pricing_engine.py  # Fallback fare when FareSettings missing
│   └── tracking_service.py      # Redis mirror of partner location
├── signals.py             # Post-save hooks (verify alignment with views)
├── admin.py
├── apps.py
└── tests.py

api/
├── views.py               # Partner + customer + admin logistics APIViews / ViewSets
├── serializers.py
└── urls.py                # Logistics routes under project /api/
```

### 2.2 Dependencies
```
delivery_partner/
    ├── depends on → accounts.User (AUTH_USER_MODEL)
    ├── depends on → accounts.TimestampedModel, ActiveStatusModel
    ├── depends on → Django REST Framework + Token auth
    └── optional runtime → Redis (settings.REDIS_CONN) for tracking_service

api/
    ├── depends on → delivery_partner (models + services)
    └── depends on → accounts (OTP for logistics auth endpoints)
```

### 2.3 Base Models (from `accounts`)
| Model | Usage in delivery_partner |
|-------|-------------------------|
| `TimestampedModel` | `LogisticsPartner`, `LogisticsOrder`, wallets, payouts, fare settings, etc. |
| `ActiveStatusModel` | `LogisticsPartner`, `FareSettings` |

---

## 3. Data Models

### 3.1 LogisticsPartner
```
LogisticsPartner
├── user (OneToOne → User, related_name='logistics_partner')
├── Profile
│   ├── profile_image
│   └── vehicle_type (bike | scooter | car | mini_truck)
├── Vehicle
│   ├── vehicle_number
│   └── vehicle_model
├── KYC
│   ├── aadhar_number, pan_number, licence_number
│   ├── licence_image, aadhar_image
│   └── kyc_status (pending | submitted | verified | rejected)
├── Operations
│   ├── online (bool)
│   ├── available (bool) — false while committed to an active order
│   └── approved_by_admin (bool)
├── Location
│   ├── current_lat, current_lng
│   └── location_updated_at
├── Financials
│   ├── commission_rate (%)
│   ├── cash_in_hand
│   ├── total_earnings
│   ├── last_payout_date
│   └── bank / UPI / Razorpay identifiers
```

### 3.2 LogisticsOrder (partner-facing subset)
```
LogisticsOrder
├── order_number (auto-generated)
├── user (customer FK)
├── pickup_* / drop_* (address JSON, lat/lng, contacts, instructions)
├── package_* (type, description, weight, dimensions JSON)
├── vehicle_type, distance_km, estimated_duration_mins
├── Pricing (base_fare, distance_fare, surge, fare, fees, gst, total_amount)
├── payment_mode, payment_status, payment_id
├── assigned_partner (nullable FK → LogisticsPartner)
├── status (OrderStatus — see Appendix B)
├── Timestamps: accepted_at, arrived_at, picked_at, delivered_at, cancelled_at
├── Cancellation: cancelled_by, cancellation_reason
├── pickup_otp, delivery_otp
├── delivery_proof_image, delivery_signature
└── user_rating, user_feedback, partner_rating
```

### 3.3 LiveOrderAssignment
```
LiveOrderAssignment
├── order (OneToOne → LogisticsOrder)
├── broadcast_at
├── expires_at
├── JSON map: partner_id → { status, distance, offered_at, ... }  [see implementation note in §7]
└── accepted_by (optional FK — reserved for future use)
```

### 3.4 Supporting Models
| Model | Purpose |
|-------|---------|
| `OrderStatusHistory` | Audit trail for every status change |
| `FareSettings` | Per-vehicle fare rules; used by customer fare estimate and order creation |
| `PartnerWallet` / `WalletTransaction` | Partner wallet ledger |
| `PartnerPayout` | Payout line items per order / batch |
| `PartnerWorkingHour` | Online session start/end and duration |

---

## 4. Partner Lifecycle & Flows

### 4.1 Authentication (Logistics API)
Partners use the same **token** model as the rest of the platform.

| Step | Endpoint | Notes |
|------|----------|--------|
| Send OTP | `POST /api/auth/send-otp/` | Mobile; dev may return OTP in body |
| Verify OTP | `POST /api/auth/verify-otp/` | Returns `token`, `is_partner`, `partner_approved` |
| Complete profile (optional) | `POST /api/auth/register/` | Name/email after OTP |
| Logout | `POST /api/auth/logout/` | Deletes token |

**Full password, email OTP, and rich account flows** live under `/api/accounts/` — see [PRD_ACCOUNTS_APP.md](./PRD_ACCOUNTS_APP.md).

### 4.2 Partner Registration
```
POST /api/auth/register-partner/
Authorization: Token <token>

Preconditions:
- User must NOT already have logistics_partner

Creates:
- LogisticsPartner (kyc_status = submitted)
- PartnerWallet (empty)

Post-registration:
- Admin must approve before partner can go online
```

### 4.3 Go Online / Offline
```
POST /api/partner/online-status/
Body: { "online": true | false }

Rules:
- If not approved_by_admin → 403 "Your account is not yet approved."
- Going online: starts PartnerWorkingHour session (started_at = now)
- Going offline: ends open session (ended_at, duration), sets available = true
```

### 4.4 Location Updates
```
POST /api/partner/location/
Body: { "lat", "lng" }

Actions:
1. Persist to LogisticsPartner (current_lat, current_lng, location_updated_at)
2. Mirror to Redis via tracking_service (key agent:{id}:location) for fast reads on tracking
```

---

## 5. Order Matching & Fulfillment

### 5.1 Customer Creates Order (Context)
When a customer calls `POST /api/orders/create/`:

1. Order is created (`PENDING`).
2. `find_nearby_agents(order, radius=5.0)` runs.
3. If matches exist:
   - `LiveOrderAssignment` created with `expires_at = now + 5 minutes`.
   - Push notification stub invoked per matched partner.
   - Order → `BROADCASTED`.
4. If no matches: order stays `PENDING` (no broadcast).

### 5.2 Matching Rules (`find_nearby_agents`)
| Rule | Detail |
|------|--------|
| Distance metric | Haversine (km) from **order pickup** to partner `current_lat` / `current_lng` |
| Radius | Default **5 km** |
| Max offers | **5** nearest partners |
| Partner filters | `online=True`, `available=True`, `approved_by_admin=True`, same `vehicle_type`, non-null GPS |

### 5.3 Partner Views Available Orders
```
GET /api/partner/available-orders/

Returns [] if:
- No logistics_partner profile
- Not approved OR not online

Otherwise: non-expired LiveOrderAssignment where partner appears as status "offered"
Each item: order summary, distance_km, expires_at
```

### 5.4 Accept Order
```
POST /api/partner/orders/<id>/accept/

Requirements:
- order.status == BROADCASTED
- partner.available == true
- Row-level lock (select_for_update nowait) to avoid double accept

Effects:
- assigned_partner = partner, status = ACCEPTED, accepted_at = now
- partner.available = false
- LiveOrderAssignment row removed for this order
```

### 5.5 Update Status (Partner)
```
POST /api/partner/orders/<id>/status/
Body: { "status", "otp" (when required), optional lat/lng/notes }

Allowed transitions (strict):
ACCEPTED → ARRIVED → PICKED → IN_TRANSIT → DELIVERED

OTP:
- PICKED: must match pickup_otp
- DELIVERED: must match delivery_otp

On DELIVERED:
- partner.available = true
- If payment_mode == cash: increment partner.cash_in_hand by total_amount
- Create PartnerPayout; credit PartnerWallet (net after commission)
```

---

## 6. API Endpoints

Base path in project: **`/api/`** (see `india_delivery_partner/urls.py`).

### 6.1 Auth (Shared with Customer App on Logistics API)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/auth/send-otp/` | No | Send OTP to mobile |
| POST | `/api/auth/verify-otp/` | No | Verify OTP, return token + partner flags |
| POST | `/api/auth/register/` | Yes | Complete user name/email |
| POST | `/api/auth/register-partner/` | Yes | Create partner + wallet |
| POST | `/api/auth/logout/` | Yes | Invalidate token |

### 6.2 Partner App
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET / PATCH | `/api/partner/profile/` | Yes | Get / update partner profile |
| POST | `/api/partner/kyc/` | Yes | Submit / update KYC documents |
| POST | `/api/partner/location/` | Yes | Update GPS |
| POST | `/api/partner/online-status/` | Yes | Toggle online + working hours |
| GET | `/api/partner/available-orders/` | Yes | List broadcast offers for this partner |
| GET | `/api/partner/orders/` | Yes | List assigned orders (`?status=` optional) |
| POST | `/api/partner/orders/<id>/accept/` | Yes | Accept broadcasted order |
| POST | `/api/partner/orders/<id>/status/` | Yes | Advance order status |
| GET | `/api/partner/wallet/` | Yes | Wallet + recent transactions |
| GET | `/api/partner/earnings/` | Yes | Summary (`?days=` default 7) |
| GET | `/api/partner/payouts/` | Yes | List payouts |

### 6.3 Admin (Logistics)
| Endpoint | Methods | Description |
|----------|---------|-------------|
| `/api/admin/partners/` | CRUD | Manage partners |
| `/api/admin/partners/<id>/approve/` | POST | Set approved + kyc verified |
| `/api/admin/partners/<id>/reject/` | POST | Set kyc rejected |
| `/api/admin/orders/` | CRUD + filters | `status`, `date_from` |
| `/api/admin/orders/<id>/assign_partner/` | POST | Manual assign (`partner_id`) |
| `/api/admin/fare-settings/` | CRUD | Fare rules per vehicle |

---

## 7. Business Logic & Edge Cases

### 7.1 Approval Gate
| Scenario | Behaviour |
|----------|-----------|
| Partner not approved | Cannot go online (403) |
| Partner not online | `available-orders` returns empty list (not an error) |

### 7.2 No Nearby Partners
| Scenario | Behaviour |
|----------|-----------|
| Zero agents in radius | Order remains `PENDING`; no `LiveOrderAssignment`; no push |

### 7.3 Broadcast Expiry
| Scenario | Behaviour |
|----------|-----------|
| `expires_at` passed | Order hidden from `available-orders` |
| Background cleanup | **Not implemented** — order may stay `BROADCASTED` until customer cancels or system is extended |

### 7.4 Accept Race
| Scenario | Behaviour |
|----------|-----------|
| Two partners accept same order | First wins; second gets 409-style conflict ("Order is being processed. Try another.") |
| Order already accepted | 409 "Order is no longer available." |

### 7.5 Availability
| Scenario | Behaviour |
|----------|-----------|
| Partner accepts order | `available = false` until delivered (or user cancels after assign — customer cancel sets partner available) |
| Partner goes offline while on trip | Online flag changes; business rules for in-flight orders should be clarified in a future revision |

### 7.6 Location for Matching vs Tracking
| Source | Used for |
|--------|----------|
| DB `current_lat`/`current_lng` | `find_nearby_agents` |
| Redis | `OrderTrackingView` reads for map display |

**Edge case:** DB and Redis can diverge until next location POST.

### 7.7 Manual Admin Assign
| Scenario | Behaviour |
|----------|-----------|
| `assign_partner` | Sets `ACCEPTED`, `accepted_at`, partner `available = false` |
| LiveOrderAssignment | Not created by this path; partner should already be eligible to fulfil |

### 7.8 Implementation Notes (Engineering Debt)
| Item | Risk |
|------|------|
| `LiveOrderAssignment` JSON field name | Model may use `driver` while views/serializers use `offered_partners` — align before production |
| `delivery_partner/signals.py` | References must match actual `OrderStatus` / model APIs; avoid duplicate payout if both signals and views fire |
| `logistics.*` imports | Some services import `logistics.models`; must match Django app label for `LogisticsPartner` |

---

## 8. Security Considerations

### 8.1 Authentication
| Measure | Implementation |
|---------|----------------|
| Token-based auth | DRF `TokenAuthentication` on partner endpoints |
| HTTPS | Required in production (transport) |

### 8.2 Authorization
| Rule | Detail |
|-------|--------|
| Partner endpoints | `IsAuthenticated`; actions scoped to `request.user.logistics_partner` |
| Order status updates | Only if `order.assigned_partner_id == partner.pk` |
| Admin ViewSets | Restrict to staff/admin in production |

### 8.3 Sensitive Data
| Data | Guidance |
|------|----------|
| KYC documents | Store securely; restrict media URLs; consider encryption at rest |
| OTPs | Pickup/delivery OTPs gate handover; do not log in plain text |
| Bank / UPI | Minimize exposure in API serializers for non-admin roles |

---

## 9. Error Handling

### 9.1 HTTP Status Codes (Partner API)
| Code | Usage |
|------|--------|
| 200 | Success |
| 201 | Created (e.g. partner registration) |
| 400 | Validation / wrong OTP / not available |
| 401 | Missing or invalid token |
| 403 | Not approved, or not assigned to order |
| 404 | Partner profile or order not found |
| 409 | Order no longer available / lock conflict |
| 500 | Unhandled server error |

### 9.2 Common Error Messages
| Context | Message |
|---------|---------|
| No partner profile | "Partner profile not found." |
| Not approved | "Your account is not yet approved." |
| Accept invalid state | "Order is no longer available." |
| Accept lock | "Order is being processed. Try another." |
| Not available | "You are not available to accept orders." |
| Wrong status transition | "Invalid transition. Expected: …" |
| Wrong OTP | "Invalid pickup OTP." / "Invalid delivery OTP." |
| Not assignee | "You are not assigned to this order." |

---

## 10. Integration Points

### 10.1 With Accounts App
- **User** is the foreign key owner for `LogisticsPartner` and customer `LogisticsOrder.user`.
- Partner may use **Accounts** APIs for profile/password if the mobile app uses `/api/accounts/` routes; logistics API provides a slimmer OTP path under `/api/auth/`.

### 10.2 Redis (Tracking)
```python
# Key pattern
agent:{partner_id}:location → JSON {"lat", "lng"}
```
Requires `settings.REDIS_CONN` to be configured for tracking writes/reads.

### 10.3 Notifications (Future)
- `notification_service`: intended for **FCM / OneSignal** (partner push), **SMS** providers, and customer push on status updates.

---

## 11. Future Enhancements

1. **Push notifications**: Wire FCM for new offer, acceptance confirmation, cancellation by customer.
2. **WebSockets / SSE**: Push offers and expiry without polling.
3. **Celery**: Auto-expire broadcasts; widen radius; retry matching; scheduled orders.
4. **In-app navigation**: Deep links to pickup/drop from order payload.
5. **Batch payouts**: Razorpay (fields exist) end-to-end automation and webhooks.
6. **Partner ratings**: Surface rolling rating to dispatch / fairness (not in current matcher).
7. **Surge-aware dispatch**: Optional partner incentive when surge > 1.
8. **Break / pause**: Distinct state from offline without losing session metrics.
9. **Document encryption** for Aadhar/PAN at rest.
10. **Unified import paths**: Replace `logistics.*` with `delivery_partner.*` where applicable.

---

## Appendix A: Request/Response Examples

### A.1 Verify OTP (Logistics API)
**Request:**
```http
POST /api/auth/verify-otp/
Content-Type: application/json

{
    "mobile": "9876543210",
    "otp": "123456"
}
```

**Response (200):**
```json
{
    "token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b",
    "user_id": 42,
    "is_new_user": false,
    "is_partner": true,
    "partner_approved": true
}
```

### A.2 Go Online
**Request:**
```http
POST /api/partner/online-status/
Authorization: Token <token>
Content-Type: application/json

{ "online": true }
```

**Response (200):**
```json
{
    "online": true,
    "available": true
}
```

### A.3 Update Location
**Request:**
```http
POST /api/partner/location/
Authorization: Token <token>
Content-Type: application/json

{ "lat": 19.076, "lng": 72.8777 }
```

**Response (200):**
```json
{ "message": "Location updated." }
```

### A.4 Accept Order
**Request:**
```http
POST /api/partner/orders/101/accept/
Authorization: Token <token>
```

**Response (200):** `PartnerOrderSerializer` payload for order `101`.

### A.5 Advance Status (Pickup OTP)
**Request:**
```http
POST /api/partner/orders/101/status/
Authorization: Token <token>
Content-Type: application/json

{
    "status": "PICKED",
    "otp": "1234"
}
```

---

## Appendix B: Order Status Reference

| Status | Meaning |
|--------|---------|
| `PENDING` | Created; not yet broadcast (or no agents found) |
| `BROADCASTED` | Offered to nearby partners |
| `ACCEPTED` | Assigned to a partner |
| `ARRIVED` | Partner at pickup |
| `PICKED` | Package collected (pickup OTP verified) |
| `IN_TRANSIT` | En route to drop |
| `DELIVERED` | Completed (delivery OTP verified); wallet/payout logic runs |
| `CANCELLED` | Cancelled by user/system |

---

*Document Version: 1.0*  
*Last Updated: April 2026*  
*Related: [PRD_ACCOUNTS_APP.md](./PRD_ACCOUNTS_APP.md), [BACKEND_TECHNICAL_DESIGN.md](./BACKEND_TECHNICAL_DESIGN.md)*
