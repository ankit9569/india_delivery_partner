# End-to-End Flow Diagrams
# India Delivery Partner Platform

## 1. Complete Order Flow (Customer + Partner)

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                    COMPLETE ORDER FLOW                                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────┘

    CUSTOMER APP                           SERVER                           PARTNER APP
         │                                    │                                   │
    ┌────┴────┐                               │                              ┌────┴────┐
    │ Login   │                               │                              │ Login   │
    │ via OTP │                               │                              │ via OTP │
    └────┬────┘                               │                              └────┬────┘
         │                                    │                                   │
         │ POST /auth/verify-otp              │                                   │
         │───────────────────────────────────>│                                   │
         │                                    │                                   │
         │ { token: "cust_token" }            │                                   │
         │<───────────────────────────────────│                                   │
         │                                    │                                   │
         │                                    │      POST /partner/online-status  │
         │                                    │<───────────────────────────────────│
         │                                    │                                   │
         │                                    │      { online: true }             │
         │                                    │───────────────────────────────────>│
         │                                    │                                   │
         │                                    │      (Partner is now online and   │
         │                                    │       waiting for orders)         │
         │                                    │                                   │
    ┌────┴────┐                               │                                   │
    │ Get fare│                               │                                   │
    │ estimate│                               │                                   │
    └────┬────┘                               │                                   │
         │                                    │                                   │
         │ POST /fare-estimate                │                                   │
         │ { pickup, drop, vehicle }          │                                   │
         │───────────────────────────────────>│                                   │
         │                                    │                                   │
         │ { distance: 5km, total: ₹97 }      │                                   │
         │<───────────────────────────────────│                                   │
         │                                    │                                   │
    ┌────┴────┐                               │                                   │
    │ Create  │                               │                                   │
    │  Order  │                               │                                   │
    └────┬────┘                               │                                   │
         │                                    │                                   │
         │ POST /orders/create                │                                   │
         │ { addresses, package, payment }    │                                   │
         │───────────────────────────────────>│                                   │
         │                                    │                                   │
         │                          ┌─────────┴─────────┐                         │
         │                          │ 1. Create Order   │                         │
         │                          │ 2. Generate OTPs  │                         │
         │                          │ 3. Find partners  │                         │
         │                          │ 4. Broadcast      │                         │
         │                          └─────────┬─────────┘                         │
         │                                    │                                   │
         │ { order_number, status: BROADCASTED }                                  │
         │<───────────────────────────────────│                                   │
         │                                    │                                   │
         │                                    │ ══════════════════════════════════│
         │                                    │ PUSH: "New order nearby! ₹97"     │
         │                                    │═══════════════════════════════════>│
         │                                    │                                   │
         │                                    │      GET /partner/available-orders│
         │                                    │<───────────────────────────────────│
         │                                    │                                   │
         │                                    │      [ { order, distance: 1.2km }]│
         │                                    │───────────────────────────────────>│
         │                                    │                                   │
         │                                    │                              ┌────┴────┐
         │                                    │                              │ Accept  │
         │                                    │                              │  Order  │
         │                                    │                              └────┬────┘
         │                                    │                                   │
         │                                    │      POST /partner/orders/1/accept│
         │                                    │<───────────────────────────────────│
         │                                    │                                   │
         │                          ┌─────────┴─────────┐                         │
         │                          │ 1. Lock order     │                         │
         │                          │ 2. Assign partner │                         │
         │                          │ 3. Status=ACCEPTED│                         │
         │                          └─────────┬─────────┘                         │
         │                                    │                                   │
         │ ═══════════════════════════════════│      { status: ACCEPTED }         │
         │ PUSH: "Partner assigned!"          │───────────────────────────────────>│
         │<═══════════════════════════════════│                                   │
         │                                    │                                   │
    ┌────┴────┐                               │                              ┌────┴────┐
    │ Track   │                               │                              │Navigate │
    │  Order  │                               │                              │to pickup│
    └────┬────┘                               │                              └────┬────┘
         │                                    │                                   │
         │ GET /orders/1/tracking             │      POST /partner/location       │
         │───────────────────────────────────>│<───────────────────────────────────│
         │                                    │      (continuous updates)         │
         │ { partner_location: {...} }        │                                   │
         │<───────────────────────────────────│                                   │
         │                                    │                                   │
         │                                    │      POST /partner/orders/1/status│
         │                                    │      { status: ARRIVED }          │
         │                                    │<───────────────────────────────────│
         │                                    │                                   │
         │ ═══════════════════════════════════│      { status: ARRIVED }          │
         │ PUSH: "Partner arrived at pickup"  │───────────────────────────────────>│
         │<═══════════════════════════════════│                                   │
         │                                    │                              ┌────┴────┐
         │                                    │                              │ Verify  │
         │                                    │                              │pickup OTP│
         │                                    │                              └────┬────┘
         │                                    │                                   │
         │    (Customer shares pickup_otp)    │      POST /partner/orders/1/status│
         │ ──────────────────────────────────────────────────────────────────────>│
         │    "OTP: 1234"                     │      { status: PICKED, otp: 1234 }│
         │                                    │<───────────────────────────────────│
         │                                    │                                   │
         │                          ┌─────────┴─────────┐                         │
         │                          │ Verify OTP=1234   │                         │
         │                          │ Status=PICKED     │                         │
         │                          └─────────┬─────────┘                         │
         │                                    │                                   │
         │ ═══════════════════════════════════│      { status: PICKED }           │
         │ PUSH: "Package picked up!"         │───────────────────────────────────>│
         │<═══════════════════════════════════│                                   │
         │                                    │                                   │
         │                                    │      POST /partner/orders/1/status│
         │                                    │      { status: IN_TRANSIT }       │
         │                                    │<───────────────────────────────────│
         │                                    │                                   │
         │ ═══════════════════════════════════│                              ┌────┴────┐
         │ PUSH: "Package on the way!"        │                              │Navigate │
         │<═══════════════════════════════════│                              │to drop  │
         │                                    │                              └────┬────┘
         │                                    │                                   │
         │                                    │      POST /partner/orders/1/status│
         │    (Receiver shares delivery_otp)  │      { status: DELIVERED,         │
         │ ──────────────────────────────────────────  otp: 5678 }                │
         │    "OTP: 5678"                     │<───────────────────────────────────│
         │                                    │                                   │
         │                          ┌─────────┴─────────┐                         │
         │                          │ 1. Verify OTP     │                         │
         │                          │ 2. Status=DELIVERED                         │
         │                          │ 3. Calculate earn │                         │
         │                          │ 4. Credit wallet  │                         │
         │                          │ 5. Free partner   │                         │
         │                          └─────────┬─────────┘                         │
         │                                    │                                   │
         │ ═══════════════════════════════════│      { status: DELIVERED,         │
         │ PUSH: "Delivered! Rate your exp."  │        earnings: ₹87 }            │
         │<═══════════════════════════════════│───────────────────────────────────>│
         │                                    │                                   │
    ┌────┴────┐                               │                              ┌────┴────┐
    │  Rate   │                               │                              │ Ready   │
    │ partner │                               │                              │for next │
    └─────────┘                               │                              └─────────┘
