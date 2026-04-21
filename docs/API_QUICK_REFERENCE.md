# Accounts API - Quick Reference

## Base URL
```
/api/accounts/
```

## Authentication
All authenticated endpoints require:
```
Authorization: Token <your_token>
```

---

## 1. Authentication Endpoints

### Send OTP
```http
POST /api/accounts/auth/send-otp/

# Request
{
    "mobile": "9876543210",     // OR
    "email": "user@example.com",
    "purpose": "login"          // login|registration|password_reset|mobile_verification|email_verification
}

# Response 200
{
    "message": "OTP sent successfully.",
    "otp": "123456",            // Remove in production
    "expires_in": 300
}

# Errors
400: Invalid mobile format
```

### Verify OTP
```http
POST /api/accounts/auth/verify-otp/

# Request
{
    "mobile": "9876543210",     // OR
    "email": "user@example.com",
    "otp": "123456"
}

# Response 200
{
    "token": "abc123...",
    "user_id": 42,
    "is_new_user": false,
    "user": { /* user object */ }
}

# Errors
400: Invalid OTP / OTP expired or max attempts reached
```

### Resend OTP
```http
POST /api/accounts/auth/resend-otp/

# Request
{
    "mobile": "9876543210",
    "purpose": "login"
}

# Response 200
{
    "message": "OTP resent successfully.",
    "otp": "654321",
    "expires_in": 300
}

# Errors
429: Please wait 30 seconds before requesting another OTP
```

### Register
```http
POST /api/accounts/auth/register/

# Request
{
    "email": "user@example.com",        // Required
    "mobile": "9876543210",
    "first_name": "John",               // Required
    "last_name": "Doe",
    "password": "SecurePass123!",
    "confirm_password": "SecurePass123!",
    "source": "android",                // web|ios|android|mobile_web
    "is_customer": true,
    "is_delivery_partner": false,
    "is_vendor": false
}

# Response 201
{
    "message": "Registration successful.",
    "token": "abc123...",
    "user": { /* user object */ }
}

# Errors
400: Email already exists / Passwords do not match / Password validation errors
```

### Login (Password)
```http
POST /api/accounts/auth/login/

# Request
{
    "email": "user@example.com",        // OR
    "mobile": "9876543210",
    "password": "SecurePass123!"
}

# Response 200
{
    "token": "abc123...",
    "user": { /* user object */ }
}

# Errors
400: Password is required / Invalid password
403: Account is inactive
404: User not found
```

### Logout
```http
POST /api/accounts/auth/logout/
Authorization: Token abc123...

# Response 200
{
    "message": "Logged out successfully."
}
```

### Change Password
```http
POST /api/accounts/auth/change-password/
Authorization: Token abc123...

# Request
{
    "old_password": "OldPass123!",
    "new_password": "NewPass456!",
    "confirm_password": "NewPass456!"
}

# Response 200
{
    "message": "Password changed successfully.",
    "token": "new_token_abc..."         // Old token invalidated
}

# Errors
400: Old password is incorrect / Passwords do not match
```

### Reset Password
```http
POST /api/accounts/auth/reset-password/

# Request
{
    "mobile": "9876543210",             // OR email
    "otp": "123456",
    "new_password": "NewPass456!",
    "confirm_password": "NewPass456!"
}

# Response 200
{
    "message": "Password reset successfully."
}

# Errors
400: Invalid OTP or user not found / OTP expired
```

---

## 2. Profile Endpoints

### Get Profile
```http
GET /api/accounts/profile/
Authorization: Token abc123...

# Response 200
{
    "id": 42,
    "email": "user@example.com",
    "mobile": "9876543210",
    "alternate_mobile": null,
    "first_name": "John",
    "last_name": "Doe",
    "full_name": "John Doe",
    "gender": "male",
    "profile_image": "/media/accounts/profile/image.jpg",
    "date_of_birth": "1990-01-15",
    "is_customer": true,
    "is_delivery_partner": false,
    "is_vendor": false,
    "email_verified": true,
    "mobile_verified": true,
    "referral_code": "ABC12345",
    "source": "android",
    "default_address": { /* address object */ },
    "created_at": "2024-01-15T10:30:00Z",
    "updated_at": "2024-01-20T14:20:00Z"
}
```

### Update Profile
```http
PATCH /api/accounts/profile/
Authorization: Token abc123...

# Request (partial update)
{
    "first_name": "Johnny",
    "gender": "male"
}

# Response 200
{ /* updated user object */ }
```

### Get KYC Status
```http
GET /api/accounts/profile/kyc/
Authorization: Token abc123...

# Response 200
{
    "id_proof_type": "aadhar",
    "id_proof": "/media/accounts/documents/id.pdf",
    "aadhar_number": "123456789012",
    "pan_number": "ABCDE1234F",
    "aadhar_verified": true,
    "pan_verified": false
}
```

