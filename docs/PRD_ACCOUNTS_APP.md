# Product Requirements Document (PRD)
# India Delivery Partner - Accounts App

## Table of Contents
1. [Overview](#overview)
2. [System Architecture](#system-architecture)
3. [Data Models](#data-models)
4. [Authentication Flows](#authentication-flows)
5. [API Endpoints](#api-endpoints)
6. [Business Logic & Edge Cases](#business-logic--edge-cases)
7. [Security Considerations](#security-considerations)
8. [Error Handling](#error-handling)

---

## 1. Overview

### 1.1 Purpose
The Accounts App serves as the foundational authentication and user management system for the India Delivery Partner platform. It provides:
- User authentication (OTP-based and password-based)
- User profile management
- Address management
- KYC verification
- Referral system
- Policy management

### 1.2 User Types
| User Type | Description | Flag |
|-----------|-------------|------|
| Customer | End users who place delivery orders | `is_customer=True` |
| Delivery Partner | Agents who deliver packages | `is_delivery_partner=True` |
| Vendor | Business owners who ship packages | `is_vendor=True` |
| Staff | Internal staff with limited admin access | `staff=True` |
| Admin | Full administrative access | `admin=True` |

### 1.3 Key Features
- OTP-based authentication (SMS/Email)
- Password-based authentication
- Multi-type user support (one user can be customer + vendor)
- Address management with default selection
- KYC document verification
- Referral code system
- App version management
- Policy content management

---

## 2. System Architecture

### 2.1 App Structure
```
accounts/
├── models.py          # Data models
├── serializers.py     # API serializers
├── views.py           # API views (customer-facing)
├── viewsets.py        # Admin viewsets
├── urls.py            # URL routing
├── admin.py           # Django admin configuration
├── signals.py         # Signal handlers
├── managers.py        # Custom model managers
├── apps.py            # App configuration
└── tests.py           # Unit tests
```

### 2.2 Dependencies
```
accounts/
    ├── depends on → Django Auth System
    ├── depends on → Django REST Framework
    ├── depends on → rest_framework.authtoken
    └── provides to → delivery_partner app (User model, abstract models)
```

### 2.3 Abstract Models (For Inheritance)
| Model | Fields | Usage |
|-------|--------|-------|
| `TimestampedModel` | `created_at`, `updated_at` | All models with timestamps |
| `ActiveStatusModel` | `active` | Soft delete support |
| `NameDescriptionModel` | `name`, `description` | Named entities |
| `AddressModel` | Full address fields | Any model needing address |

---

## 3. Data Models

### 3.1 User Model

```
User
├── Core Fields
│   ├── email (unique, required) - Primary identifier
│   ├── mobile (10 digits, optional)
│   ├── alternate_mobile (optional)
│   └── password (hashed)
│
├── Profile Fields
│   ├── first_name
│   ├── last_name
│   ├── gender (male/female/other)
│   ├── profile_image
│   └── date_of_birth
│
├── User Type Flags
│   ├── is_customer (bool)
│   ├── is_delivery_partner (bool)
│   └── is_vendor (bool)
│
├── Admin Flags
│   ├── staff (bool)
│   ├── admin (bool)
│   └── is_active (bool)
│
├── Verification Status
│   ├── email_verified (bool)
│   └── mobile_verified (bool)
│
├── KYC Fields
│   ├── id_proof_type (aadhar/pan/passport/voter_id/driving_license)
│   ├── id_proof (file)
│   ├── aadhar_number (12 digits)
│   ├── pan_number (10 chars)
│   ├── aadhar_verified (bool)
│   └── pan_verified (bool)
│
├── Referral
│   ├── referral_code (auto-generated, unique)
│   └── referred_by (FK to User)
│
└── Tracking
    ├── source (web/ios/android/mobile_web)
    ├── last_login_ip
    └── last_activity
```

### 3.2 Address Model

```
Address
├── user (FK to User)
├── full_name
├── mobile
├── address_line_1_en (required)
├── address_line_2_en
├── landmark
├── city_en (required)
├── state_en (required)
├── pincode (6 digits, required)
├── country (default: India)
├── latitude
├── longitude
├── address_type (home/work/other)
├── is_default (bool)
└── active (soft delete)
```

### 3.3 OTPVerification Model

```
OTPVerification
├── mobile (optional)
├── email (optional)
├── otp (6 digits)
├── purpose (login/registration/password_reset/mobile_verification/email_verification)
├── is_verified (bool)
├── expires_at (datetime)
└── attempts (max 3)
```

### 3.4 Supporting Models

| Model | Purpose |
|-------|---------|
| `IndianPinCode` | Pincode database for address validation |
| `AppVersionRelease` | Track app versions and force updates |
| `Policy` | Terms, Privacy Policy, etc. |

---

## 4. Authentication Flows

### 4.1 OTP Login Flow

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Client    │     │  Send OTP   │     │  Verify OTP │     │   Success   │
│   (App)     │     │  Endpoint   │     │  Endpoint   │     │  (Token)    │
└──────┬──────┘     └──────┬──────┘     └──────┬──────┘     └──────┬──────┘
       │                   │                   │                   │
       │ POST /send-otp    │                   │                   │
       │ {mobile: "xxx"}   │                   │                   │
       │──────────────────>│                   │                   │
       │                   │                   │                   │
       │                   │ 1. Validate mobile│                   │
       │                   │ 2. Generate 6-digit OTP               │
       │                   │ 3. Delete old unverified OTPs         │
       │                   │ 4. Save OTP (expires in 5 min)        │
       │                   │ 5. Send SMS (TODO)│                   │
       │                   │                   │                   │
       │ {message, otp}    │                   │                   │
       │<──────────────────│                   │                   │
       │                   │                   │                   │
       │ POST /verify-otp  │                   │                   │
       │ {mobile, otp}     │                   │                   │
       │───────────────────────────────────────>                   │
       │                                       │                   │
       │                   │ 1. Find OTP record│                   │
       │                   │ 2. Check validity (not expired, attempts < 3)
       │                   │ 3. Mark as verified                   │
       │                   │ 4. Get or create User                 │
       │                   │ 5. Mark mobile_verified = True        │
       │                   │ 6. Generate auth token                │
       │                                       │                   │
       │ {token, user_id, is_new_user, user}   │                   │
       │<──────────────────────────────────────────────────────────│
```

#### Edge Cases Handled:
1. **Invalid mobile format**: Returns 400 with validation error
2. **OTP not found**: Returns 400 "Invalid OTP"
3. **OTP expired**: Returns 400 "OTP expired or max attempts reached"
4. **Max attempts exceeded (3)**: Returns 400, must request new OTP
5. **Resend too quickly**: Returns 429 "Wait 30 seconds"
6. **New user**: Creates user with `is_customer=True`, returns `is_new_user=true`
7. **Existing user**: Returns existing user data

### 4.2 Password Login Flow

```
┌─────────────┐                    ┌─────────────┐
│   Client    │                    │   Server    │
└──────┬──────┘                    └──────┬──────┘
       │                                  │
       │ POST /login                      │
       │ {email/mobile, password}         │
       │─────────────────────────────────>│
       │                                  │
       │                                  │ 1. Find user by email/mobile
       │                                  │ 2. Verify password
       │                                  │ 3. Check is_active
       │                                  │ 4. Generate/get token
       │                                  │ 5. Update last_activity
       │                                  │
       │ {token, user}                    │
       │<─────────────────────────────────│
```

#### Edge Cases Handled:
1. **No password provided**: Returns 400 "Password is required"
2. **User not found**: Returns 404 "User not found"
3. **Invalid password**: Returns 400 "Invalid password"
4. **Inactive account**: Returns 403 "Account is inactive"

### 4.3 Registration Flow

```
┌─────────────┐                    ┌─────────────┐
│   Client    │                    │   Server    │
└──────┬──────┘                    └──────┬──────┘
       │                                  │
       │ POST /register                   │
       │ {email, mobile, first_name,      │
       │  last_name, password, source}    │
       │─────────────────────────────────>│
       │                                  │
       │                                  │ 1. Validate all fields
       │                                  │ 2. Check email uniqueness
       │                                  │ 3. Validate password strength
       │                                  │ 4. Create user
       │                                  │ 5. Generate referral code (signal)
       │                                  │ 6. Generate auth token
       │                                  │
       │ {message, token, user}           │
       │<─────────────────────────────────│
```

#### Edge Cases Handled:
1. **Email already exists**: Returns 400 "user with this email already exists"
2. **Weak password**: Returns 400 with password validation errors
3. **Password mismatch**: Returns 400 "Passwords do not match"
4. **Missing required fields**: Returns 400 with field errors

### 4.4 Password Reset Flow

```
Step 1: Request OTP
POST /send-otp {mobile/email, purpose: "password_reset"}

Step 2: Reset Password
POST /reset-password {mobile/email, otp, new_password, confirm_password}

Server Actions:
1. Verify OTP is valid and purpose is "password_reset"
2. Find user by mobile/email
3. Set new password
4. Delete all existing tokens (force re-login)
5. Mark OTP as verified
```

### 4.5 Change Password Flow

```
POST /change-password
Headers: Authorization: Token xxx
Body: {old_password, new_password, confirm_password}

Server Actions:
1. Verify old password is correct
2. Validate new password strength
3. Set new password
4. Delete old token, create new token
5. Return new token
```

#### Edge Cases:
1. **Wrong old password**: Returns 400 "Old password is incorrect"
2. **Password too weak**: Returns 400 with validation errors
3. **Same as old password**: Allowed (no restriction)

---

## 5. API Endpoints

### 5.1 Authentication Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/accounts/auth/send-otp/` | No | Send OTP to mobile/email |
| POST | `/api/accounts/auth/verify-otp/` | No | Verify OTP and get token |
| POST | `/api/accounts/auth/resend-otp/` | No | Resend OTP (30s cooldown) |
| POST | `/api/accounts/auth/register/` | No | Register new user |
| POST | `/api/accounts/auth/login/` | No | Login with password |
| POST | `/api/accounts/auth/logout/` | Yes | Logout (delete token) |
| POST | `/api/accounts/auth/change-password/` | Yes | Change password |
| POST | `/api/accounts/auth/reset-password/` | No | Reset password with OTP |

### 5.2 Profile Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/accounts/profile/` | Yes | Get user profile |
| PATCH | `/api/accounts/profile/` | Yes | Update profile (partial) |
| PUT | `/api/accounts/profile/` | Yes | Update profile (full) |
| GET | `/api/accounts/profile/kyc/` | Yes | Get KYC status |
| POST | `/api/accounts/profile/kyc/` | Yes | Submit KYC documents |
| POST | `/api/accounts/profile/delete/` | Yes | Delete account (soft) |

### 5.3 Address Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/accounts/addresses/` | Yes | List user addresses |
| POST | `/api/accounts/addresses/` | Yes | Create new address |
| GET | `/api/accounts/addresses/{id}/` | Yes | Get address details |
| PATCH | `/api/accounts/addresses/{id}/` | Yes | Update address |
| DELETE | `/api/accounts/addresses/{id}/` | Yes | Delete address (soft) |
| POST | `/api/accounts/addresses/set-default/` | Yes | Set default address |

### 5.4 Utility Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/accounts/pincode/lookup/?pincode=xxx` | No | Lookup pincode details |
| GET | `/api/accounts/pincode/search/?q=xxx` | No | Search pincodes |
| POST | `/api/accounts/app-version/check/` | No | Check for app updates |
| GET | `/api/accounts/policies/` | No | List all policies |
| GET | `/api/accounts/policies/{type}/` | No | Get policy by type |
| POST | `/api/accounts/referral/apply/` | Yes | Apply referral code |
| GET | `/api/accounts/referral/stats/` | Yes | Get referral statistics |
| POST | `/api/accounts/contact/` | No | Submit contact form |
| POST | `/api/accounts/feedback/` | Yes | Submit feedback |
| GET | `/api/accounts/health/` | No | API health check |

### 5.5 Admin Endpoints (ViewSets)

| Endpoint | Methods | Description |
|----------|---------|-------------|
| `/api/accounts/admin/users/` | CRUD | Manage users |
| `/api/accounts/admin/users/{id}/activate/` | POST | Activate user |
| `/api/accounts/admin/users/{id}/deactivate/` | POST | Deactivate user |
| `/api/accounts/admin/users/{id}/verify_email/` | POST | Verify email manually |
| `/api/accounts/admin/users/{id}/verify_mobile/` | POST | Verify mobile manually |
| `/api/accounts/admin/users/{id}/verify_kyc/` | POST | Verify KYC documents |
| `/api/accounts/admin/users/{id}/addresses/` | GET | Get user addresses |
| `/api/accounts/admin/users/{id}/referrals/` | GET | Get user's referrals |
| `/api/accounts/admin/users/stats/` | GET | User statistics |
| `/api/accounts/admin/addresses/` | CRUD | Manage addresses |
| `/api/accounts/admin/pincodes/` | CRUD | Manage pincodes |
| `/api/accounts/admin/app-versions/` | CRUD | Manage app versions |
| `/api/accounts/admin/policies/` | CRUD | Manage policies |
| `/api/accounts/admin/otp-verifications/` | READ | View OTP records |

---

## 6. Business Logic & Edge Cases

### 6.1 OTP Management

| Scenario | Behavior |
|----------|----------|
| New OTP requested | Delete all old unverified OTPs for that mobile/email |
| OTP validity | 5 minutes from creation |
| Max attempts | 3 attempts before OTP is invalidated |
| Resend cooldown | 30 seconds between resend requests |
| OTP format | 6-digit numeric code |

```python
# OTP Validation Logic
def is_valid(self):
    return (
        not self.is_verified
        and self.expires_at > timezone.now()
        and self.attempts < 3
    )
```

### 6.2 Address Management

| Scenario | Behavior |
|----------|----------|
| Create first address | Automatically set as default |
| Set new default | Previous default is unset |
| Delete default address | No automatic reassignment (manual selection needed) |
| Delete address | Soft delete (active=False) |
| User can only access | Their own addresses |

```python
# Default Address Logic
def save(self, *args, **kwargs):
    if self.is_default:
        Address.objects.filter(user=self.user, is_default=True).update(is_default=False)
    super().save(*args, **kwargs)
```

### 6.3 Referral System

| Scenario | Behavior |
|----------|----------|
| Referral code generation | Auto-generated on user creation (8 chars, uppercase + digits) |
| Apply own code | Rejected with error |
| Apply code twice | Rejected with error |
| Invalid code | Rejected with error |
| Referrer tracking | `referred_by` FK stored on user |

### 6.4 KYC Verification

| Field | Validation |
|-------|------------|
| Aadhar Number | 12 digits |
| PAN Number | 10 characters (alphanumeric) |
| ID Proof File | png, jpeg, jpg, pdf only |
| Verification | Manual by admin |

### 6.5 App Version Check

```python
# Version Comparison Logic
def compare_versions(current, target):
    """Returns True if target > current"""
    # "1.0.0" vs "1.0.1" -> True
    # "2.0.0" vs "1.9.9" -> False
```

| Scenario | Response |
|----------|----------|
| Current version is latest | `update_available: false` |
| Newer version exists | `update_available: true` |
| Current < min_supported | `force_update: true` |
| Critical release | `force_update: true` |

### 6.6 User Deletion

| Step | Action |
|------|--------|
| 1 | Verify password (if user has password) |
| 2 | Set `is_active = False` |
| 3 | Delete all auth tokens |
| 4 | User data is retained (soft delete) |

---

## 7. Security Considerations

### 7.1 Authentication

| Measure | Implementation |
|---------|----------------|
| Token-based auth | DRF TokenAuthentication |
| Password hashing | Django's PBKDF2 |
| OTP expiry | 5 minutes |
| Rate limiting | 30s cooldown on OTP resend |
| Max OTP attempts | 3 |

### 7.2 Authorization

| Endpoint Type | Permission |
|---------------|------------|
| Auth endpoints | AllowAny |
| User endpoints | IsAuthenticated |
| Admin endpoints | IsAdminUser |

### 7.3 Data Validation

| Field | Validation |
|-------|------------|
| Email | Valid email format |
| Mobile | Exactly 10 digits |
| Pincode | Exactly 6 digits |
| Password | Django password validators |
| Files | Extension whitelist |

### 7.4 Sensitive Data

| Data | Protection |
|------|------------|
| Password | Never returned in API |
| OTP | Shown in dev only (TODO: remove) |
| Aadhar | Stored as string (consider encryption) |
| Tokens | Deleted on logout/password change |

---

## 8. Error Handling

### 8.1 HTTP Status Codes

| Code | Usage |
|------|-------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request / Validation Error |
| 401 | Unauthorized (no/invalid token) |
| 403 | Forbidden (inactive account, not approved) |
| 404 | Not Found |
| 429 | Too Many Requests (OTP cooldown) |
| 500 | Server Error |

### 8.2 Error Response Format

```json
{
    "error": "Human readable error message"
}
```

Or for validation errors:

```json
{
    "field_name": ["Error message 1", "Error message 2"]
}
```

### 8.3 Common Error Messages

| Error | Message |
|-------|---------|
| Invalid mobile | "Enter a valid 10-digit mobile number." |
| Invalid OTP | "Invalid OTP." |
| OTP expired | "OTP expired or max attempts reached." |
| User not found | "User not found." |
| Invalid password | "Invalid password." |
| Account inactive | "Account is inactive." |
| Address not found | "Address not found." |
| Invalid referral | "Invalid referral code." |
| Self referral | "You cannot use your own referral code." |
| Already referred | "You have already used a referral code." |

---

## 9. Integration Points

### 9.1 With delivery_partner App

```python
# delivery_partner/models.py imports from accounts
from accounts.models import TimestampedModel, ActiveStatusModel

class LogisticsPartner(TimestampedModel, ActiveStatusModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, ...)
```

### 9.2 Settings Configuration

```python
# settings.py
AUTH_USER_MODEL = 'accounts.User'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ],
}
```

### 9.3 URL Configuration

```python
# urls.py
urlpatterns = [
    path('api/accounts/', include('accounts.urls', namespace='accounts')),
]
```

---

## 10. Future Enhancements

1. **SMS Integration**: Integrate MSG91/Twilio for actual OTP delivery
2. **Email Integration**: Send OTP via email
3. **Social Login**: Google, Facebook authentication
4. **Two-Factor Auth**: Additional security layer
5. **Biometric Auth**: Fingerprint/Face ID support
6. **Session Management**: Multiple device login tracking
7. **Audit Logs**: Track all user actions
8. **GDPR Compliance**: Data export/deletion features

---

## Appendix A: Request/Response Examples

### A.1 Send OTP

**Request:**
```http
POST /api/accounts/auth/send-otp/
Content-Type: application/json

{
    "mobile": "9876543210",
    "purpose": "login"
}
```

**Response (200):**
```json
{
    "message": "OTP sent successfully.",
    "otp": "123456",
    "expires_in": 300
}
```

### A.2 Verify OTP

**Request:**
```http
POST /api/accounts/auth/verify-otp/
Content-Type: application/json

{
    "mobile": "9876543210",
    "otp": "123456"
}
```

**Response (200):**
```json
{
    "token": "abc123def456...",
    "user_id": 42,
    "is_new_user": false,
    "user": {
        "id": 42,
        "email": "user@example.com",
        "mobile": "9876543210",
        "first_name": "John",
        "last_name": "Doe",
        "full_name": "John Doe",
        "is_customer": true,
        "is_delivery_partner": false,
        "is_vendor": false,
        "email_verified": true,
        "mobile_verified": true,
        "referral_code": "ABC12345",
        "created_at": "2024-01-15T10:30:00Z"
    }
}
```

### A.3 Create Address

**Request:**
```http
POST /api/accounts/addresses/
Authorization: Token abc123...
Content-Type: application/json

{
    "full_name": "John Doe",
    "mobile": "9876543210",
    "address_line_1_en": "123 Main Street",
    "address_line_2_en": "Apartment 4B",
    "landmark": "Near City Mall",
    "city_en": "Mumbai",
    "state_en": "Maharashtra",
    "pincode": "400001",
    "address_type": "home",
    "is_default": true
}
```

**Response (201):**
```json
{
    "id": 15,
    "full_name": "John Doe",
    "mobile": "9876543210",
    "address_line_1_en": "123 Main Street",
    "address_line_2_en": "Apartment 4B",
    "landmark": "Near City Mall",
    "city_en": "Mumbai",
    "state_en": "Maharashtra",
    "pincode": "400001",
    "country": "India",
    "latitude": null,
    "longitude": null,
    "address_type": "home",
    "is_default": true,
    "active": true,
    "full_address": "123 Main Street, Apartment 4B, Near City Mall, Mumbai, Maharashtra, 400001, India",
    "created_at": "2024-01-15T11:00:00Z",
    "updated_at": "2024-01-15T11:00:00Z"
}
```

---

## Appendix B: Database Schema

```sql
-- User Table
CREATE TABLE accounts_user (
    id BIGSERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    mobile VARCHAR(10),
    password VARCHAR(128) NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    gender VARCHAR(10),
    profile_image VARCHAR(100),
    date_of_birth DATE,
    is_customer BOOLEAN DEFAULT FALSE,
    is_delivery_partner BOOLEAN DEFAULT FALSE,
    is_vendor BOOLEAN DEFAULT FALSE,
    staff BOOLEAN DEFAULT FALSE,
    admin BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    email_verified BOOLEAN DEFAULT FALSE,
    mobile_verified BOOLEAN DEFAULT FALSE,
    referral_code VARCHAR(20) UNIQUE,
    referred_by_id BIGINT REFERENCES accounts_user(id),
    source VARCHAR(15),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Address Table
CREATE TABLE accounts_address (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES accounts_user(id),
    full_name VARCHAR(255) NOT NULL,
    mobile VARCHAR(10),
    address_line_1_en VARCHAR(255) NOT NULL,
    address_line_2_en VARCHAR(255),
    landmark VARCHAR(255),
    city_en VARCHAR(100) NOT NULL,
    state_en VARCHAR(100) NOT NULL,
    pincode VARCHAR(6) NOT NULL,
    country VARCHAR(100) DEFAULT 'India',
    latitude FLOAT,
    longitude FLOAT,
    address_type VARCHAR(20) DEFAULT 'home',
    is_default BOOLEAN DEFAULT FALSE,
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- OTP Verification Table
CREATE TABLE accounts_otpverification (
    id BIGSERIAL PRIMARY KEY,
    mobile VARCHAR(15),
    email VARCHAR(255),
    otp VARCHAR(6) NOT NULL,
    purpose VARCHAR(30) DEFAULT 'login',
    is_verified BOOLEAN DEFAULT FALSE,
    expires_at TIMESTAMP NOT NULL,
    attempts SMALLINT DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

---

*Document Version: 1.0*
*Last Updated: April 2026*
