# India Delivery Partner — Backend Technical Design

**Audience:** Engineering, QA, Product  
**Format:** Confluence-ready (paste sections as needed)  
**Scope:** Django REST API, domain models, partner matching, notifications (as coded), real-time location (Redis), admin ViewSets, gaps (Celery, email, WebSockets).

---

## 1. System overview

The backend is a **Django 6** project with **Django REST Framework** and **Token authentication**. Core domains live in:

| App | Role |
|-----|------|
| `accounts` | Custom `User`, addresses, OTP (mobile), policies, pincodes, app versions, admin user tooling |
| `delivery_partner` | Logistics partners, orders, fares, wallet, payouts, live broadcast state, working hours |
| `api` | Public/partner REST endpoints + admin routers for logistics |

**HTTP entry:** `india_delivery_partner/urls.py` mounts `api/accounts/` and `api/` (logistics API under `api.urls`).

### Naming / import caveat

Several modules import `logistics.models` and `logistics.services.*`, while `INSTALLED_APPS` registers `delivery_partner`. The default Django **app label** for `delivery_partner` is typically `delivery_partner`, not `logistics`. Those `logistics.*` imports should be reconciled with the actual app label for a clean deploy. Treat this as a **deployment / import-path risk**.

---

## 2. Authentication and identity

### 2.1 User model (`accounts.User`)

- **USERNAME_FIELD:** `email` (unique).
- **Roles:** flags such as `is_customer`, `is_delivery_partner`, `is_vendor`; staff/admin via `staff`, `admin`.
- **Verification:** `email_verified`, `mobile_verified`, KYC-related fields.
- **Logistics partner link:** `LogisticsPartner.user` is `OneToOne` with `related_name='logistics_partner'`.

### 2.2 Logistics API auth (`api.views`)

- **Partner/customer OTP flow:** `SendOTPView` / `VerifyOTPView` use `accounts.models.OTPVerification` for **10-digit mobile** OTP, 5-minute expiry; development responses may include the OTP in the JSON body.
- **Token:** `rest_framework.authtoken` — token created on successful verify.
- **Logout:** deletes the token.

The separate **`accounts`** app also exposes a richer OTP/registration/login surface (`accounts/views.py`) with **email + mobile** paths; email OTP sending is marked **TODO** there.

---

## 3. Data model — logistics (`delivery_partner.models`)

### 3.1 `LogisticsPartner`

Represents a delivery agent.

| Area | Fields / behaviour |
|------|----------------------|
| Identity | `user` (OneToOne) |
| Vehicle | `vehicle_type` (`VehicleType` choices), number, model |
| KYC | documents, `kyc_status` (`pending` → `submitted` → …) |
| Ops state | `online`, `available`, `approved_by_admin` |
| Location | `current_lat`, `current_lng`, `location_updated_at`; `update_location()` persists to DB |
| Money | `commission_rate`, `cash_in_hand`, `total_earnings`, bank/UPI, Razorpay IDs |

**Indexes:** `(online, available)`, `vehicle_type`, `kyc_status`.

### 3.2 `LogisticsOrder`

End-to-end delivery request (pickup → drop).

| Area | Behaviour |
|------|-----------|
| Identity | `order_number` auto-generated on save (`LOG` + timestamp + short UUID) |
| Geo | pickup/drop JSON addresses + lat/lng |
| Package | type, description, weight, optional dimensions JSON |
| Pricing | distance, fare breakdown fields, surge, GST, platform fee, `total_amount` |
| Assignment | `assigned_partner` (nullable FK) |
| Lifecycle | `status` using `OrderStatus` (`PENDING` → `BROADCASTED` → `ACCEPTED` → … → `DELIVERED` / `CANCELLED`) |
| Proof / rating | POD image/signature, ratings |
| OTP | `pickup_otp`, `delivery_otp` (4-digit random in `CreateLogisticsOrder`) |

**Scheduled bookings:** There is **no** `scheduled_pickup_at` (or similar) field on `LogisticsOrder` in this codebase. Flow is **create order → match now** (see §6).

### 3.3 `LiveOrderAssignment`

Intended to track **broadcast** of an order to multiple partners before acceptance.

- `order` — **OneToOne** with `LogisticsOrder`
- `broadcast_at`, `expires_at`
- JSON map of offers — **model vs code mismatch** (see §7.1)
- `accepted_by` (optional FK)