```

---

## 2. Partner Registration & Approval Flow

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                              PARTNER REGISTRATION & APPROVAL FLOW                                        │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────┘

    PARTNER APP                           SERVER                           ADMIN PANEL
         │                                    │                                   │
    ┌────┴────┐                               │                                   │
    │Download │                               │                                   │
    │   App   │                               │                                   │
    └────┬────┘                               │                                   │
         │                                    │                                   │
         │ POST /auth/send-otp                │                                   │
         │ { mobile: "9876543210" }           │                                   │
         │───────────────────────────────────>│                                   │
         │                                    │                                   │
         │ { otp: "123456" }                  │                                   │
         │<───────────────────────────────────│                                   │
         │                                    │                                   │
         │ POST /auth/verify-otp              │                                   │
         │───────────────────────────────────>│                                   │
         │                                    │                                   │
         │                          ┌─────────┴─────────┐                         │
         │                          │ 1. Create User    │                         │
         │                          │ 2. is_customer=T  │                         │
         │                          │ 3. Generate token │                         │
         │                          └─────────┬─────────┘                         │
         │                                    │                                   │
         │ { token, is_new_user: true }       │                                   │
         │<───────────────────────────────────│                                   │
         │                                    │                                   │
    ┌────┴────┐                               │                                   │
    │ Fill    │                               │                                   │
    │ profile │                               │                                   │
    └────┬────┘                               │                                   │
         │                                    │                                   │
         │ POST /auth/register-partner        │                                   │
         │ {                                  │                                   │
         │   vehicle_type: "bike",            │                                   │
         │   vehicle_number: "MH01AB1234",    │                                   │
         │   aadhar_number: "123456789012",   │                                   │
         │   pan_number: "ABCDE1234F",        │                                   │
         │   licence_number: "DL12345",       │                                   │
         │   licence_image: <file>,           │                                   │
         │   aadhar_image: <file>,            │                                   │
         │   bank_account: "123456789",       │                                   │
         │   bank_ifsc: "HDFC0001234"         │                                   │
         │ }                                  │                                   │
         │───────────────────────────────────>│                                   │
         │                                    │                                   │
         │                          ┌─────────┴─────────┐                         │
         │                          │ 1. Create Partner │                         │
         │                          │ 2. kyc=SUBMITTED  │                         │
         │                          │ 3. Create Wallet  │                         │
         │                          │ 4. is_delivery_   │                         │
         │                          │    partner=True   │                         │
         │                          └─────────┬─────────┘                         │
         │                                    │                                   │
         │ { kyc_status: "submitted" }        │                                   │
         │<───────────────────────────────────│                                   │
         │                                    │                                   │
    ┌────┴────┐                               │                                   │
    │ Wait    │                               │                                   │
    │ approval│                               │                              ┌────┴────┐
    └────┬────┘                               │                              │ Review  │
         │                                    │                              │documents│
         │                                    │                              └────┬────┘
         │                                    │                                   │
         │                                    │      GET /admin/partners?kyc=submitted
         │                                    │<───────────────────────────────────│
         │                                    │                                   │
         │                                    │      [ partner with documents ]   │
         │                                    │───────────────────────────────────>│
         │                                    │                                   │
         │                                    │                              ┌────┴────┐
         │                                    │                              │ Verify  │
         │                                    │                              │ Aadhar  │
         │                                    │                              │  PAN    │
         │                                    │                              │ Licence │
         │                                    │                              └────┬────┘
         │                                    │                                   │
         │                                    │      POST /admin/partners/1/approve
         │                                    │<───────────────────────────────────│
         │                                    │                                   │
         │                          ┌─────────┴─────────┐                         │
         │                          │ approved_by_admin │                         │
         │                          │     = True        │                         │
         │                          │ kyc_status =      │                         │
         │                          │     VERIFIED      │                         │
         │                          └─────────┬─────────┘                         │
         │                                    │                                   │
         │ ═══════════════════════════════════│      { message: "Approved" }      │
         │ PUSH: "Congratulations! Approved!" │───────────────────────────────────>│
         │<═══════════════════════════════════│                                   │
         │                                    │                                   │
    ┌────┴────┐                               │                                   │
    │ Can now │                               │                                   │
    │go online│                               │                                   │
    └─────────┘                               │                                   │
```

