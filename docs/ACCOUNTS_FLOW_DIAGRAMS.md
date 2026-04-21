# Accounts App - Flow Diagrams & State Machines

## 1. User Authentication State Machine

```
                                    ┌─────────────────┐
                                    │                 │
                                    │   ANONYMOUS     │
                                    │                 │
                                    └────────┬────────┘
                                             │
                    ┌────────────────────────┼────────────────────────┐
                    │                        │                        │
                    ▼                        ▼                        ▼
         ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
         │                  │    │                  │    │                  │
         │  OTP_REQUESTED   │    │   REGISTERING    │    │  PASSWORD_LOGIN  │
         │                  │    │                  │    │                  │
         └────────┬─────────┘    └────────┬─────────┘    └────────┬─────────┘
                  │                       │                       │
                  │ verify_otp            │ complete              │ success
                  │                       │                       │
                  ▼                       ▼                       ▼
         ┌──────────────────────────────────────────────────────────────────┐
         │                                                                  │
         │                        AUTHENTICATED                             │
         │                                                                  │
         │    ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
         │    │ Can manage  │  │ Can manage  │  │ Can change  │            │
         │    │  profile    │  │  addresses  │  │  password   │            │
         │    └─────────────┘  └─────────────┘  └─────────────┘            │
         │                                                                  │
         └────────────────────────────────┬─────────────────────────────────┘
                                          │
                         ┌────────────────┼────────────────┐
                         │                │                │
                         ▼                ▼                ▼
              ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
              │              │  │              │  │              │
              │   LOGOUT     │  │   INACTIVE   │  │   DELETED    │
              │              │  │  (by admin)  │  │  (by user)   │
              │              │  │              │  │              │
              └──────┬───────┘  └──────────────┘  └──────────────┘
                     │
                     ▼
              ┌──────────────┐
              │              │
              │  ANONYMOUS   │
              │              │
              └──────────────┘
```

---

## 2. OTP Lifecycle

```
┌────────────────────────────────────────────────────────────────────────────┐
│                           OTP LIFECYCLE                                     │
└────────────────────────────────────────────────────────────────────────────┘

    CREATED                 PENDING                 FINAL STATE
       │                       │                         │
       ▼                       ▼                         ▼
  ┌─────────┐            ┌─────────┐            ┌───────────────┐
  │         │  attempt   │         │  success   │               │
  │  NEW    │───────────>│ TRYING  │───────────>│   VERIFIED    │
  │         │            │         │            │               │
  └────┬────┘            └────┬────┘            └───────────────┘
       │                      │
       │                      │ wrong OTP
       │                      │ (attempts++)
       │                      │
       │                      ▼
       │                 ┌─────────┐
       │   5 min         │         │  attempts >= 3
       │   timeout       │ INVALID │<──────────────┐
       │                 │         │               │
       └────────────────>└─────────┘               │
                                                   │
                         ┌─────────┐               │
                         │  MORE   │───────────────┘
                         │ ATTEMPTS│
                         └─────────┘
```

### OTP State Transitions

| Current State | Event | New State | Action |
|---------------|-------|-----------|--------|
| NEW | 5 min elapsed | INVALID | Cannot be used |
| NEW | Verify attempt (wrong) | TRYING | Increment attempts |
| TRYING | Verify attempt (correct) | VERIFIED | Issue token |
| TRYING | Verify attempt (wrong, attempts < 3) | TRYING | Increment attempts |
| TRYING | Verify attempt (wrong, attempts >= 3) | INVALID | Lock out |
| ANY | New OTP requested | DELETED | Replace with new |

---

## 3. Address Management Flow