### 3.4 Supporting models

- **`OrderStatusHistory`:** audit trail (`from_status`, `to_status`, `changed_by`, optional lat/lng/notes).
- **`FareSettings`:** per-vehicle active config; `calculate_fare(distance_km, weight_kg, surge)`.
- **`PartnerWallet` / `WalletTransaction`:** ledger-style wallet.
- **`PartnerPayout`:** payout rows with idempotency key.
- **`PartnerWorkingHour`:** online session tracking when partner toggles online/offline.

---

## 4. API layer — ViewSets vs APIViews

### 4.1 `api` app — functional `APIView`s (customer + partner)

Implemented in `api/views.py` and routed in `api/urls.py`:

| Endpoint group | Examples | Purpose |
|----------------|----------|---------|
| Auth | `auth/send-otp/`, `auth/verify-otp/`, `auth/register/`, `auth/register-partner/`, `auth/logout/` | OTP login, profile completion, partner onboarding |
| Partner | `partner/profile/`, `partner/kyc/`, `partner/location/`, `partner/online-status/` | Profile, KYC, GPS, online |
| Partner orders | `partner/available-orders/`, `partner/orders/<id>/accept/`, `partner/orders/<id>/status/` | See offers, accept, state machine |
| Partner money | `partner/wallet/`, `partner/earnings/`, `partner/payouts/` | Wallet and earnings |
| Customer | `fare-estimate/`, `orders/`, `orders/create/`, `orders/<id>/`, cancel, tracking | Booking and tracking |

**Permissions:** mix of `AllowAny` (OTP) and `IsAuthenticated` (most actions). Partner going **online** requires `approved_by_admin`.

### 4.2 `api` app — admin `ModelViewSet`s

Registered on `DefaultRouter`:

- `LogisticsPartnerViewSet` — `admin/partners/`
- `LogisticsOrderViewSet` — `admin/orders/` (filters: `status`, `date_from`; custom `assign_partner` action)
- `FareSettingsViewSet` — `admin/fare-settings/`

Confirm `permission_classes` on each ViewSet for production (staff-only admin).

### 4.3 `accounts` app — ViewSets

From `accounts/urls.py` / `accounts/viewsets.py`:

- **Admin:** `UserViewSet`, `IndianPinCodeViewSet`, `AppVersionReleaseViewSet`, `PolicyViewSet`, `OTPVerificationViewSet` (read-only), etc.
- **User-scoped:** `AddressViewSet` with `set_default` action; soft delete via `active=False`.

---

## 5. Services (business logic outside views)

### 5.1 Matching — `delivery_partner.services.matching_engine`

- **`haversine_distance`:** great-circle distance in km between two lat/lng pairs.
- **`find_nearby_agents(order, radius=5.0)`:**  
  - Filters partners: `online=True`, `available=True`, `approved_by_admin=True`, **same `vehicle_type` as order**, non-null `current_lat` / `current_lng`.  
  - Computes distance from **order pickup** to each partner.  
  - Keeps those within **`radius` km** (default **5**).  
  - Sorts by distance ascending.  
  - Returns **at most 5** partners as `{'agent': LogisticsPartner, 'distance_km': float}`.

**Implication:** Matching is **purely geographic + vehicle match + availability flags**, not rating, load, fairness, or surge-based partner ranking.

### 5.2 Pricing — `delivery_partner.services.pricing_engine`

Used when no active `FareSettings` row exists for the vehicle type; `FareEstimateView` / `CreateLogisticsOrder` fall back to this plus hard-coded decimals in places.

### 5.3 Notifications — `delivery_partner.services.notification_service`

- **`notify_agents_new_order`:** loops matched agents and calls **`_send_push_notification`** (placeholder returning `True`; comments reference **FCM / OneSignal**).
- **`notify_order_accepted`**, **`notify_order_status_update`:** call **`_send_user_notification`** (also placeholder).
- **`send_sms`:** placeholder (MSG91/Twilio TODO).

**Email:** There is **no transactional email** wired for order lifecycle in this service. Account flows in `accounts/views.py` include **TODO: Send OTP via email**.

### 5.4 Live location — `delivery_partner.services.tracking_service`

- Stores JSON `{'lat','lng'}` in **Redis** under key `agent:{id}:location`.
- **`update_location` / `get_location`** swallow exceptions and return False/None on failure.