### Submit KYC
```http
POST /api/accounts/profile/kyc/
Authorization: Token abc123...
Content-Type: multipart/form-data

# Request
{
    "id_proof_type": "aadhar",
    "id_proof": <file>,
    "aadhar_number": "123456789012",
    "pan_number": "ABCDE1234F"
}

# Response 200
{
    "message": "KYC documents submitted for verification.",
    "data": { /* KYC data */ }
}
```

### Delete Account
```http
POST /api/accounts/profile/delete/
Authorization: Token abc123...

# Request
{
    "password": "YourPassword123!"      // Required if user has password
}

# Response 200
{
    "message": "Account deleted successfully."
}

# Errors
400: Invalid password
```

---

## 3. Address Endpoints

### List Addresses
```http
GET /api/accounts/addresses/
Authorization: Token abc123...

# Response 200
[
    {
        "id": 15,
        "full_name": "John Doe",
        "mobile": "9876543210",
        "address_line_1_en": "123 Main Street",
        "address_line_2_en": "Apt 4B",
        "landmark": "Near Mall",
        "city_en": "Mumbai",
        "state_en": "Maharashtra",
        "pincode": "400001",
        "country": "India",
        "latitude": 19.0760,
        "longitude": 72.8777,
        "address_type": "home",
        "is_default": true,
        "active": true,
        "full_address": "123 Main Street, Apt 4B, Near Mall, Mumbai, Maharashtra, 400001, India",
        "created_at": "2024-01-15T10:30:00Z",
        "updated_at": "2024-01-15T10:30:00Z"
    }
]
```

### Create Address
```http
POST /api/accounts/addresses/
Authorization: Token abc123...

# Request
{
    "full_name": "John Doe",
    "mobile": "9876543210",
    "address_line_1_en": "123 Main Street",
    "address_line_2_en": "Apt 4B",
    "landmark": "Near Mall",
    "city_en": "Mumbai",
    "state_en": "Maharashtra",
    "pincode": "400001",
    "latitude": 19.0760,
    "longitude": 72.8777,
    "address_type": "home",
    "is_default": true
}

# Response 201
{ /* address object */ }
```

### Get Address
```http
GET /api/accounts/addresses/{id}/
Authorization: Token abc123...

# Response 200
{ /* address object */ }

# Errors
404: Address not found
```

### Update Address
```http
PATCH /api/accounts/addresses/{id}/
Authorization: Token abc123...

# Request
{
    "city_en": "Delhi"
}

# Response 200
{ /* updated address object */ }
```

### Delete Address
```http
DELETE /api/accounts/addresses/{id}/
Authorization: Token abc123...

# Response 200
{
    "message": "Address deleted successfully."
}
```

### Set Default Address
```http
POST /api/accounts/addresses/set-default/
Authorization: Token abc123...

# Request
{
    "address_id": 15
}

# Response 200
{
    "message": "Default address updated."
}

# Errors
404: Address not found
```

---

## 4. Utility Endpoints

### Pincode Lookup
```http
GET /api/accounts/pincode/lookup/?pincode=400001

# Response 200
[
    {
        "id": 1,
        "pincode": "400001",
        "place_name": "Fort",
        "district": "Mumbai",
        "state": "Maharashtra",
        "latitude": 18.9388,
        "longitude": 72.8354
    }
]

# Errors
400: Pincode is required / Invalid pincode format
404: Pincode not found
```

### Pincode Search
```http
GET /api/accounts/pincode/search/?q=Mumbai&state=Maharashtra

# Response 200
[ /* array of pincode objects */ ]

# Errors
400: Query must be at least 3 characters
```

### Check App Version
```http
POST /api/accounts/app-version/check/

# Request
{
    "version": "1.0.5",
    "platform": "android"           // android|ios
}

# Response 200
{
    "update_available": true,
    "force_update": false,
    "latest_version": "1.1.0",
    "release_notes": "Bug fixes and improvements",
    "download_url": null
}
```

### List Policies
```http
GET /api/accounts/policies/

# Response 200
[
    {
        "id": 1,
        "name": "Terms of Service",
        "policy_type": "terms",
        "version": "1.0",
        "updated_at": "2024-01-01T00:00:00Z"
    }
]
```

### Get Policy
```http
GET /api/accounts/policies/{type}/
# type: terms|privacy|refund|cancellation|delivery

# Response 200
{
    "id": 1,
    "name": "Terms of Service",
    "policy_type": "terms",
    "content": "Full policy content here...",
    "version": "1.0",
    "updated_at": "2024-01-01T00:00:00Z"
}

# Errors
404: Policy not found
```