```
┌────────────────────────────────────────────────────────────────────────────┐
│                      ADDRESS MANAGEMENT FLOW                                │
└────────────────────────────────────────────────────────────────────────────┘

User has no addresses
        │
        │ POST /addresses/
        ▼
┌───────────────────┐
│                   │
│  CREATE ADDRESS   │──────┐
│                   │      │
└───────────────────┘      │ First address?
                           │
           ┌───────────────┼───────────────┐
           │ YES           │               │ NO
           ▼               │               ▼
┌──────────────────┐       │    ┌──────────────────┐
│                  │       │    │                  │
│  Set is_default  │       │    │  Keep existing   │
│     = TRUE       │       │    │    defaults      │
│                  │       │    │                  │
└────────┬─────────┘       │    └────────┬─────────┘
         │                 │             │
         └─────────────────┴─────────────┘
                           │
                           ▼
                  ┌───────────────────┐
                  │                   │
                  │  ADDRESS SAVED    │
                  │                   │
                  └───────────────────┘


Set Default Address Flow:
─────────────────────────

User selects address to make default
        │
        │ POST /addresses/set-default/
        ▼
┌───────────────────────────────────────┐
│                                       │
│  1. Unset ALL current defaults        │
│     (is_default = FALSE)              │
│                                       │
│  2. Set selected address              │
│     (is_default = TRUE)               │
│                                       │
└───────────────────────────────────────┘


Delete Address Flow:
────────────────────

User deletes address
        │
        │ DELETE /addresses/{id}/
        ▼
┌───────────────────────────────────────┐
│                                       │
│  Soft Delete: active = FALSE          │
│                                       │
│  Address data is retained             │
│  (for order history references)       │
│                                       │
└───────────────────────────────────────┘
        │
        │ If deleted was default?
        ▼
┌───────────────────────────────────────┐
│                                       │
│  No automatic reassignment            │
│  User must manually select new        │
│  default                              │
│                                       │
└───────────────────────────────────────┘
```

---

## 4. User Registration Flow

```
┌────────────────────────────────────────────────────────────────────────────┐
│                        USER REGISTRATION FLOW                               │
└────────────────────────────────────────────────────────────────────────────┘

                    ┌─────────────────┐
                    │                 │
                    │  User opens app │
                    │                 │
                    └────────┬────────┘
                             │
              ┌──────────────┴──────────────┐
              │                             │
              ▼                             ▼
     ┌──────────────┐              ┌──────────────┐
     │              │              │              │
     │  OTP Login   │              │   Register   │
     │              │              │              │
     └──────┬───────┘              └──────┬───────┘
            │                             │
            │                             ▼
            │                    ┌────────────────┐
            │                    │ Validate:      │
            │                    │ - Email unique │
            │                    │ - Mobile valid │
            │                    │ - Password     │
            │                    └───────┬────────┘
            │                            │
            │                            ▼
            │                    ┌────────────────┐
            │                    │ Create User:   │
            │                    │ - Hash password│
            │                    │ - Set flags    │
            │                    │ - Generate ref │
            │                    └───────┬────────┘
            │                            │
            └──────────────┬─────────────┘
                           │
                           ▼
                  ┌────────────────┐
                  │                │
                  │  Generate      │
                  │  Auth Token    │
                  │                │
                  └───────┬────────┘
                          │
                          ▼
                  ┌────────────────┐
                  │                │
                  │  LOGGED IN     │
                  │                │
                  └────────────────┘
```

---

## 5. Password Reset Flow

```
┌────────────────────────────────────────────────────────────────────────────┐
│                        PASSWORD RESET FLOW                                  │
└────────────────────────────────────────────────────────────────────────────┘

User forgot password
        │
        ▼
┌───────────────────────────────────────┐
│ POST /send-otp                        │
│ {                                     │
│   mobile: "9876543210",               │
│   purpose: "password_reset"           │
│ }                                     │
└────────────────────┬──────────────────┘
                     │
                     ▼
        ┌────────────────────────┐
        │ System:                │
        │ 1. Delete old OTPs     │
        │ 2. Generate new OTP    │
        │ 3. Send SMS            │
        │ 4. Set 5 min expiry    │
        └────────────┬───────────┘
                     │
                     ▼
            User receives OTP
                     │
                     ▼
┌───────────────────────────────────────┐
│ POST /reset-password                  │
│ {                                     │
│   mobile: "9876543210",               │
│   otp: "123456",                      │
│   new_password: "SecurePass123!",     │
│   confirm_password: "SecurePass123!"  │
│ }                                     │
└────────────────────┬──────────────────┘
                     │
                     ▼
        ┌────────────────────────┐
        │ System:                │
        │ 1. Verify OTP          │
        │ 2. Check purpose       │
        │ 3. Validate password   │
        │ 4. Update password     │
        │ 5. Delete all tokens   │
        │ 6. Mark OTP verified   │
        └────────────┬───────────┘
                     │
                     ▼
        ┌────────────────────────┐
        │                        │
        │  Password Changed!     │
        │  User must log in      │
        │  again                 │
        │                        │
        └────────────────────────┘
```

---

## 6. Referral System Flow