**Dependency:** Code expects **`settings.REDIS_CONN`**; if that attribute is missing in `settings.py`, runtime calls from `PartnerLocationView` / `OrderTrackingView` will fail until configured.

---

## 6. Order lifecycle and booking / scheduling

### 6.1 On-demand flow (implemented)

There is **no separate scheduling engine**: a “booking” is **creating a `LogisticsOrder` immediately** via `CreateLogisticsOrder`.

**Sequence:**

1. **Fare** (optional beforehand): `FareEstimateView` computes pickup→drop distance (Haversine), applies `FareSettings.calculate_fare` or fallback.
2. **Create order** (`CreateLogisticsOrder`):  
   - Atomic transaction.  
   - Computes distance/fare again.  
   - Generates pickup + delivery OTPs.  
   - Saves order with `status=PENDING`, history row (`changed_by='user'`).
3. **Matching:** `find_nearby_agents(order, radius=5.0)`.
4. **If any partners:**  
   - Creates `LiveOrderAssignment` with `expires_at = now + 5 minutes`.  
   - Calls `notify_agents_new_order` (push placeholder).  
   - Sets order `status=BROADCASTED`, adds history (`system`).
5. **If no partners:**  
   - Order remains **`PENDING`** (no broadcast record, no notifications in code).

**Partner sees offers:** `AvailableOrdersView` lists non-expired `LiveOrderAssignment` rows where `accepted_by` is null **and** the current partner’s id appears in the assignment’s partner map with `status == 'offered'`.

**Accept:** `AcceptLogisticsOrder`:  
- `select_for_update(nowait=True)` on order and partner.  
- Requires `order.status == BROADCASTED`.  
- Requires `partner.available`.  
- Sets `assigned_partner`, `ACCEPTED`, `accepted_at`, partner `available=False`, deletes `LiveOrderAssignment`.  
- On lock failure, returns generic conflict.

**Fulfillment:** `UpdateOrderStatus` enforces a **strict linear** transition map:

`ACCEPTED → ARRIVED → PICKED → IN_TRANSIT → DELIVERED`

- **PICKED** requires `pickup_otp`.  
- **DELIVERED** requires `delivery_otp`.  
- Timestamps set for `ARRIVED`, `PICKED`, `DELIVERED`.  
- On **DELIVERED:** partner `available=True`, cash-on-hand update for cash mode, `PartnerPayout` created, wallet **credited**.

**Cancel:** `CancelOrderView` allows cancel in `PENDING`, `BROADCASTED`, or `ACCEPTED`; sets `CANCELLED`, frees `assigned_partner.available` if assigned.

### 6.2 Scheduled booking (not implemented — design guidance)

To support **pickup windows / deferred dispatch**, you would typically add:

- Fields on `LogisticsOrder`: e.g. `scheduled_pickup_start`, `scheduled_pickup_end`, `timezone`, `dispatch_status`.
- A **scheduler:** Celery beat or a queue worker that at `T - X minutes` transitions eligible orders from `SCHEDULED` → runs `find_nearby_agents` and broadcast.
- **Matching constraints:** exclude partners not working that window; optionally pre-assign vs broadcast.

### 6.3 Sequence diagram (on-demand)

```mermaid
sequenceDiagram
    participant U as Customer API
    participant API as CreateLogisticsOrder
    participant ME as find_nearby_agents
    participant DB as Database
    participant NS as notification_service
    participant P as Partner app

    U->>API: POST orders/create
    API->>DB: INSERT LogisticsOrder PENDING
    API->>ME: find_nearby_agents
    ME->>DB: Query online+available+approved+vehicle
    alt partners found
        API->>DB: INSERT LiveOrderAssignment, UPDATE BROADCASTED
        API->>NS: notify_agents_new_order (placeholder)
    else no partners
        API->>DB: order stays PENDING
    end
    P->>API: GET available-orders
    P->>API: POST accept
    API->>DB: ACCEPTED, partner unavailable, delete LiveOrderAssignment
```

---

## 7. Edge cases and operational behaviour

### 7.1 Schema / code consistency (`LiveOrderAssignment`)

- The **model** defines a JSON field named **`driver`** (`delivery_partner/models.py`).
- **Views and serializers** use **`offered_partners`**.

This is a **defect** until aligned: migrate the model to `offered_partners` or update all code to use `driver`.