### Apply Referral
```http
POST /api/accounts/referral/apply/
Authorization: Token abc123...

# Request
{
    "referral_code": "XYZ98765"
}

# Response 200
{
    "message": "Referral code applied successfully."
}

# Errors
400: Invalid referral code / Already used referral / Cannot use own code
```

### Get Referral Stats
```http
GET /api/accounts/referral/stats/
Authorization: Token abc123...

# Response 200
{
    "referral_code": "ABC12345",
    "total_referrals": 10,
    "successful_referrals": 8
}
```

### Contact Us
```http
POST /api/accounts/contact/

# Request
{
    "name": "John Doe",
    "email": "john@example.com",
    "mobile": "9876543210",
    "subject": "Need help",
    "message": "I have a question about..."
}

# Response 200
{
    "message": "Your message has been submitted. We will get back to you soon."
}
```

### Submit Feedback
```http
POST /api/accounts/feedback/
Authorization: Token abc123...

# Request
{
    "rating": 5,
    "feedback": "Great app!",
    "category": "app"               // app|delivery|support|other
}

# Response 200
{
    "message": "Thank you for your feedback!"
}
```

### Health Check
```http
GET /api/accounts/health/

# Response 200
{
    "status": "healthy",
    "timestamp": "2024-01-15T10:30:00Z"
}
```

---

## 5. Admin Endpoints

All admin endpoints require `IsAdminUser` permission.

### Users
```http
GET    /api/accounts/admin/users/                    # List users
GET    /api/accounts/admin/users/?type=customer      # Filter by type
GET    /api/accounts/admin/users/?search=john        # Search
POST   /api/accounts/admin/users/                    # Create user
GET    /api/accounts/admin/users/{id}/               # Get user
PUT    /api/accounts/admin/users/{id}/               # Update user
DELETE /api/accounts/admin/users/{id}/               # Delete user
POST   /api/accounts/admin/users/{id}/activate/      # Activate user
POST   /api/accounts/admin/users/{id}/deactivate/    # Deactivate user
POST   /api/accounts/admin/users/{id}/verify_email/  # Verify email
POST   /api/accounts/admin/users/{id}/verify_mobile/ # Verify mobile
POST   /api/accounts/admin/users/{id}/verify_kyc/    # Verify KYC (type: aadhar|pan|all)
GET    /api/accounts/admin/users/{id}/addresses/     # Get user addresses
GET    /api/accounts/admin/users/{id}/referrals/     # Get user referrals
GET    /api/accounts/admin/users/stats/              # User statistics
```

### Addresses
```http
GET    /api/accounts/admin/addresses/
POST   /api/accounts/admin/addresses/
GET    /api/accounts/admin/addresses/{id}/
PUT    /api/accounts/admin/addresses/{id}/
DELETE /api/accounts/admin/addresses/{id}/
POST   /api/accounts/admin/addresses/{id}/set_default/
```

### Pincodes
```http
GET    /api/accounts/admin/pincodes/
POST   /api/accounts/admin/pincodes/
GET    /api/accounts/admin/pincodes/{id}/
PUT    /api/accounts/admin/pincodes/{id}/
DELETE /api/accounts/admin/pincodes/{id}/
GET    /api/accounts/admin/pincodes/states/          # List unique states
GET    /api/accounts/admin/pincodes/districts/?state=Maharashtra
POST   /api/accounts/admin/pincodes/bulk_create/     # Bulk import
```

### App Versions
```http
GET    /api/accounts/admin/app-versions/
POST   /api/accounts/admin/app-versions/
GET    /api/accounts/admin/app-versions/{id}/
PUT    /api/accounts/admin/app-versions/{id}/
DELETE /api/accounts/admin/app-versions/{id}/
GET    /api/accounts/admin/app-versions/latest/      # Latest per platform
```

### Policies
```http
GET    /api/accounts/admin/policies/
POST   /api/accounts/admin/policies/
GET    /api/accounts/admin/policies/{id}/
PUT    /api/accounts/admin/policies/{id}/
DELETE /api/accounts/admin/policies/{id}/
POST   /api/accounts/admin/policies/{id}/publish/
POST   /api/accounts/admin/policies/{id}/unpublish/
```

### OTP Verifications (Read-only)
```http
GET    /api/accounts/admin/otp-verifications/
GET    /api/accounts/admin/otp-verifications/?mobile=9876543210
DELETE /api/accounts/admin/otp-verifications/cleanup_expired/
```

---

## Error Response Format

### Validation Errors (400)
```json
{
    "field_name": ["Error message 1", "Error message 2"],
    "another_field": ["Error message"]
}
```

### General Errors
```json
{
    "error": "Human readable error message"
}
```

### HTTP Status Codes
| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request / Validation Error |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 429 | Too Many Requests |
| 500 | Server Error |

---

*Last Updated: April 2026*