```
┌────────────────────────────────────────────────────────────────────────────┐
│                          REFERRAL SYSTEM FLOW                               │
└────────────────────────────────────────────────────────────────────────────┘

    REFERRER                                          REFEREE
        │                                                │
        │                                                │
        ▼                                                │
┌───────────────────┐                                    │
│                   │     Share                          │
│  Has unique       │────────────────────────────────────┤
│  referral_code    │     referral code                  │
│  (ABC12345)       │                                    │
│                   │                                    │
└───────────────────┘                                    │
                                                         │
                                                         ▼
                                            ┌───────────────────┐
                                            │                   │
                                            │  Signs up for app │
                                            │                   │
                                            └─────────┬─────────┘
                                                      │
                                                      ▼
                                            ┌───────────────────┐
                                            │                   │
                                            │  Enter referral   │
                                            │  code: ABC12345   │
                                            │                   │
                                            └─────────┬─────────┘
                                                      │
                                    ┌─────────────────┼─────────────────┐
                                    │                 │                 │
                                    ▼                 ▼                 ▼
                            ┌─────────────┐   ┌─────────────┐   ┌─────────────┐
                            │   Valid &   │   │  Invalid    │   │  Own code   │
                            │   Unused    │   │   code      │   │  entered    │
                            └──────┬──────┘   └──────┬──────┘   └──────┬──────┘
                                   │                 │                 │
                                   ▼                 ▼                 ▼
                            ┌─────────────┐   ┌─────────────┐   ┌─────────────┐
                            │             │   │             │   │             │
                            │  Link user  │   │   ERROR:    │   │   ERROR:    │
                            │  to referrer│   │   Invalid   │   │  Cannot use │
                            │             │   │   code      │   │  own code   │
                            └──────┬──────┘   └─────────────┘   └─────────────┘
                                   │
                                   ▼
                            ┌─────────────────────────────────┐
                            │                                 │
                            │  referee.referred_by = referrer │
                            │                                 │
                            └─────────────────────────────────┘


Validation Rules:
─────────────────

┌─────────────────────────────────────────────────────────────────────────┐
│ CHECK                         │ ERROR MESSAGE                           │
├───────────────────────────────┼─────────────────────────────────────────┤
│ Code doesn't exist            │ "Invalid referral code."                │
│ User already referred         │ "You have already used a referral code."│
│ User uses own code            │ "You cannot use your own referral code."│
└───────────────────────────────┴─────────────────────────────────────────┘
```

---

## 7. KYC Verification Flow

```
┌────────────────────────────────────────────────────────────────────────────┐
│                          KYC VERIFICATION FLOW                              │
└────────────────────────────────────────────────────────────────────────────┘

        USER                                           ADMIN
          │                                              │
          │                                              │
          ▼                                              │
  ┌───────────────────┐                                  │
  │                   │                                  │
  │  Upload KYC       │                                  │
  │  Documents        │                                  │
  │  - Aadhar/PAN     │                                  │
  │  - ID proof file  │                                  │
  │                   │                                  │
  └─────────┬─────────┘                                  │
            │                                            │
            ▼                                            │
  ┌───────────────────┐                                  │
  │                   │                                  │
  │  Status:          │                                  │
  │  aadhar_verified  │                                  │
  │  = FALSE          │                                  │
  │  pan_verified     │                                  │
  │  = FALSE          │                                  │
  │                   │                                  │
  └─────────┬─────────┘                                  │
            │                                            │
            │         Documents submitted                │
            │─────────────────────────────────────────────>
            │                                            │
            │                                            ▼
            │                              ┌───────────────────────┐
            │                              │                       │
            │                              │  Review documents     │
            │                              │                       │
            │                              └───────────┬───────────┘
            │                                          │
            │                         ┌────────────────┼────────────────┐
            │                         │                │                │
            │                         ▼                ▼                ▼
            │               ┌─────────────┐   ┌─────────────┐   ┌─────────────┐
            │               │  Verify     │   │  Verify     │   │  Verify     │
            │               │  Aadhar     │   │  PAN        │   │  All        │
            │               └──────┬──────┘   └──────┬──────┘   └──────┬──────┘
            │                      │                 │                 │
            │                      ▼                 ▼                 ▼
  ┌─────────────────────────────────────────────────────────────────────────┐
  │                                                                         │
  │  POST /admin/users/{id}/verify_kyc/                                    │
  │  { type: "aadhar" | "pan" | "all" }                                    │
  │                                                                         │
  └────────────────────────────────────┬────────────────────────────────────┘
                                       │
                                       ▼
                            ┌───────────────────┐
                            │                   │
                            │  Update flags:    │
                            │  aadhar_verified  │
                            │  pan_verified     │
                            │                   │
                            └───────────────────┘
```