---

## 3. Wallet & Earnings Flow

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   WALLET & EARNINGS FLOW                                                 │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────┘

                              ORDER DELIVERED
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │                               │
                    │    CALCULATE EARNINGS         │
                    │                               │
                    │  Order fare:        ₹100.00   │
                    │  Commission (10%):  -₹10.00   │
                    │  ──────────────────────────   │
                    │  Net earnings:      ₹90.00    │
                    │                               │
                    └───────────────┬───────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
                    │     IF payment_mode = COD     │
                    │                               │
                    └───────────────┬───────────────┘
                                    │
              ┌─────────────────────┼─────────────────────┐
              │ YES                 │                     │ NO (Online/Wallet)
              ▼                     │                     ▼
    ┌─────────────────────┐         │         ┌─────────────────────┐
    │                     │         │         │                     │
    │  partner.cash_in_   │         │         │  No cash collected  │
    │  hand += ₹100       │         │         │                     │
    │                     │         │         │                     │
    └──────────┬──────────┘         │         └──────────┬──────────┘
               │                    │                    │
               └────────────────────┼────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │                               │
                    │    CREATE PartnerPayout       │
                    │                               │
                    │  partner: Partner #1          │
                    │  order: LOG202401151234ABCD   │
                    │  amount: ₹100.00              │
                    │  commission: ₹10.00           │
                    │  net_amount: ₹90.00           │
                    │  status: PENDING              │
                    │                               │
                    └───────────────┬───────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │                               │
                    │    CREDIT PartnerWallet       │
                    │                               │
                    │  wallet.balance += ₹90.00     │
                    │  wallet.total_earnings += ₹90 │
                    │                               │
                    └───────────────┬───────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │                               │
                    │  CREATE WalletTransaction     │
                    │                               │
                    │  type: CREDIT                 │
                    │  amount: ₹90.00               │
                    │  description: "Order #LOG...  │
                    │               earnings"       │
                    │  balance_after: ₹1,290.00     │
                    │                               │
                    └───────────────────────────────┘


