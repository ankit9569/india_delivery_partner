# India Delivery Partner Platform
# Complete System PRD - End-to-End Flow

## Table of Contents
1. [System Overview](#1-system-overview)
2. [Architecture & App Relationships](#2-architecture--app-relationships)
3. [Data Model Relationships](#3-data-model-relationships)
4. [Complete User Journeys](#4-complete-user-journeys)
5. [Order Lifecycle](#5-order-lifecycle)
6. [Payment & Wallet System](#6-payment--wallet-system)
7. [Real-time Features](#7-real-time-features)
8. [API Endpoint Map](#8-api-endpoint-map)
9. [Edge Cases & Error Handling](#9-edge-cases--error-handling)

---

## 1. System Overview

### 1.1 Platform Description
India Delivery Partner is a logistics platform connecting customers who need to send packages with delivery partners who fulfill those deliveries. Think of it as an "Uber for package delivery."

### 1.2 Core Apps

| App | Purpose | Key Models |
|-----|---------|------------|
| **accounts** | User authentication, profiles, addresses | User, Address, OTPVerification, Policy |
| **delivery_partner** | Logistics operations, orders, partners | LogisticsPartner, LogisticsOrder, Wallet, Payout |
| **api** | REST API endpoints | Views, Serializers |

### 1.3 User Roles

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              USER TYPES                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌───────────────┐    ┌───────────────┐    ┌───────────────┐               │
│  │               │    │               │    │               │               │
│  │   CUSTOMER    │    │   DELIVERY    │    │    VENDOR     │               │
│  │               │    │   PARTNER     │    │               │               │
│  │  Places orders│    │  Delivers     │    │  Ships bulk   │               │
│  │  Tracks them  │    │  packages     │    │  packages     │               │
│  │               │    │  Earns money  │    │               │               │
│  └───────────────┘    └───────────────┘    └───────────────┘               │
│         │                    │                    │                         │
│         │                    │                    │                         │
│         └────────────────────┼────────────────────┘                         │
│                              │                                              │
│                              ▼                                              │
│                    ┌───────────────┐                                        │
│                    │               │                                        │
│                    │  accounts.User│                                        │
│                    │               │                                        │
│                    │ is_customer   │                                        │
│                    │ is_delivery_  │                                        │
│                    │   partner     │                                        │
│                    │ is_vendor     │                                        │
│                    │               │                                        │
│                    └───────────────┘                                        │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Architecture & App Relationships

### 2.1 App Dependencies

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         APP DEPENDENCY DIAGRAM                               │
└─────────────────────────────────────────────────────────────────────────────┘

                    ┌─────────────────────────────────┐
                    │                                 │
                    │      Django Framework           │
                    │  (Auth, ORM, Admin, REST)       │
                    │                                 │
                    └─────────────────┬───────────────┘
                                      │
                    ┌─────────────────┴───────────────┐
                    │                                 │
                    │         ACCOUNTS APP            │
                    │                                 │
                    │  ┌───────────────────────────┐  │
                    │  │ Provides:                 │  │
                    │  │ • User Model (AUTH_USER)  │  │
                    │  │ • TimestampedModel        │  │
                    │  │ • ActiveStatusModel       │  │
                    │  │ • AddressModel            │  │
                    │  │ • Address                 │  │
                    │  │ • OTPVerification         │  │
                    │  │ • Policy                  │  │
                    │  └───────────────────────────┘  │
                    │                                 │
                    └─────────────────┬───────────────┘
                                      │
                                      │ imports
                                      │ settings.AUTH_USER_MODEL
                                      │ TimestampedModel
                                      │ ActiveStatusModel
                                      │
                    ┌─────────────────▼───────────────┐
                    │                                 │
                    │      DELIVERY_PARTNER APP       │
                    │                                 │
                    │  ┌───────────────────────────┐  │
                    │  │ Provides:                 │  │
                    │  │ • LogisticsPartner        │  │
                    │  │ • LogisticsOrder          │  │
                    │  │ • LiveOrderAssignment     │  │
                    │  │ • PartnerWallet           │  │
                    │  │ • PartnerPayout           │  │
                    │  │ • FareSettings            │  │
                    │  │ • OrderStatusHistory      │  │
                    │  └───────────────────────────┘  │
                    │                                 │
                    └─────────────────┬───────────────┘
                                      │
                                      │ imports from both
                                      │
                    ┌─────────────────▼───────────────┐
                    │                                 │
                    │            API APP              │
                    │                                 │
                    │  ┌───────────────────────────┐  │
                    │  │ Provides:                 │  │
                    │  │ • REST API Views          │  │
                    │  │ • Serializers             │  │
                    │  │ • ViewSets                │  │
                    │  │ • URL routing             │  │
                    │  └───────────────────────────┘  │
                    │                                 │
                    └─────────────────────────────────┘
```

### 2.2 Model Inheritance

```python
# delivery_partner/models.py imports from accounts

from accounts.models import TimestampedModel, ActiveStatusModel

class LogisticsPartner(TimestampedModel, ActiveStatusModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, ...)
    # Inherits: created_at, updated_at, active
    
class LogisticsOrder(TimestampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, ...)
    # Inherits: created_at, updated_at
```

### 2.3 Settings Configuration

```python
# settings.py

INSTALLED_APPS = [
    # Django
    'django.contrib.admin',
    'django.contrib.auth',
    # Third-party
    'rest_framework',
    'rest_framework.authtoken',
    # Local apps (ORDER MATTERS!)
    'accounts',           # Must be first (provides User model)
    'delivery_partner',   # Depends on accounts
    'api',                # Depends on both
]

# Custom User Model
AUTH_USER_MODEL = 'accounts.User'
```

---

## 3. Data Model Relationships

### 3.1 Complete Entity Relationship Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     ENTITY RELATIONSHIP DIAGRAM                              │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────┐          ┌─────────────────┐          ┌─────────────────┐
│                 │          │                 │          │                 │
│  OTPVerification│          │      User       │          │    Address      │
│                 │          │   (accounts)    │          │   (accounts)    │
│ mobile          │          │                 │          │                 │
│ otp             │          │ email        ◄──┼──────────┼─► user (FK)     │
│ purpose         │          │ mobile          │          │ address_line_1  │
│ is_verified     │          │ first_name      │   1:N    │ city            │
│ expires_at      │          │ is_customer     │          │ pincode         │
│                 │          │ is_delivery_    │          │ is_default      │
└─────────────────┘          │   partner       │          │                 │
                             │ referral_code   │          └─────────────────┘
                             │                 │
                             └────────┬────────┘
                                      │
              ┌───────────────────────┼───────────────────────┐
              │                       │                       │
              │ 1:1                   │ 1:N                   │ 1:N
              ▼                       ▼                       ▼
┌─────────────────────┐    ┌─────────────────────┐    ┌─────────────────┐
│                     │    │                     │    │                 │
│  LogisticsPartner   │    │   LogisticsOrder    │    │   (referred_by) │
│  (delivery_partner) │    │  (delivery_partner) │    │   Self-ref      │
│                     │    │                     │    │                 │
│ user (FK) ──────────┼────│ user (FK)           │    └─────────────────┘
│ vehicle_type        │    │ pickup_address      │
│ kyc_status          │    │ drop_address        │
│ online              │    │ package_type        │
│ available           │    │ status              │
│ approved_by_admin   │    │ total_amount        │
│ current_lat/lng     │    │ pickup_otp          │
│ commission_rate     │    │ delivery_otp        │
│ cash_in_hand        │    │                     │
│                     │    │ assigned_partner ───┼──┐
└──────────┬──────────┘    └──────────┬──────────┘  │
           │                          │             │
           │ 1:1                      │ 1:N         │ N:1
           ▼                          ▼             │
┌─────────────────────┐    ┌─────────────────────┐  │
│                     │    │                     │  │
│   PartnerWallet     │    │ OrderStatusHistory  │  │
│                     │    │                     │  │
│ partner (FK)        │    │ order (FK)          │  │
│ balance             │    │ from_status         │  │
│ total_earnings      │    │ to_status           │  │
│ total_withdrawn     │    │ changed_by          │  │
│                     │    │ lat/lng             │  │
└──────────┬──────────┘    └─────────────────────┘  │
           │                                        │
           │ 1:N                                    │
           ▼                                        │
┌─────────────────────┐    ┌─────────────────────┐  │
│                     │    │                     │  │
│ WalletTransaction   │    │ LiveOrderAssignment │  │
│                     │    │                     │  │
│ wallet (FK)         │    │ order (1:1)         │  │
│ transaction_type    │    │ expires_at          │  │
│ amount              │    │ offered_partners    │  │
│ description         │    │ accepted_by (FK) ───┼──┘
│ order (FK)          │    │                     │
│ balance_after       │    └─────────────────────┘
│                     │
└─────────────────────┘    ┌─────────────────────┐
                           │                     │
┌─────────────────────┐    │    PartnerPayout    │
│                     │    │                     │
│  PartnerWorkingHour │    │ partner (FK)        │
│                     │    │ order (FK)          │
│ partner (FK)        │    │ amount              │
│ started_at          │    │ commission_deducted │
│ ended_at            │    │ net_amount          │
│ duration            │    │ status              │
│                     │    │ razorpay_payout_id  │
└─────────────────────┘    │                     │
                           └─────────────────────┘

┌─────────────────────┐    ┌─────────────────────┐
│                     │    │                     │
│   FareSettings      │    │   IndianPinCode     │
│                     │    │     (accounts)      │
│ vehicle_type        │    │                     │
│ base_fare           │    │ pincode             │
│ per_km_charge       │    │ place_name          │
│ gst_percentage      │    │ district            │
│ platform_fee_%      │    │ state               │
│                     │    │                     │
└─────────────────────┘    └─────────────────────┘
```

### 3.2 Key Relationships Summary

| Relationship | From | To | Type | Description |
|--------------|------|-----|------|-------------|
| User → LogisticsPartner | accounts.User | LogisticsPartner | 1:1 | User becomes delivery partner |
| User → LogisticsOrder | accounts.User | LogisticsOrder | 1:N | Customer places orders |
| User → Address | accounts.User | Address | 1:N | User has multiple addresses |
| LogisticsPartner → LogisticsOrder | LogisticsPartner | LogisticsOrder | 1:N | Partner assigned to orders |
| LogisticsPartner → PartnerWallet | LogisticsPartner | PartnerWallet | 1:1 | Partner has one wallet |
| LogisticsOrder → OrderStatusHistory | LogisticsOrder | OrderStatusHistory | 1:N | Order status tracking |
| LogisticsOrder → LiveOrderAssignment | LogisticsOrder | LiveOrderAssignment | 1:1 | Real-time assignment |

---

## 4. Complete User Journeys

### 4.1 Customer Journey - Place an Order

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    CUSTOMER JOURNEY: PLACE ORDER                             │
└─────────────────────────────────────────────────────────────────────────────┘

STEP 1: AUTHENTICATION
══════════════════════

    Customer App                                    Server
         │                                            │
         │ POST /api/accounts/auth/send-otp/          │
         │ { mobile: "9876543210" }                   │
         │───────────────────────────────────────────>│
         │                                            │
         │                                            │ 1. Generate 6-digit OTP
         │                                            │ 2. Save to OTPVerification
         │                                            │ 3. Send SMS (TODO)
         │                                            │
         │ { message: "OTP sent", otp: "123456" }     │
         │<───────────────────────────────────────────│
         │                                            │
         │ POST /api/accounts/auth/verify-otp/        │
         │ { mobile: "9876543210", otp: "123456" }    │
         │───────────────────────────────────────────>│
         │                                            │
         │                                            │ 1. Verify OTP
         │                                            │ 2. Get/Create User
         │                                            │ 3. Set is_customer=True
         │                                            │ 4. Generate Token
         │                                            │
         │ { token: "abc123", user: {...} }           │
         │<───────────────────────────────────────────│


STEP 2: SET UP ADDRESS (if needed)
══════════════════════════════════

         │                                            │
         │ POST /api/accounts/addresses/              │
         │ Authorization: Token abc123                │
         │ { address_line_1: "123 Main St", ... }     │
         │───────────────────────────────────────────>│
         │                                            │
         │                                            │ 1. Validate address
         │                                            │ 2. Save Address
         │                                            │ 3. Set as default
         │                                            │
         │ { id: 15, full_address: "..." }            │
         │<───────────────────────────────────────────│


STEP 3: GET FARE ESTIMATE
═════════════════════════

         │                                            │
         │ POST /api/fare-estimate/                   │
         │ {                                          │
         │   pickup_lat: 19.07, pickup_lng: 72.87,    │
         │   drop_lat: 19.12, drop_lng: 72.91,        │
         │   vehicle_type: "bike",                    │
         │   package_weight: 2.5                      │
         │ }                                          │
         │───────────────────────────────────────────>│
         │                                            │
         │                                            │ 1. Calculate distance
         │                                            │ 2. Get FareSettings
         │                                            │ 3. Calculate fare
         │                                            │
         │ {                                          │
         │   distance_km: 5.2,                        │
         │   base_fare: 30,                           │
         │   distance_fare: 52,                       │
         │   gst: 14.76,                              │
         │   total_amount: 96.76                      │
         │ }                                          │
         │<───────────────────────────────────────────│


STEP 4: CREATE ORDER
════════════════════

         │                                            │
         │ POST /api/orders/create/                   │
         │ {                                          │
         │   pickup_address: {...},                   │
         │   pickup_lat: 19.07, pickup_lng: 72.87,    │
         │   pickup_contact_name: "John",             │
         │   pickup_contact_phone: "9876543210",      │
         │   drop_address: {...},                     │
         │   drop_lat: 19.12, drop_lng: 72.91,        │
         │   drop_contact_name: "Jane",               │
         │   drop_contact_phone: "9123456780",        │
         │   package_type: "Document",                │
         │   package_weight: 0.5,                     │
         │   vehicle_type: "bike",                    │
         │   payment_mode: "cash"                     │
         │ }                                          │
         │───────────────────────────────────────────>│
         │                                            │
         │                                            │ 1. Calculate fare
         │                                            │ 2. Create LogisticsOrder
         │                                            │ 3. Generate OTPs
         │                                            │ 4. Find nearby partners
         │                                            │ 5. Create LiveOrderAssignment
         │                                            │ 6. Broadcast to partners
         │                                            │ 7. Set status=BROADCASTED
         │                                            │
         │ {                                          │
         │   order_number: "LOG20240115123456ABCD",   │
         │   status: "BROADCASTED",                   │
         │   pickup_otp: "1234",                      │
         │   delivery_otp: "5678",                    │
         │   total_amount: 96.76                      │
         │ }                                          │
         │<───────────────────────────────────────────│


STEP 5: TRACK ORDER
═══════════════════

         │                                            │
         │ GET /api/orders/{id}/tracking/             │
         │───────────────────────────────────────────>│
         │                                            │
         │ {                                          │
         │   order: {...},                            │
         │   partner_location: {lat, lng},            │
         │   status_history: [...]                    │
         │ }                                          │
         │<───────────────────────────────────────────│
```

### 4.2 Delivery Partner Journey - Complete an Order

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                 DELIVERY PARTNER JOURNEY: COMPLETE ORDER                     │
└─────────────────────────────────────────────────────────────────────────────┘

STEP 1: REGISTRATION & KYC
══════════════════════════

    Partner App                                     Server
         │                                            │
         │ 1. Login via OTP (same as customer)        │
         │───────────────────────────────────────────>│
         │                                            │
         │ POST /api/auth/register-partner/           │
         │ {                                          │
         │   vehicle_type: "bike",                    │
         │   vehicle_number: "MH01AB1234",            │
         │   aadhar_number: "123456789012",           │
         │   pan_number: "ABCDE1234F",                │
         │   licence_number: "DL12345",               │
         │   licence_image: <file>,                   │
         │   aadhar_image: <file>,                    │
         │   bank_account_number: "123456789",        │
         │   bank_ifsc_code: "HDFC0001234"            │
         │ }                                          │
         │───────────────────────────────────────────>│
         │                                            │
         │                                            │ 1. Create LogisticsPartner
         │                                            │ 2. Set kyc_status=SUBMITTED
         │                                            │ 3. Create PartnerWallet
         │                                            │ 4. Set user.is_delivery_partner=True
         │                                            │
         │ { partner: {...}, kyc_status: "submitted" }│
         │<───────────────────────────────────────────│
         │                                            │
         │         ═══ ADMIN APPROVES KYC ═══         │
         │                                            │
         │ (Admin sets approved_by_admin=True)        │
         │                                            │


STEP 2: GO ONLINE
═════════════════

         │                                            │
         │ POST /api/partner/online-status/           │
         │ { online: true }                           │
         │───────────────────────────────────────────>│
         │                                            │
         │                                            │ 1. Check approved_by_admin
         │                                            │ 2. Set partner.online=True
         │                                            │ 3. Create PartnerWorkingHour
         │                                            │
         │ { online: true, available: true }          │
         │<───────────────────────────────────────────│


STEP 3: UPDATE LOCATION (Continuous)
════════════════════════════════════

         │                                            │
         │ POST /api/partner/location/                │
         │ { lat: 19.0760, lng: 72.8777 }             │
         │───────────────────────────────────────────>│
         │                                            │
         │                                            │ 1. Update current_lat/lng
         │                                            │ 2. Store in Redis (tracking)
         │                                            │
         │ { message: "Location updated" }            │
         │<───────────────────────────────────────────│


STEP 4: RECEIVE ORDER (Push Notification)
═════════════════════════════════════════

         │                                            │
         │ <── Push: "New order nearby! ₹96.76" ──────│
         │                                            │
         │ GET /api/partner/available-orders/         │
         │───────────────────────────────────────────>│
         │                                            │
         │ [                                          │
         │   {                                        │
         │     order: {...},                          │
         │     distance_km: 1.2,                      │
         │     expires_at: "2024-01-15T10:35:00Z"     │
         │   }                                        │
         │ ]                                          │
         │<───────────────────────────────────────────│


STEP 5: ACCEPT ORDER
════════════════════

         │                                            │
         │ POST /api/partner/orders/{id}/accept/      │
         │───────────────────────────────────────────>│
         │                                            │
         │                                            │ 1. Lock order (SELECT FOR UPDATE)
         │                                            │ 2. Check status=BROADCASTED
         │                                            │ 3. Set assigned_partner
         │                                            │ 4. Set status=ACCEPTED
         │                                            │ 5. Set partner.available=False
         │                                            │ 6. Delete LiveOrderAssignment
         │                                            │ 7. Create OrderStatusHistory
         │                                            │
         │ { order_number: "...", status: "ACCEPTED" }│
         │<───────────────────────────────────────────│


STEP 6: ARRIVE AT PICKUP
════════════════════════

         │                                            │
         │ POST /api/partner/orders/{id}/status/      │
         │ { status: "ARRIVED", lat: 19.07, lng: 72.87}│
         │───────────────────────────────────────────>│
         │                                            │
         │                                            │ 1. Validate transition
         │                                            │ 2. Set status=ARRIVED
         │                                            │ 3. Set arrived_at timestamp
         │                                            │ 4. Create OrderStatusHistory
         │                                            │
         │ { status: "ARRIVED" }                      │
         │<───────────────────────────────────────────│


STEP 7: PICK UP PACKAGE (Verify OTP)
════════════════════════════════════

         │                                            │
         │ POST /api/partner/orders/{id}/status/      │
         │ { status: "PICKED", otp: "1234" }          │  ◄── pickup_otp from sender
         │───────────────────────────────────────────>│
         │                                            │
         │                                            │ 1. Validate OTP matches
         │                                            │ 2. Set status=PICKED
         │                                            │ 3. Set picked_at timestamp
         │                                            │
         │ { status: "PICKED" }                       │
         │<───────────────────────────────────────────│


STEP 8: IN TRANSIT
══════════════════

         │                                            │
         │ POST /api/partner/orders/{id}/status/      │
         │ { status: "IN_TRANSIT" }                   │
         │───────────────────────────────────────────>│
         │                                            │
         │ { status: "IN_TRANSIT" }                   │
         │<───────────────────────────────────────────│


STEP 9: DELIVER PACKAGE (Verify OTP)
════════════════════════════════════

         │                                            │
         │ POST /api/partner/orders/{id}/status/      │
         │ { status: "DELIVERED", otp: "5678" }       │  ◄── delivery_otp from receiver
         │───────────────────────────────────────────>│
         │                                            │
         │                                            │ 1. Validate OTP matches
         │                                            │ 2. Set status=DELIVERED
         │                                            │ 3. Set delivered_at timestamp
         │                                            │ 4. Set partner.available=True
         │                                            │ 5. If COD: add to cash_in_hand
         │                                            │ 6. Calculate commission
         │                                            │ 7. Create PartnerPayout
         │                                            │ 8. Credit to PartnerWallet
         │                                            │
         │ { status: "DELIVERED", earnings: 86.76 }   │
         │<───────────────────────────────────────────│


STEP 10: GO OFFLINE (End of Day)
════════════════════════════════

         │                                            │
         │ POST /api/partner/online-status/           │
         │ { online: false }                          │
         │───────────────────────────────────────────>│
         │                                            │
         │                                            │ 1. Set partner.online=False
         │                                            │ 2. End PartnerWorkingHour
         │                                            │ 3. Calculate duration
         │                                            │
         │ { online: false, session_duration: "8:30" }│
         │<───────────────────────────────────────────│
```

---

## 5. Order Lifecycle

### 5.1 Order State Machine

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         ORDER STATE MACHINE                                  │
└─────────────────────────────────────────────────────────────────────────────┘

                              Customer creates order
                                       │
                                       ▼
                              ┌────────────────┐
                              │                │
                              │    PENDING     │
                              │                │
                              └───────┬────────┘
                                      │
                     Partners found?  │
                ┌─────────────────────┼─────────────────────┐
                │ YES                 │                     │ NO
                ▼                     │                     ▼
       ┌────────────────┐             │            ┌────────────────┐
       │                │             │            │                │
       │  BROADCASTED   │─────────────┼───────────>│   CANCELLED    │
       │                │  5 min      │  No        │  (by system)   │
       └───────┬────────┘  timeout    │  accepts   │                │
               │                      │            └────────────────┘
               │ Partner accepts      │
               ▼                      │
       ┌────────────────┐             │
       │                │             │
       │   ACCEPTED     │─────────────┤
       │                │             │
       └───────┬────────┘             │
               │                      │
               │ Partner arrives      │
               ▼                      │
       ┌────────────────┐             │            ┌────────────────┐
       │                │             │            │                │
       │    ARRIVED     │─────────────┼───────────>│   CANCELLED    │
       │ (at pickup)    │             │  User/     │                │
       └───────┬────────┘             │  Partner   └────────────────┘
               │                      │  cancels
               │ Pickup OTP verified  │
               ▼                      │
       ┌────────────────┐             │
       │                │             │
       │    PICKED      │             │
       │                │             │
       └───────┬────────┘             │
               │                      │
               │ Starts driving       │
               ▼                      │
       ┌────────────────┐             │
       │                │             │
       │   IN_TRANSIT   │             │
       │                │             │
       └───────┬────────┘             │
               │                      │
               │ Delivery OTP verified│
               ▼                      │
       ┌────────────────┐             │
       │                │             │
       │   DELIVERED    │             │
       │   (COMPLETE)   │             │
       │                │             │
       └────────────────┘             │
```

### 5.2 Valid Status Transitions

| From Status | To Status | Triggered By | Requires |
|-------------|-----------|--------------|----------|
| PENDING | BROADCASTED | System | Partners found |
| PENDING | CANCELLED | User | Reason |
| BROADCASTED | ACCEPTED | Partner | Partner available |
| BROADCASTED | CANCELLED | User/System | Reason/Timeout |
| ACCEPTED | ARRIVED | Partner | Location |
| ACCEPTED | CANCELLED | User/Partner | Reason |
| ARRIVED | PICKED | Partner | Pickup OTP |
| PICKED | IN_TRANSIT | Partner | - |
| IN_TRANSIT | DELIVERED | Partner | Delivery OTP |

---

## 6. Payment & Wallet System

### 6.1 Payment Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           PAYMENT FLOW                                       │
└─────────────────────────────────────────────────────────────────────────────┘

                        ORDER CREATED
                             │
            ┌────────────────┼────────────────┐
            │                │                │
            ▼                ▼                ▼
    ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
    │    CASH     │  │   ONLINE    │  │   WALLET    │
    │   (COD)     │  │  (Prepaid)  │  │  (Future)   │
    └──────┬──────┘  └──────┬──────┘  └──────┬──────┘
           │                │                │
           │                │                │
           ▼                ▼                ▼
    ┌─────────────────────────────────────────────┐
    │                                             │
    │              ORDER DELIVERED                │
    │                                             │
    └─────────────────────┬───────────────────────┘
                          │
           ┌──────────────┼──────────────┐
           │              │              │
           ▼              ▼              ▼
    ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
    │ COD:        │ │ Online:     │ │ Wallet:     │
    │ Partner     │ │ Already     │ │ Already     │
    │ collects    │ │ paid        │ │ deducted    │
    │ cash        │ │             │ │             │
    └──────┬──────┘ └──────┬──────┘ └──────┬──────┘
           │               │               │
           └───────────────┼───────────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │                        │
              │  CALCULATE EARNINGS    │
              │                        │
              │  Fare: ₹100            │
              │  Commission (10%): ₹10 │
              │  ─────────────────     │
              │  Net Earnings: ₹90     │
              │                        │
              └───────────┬────────────┘
                          │
                          ▼
              ┌────────────────────────┐
              │                        │
              │  CREATE PartnerPayout  │
              │                        │
              │  amount: 100           │
              │  commission: 10        │
              │  net_amount: 90        │
              │  status: PENDING       │
              │                        │
              └───────────┬────────────┘
                          │
                          ▼
              ┌────────────────────────┐
              │                        │
              │  CREDIT PartnerWallet  │
              │                        │
              │  balance += 90         │
              │  total_earnings += 90  │
              │                        │
              │  Create Transaction    │
              │  type: CREDIT          │
              │  amount: 90            │
              │                        │
              └────────────────────────┘
```

### 6.2 Wallet Operations

```python
# Credit wallet (after delivery)
wallet.credit(
    amount=Decimal('90.00'),
    description='Order #LOG123 earnings',
    order=order
)

# Debit wallet (future: withdrawal)
wallet.debit(
    amount=Decimal('500.00'),
    description='Withdrawal to bank',
    order=None
)
```

### 6.3 Commission Calculation

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       COMMISSION CALCULATION                                 │
└─────────────────────────────────────────────────────────────────────────────┘

Order Total Breakdown:
─────────────────────
  Base Fare:        ₹30.00
  Distance Fare:    ₹52.00  (5.2 km × ₹10/km)
  ─────────────────────────
  Subtotal:         ₹82.00
  Platform Fee (5%): ₹4.10
  GST (18%):        ₹14.76
  ─────────────────────────
  Total (Customer): ₹100.86

Partner Earnings:
─────────────────
  Fare:             ₹82.00
  Commission (10%): -₹8.20
  ─────────────────────────
  Net Earnings:     ₹73.80

Platform Revenue:
─────────────────
  Platform Fee:     ₹4.10
  Commission:       ₹8.20
  ─────────────────────────
  Total:            ₹12.30
```

---

## 7. Real-time Features

### 7.1 Order Broadcast System

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       ORDER BROADCAST SYSTEM                                 │
└─────────────────────────────────────────────────────────────────────────────┘

                         NEW ORDER CREATED
                               │
                               ▼
                    ┌─────────────────────┐
                    │                     │
                    │  find_nearby_agents │
                    │  (radius: 5km)      │
                    │                     │
                    └──────────┬──────────┘
                               │
                               ▼
            ┌──────────────────────────────────────┐
            │                                      │
            │    Calculate distance for each       │
            │    online + available partner        │
            │                                      │
            │    Sort by distance (nearest first)  │
            │                                      │
            └──────────────────┬───────────────────┘
                               │
                               ▼
            ┌──────────────────────────────────────┐
            │                                      │
            │     Create LiveOrderAssignment       │
            │                                      │
            │     offered_partners: {              │
            │       "partner_1": {                 │
            │         status: "offered",           │
            │         distance: 1.2,               │
            │         offered_at: "..."            │
            │       },                             │
            │       "partner_2": {...}             │
            │     }                                │
            │                                      │
            │     expires_at: now + 5 minutes      │
            │                                      │
            └──────────────────┬───────────────────┘
                               │
                               ▼
            ┌──────────────────────────────────────┐
            │                                      │
            │     notify_agents_new_order          │
            │     (Push notification to all)       │
            │                                      │
            │     "New order nearby!"              │
            │     "₹100.86 | 5.2 km"               │
            │     "Document delivery"              │
            │                                      │
            └──────────────────────────────────────┘
                               │
                    ┌──────────┼──────────┐
                    │          │          │
                    ▼          ▼          ▼
              Partner 1   Partner 2   Partner 3
              (1.2 km)    (2.1 km)    (3.5 km)
                    │          │          │
                    │          │          │
           ┌────────┴──────────┴──────────┘
           │
           │ First partner to accept wins
           │ (Race condition handled with SELECT FOR UPDATE)
           │
           ▼
    ┌─────────────────┐
    │                 │
    │ Partner 2 wins! │
    │ (was faster)    │
    │                 │
    └─────────────────┘
```

### 7.2 Location Tracking

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        LOCATION TRACKING SYSTEM                              │
└─────────────────────────────────────────────────────────────────────────────┘

    Partner App                        Server                      Redis
         │                               │                           │
         │ POST /partner/location/       │                           │
         │ { lat: 19.07, lng: 72.87 }    │                           │
         │──────────────────────────────>│                           │
         │                               │                           │
         │                               │ partner.update_location() │
         │                               │──────────────────────────>│
         │                               │                           │
         │                               │ SET partner:123:location  │
         │                               │ { lat, lng, timestamp }   │
         │                               │──────────────────────────>│
         │                               │                           │
         │                               │                           │
         │ Customer requests tracking    │                           │
         │                               │                           │
    Customer App                         │                           │
         │                               │                           │
         │ GET /orders/{id}/tracking/    │                           │
         │──────────────────────────────>│                           │
         │                               │                           │
         │                               │ GET partner:123:location  │
         │                               │<──────────────────────────│
         │                               │                           │
         │ { partner_location: {...} }   │                           │
         │<──────────────────────────────│                           │
```

---

## 8. API Endpoint Map

### 8.1 Complete Endpoint Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         API ENDPOINT MAP                                     │
└─────────────────────────────────────────────────────────────────────────────┘

/api/
├── accounts/                          # ACCOUNTS APP
│   ├── health/                        GET     Health check
│   │
│   ├── auth/
│   │   ├── send-otp/                  POST    Send OTP
│   │   ├── verify-otp/                POST    Verify OTP & login
│   │   ├── resend-otp/                POST    Resend OTP
│   │   ├── register/                  POST    Register new user
│   │   ├── login/                     POST    Login with password
│   │   ├── logout/                    POST    Logout
│   │   ├── change-password/           POST    Change password
│   │   └── reset-password/            POST    Reset with OTP
│   │
│   ├── profile/                       GET/PATCH  User profile
│   │   ├── kyc/                       GET/POST   KYC documents
│   │   └── delete/                    POST       Delete account
│   │
│   ├── addresses/                     GET/POST   List/create addresses
│   │   ├── {id}/                      GET/PATCH/DELETE  Address detail
│   │   └── set-default/               POST       Set default
│   │
│   ├── pincode/
│   │   ├── lookup/                    GET     Lookup by pincode
│   │   └── search/                    GET     Search pincodes
│   │
│   ├── app-version/check/             POST    Check for updates
│   │
│   ├── policies/                      GET     List policies
│   │   └── {type}/                    GET     Policy by type
│   │
│   ├── referral/
│   │   ├── apply/                     POST    Apply referral code
│   │   └── stats/                     GET     Referral statistics
│   │
│   ├── contact/                       POST    Contact form
│   ├── feedback/                      POST    Submit feedback
│   │
│   └── admin/                         # ADMIN VIEWSETS
│       ├── users/                     CRUD    Manage users
│       ├── addresses/                 CRUD    Manage addresses
│       ├── pincodes/                  CRUD    Manage pincodes
│       ├── app-versions/              CRUD    Manage app versions
│       ├── policies/                  CRUD    Manage policies
│       └── otp-verifications/         READ    View OTP records
│
└── (logistics)/                       # DELIVERY_PARTNER/API APP
    │
    ├── auth/
    │   ├── send-otp/                  POST    Send OTP
    │   ├── verify-otp/                POST    Verify OTP
    │   ├── register/                  POST    Register user
    │   ├── register-partner/          POST    Register as partner
    │   └── logout/                    POST    Logout
    │
    ├── partner/                       # PARTNER APP ENDPOINTS
    │   ├── profile/                   GET/PATCH  Partner profile
    │   ├── kyc/                       POST       Submit KYC
    │   ├── location/                  POST       Update location
    │   ├── online-status/             POST       Toggle online
    │   │
    │   ├── available-orders/          GET     Orders to accept
    │   ├── orders/                    GET     My assigned orders
    │   │   ├── {id}/accept/           POST    Accept order
    │   │   └── {id}/status/           POST    Update status
    │   │
    │   ├── wallet/                    GET     Wallet details
    │   ├── earnings/                  GET     Earnings summary
    │   └── payouts/                   GET     Payout history
    │
    ├── fare-estimate/                 POST    Get fare estimate
    │
    ├── orders/                        # CUSTOMER ENDPOINTS
    │   ├── (list)                     GET     My orders
    │   ├── create/                    POST    Create order
    │   ├── {id}/                      GET     Order detail
    │   ├── {id}/cancel/               POST    Cancel order
    │   └── {id}/tracking/             GET     Track order
    │
    └── admin/                         # ADMIN VIEWSETS
        ├── partners/                  CRUD    Manage partners
        ├── orders/                    CRUD    Manage orders
        └── fare-settings/             CRUD    Manage fares
```

### 8.2 Authentication Requirements

| Endpoint Pattern | Auth Required | Permission |
|------------------|---------------|------------|
| `/auth/*` | No | AllowAny |
| `/profile/*` | Yes | IsAuthenticated |
| `/partner/*` | Yes | IsAuthenticated + is_delivery_partner |
| `/orders/*` | Yes | IsAuthenticated |
| `/admin/*` | Yes | IsAdminUser |

---

## 9. Edge Cases & Error Handling

### 9.1 Order Edge Cases

| Scenario | Behavior |
|----------|----------|
| No partners available | Order stays PENDING, retry broadcast |
| All partners reject | Order CANCELLED after timeout (5 min) |
| Partner goes offline during delivery | Admin manual reassignment |
| Wrong pickup OTP | Returns 400, order stays ARRIVED |
| Wrong delivery OTP | Returns 400, order stays IN_TRANSIT |
| Customer cancels after pickup | Not allowed (status check) |
| Partner cancels after pickup | Admin handles refund |
| Payment fails (online) | Order not created |
| Two partners accept simultaneously | First one wins (DB lock) |

### 9.2 Partner Edge Cases

| Scenario | Behavior |
|----------|----------|
| Go online without approval | Returns 403 "Not approved" |
| Accept order while unavailable | Returns 400 "Not available" |
| Update status out of sequence | Returns 400 "Invalid transition" |
| Go offline with active order | Blocked until order complete |
| KYC rejected | Cannot go online |
| Commission > earnings | Edge case, should not happen |

### 9.3 User Edge Cases

| Scenario | Behavior |
|----------|----------|
| OTP expired | Returns 400 "OTP expired" |
| Max OTP attempts (3) | Must request new OTP |
| Resend too quickly | Returns 429 "Wait 30 seconds" |
| Delete account with active orders | Not allowed |
| Use own referral code | Returns 400 "Cannot use own code" |
| Apply referral twice | Returns 400 "Already used" |

### 9.4 Error Response Format

```json
// Validation Error (400)
{
    "field_name": ["Error message 1", "Error message 2"]
}

// Business Logic Error
{
    "error": "Human readable error message"
}

// HTTP Status Codes
200 - Success
201 - Created
400 - Bad Request / Validation Error
401 - Unauthorized (missing/invalid token)
403 - Forbidden (not allowed)
404 - Not Found
409 - Conflict (race condition)
429 - Too Many Requests
500 - Server Error
```

---

## 10. Database Indexes

### 10.1 Critical Indexes

```sql
-- accounts.User
CREATE INDEX ON accounts_user (email);
CREATE INDEX ON accounts_user (mobile);
CREATE INDEX ON accounts_user (is_customer, is_active);
CREATE INDEX ON accounts_user (is_delivery_partner, is_active);

-- accounts.Address
CREATE INDEX ON accounts_address (user_id);
CREATE INDEX ON accounts_address (is_default);

-- delivery_partner.LogisticsPartner
CREATE INDEX ON logistics_partner (online, available);
CREATE INDEX ON logistics_partner (vehicle_type);
CREATE INDEX ON logistics_partner (kyc_status);

-- delivery_partner.LogisticsOrder
CREATE INDEX ON logistics_order (status);
CREATE INDEX ON logistics_order (created_at);
CREATE INDEX ON logistics_order (user_id, status);
CREATE INDEX ON logistics_order (assigned_partner_id, status);
CREATE INDEX ON logistics_order (payment_status);
```

---

*Document Version: 1.0*
*Last Updated: April 2026*
*Platform: India Delivery Partner*