---

## 8. App Version Check Flow

```
┌────────────────────────────────────────────────────────────────────────────┐
│                        APP VERSION CHECK FLOW                               │
└────────────────────────────────────────────────────────────────────────────┘

App launches
     │
     ▼
┌─────────────────────────────────────┐
│ POST /app-version/check/            │
│ {                                   │
│   version: "1.0.5",                 │
│   platform: "android"               │
│ }                                   │
└──────────────────┬──────────────────┘
                   │
                   ▼
     ┌─────────────────────────────────┐
     │ Server:                         │
     │ 1. Get latest release           │
     │ 2. Compare versions             │
     │ 3. Check min_supported_version  │
     │ 4. Check is_critical flag       │
     └──────────────┬──────────────────┘
                    │
        ┌───────────┼───────────┐
        │           │           │
        ▼           ▼           ▼
┌───────────┐ ┌───────────┐ ┌───────────┐
│ Up to     │ │ Update    │ │ Force     │
│ date      │ │ available │ │ update    │
└─────┬─────┘ └─────┬─────┘ └─────┬─────┘
      │             │             │
      ▼             ▼             ▼
┌───────────┐ ┌───────────┐ ┌───────────┐
│update_    │ │update_    │ │update_    │
│available: │ │available: │ │available: │
│false      │ │true       │ │true       │
│           │ │force_     │ │force_     │
│           │ │update:    │ │update:    │
│           │ │false      │ │true       │
└───────────┘ └───────────┘ └───────────┘
      │             │             │
      ▼             ▼             ▼
┌───────────┐ ┌───────────┐ ┌───────────┐
│           │ │  Show     │ │  Block    │
│ Continue  │ │  "Update  │ │  app      │
│   app     │ │  Later"   │ │  until    │
│           │ │  dialog   │ │  updated  │
└───────────┘ └───────────┘ └───────────┘


Version Comparison Logic:
─────────────────────────

1.2.3 vs 1.2.4 = target > current (update available)
2.0.0 vs 1.9.9 = target > current (update available)
1.0.0 vs 1.0.0 = equal (no update)
1.0.1 vs 1.0.0 = target < current (no update - user has newer)

Force Update Conditions:
1. current_version < min_supported_version
2. latest_release.is_critical = true
```

---

## 9. Error Handling Flow

```
┌────────────────────────────────────────────────────────────────────────────┐
│                          ERROR HANDLING FLOW                                │
└────────────────────────────────────────────────────────────────────────────┘

     Request received
            │
            ▼
     ┌─────────────────┐
     │ Serializer      │
     │ Validation      │
     └────────┬────────┘
              │
    ┌─────────┴─────────┐
    │                   │
    ▼                   ▼
 Valid              Invalid
    │                   │
    │                   ▼
    │            ┌─────────────────────────┐
    │            │ Return 400 Bad Request  │
    │            │ {                       │
    │            │   "field_name": [       │
    │            │     "error message"     │
    │            │   ]                     │
    │            │ }                       │
    │            └─────────────────────────┘
    │
    ▼
┌─────────────────┐
│ Business Logic  │
│ Validation      │
└────────┬────────┘
         │
   ┌─────┴─────┐
   │           │
   ▼           ▼
 Pass       Fail
   │           │
   │           ▼
   │    ┌─────────────────────────┐
   │    │ Return appropriate code │
   │    │ 400 - Bad Request       │
   │    │ 401 - Unauthorized      │
   │    │ 403 - Forbidden         │
   │    │ 404 - Not Found         │
   │    │ 409 - Conflict          │
   │    │ 429 - Too Many Requests │
   │    └─────────────────────────┘
   │
   ▼
┌─────────────────┐
│ Execute         │
│ Operation       │
└────────┬────────┘
         │
   ┌─────┴─────┐
   │           │
   ▼           ▼
Success     Error
   │           │
   ▼           ▼
┌─────────┐ ┌─────────────────────────┐
│ 200/201 │ │ Return 500              │
│ Return  │ │ Server Error            │
│ data    │ │ (log for debugging)     │
└─────────┘ └─────────────────────────┘
```

---

*Document Version: 1.0*
*Last Updated: April 2026*