WALLET VIEW (Partner App):
══════════════════════════

    ┌─────────────────────────────────────────┐
    │                                         │
    │   💰 Wallet Balance: ₹1,290.00          │
    │                                         │
    │   ─────────────────────────────────     │
    │                                         │
    │   Total Earnings:    ₹15,430.00         │
    │   Total Withdrawn:   ₹14,140.00         │
    │                                         │
    │   ─────────────────────────────────     │
    │                                         │
    │   Recent Transactions:                  │
    │                                         │
    │   ↑ ₹90.00   Order #LOG...1234  10:30  │
    │   ↑ ₹85.00   Order #LOG...5678  09:15  │
    │   ↓ ₹500.00  Withdrawal         08:00  │
    │   ↑ ₹92.00   Order #LOG...9012  Y'day  │
    │                                         │
    └─────────────────────────────────────────┘
```

---

## 4. Order Cancellation Flows

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   ORDER CANCELLATION FLOWS                                               │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────┘


SCENARIO 1: Customer cancels before acceptance
══════════════════════════════════════════════

    Status: PENDING or BROADCASTED
         │
         │ Customer: POST /orders/1/cancel
         │           { reason: "Changed my mind" }
         │
         ▼
    ┌─────────────────────────────────────────┐
    │                                         │
    │  1. Check status is cancellable         │
    │  2. Set status = CANCELLED              │
    │  3. Set cancelled_by = "user"           │
    │  4. Set cancellation_reason             │
    │  5. Delete LiveOrderAssignment          │
    │  6. Create OrderStatusHistory           │
    │                                         │
    └─────────────────────────────────────────┘
         │
         ▼
    Status: CANCELLED
    
    ✅ No charges
    ✅ No partner affected


SCENARIO 2: Customer cancels after acceptance (before pickup)
═════════════════════════════════════════════════════════════

    Status: ACCEPTED or ARRIVED
         │
         │ Customer: POST /orders/1/cancel
         │           { reason: "Found another option" }
         │
         ▼
    ┌─────────────────────────────────────────┐
    │                                         │
    │  1. Check status is cancellable         │
    │  2. Set status = CANCELLED              │
    │  3. Set cancelled_by = "user"           │
    │  4. Set cancellation_reason             │
    │  5. Set partner.available = True        │
    │  6. Create OrderStatusHistory           │
    │  7. Notify partner                      │
    │                                         │
    └─────────────────────────────────────────┘
         │
         ▼
    Status: CANCELLED
    
    ⚠️ Possible cancellation fee (future)
    ✅ Partner freed for new orders


SCENARIO 3: Cannot cancel after pickup
══════════════════════════════════════

    Status: PICKED or IN_TRANSIT
         │
         │ Customer: POST /orders/1/cancel
         │
         ▼
    ┌─────────────────────────────────────────┐
    │                                         │
    │  Return 400:                            │
    │  "Order cannot be cancelled at this     │
    │   stage"                                │
    │                                         │
    └─────────────────────────────────────────┘
         │
         ▼
    Status: UNCHANGED (PICKED/IN_TRANSIT)
    
    ❌ Must complete delivery
    📞 Contact support for issues


SCENARIO 4: System timeout (no partner accepted)
════════════════════════════════════════════════

    Status: BROADCASTED
    LiveOrderAssignment.expires_at passed
         │
         │ System: Background job
         │
         ▼
    ┌─────────────────────────────────────────┐
    │                                         │
    │  1. Check LiveOrderAssignment expired   │
    │  2. No accepted_by set                  │
    │  3. Set status = CANCELLED              │
    │  4. Set cancelled_by = "system"         │
    │  5. Set reason = "No partners available"│
    │  6. Notify customer                     │
    │  7. Refund if online payment            │
    │                                         │
    └─────────────────────────────────────────┘
         │
         ▼
    Status: CANCELLED
    
    ✅ Full refund
    📱 Customer notified to retry
```