### 7.2 Broadcast expiry

- `expires_at` is stored and **`AvailableOrdersView`** filters `expires_at > now`.
- There is **no background job** in-repo to move `BROADCASTED` orders to another state, delete stale assignments, or notify the customer.

**Edge case:** Order can remain **`BROADCASTED`** after expiry; partners stop seeing it, but status/history may not reflect “no riders accepted.”

### 7.3 No agents in radius

- Order stays **`PENDING`**; no `LiveOrderAssignment`; no notification.
- **Gap:** no retry with larger radius, no queue, no automated user messaging beyond client interpretation of status.

### 7.4 Race conditions on accept

- `select_for_update(nowait=True)` reduces double-accept; second partner gets **409** with a generic message.
- **Gap:** Other offered partners are not explicitly marked “lost” in JSON; assignment row is deleted on success only for the winner.

### 7.5 Partner eligibility

- Must be **`approved_by_admin`** to go **online** (`PartnerOnlineStatusView`).
- **`AvailableOrdersView`** returns **empty list** if not approved or not online.

### 7.6 Location staleness

- Matching uses **DB** `current_lat`/`current_lng`.  
- **Redis** mirror is updated on location POST for tracking display.  
- **Edge case:** If Redis and DB diverge, **matching** follows DB, **tracking** may follow Redis until next POST.

### 7.7 Cancellation after broadcast, before accept

- Allowed; no explicit cleanup of push notifications (placeholders anyway).

### 7.8 Signals (`delivery_partner/signals.py`)

Post-save handlers reference **`LogisticsOrder.Status`**-style enums; the model uses **`OrderStatus`** as a separate choices class. Signals may be **misaligned / non-functional** until refactored. Watch for **duplicate wallet/payout** logic if both signals and `UpdateOrderStatus` run on delivery.

### 7.9 Duplicate imports / app label

`notification_service` and `matching_engine` import `LogisticsPartner` from `logistics.models`; ensure this matches the deployed Django app configuration.

---

## 8. Celery, email, and WebSockets

### 8.1 Celery

**Not present** in the project source (no worker app, no `@shared_task` in application code).

**Typical uses:**

- Expire broadcasts and transition order state.
- Retry matching / widen radius.
- Async push/email/SMS dispatch.
- Scheduled bookings (§6.2).
- Payout / webhook reconciliation.

### 8.2 Email notifications

**Current:** No order lifecycle emails. Account email OTP is TODO in `accounts/views.py`.

**Typical implementation:** Django `send_mail` / Anymail + templates; optionally triggered via Celery.

### 8.3 WebSockets

**Not implemented** (no Django Channels consumers/routing in application code).

**Typical design:** Channels + Redis layer; groups `partner_{id}`, `order_{id}`; events for offers, expiry, acceptance, optional live location.

**Current client pattern:** Poll `partner/available-orders/` and `orders/<id>/tracking/`.

---

## 9. Suggested Confluence page outline

1. Overview — stack, apps, URLs.  
2. Domain model — ER-style description of §3.  
3. API reference — link to `api/urls.py` + `accounts/urls.py`.  
4. Matching algorithm — from `find_nearby_agents`.  
5. Order state machine — statuses and legal transitions.  
6. Notifications and comms — actual vs planned.  
7. Real-time — Redis keys; polling vs future WebSockets.  
8. Background jobs — Celery roadmap + broadcast expiry.  
9. Scheduled bookings — gap + proposed fields/jobs.  
10. Known issues — `LiveOrderAssignment` field drift, `logistics` imports, signals, `REDIS_CONN`, duplicate payout risk.

---

## 10. File reference (source of truth)

| Topic | Primary files |
|-------|----------------|
| Logistics API | `api/views.py`, `api/urls.py`, `api/serializers.py` |
| Models | `delivery_partner/models.py` |
| Matching | `delivery_partner/services/matching_engine.py` |
| Notifications | `delivery_partner/services/notification_service.py` |
| Tracking | `delivery_partner/services/tracking_service.py` |
| Accounts | `accounts/models.py`, `accounts/views.py`, `accounts/viewsets.py`, `accounts/urls.py` |
| Project URLs | `india_delivery_partner/urls.py` |
| Settings | `india_delivery_partner/settings.py` |

---

*Document generated to reflect the repository state at authoring time; re-verify after refactors.*