---

## 5. Authentication Token Flow

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   AUTHENTICATION TOKEN LIFECYCLE                                         │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────┘

                              USER ACTIONS
                                   │
      ┌────────────────────────────┼────────────────────────────┐
      │                            │                            │
      ▼                            ▼                            ▼
┌───────────┐              ┌───────────┐              ┌───────────────┐
│           │              │           │              │               │
│  LOGIN    │              │  LOGOUT   │              │ CHANGE/RESET  │
│  (OTP)    │              │           │              │   PASSWORD    │
│           │              │           │              │               │
└─────┬─────┘              └─────┬─────┘              └───────┬───────┘
      │                          │                            │
      ▼                          ▼                            ▼
┌───────────────┐        ┌───────────────┐        ┌───────────────────┐
│               │        │               │        │                   │
│ GET or CREATE │        │ DELETE token  │        │ DELETE old token  │
│ token         │        │               │        │ CREATE new token  │
│               │        │               │        │                   │
└───────┬───────┘        └───────┬───────┘        └─────────┬─────────┘
        │                        │                          │
        ▼                        ▼                          ▼
┌───────────────┐        ┌───────────────┐        ┌───────────────────┐
│               │        │               │        │                   │
│ Return token  │        │ Return 200    │        │ Return new token  │
│ to client     │        │ { logged out }│        │ to client         │
│               │        │               │        │                   │
└───────────────┘        └───────────────┘        └───────────────────┘


TOKEN STORAGE:
══════════════

    Database: authtoken_token
    ┌────────────────────────────────────────┐
    │ key (token)    │ user_id  │ created   │
    ├────────────────┼──────────┼───────────┤
    │ abc123def456...│    42    │ 2024-01-15│
    │ xyz789ghi012...│    43    │ 2024-01-14│
    └────────────────┴──────────┴───────────┘


TOKEN VALIDATION (Every Request):
═════════════════════════════════

    Client Request
         │
         │ Authorization: Token abc123def456...
         │
         ▼
    ┌─────────────────────────────────────────┐
    │                                         │
    │  TokenAuthentication.authenticate()     │
    │                                         │
    │  1. Extract token from header           │
    │  2. Lookup in authtoken_token           │
    │  3. If found: return (user, token)      │
    │  4. If not: raise AuthenticationFailed  │
    │                                         │
    └─────────────────────────────────────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
 Valid     Invalid
    │         │
    ▼         ▼
 Process   Return 401
 Request   Unauthorized
```

---

## 6. Data Flow Between Apps

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   DATA FLOW BETWEEN APPS                                                 │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────┘


                    ┌─────────────────────────────────────────────────────┐
                    │                  ACCOUNTS APP                        │
                    │                                                      │
                    │  ┌──────────┐  ┌──────────┐  ┌──────────────────┐   │
                    │  │   User   │  │ Address  │  │ OTPVerification  │   │
                    │  │          │  │          │  │                  │   │
                    │  │ • email  │  │ • user   │  │ • mobile         │   │
                    │  │ • mobile │  │ • city   │  │ • otp            │   │
                    │  │ • is_    │  │ • pincode│  │ • expires_at     │   │
                    │  │   customer│ │          │  │                  │   │
                    │  │ • is_    │  │          │  │                  │   │
                    │  │   delivery│ │          │  │                  │   │
                    │  │   partner│  │          │  │                  │   │
                    │  └────┬─────┘  └──────────┘  └──────────────────┘   │
                    │       │                                              │
                    │  ┌────┴─────┐                                        │
                    │  │Abstract  │                                        │
                    │  │Models:   │                                        │
                    │  │• Timestamped                                      │
                    │  │• ActiveStatus                                     │
                    │  └────┬─────┘                                        │
                    │       │                                              │
                    └───────┼──────────────────────────────────────────────┘
                            │
                            │ settings.AUTH_USER_MODEL
                            │ Import abstract models
                            │
                    ┌───────▼──────────────────────────────────────────────┐
                    │              DELIVERY_PARTNER APP                     │
                    │                                                       │
                    │  ┌──────────────────┐     ┌──────────────────┐       │
                    │  │ LogisticsPartner │     │  LogisticsOrder  │       │
                    │  │                  │     │                  │       │
                    │  │ user ────────────┼─────│► user            │       │
                    │  │    (FK to User)  │     │  (FK to User)    │       │
                    │  │                  │     │                  │       │
                    │  │ • vehicle_type   │◄────┼── assigned_      │       │
                    │  │ • online         │     │    partner       │       │
                    │  │ • available      │     │                  │       │
                    │  │ • kyc_status     │     │ • pickup_address │       │
                    │  │ • commission     │     │ • drop_address   │       │
                    │  │                  │     │ • status         │       │
                    │  └────────┬─────────┘     └──────────────────┘       │
                    │           │                                          │
                    │  ┌────────▼─────────┐     ┌──────────────────┐       │
                    │  │  PartnerWallet   │     │   PartnerPayout  │       │
                    │  │                  │     │                  │       │
                    │  │ • partner (1:1)  │     │ • partner (FK)   │       │
                    │  │ • balance        │     │ • order (FK)     │       │
                    │  │ • total_earnings │     │ • net_amount     │       │
                    │  │                  │     │                  │       │
                    │  └──────────────────┘     └──────────────────┘       │
                    │                                                       │
                    └───────────────────────────────────────────────────────┘
                            │
                            │ Import models from both apps
                            │
                    ┌───────▼──────────────────────────────────────────────┐
                    │                      API APP                          │
                    │                                                       │
                    │  ┌──────────────────┐     ┌──────────────────┐       │
                    │  │    Serializers   │     │      Views       │       │
                    │  │                  │     │                  │       │
                    │  │ • UserSerializer │     │ • SendOTPView    │       │
                    │  │ • OrderSerializer│     │ • CreateOrder    │       │
                    │  │ • PartnerSerial..│     │ • AcceptOrder    │       │
                    │  │                  │     │ • UpdateStatus   │       │
                    │  └──────────────────┘     └──────────────────┘       │
                    │                                                       │
                    │  ┌──────────────────────────────────────────────┐    │
                    │  │                   URLs                        │    │
                    │  │                                               │    │
                    │  │  /api/accounts/* → accounts.views             │    │
                    │  │  /api/*          → api.views                  │    │
                    │  │                                               │    │
                    │  └──────────────────────────────────────────────┘    │
                    │                                                       │
                    └───────────────────────────────────────────────────────┘
```

---

*Document Version: 1.0*
*Last Updated: April 2026*
