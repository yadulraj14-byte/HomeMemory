# HomeMemory REST API Reference

This document provides the verified API reference for the **HomeMemory (`HomeMemory-3`)** Django REST Framework backend and documents how the React single-page frontend consumes it.

> **Illustrative Examples Notice:** All usernames, family names, dates, amounts, and token strings shown in request/response examples are fictional, sanitized examples for documentation purposes only.

---

## 1. API Overview & Base URL

- **Backend Framework:** Django `6.1.2` + Django REST Framework `3.18.3` + `djangorestframework-simplejwt` `5.5.1`
- **Local Development Base URL:** `http://127.0.0.1:8000/api/` *(configured on the frontend via `VITE_API_BASE_URL`, falling back to `http://127.0.0.1:8000/api/` in `frontend/src/api.js`)*
- **Coverage Summary:** **`26` distinct `/api/...` paths** exposing **`41` core HTTP method/endpoint combinations** (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`), plus standard DRF `OPTIONS` (and `HEAD` where `GET` is supported).

---

## 2. Authentication, JWT Workflow & Session Security

HomeMemory uses stateless **JWT Bearer authentication** backed by Django SimpleJWT and a database token blacklist (`rest_framework_simplejwt.token_blacklist`).

### Configuration Defaults (`settings.py`)
- **Access Token Lifetime:** `5` minutes default (`JWT_ACCESS_TOKEN_MINUTES`)
- **Refresh Token Lifetime:** `1` day default (`JWT_REFRESH_TOKEN_DAYS`)
- **Refresh Rotation:** Disabled (`ROTATE_REFRESH_TOKENS = False`, `BLACKLIST_AFTER_ROTATION = False`)
- **Password Revocation Claim:** Enabled (`CHECK_REVOKE_TOKEN = True`) via custom `RevokeAwareTokenRefreshSerializer`

### Required Header for Protected Endpoints
```http
Authorization: Bearer <access_token>
Content-Type: application/json
```

### Login, Refresh & Logout Lifecycle
1. **Login (`POST /api/login/`):** Validates credentials and returns `{ "refresh": "<jwt>", "access": "<jwt>" }`. Records an `OutstandingToken` row.
2. **Authenticated Requests:** Clients include `Authorization: Bearer <access>` on all protected routes.
3. **Token Refresh (`POST /api/token/refresh/`):** Clients submit `{ "refresh": "<jwt>" }`. `RevokeAwareTokenRefreshSerializer` verifies the token is neither expired, blacklisted, missing its user, nor invalidated by a password hash change (`"The user's password has been changed."`), then returns a fresh `{ "access": "<jwt>" }`.
4. **Logout (`POST /api/logout/`):** Authenticated client submits `{ "refresh": "<jwt>" }` alongside its Bearer access token. `LogoutView` verifies ownership (`token user_id == request.user.pk`) and inserts a `BlacklistedToken` record so the refresh token can no longer be refreshed.

---

## 3. Common Conventions, Pagination & Error Formats

- **Plain Array List Responses:** No global `DEFAULT_PAGINATION_CLASS` is configured in `REST_FRAMEWORK`. Every collection `GET` endpoint returns an unpaginated JSON array (`[...]`).
- **CORS:** Controlled via `DJANGO_CORS_ALLOWED_ORIGINS` (`http://localhost:5173`, `http://127.0.0.1:5173`, `http://localhost:5174`, `http://127.0.0.1:5174` by default; `CORS_ALLOW_ALL_ORIGINS` defaults to `False`).
- **No-Family Response Differences:** When `request.user.family` is `None`:
  - List endpoints (`/api/families/`, `/members/`, `/assets/`, `/maintenance/`, `/expenses/`, `/warranties/`, `/notifications/`) return `200 OK` with `[]`.
  - Onboarding/admin endpoints (`/api/families/join-requests/pending/`, `/invitations/`, `/join-requests/<pk>/approve|reject/`, and `POST` creation views) raise `403 Forbidden`.
  - Summary & manual alert endpoints (`/api/families/dashboard/`, `/warranty-alerts/`, `/warranty-alerts/generate/`, `/maintenance-alerts/generate/`) return `200 OK` with `{"message": "You are not connected to a family yet."}`.
- **Mixed Error Response Keys:** Depending on whether an error originates from SimpleJWT, DRF field validation, DRF `PermissionDenied`/`404`, or a custom `GenericAPIView`, JSON error bodies may use `"detail"`, `"error"`, `"message"`, or field-keyed arrays/strings (`{"email": ["..."]}`).

### Standard HTTP Status Codes

| Code | Meaning in HomeMemory |
|---|---|
| `200 OK` | Successful `GET`, `PATCH`, `PUT`, `POST /login/`, `POST /token/refresh/`, `POST /logout/`, or action endpoint |
| `201 Created` | Resource created (`register/`, `families/`, `invitations/`, `join-requests/`, `assets/`, `maintenance/`, `expenses/`) |
| `204 No Content` | Successful `DELETE` on an asset, maintenance task, or expense |
| `400 Bad Request` | Validation error, unsupported/read-only field submitted, invalid/expired invitation, or invalid token payload |
| `401 Unauthorized` | Missing/expired/invalid JWT Bearer token, wrong login credentials, or blacklisted/revoked refresh token |
| `403 Forbidden` | Valid JWT, but role/ownership rule denies access (e.g., non-admin action, personal-asset bypass attempt, no-family write) |
| `404 Not Found` | Resource ID does not exist or belongs to another family / another notification recipient |
| `405 Method Not Allowed` | Disallowed HTTP method (e.g., `PUT /api/profile/`, `POST /api/families/notifications/`, `PUT`/`DELETE /api/families/notifications/<pk>/`) |

---

## 4. Complete Endpoint Inventory (26 Paths / 41 Core Operations)

### A. Authentication & User Profile (`5` paths, `6` core operations)

#### 1. Register User
- **Method & Path:** `POST /api/register/`
- **Auth & Permission:** None (`authentication_classes = []`, `permission_classes = [AllowAny]`; invalid/expired `Authorization` headers are ignored)
- **Frontend Usage:** **Frontend-integrated** (`Register.jsx`)
- **Request Body (`RegisterSerializer`):**
  ```json
  {
    "username": "ananya_k",
    "first_name": "Ananya",
    "last_name": "Kapoor",
    "email": "Ananya.Kapoor@example.com",
    "password": "ExampleStrongPass!2026",
    "phone": "+91 9800000001",
    "family_role": "daughter"
  }
  ```
  - Required: `username`, `email`, `password`, `family_role` (`father`, `mother`, `son`, `daughter`).
  - Optional: `first_name`, `last_name`, `phone` (max `15` chars; blanks allowed, `null` rejected).
- **Success Response (`201 Created`):**
  ```json
  {
    "username": "ananya_k",
    "first_name": "Ananya",
    "last_name": "Kapoor",
    "email": "ananya.kapoor@example.com",
    "phone": "+91 9800000001",
    "family_role": "daughter"
  }
  ```
- **Validation & Errors (`400 Bad Request`):** Rejects non-dict payloads, any extra/protected field outside `ALLOWED_REGISTER_FIELDS` (`family`, `is_family_admin`, `is_staff`, `is_superuser`, `profile_picture`, `id`, etc. — including `multipart` `profile_picture` uploads) with `"This field cannot be set during registration."`, duplicate usernames, blank/invalid/duplicate (case-insensitive) emails, and passwords failing Django `AUTH_PASSWORD_VALIDATORS`. Always assigns `family=None` and `is_family_admin=False`.

---

#### 2. Obtain JWT Pair (Login)
- **Method & Path:** `POST /api/login/`
- **Auth & Permission:** Public (`TokenObtainPairView`, `authentication_classes = ()`, `permission_classes = ()`)
- **Frontend Usage:** **Frontend-integrated** (`Login.jsx`)
- **Request Body:**
  ```json
  {
    "username": "ananya_k",
    "password": "ExampleStrongPass!2026"
  }
  ```
- **Success Response (`200 OK`):**
  ```json
  {
    "refresh": "<jwt-refresh-token>",
    "access": "<jwt-access-token>"
  }
  ```
- **Errors:** `400 Bad Request` (missing `username` or `password`), `401 Unauthorized` (`{"detail": "No active account found with the given credentials"}`).

---

#### 3. Refresh JWT Access Token
- **Method & Path:** `POST /api/token/refresh/`
- **Auth & Permission:** Public (`TokenRefreshView` configured with `RevokeAwareTokenRefreshSerializer`)
- **Frontend Usage:** **Frontend-integrated** (`api.js` automatic `401` interceptor)
- **Request Body:**
  ```json
  {
    "refresh": "<jwt-refresh-token>"
  }
  ```
- **Success Response (`200 OK`):**
  ```json
  {
    "access": "<new-jwt-access-token>"
  }
  ```
- **Errors:** `400 Bad Request` (missing `refresh`), `401 Unauthorized` (invalid, expired, blacklisted, wrong token type, or `"The user's password has been changed."`).

---

#### 4. Logout & Blacklist Refresh Token
- **Method & Path:** `POST /api/logout/`
- **Auth & Permission:** `JWTAuthentication` + `IsAuthenticated`
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `handleLogout`)
- **Request Body:**
  ```json
  {
    "refresh": "<jwt-refresh-token>"
  }
  ```
- **Success Response (`200 OK`):**
  ```json
  {
    "message": "Logged out successfully."
  }
  ```
- **Errors:** `400 Bad Request` (`"Refresh token is required."` or `"Invalid or expired refresh token."`), `401 Unauthorized` (missing/invalid access token), `403 Forbidden` (`"You cannot log out a token that belongs to another user."`).

---

#### 5. View Current User Profile
- **Method & Path:** `GET /api/profile/`
- **Auth & Permission:** `IsAuthenticated` (`ProfileView`, `http_method_names = ['get', 'patch', 'head', 'options']`)
- **Frontend Usage:** **Frontend-integrated** (`App.jsx`)
- **Success Response (`200 OK`):**
  ```json
  {
    "message": "Welcome to HomeMemory!",
    "id": 12,
    "username": "ananya_k",
    "first_name": "Ananya",
    "last_name": "Kapoor",
    "email": "ananya.kapoor@example.com",
    "phone": "+91 9800000001",
    "family_role": "daughter",
    "family": 4,
    "family_name": "Kapoor Home",
    "is_family_admin": false
  }
  ```
  *(When the user has no family, `"family": null` and `"family_name": null`.)*
- **Errors:** `401 Unauthorized`, `405 Method Not Allowed` (for `PUT`/`POST`/`DELETE`).

---

#### 6. Partially Update Current User Profile
- **Method & Path:** `PATCH /api/profile/`
- **Auth & Permission:** `IsAuthenticated` (self-only)
- **Frontend Usage:** **Backend-only** *(no profile-editing UI exists in React)*
- **Request Body (`ProfileSerializer` — writable fields: `first_name`, `last_name`, `email`, `phone`):**
  ```json
  {
    "first_name": "Ananya",
    "phone": "+91 9800000099"
  }
  ```
- **Success Response (`200 OK`):** Returns `"message": "Profile updated successfully."` plus the full `ProfileSerializer` fields above.
- **Validation & Errors (`400 Bad Request`):** Rejects `null` or non-string values, invalid email syntax (`>254` chars), phone numbers `>15` chars, and any read-only field (`id`, `username`, `family`, `family_name`, `family_role`, `is_family_admin`, `profile_picture`) atomically with `"This profile field is read-only and cannot be modified."`.

---

### B. Family Workspace, Invitations & Join Requests (`8` paths, `9` core operations)

#### 7. List User's Family
- **Method & Path:** `GET /api/families/`
- **Auth & Permission:** `IsAuthenticated`
- **Frontend Usage:** **Backend-only** *(frontend obtains `family` and `family_name` via `GET /api/profile/`)*
- **Success Response (`200 OK`):** Array containing the user's single family (`[{"id": 4, "name": "Kapoor Home", "created_at": "2026-01-15T10:30:00+05:30"}]`) or `[]` if `user.family` is `None`.

---

#### 8. Create Family Workspace
- **Method & Path:** `POST /api/families/`
- **Auth & Permission:** `IsAuthenticated`; caller must have `user.family is None`
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `handleCreateFamily`)
- **Request Body:**
  ```json
  {
    "name": "Kapoor Home"
  }
  ```
- **Success Response (`201 Created`):**
  ```json
  {
    "id": 4,
    "name": "Kapoor Home",
    "created_at": "2026-01-15T10:30:00+05:30"
  }
  ```
  *Side effect (atomic):* Assigns `user.family = family` and `user.is_family_admin = True`.
- **Errors:** `400 Bad Request` (missing/invalid `name`), `403 Forbidden` (`"You already belong to a family."`).

---

#### 9. List Family Members
- **Method & Path:** `GET /api/families/members/`
- **Auth & Permission:** `IsAuthenticated`
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `fetchFamilyMembers`)
- **Success Response (`200 OK`):** Array of `FamilyMemberSerializer` objects (or `[]` if no family):
  ```json
  [
    {
      "id": 12,
      "username": "ananya_k",
      "first_name": "Ananya",
      "last_name": "Kapoor",
      "family_role": "daughter",
      "phone": "+91 9800000001"
    }
  ]
  ```
  *(Note: `profile_picture` is not exposed by `FamilyMemberSerializer`.)*

---

#### 10. Create Family Invitation Code
- **Method & Path:** `POST /api/families/invitations/`
- **Auth & Permission:** `IsAuthenticated` + must belong to a family + `is_family_admin=True`
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `handleGenerateInvitation`)
- **Request Body:** None required (`family`, `code`, `expires_at`, `is_active`, `created_at` are server-assigned/read-only).
- **Success Response (`201 Created`):**
  ```json
  {
    "id": 7,
    "family": 4,
    "code": "<32-char-url-safe-random-token>",
    "expires_at": "2026-01-22T10:30:00+05:30",
    "is_active": true,
    "created_at": "2026-01-15T10:30:00+05:30"
  }
  ```
- **Errors:** `403 Forbidden` (`"You must belong to a family to create invitations."` or `"Only a family administrator can create invitations."`).

---

#### 11. Deactivate Family Invitation Code
- **Method & Path:** `POST /api/families/invitations/<int:pk>/deactivate/`
- **Auth & Permission:** `IsAuthenticated` + `is_family_admin=True` within same family
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `handleDeactivateInvitation`)
- **Path Parameter:** `pk` (integer invitation ID)
- **Success Response (`200 OK`):** `{"message": "Invitation deactivated successfully."}`
- **Errors:** `400 Bad Request` (`"Invitation is already inactive."`), `403 Forbidden` (not family admin / no family), `404 Not Found` (`{"error": "Invitation not found."}` — including cross-family IDs).

---

#### 12. Submit Family Join Request
- **Method & Path:** `POST /api/families/join-requests/`
- **Auth & Permission:** `IsAuthenticated`; caller must have `user.family is None`
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `handleSubmitJoinRequest` sends both `code` and `invitation_code`)
- **Request Body:** Accepts either `"code"` or `"invitation_code"` as a non-empty string (`"code"` takes precedence if both are sent):
  ```json
  {
    "code": "<invitation-code>"
  }
  ```
- **Success Response (`201 Created`):**
  ```json
  {
    "id": 9,
    "family": 4,
    "user": 15,
    "username": "rohan_k",
    "first_name": "Rohan",
    "last_name": "Kapoor",
    "family_role": "son",
    "invitation": 7,
    "status": "pending",
    "requested_at": "2026-01-16T09:15:00+05:30",
    "reviewed_at": null,
    "reviewed_by": null
  }
  ```
- **Errors:**
  - `400 Bad Request`: invalid payload, missing/non-string/blank code, invalid/expired/inactive invitation (`"Invalid, expired, or inactive invitation code."`), or duplicate pending request (`"You already have a pending request for this family."` — protected by `transaction.atomic()` + `IntegrityError` handling against `unique_pending_family_join_request`).
  - `403 Forbidden`: `"You already belong to a family."`

---

#### 13. List Pending Join Requests
- **Method & Path:** `GET /api/families/join-requests/pending/`
- **Auth & Permission:** `IsAuthenticated` + `family` + `is_family_admin=True`
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `fetchJoinRequests`)
- **Behavior:** Returns pending requests (`status='pending'`) for the admin's family ordered newest-first (`-requested_at`), excluding stale requests from users who have already joined another family (`user__family__isnull=True`).
- **Success Response (`200 OK`):** Array of `FamilyJoinRequestSerializer` objects (see item 12).
- **Errors:** `403 Forbidden` (`"Only a family administrator can view join requests."`).

---

#### 14. Approve Join Request
- **Method & Path:** `POST /api/families/join-requests/<int:pk>/approve/`
- **Auth & Permission:** `IsAuthenticated` + `is_family_admin=True` in same family
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `handleApproveRequest`)
- **Path Parameter:** `pk` (integer join request ID)
- **Behavior:** Acquires atomic row locks (`select_for_update()`), sets `member.family = admin.family` and `member.is_family_admin = False`, and marks `status='approved'`, `reviewed_by=admin`, `reviewed_at`.
- **Success Response (`200 OK`):** `{"message": "rohan_k has successfully joined Kapoor Home."}`
- **Errors:** `400 Bad Request` (`"This user already belongs to a family."`), `403 Forbidden` (not family admin), `404 Not Found` (`"Pending join request not found."`).

---

#### 15. Reject Join Request
- **Method & Path:** `POST /api/families/join-requests/<int:pk>/reject/`
- **Auth & Permission:** `IsAuthenticated` + `is_family_admin=True` in same family
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `handleRejectRequest`)
- **Path Parameter:** `pk` (integer join request ID)
- **Success Response (`200 OK`):** `{"message": "Join request rejected successfully."}`
- **Errors:** `403 Forbidden` (not family admin), `404 Not Found` (`"Pending join request not found."`).

---

### C. Household Assets (`2` paths, `6` core operations)

#### 16. List Family Assets
- **Method & Path:** `GET /api/families/assets/`
- **Auth & Permission:** `IsAuthenticated` (all family members view both personal and shared assets within their family; returns `[]` if user has no family)
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `fetchAssets`)
- **Success Response (`200 OK`):** Array of `AssetSerializer` objects:
  ```json
  [
    {
      "id": 21,
      "family": 4,
      "ownership_type": "personal",
      "owner": 12,
      "owner_name": "Ananya Kapoor",
      "owner_username": "ananya_k",
      "owner_role": "daughter",
      "purchased_by": 12,
      "purchased_by_name": "Ananya Kapoor",
      "name": "Study Laptop",
      "category": "electronics",
      "brand": "ExampleBrand",
      "purchase_date": "2026-01-05",
      "purchase_price": "55000.00",
      "warranty_expiry": "2027-01-05",
      "notes": "Extended warranty card saved",
      "created_at": "2026-01-15T11:00:00+05:30"
    }
  ]
  ```
  *(For `shared` assets, `"owner": null` and `"owner_name": "Shared Family Asset"`.)*

---

#### 17. Create Asset
- **Method & Path:** `POST /api/families/assets/`
- **Auth & Permission:** `IsAuthenticated` + must belong to a family
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `addSampleAsset`)
- **Request Body:**
  ```json
  {
    "name": "Living Room Air Conditioner",
    "ownership_type": "shared",
    "owner": null,
    "purchased_by": 10,
    "category": "appliances",
    "brand": "ExampleCool",
    "purchase_date": "2026-01-10",
    "purchase_price": 42000,
    "warranty_expiry": "2027-01-10",
    "notes": "Mounted in hall"
  }
  ```
  - Defaults: `ownership_type` defaults to `'personal'` (`owner` defaults to `request.user` when personal; must be `null` when `'shared'`). `purchased_by` defaults to `request.user`.
  - Categories: `electronics`, `appliances`, `furniture`, `vehicles`, `other`.
- **Success Response (`201 Created`):** `AssetSerializer` object. Immediately executes `sync_asset_warranty_notifications(asset, include_expired=True)`.
- **Validation & Errors:**
  - `400 Bad Request`: `purchase_price < 0.01`, `purchase_date` in the future, `warranty_expiry < purchase_date`, non-null `owner` on `shared` asset, or cross-family `owner`/`purchased_by`.
  - `403 Forbidden`: User has no family, or non-admin tries to assign a new `personal` asset to another member.

---

#### 18. Retrieve Single Asset
- **Method & Path:** `GET /api/families/assets/<int:pk>/`
- **Auth & Permission:** `IsAuthenticated` (must belong to same family)
- **Frontend Usage:** **Backend-only**
- **Success Response (`200 OK`):** Single `AssetSerializer` object.
- **Errors:** `404 Not Found` (missing, no family, or cross-family asset).

---

#### 19. Update Asset (`PUT` & `PATCH`)
- **Methods & Path:** `PUT /api/families/assets/<int:pk>/` *(full)* and `PATCH /api/families/assets/<int:pk>/` *(partial)*
- **Auth & Permission:** `IsAuthenticated` + strict ownership rules:
  - **Personal asset:** Only `asset.owner == user` can update (no Family Admin bypass). Ordinary owner transfer while editing is blocked.
  - **Shared asset:** Any family member can edit ordinary details; only `is_family_admin=True` may convert `shared -> personal` (assigning a family member `owner`) or assign `owner`, and only admins may convert their own `personal -> shared`.
- **Frontend Usage:** `PATCH` is **Frontend-integrated** (`App.jsx` `handleUpdateAsset`); `PUT` is **Backend-only**.
- **Success Response (`200 OK`):** Updated `AssetSerializer`. Re-syncs and cleans up stale unread warranty notifications (`sync_cleanup=True`) if `name`, `warranty_expiry`, or ownership changed.
- **Errors:** `400 Bad Request` (validation or missing/shared-with-owner error), `403 Forbidden` (ownership/admin rule violated), `404 Not Found` (cross-family).

---

#### 20. Delete Asset
- **Method & Path:** `DELETE /api/families/assets/<int:pk>/`
- **Auth & Permission:** `IsAuthenticated`:
  - **Personal asset:** `asset.owner == user` only (Family Admins cannot delete another member's personal asset).
  - **Shared asset:** `is_family_admin=True` only.
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `deleteAsset`)
- **Success Response (`204 No Content`)** *(Cascades deletion to associated `Maintenance` rows; sets `Notification.asset` to `NULL` to retain warranty alert history.)*
- **Errors:** `403 Forbidden`, `404 Not Found`.

---

### D. Maintenance Tasks (`2` paths, `6` core operations)

#### 21. List Maintenance Tasks
- **Method & Path:** `GET /api/families/maintenance/`
- **Auth & Permission:** `IsAuthenticated` (`[]` if no family; scoped to `user.family`)
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `fetchMaintenance`)
- **Success Response (`200 OK`):** Array of `MaintenanceSerializer` objects:
  ```json
  [
    {
      "id": 14,
      "family": 4,
      "asset": 21,
      "title": "Clean AC Filter",
      "description": "Quarterly indoor coil wash",
      "due_date": "2026-02-01",
      "status": "pending",
      "cost": "0.00",
      "created_by": 10,
      "created_at": "2026-01-15T12:00:00+05:30"
    }
  ]
  ```

---

#### 22. Create Maintenance Task
- **Method & Path:** `POST /api/families/maintenance/`
- **Auth & Permission:** `IsAuthenticated` + family membership:
  - **Personal asset:** Only the asset's `owner` may create tasks (no admin bypass).
  - **Shared asset:** Any family member may create tasks.
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `handleCreateMaintenance`)
- **Request Body:**
  ```json
  {
    "asset": 21,
    "title": "Clean AC Filter",
    "description": "Quarterly indoor coil wash",
    "due_date": "2026-02-01",
    "status": "pending",
    "cost": 0
  }
  ```
  - `status` choices: `pending` (default), `in_progress`, `completed`.
  - `cost`: optional decimal or `null` (`>= 0`, so zero-cost `0` is valid).
- **Success Response (`201 Created`):** `MaintenanceSerializer` object. Immediately generates `reminder_stage='created'` notifications via `create_maintenance_notification_safely()` (for personal-asset owner or all shared family members).
- **Errors:** `400 Bad Request` (cross-family `asset`, `cost < 0`, invalid `status`), `403 Forbidden` (no family or personal-asset non-owner).

---

#### 23. Retrieve Maintenance Task
- **Method & Path:** `GET /api/families/maintenance/<int:pk>/`
- **Auth & Permission:** `IsAuthenticated` (same family)
- **Frontend Usage:** **Backend-only**
- **Success Response (`200 OK`):** Single `MaintenanceSerializer` object.
- **Errors:** `404 Not Found`.

---

#### 24. Update Maintenance Task (`PUT` & `PATCH`)
- **Methods & Path:** `PUT /api/families/maintenance/<int:pk>/` and `PATCH /api/families/maintenance/<int:pk>/`
- **Auth & Permission:** `IsAuthenticated`:
  - **Personal asset:** Only the personal asset owner may update (no admin bypass).
  - **Shared asset:** Any family member may edit or update `status`.
  - **Asset reassignment:** If `asset` changes, permission is validated on **both** the original asset and the target asset (`_ensure_maintenance_asset_permission`).
- **Frontend Usage:** `PATCH` is **Frontend-integrated** (`App.jsx` `handleUpdateMaintenance` and status toggle `handleUpdateMaintenanceStatus`); `PUT` is **Backend-only**.
- **Success Response (`200 OK`):** Updated `MaintenanceSerializer`.
- **Errors:** `400 Bad Request` (cross-family target `asset`, `cost < 0`), `403 Forbidden`, `404 Not Found`.

---

#### 25. Delete Maintenance Task
- **Method & Path:** `DELETE /api/families/maintenance/<int:pk>/`
- **Auth & Permission:** `IsAuthenticated`:
  - **Personal asset:** Personal asset `owner` only (no admin bypass).
  - **Shared asset:** `is_family_admin=True` only.
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `handleDeleteMaintenance`)
- **Success Response (`204 No Content`)** *(Cascades deletion to linked maintenance `Notification` rows.)*
- **Errors:** `403 Forbidden`, `404 Not Found`.

---

### E. Household Expenses (`2` paths, `6` core operations)

#### 26. List Expenses
- **Method & Path:** `GET /api/families/expenses/`
- **Auth & Permission:** `IsAuthenticated` (`[]` if no family; scoped to `user.family`)
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `fetchExpenses`)
- **Success Response (`200 OK`):** Array of `ExpenseSerializer` objects:
  ```json
  [
    {
      "id": 8,
      "family": 4,
      "title": "Monthly Electricity Bill",
      "category": "utilities",
      "amount": "2450.50",
      "expense_date": "2026-01-12",
      "description": "January billing cycle",
      "paid_by": 10,
      "paid_by_name": "Rajesh Kapoor",
      "created_at": "2026-01-15T12:15:00+05:30"
    }
  ]
  ```

---

#### 27. Create Expense
- **Method & Path:** `POST /api/families/expenses/`
- **Auth & Permission:** `IsAuthenticated` + must belong to a family
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `handleAddExpense`)
- **Request Body:**
  ```json
  {
    "title": "Monthly Electricity Bill",
    "category": "utilities",
    "amount": 2450.5,
    "expense_date": "2026-01-12",
    "description": "January billing cycle",
    "paid_by": 10
  }
  ```
  - `category` choices: `utilities`, `groceries`, `maintenance`, `repairs`, `furniture`, `other` (default `'other'`).
  - `paid_by`: optional member user ID within same family; defaults to logged-in user.
- **Success Response (`201 Created`):** `ExpenseSerializer` object.
- **Errors:** `400 Bad Request` (`amount < Decimal('0.01')`, future `expense_date`, cross-family `paid_by`), `403 Forbidden` (no family).

---

#### 28. Retrieve Expense
- **Method & Path:** `GET /api/families/expenses/<int:pk>/`
- **Auth & Permission:** `IsAuthenticated` (same family)
- **Frontend Usage:** **Backend-only**
- **Success Response (`200 OK`):** Single `ExpenseSerializer` object.
- **Errors:** `404 Not Found`.

---

#### 29. Update Expense (`PUT` & `PATCH`)
- **Methods & Path:** `PUT /api/families/expenses/<int:pk>/` and `PATCH /api/families/expenses/<int:pk>/`
- **Auth & Permission:** `IsAuthenticated` + **only `expense.paid_by == user` or `is_family_admin=True`** may update.
- **Frontend Usage:** `PATCH` is **Frontend-integrated** (`App.jsx` `handleUpdateExpense`); `PUT` is **Backend-only**.
- **Success Response (`200 OK`):** Updated `ExpenseSerializer`.
- **Errors:** `400 Bad Request` (validation rules above), `403 Forbidden`, `404 Not Found`.

---

#### 30. Delete Expense
- **Method & Path:** `DELETE /api/families/expenses/<int:pk>/`
- **Auth & Permission:** `IsAuthenticated` + **`is_family_admin=True` ONLY** (even the member who paid cannot delete if non-admin).
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `handleDeleteExpense`)
- **Success Response (`204 No Content`)**
- **Errors:** `403 Forbidden` (`"Only a family administrator can delete expenses."`), `404 Not Found`.

---

### F. Warranties & Server Dashboard (`3` paths, `3` core operations)

#### 31. List Assets with Warranties
- **Method & Path:** `GET /api/families/warranties/`
- **Auth & Permission:** `IsAuthenticated` (`[]` if no family)
- **Frontend Usage:** **Backend-only** *(React `Warranties` tab derives warranty views from `GET /api/families/assets/`)*
- **Success Response (`200 OK`):** Array of `AssetSerializer` records where `warranty_expiry` is not `null`, ordered ascending by `warranty_expiry`.

---

#### 32. List Upcoming Warranty Alerts (Next 30 Days)
- **Method & Path:** `GET /api/families/warranty-alerts/`
- **Auth & Permission:** `IsAuthenticated`
- **Frontend Usage:** **Backend-only**
- **Success Response (`200 OK`):**
  ```json
  {
    "count": 1,
    "warranty_alerts": [
      {
        "id": 21,
        "name": "Study Laptop",
        "warranty_expiry": "2026-02-01"
      }
    ]
  }
  ```
  *(Note: Full `AssetSerializer` fields are returned inside `warranty_alerts`. If user has no family, returns `200 OK`: `{"message": "You are not connected to a family yet."}`.)*

---

#### 33. Family Dashboard Summary
- **Method & Path:** `GET /api/families/dashboard/`
- **Auth & Permission:** `IsAuthenticated`
- **Frontend Usage:** **Backend-only** *(React `Overview` computes metrics and `homeInsights` client-side using `useMemo` from fetched family lists)*
- **Success Response (`200 OK`):**
  ```json
  {
    "family_name": "Kapoor Home",
    "total_assets": 6,
    "total_expenses": 14250.5,
    "total_expense_records": 4,
    "pending_maintenance": 2,
    "in_progress_maintenance": 1,
    "completed_maintenance": 3,
    "assets_with_warranty": 4,
    "upcoming_maintenance": 3
  }
  ```
  *(If user has no family, returns `200 OK`: `{"message": "You are not connected to a family yet."}`.)*

---

### G. Notifications & Alert Generation (`4` paths, `5` core operations)

#### 34. List User's Notifications
- **Method & Path:** `GET /api/families/notifications/`
- **Auth & Permission:** `IsAuthenticated` (`NotificationListCreateView`, `ListAPIView` — `POST` disabled -> `405`)
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `fetchNotifications`)
- **Behavior:** Returns notifications where `recipient=request.user` and `family=request.user.family`, ordered newest-first (`-created_at`). Family Admins cannot view other members' notifications. Returns `[]` if no family.
- **Success Response (`200 OK`):**
  ```json
  [
    {
      "id": 31,
      "family": 4,
      "recipient": 12,
      "asset": 21,
      "maintenance": null,
      "title": "Warranty Expiring Soon: Study Laptop",
      "message": "The warranty for Study Laptop expires on 2026-02-01. Please check the warranty details and plan any necessary service.",
      "notification_type": "warranty",
      "reminder_stage": "30_days",
      "is_read": false,
      "created_at": "2026-01-15T09:00:00+05:30"
    }
  ]
  ```

---

#### 35. Retrieve Single Notification
- **Method & Path:** `GET /api/families/notifications/<int:pk>/`
- **Auth & Permission:** `IsAuthenticated` (must match `recipient=user` and `family=user.family`)
- **Frontend Usage:** **Backend-only**
- **Success Response (`200 OK`):** Single `NotificationSerializer` object.
- **Errors:** `404 Not Found` (missing, cross-family, or belonging to another family member).

---

#### 36. Mark Notification Read / Unread
- **Method & Path:** `PATCH /api/families/notifications/<int:pk>/`
- **Auth & Permission:** `IsAuthenticated` (recipient-only; `PUT` disallowed -> `405`)
- **Frontend Usage:** **Frontend-integrated** (`App.jsx` `markNotificationAsRead` sends `{ is_read: true }`)
- **Request Body (`NotificationReadStatusSerializer`):**
  ```json
  {
    "is_read": true
  }
  ```
- **Success Response (`200 OK`):** Returns the updated full `NotificationSerializer` object.
- **Errors:**
  - `400 Bad Request`: Rejects requests containing any field other than `is_read` (`id`, `family`, `recipient`, `asset`, `maintenance`, `title`, `message`, `notification_type`, `reminder_stage`, `created_at`) with `"This notification field cannot be modified."` without applying partial changes.
  - `404 Not Found`: Another user's or cross-family notification.
  - `405 Method Not Allowed`: `PUT` or `DELETE`.

---

#### 37. Generate Warranty Notifications On-Demand
- **Method & Path:** `POST /api/families/warranty-alerts/generate/`
- **Auth & Permission:** `IsAuthenticated` *(any authenticated family member)*
- **Frontend Usage:** **Backend-only**
- **Behavior:** Scans family assets expiring within `today`..`today + 30 days` and creates `30_days` stage warranty alerts (`include_expired=False`) safely under DB uniqueness protection.
- **Success Response (`200 OK`):**
  ```json
  {
    "message": "Warranty notification check completed.",
    "assets_checked": 2,
    "notifications_created": 1
  }
  ```
  *(If user has no family, returns `200 OK`: `{"message": "You are not connected to a family yet."}`.)*

---

#### 38. Generate Maintenance Notifications On-Demand
- **Method & Path:** `POST /api/families/maintenance-alerts/generate/`
- **Auth & Permission:** `IsAuthenticated` *(any authenticated family member)*
- **Frontend Usage:** **Backend-only**
- **Behavior:** Calls shared `generate_maintenance_notifications(family_id=user.family_id)` (`notification_services.py`), checking `pending`/`in_progress` tasks for stages `30_days`, `7_days`, `3_days`, `1_day`, `due_today`, and `overdue` inside `transaction.atomic()` savepoints.
- **Success Response (`200 OK`):**
  ```json
  {
    "message": "Maintenance reminder check completed.",
    "tasks_checked": 4,
    "notifications_created": 2
  }
  ```
  *(If user has no family, returns `200 OK`: `{"message": "You are not connected to a family yet."}`.)*

---

## 5. Complete Method / Path Count Matrix (`41` Core Operations)

| # | Path | Supported Core Methods | Count |
|---|---|---|---|
| 1 | `/api/register/` | `POST` | 1 |
| 2 | `/api/login/` | `POST` | 1 |
| 3 | `/api/token/refresh/` | `POST` | 1 |
| 4 | `/api/logout/` | `POST` | 1 |
| 5 | `/api/profile/` | `GET`, `PATCH` | 2 |
| 6 | `/api/families/` | `GET`, `POST` | 2 |
| 7 | `/api/families/members/` | `GET` | 1 |
| 8 | `/api/families/invitations/` | `POST` | 1 |
| 9 | `/api/families/invitations/<int:pk>/deactivate/` | `POST` | 1 |
| 10 | `/api/families/join-requests/` | `POST` | 1 |
| 11 | `/api/families/join-requests/pending/` | `GET` | 1 |
| 12 | `/api/families/join-requests/<int:pk>/approve/` | `POST` | 1 |
| 13 | `/api/families/join-requests/<int:pk>/reject/` | `POST` | 1 |
| 14 | `/api/families/assets/` | `GET`, `POST` | 2 |
| 15 | `/api/families/assets/<int:pk>/` | `GET`, `PUT`, `PATCH`, `DELETE` | 4 |
| 16 | `/api/families/maintenance/` | `GET`, `POST` | 2 |
| 17 | `/api/families/maintenance/<int:pk>/` | `GET`, `PUT`, `PATCH`, `DELETE` | 4 |
| 18 | `/api/families/expenses/` | `GET`, `POST` | 2 |
| 19 | `/api/families/expenses/<int:pk>/` | `GET`, `PUT`, `PATCH`, `DELETE` | 4 |
| 20 | `/api/families/warranties/` | `GET` | 1 |
| 21 | `/api/families/warranty-alerts/` | `GET` | 1 |
| 22 | `/api/families/dashboard/` | `GET` | 1 |
| 23 | `/api/families/notifications/` | `GET` | 1 |
| 24 | `/api/families/notifications/<int:pk>/` | `GET`, `PATCH` | 2 |
| 25 | `/api/families/warranty-alerts/generate/` | `POST` | 1 |
| 26 | `/api/families/maintenance-alerts/generate/` | `POST` | 1 |
| **Total** | **`26` distinct paths** | — | **`41`** |

---

## 6. Frontend Integration Architecture (`api.js`, `Login.jsx`, `Register.jsx`, `App.jsx`)

- **Axios Client & Interceptors (`frontend/src/api.js`):**
  - Uses two instances: `api` (with request/response interceptors) and `refreshClient` (interceptor-free, preventing recursive refresh loops).
  - Public auth paths (`login/`, `register/`, `token/refresh/`) are matched via normalized URL comparison (`PUBLIC_AUTH_ENDPOINTS`), never receive an `Authorization` header, and never trigger automatic refresh on `401`.
  - Protected `401` responses share a single in-flight `refreshPromise` so simultaneous expired calls trigger one refresh request and all retry with `_retry = true`.
  - Refresh failure clears both `access_token` and `refresh_token` from `localStorage` and navigates to `/login` only when `window.location.pathname` normalizes to `/dashboard` (setting `sessionStorage.hm_session_expired = '1'`).
- **Cross-Tab Logout Sync (`App.jsx`):** Listens to browser `storage` events for `access_token` / `refresh_token` removal and clears React session state across open tabs.
- **Error Formatting (`utils/formatApiError.js`):** Normalizes DRF `detail`, `error`, `message`, and field-level arrays into clean toast messages.
- **Backend-Only Endpoints Summary:**
  - `PATCH /api/profile/`, `GET /api/families/`, `GET /api/families/warranties/`, `GET /api/families/warranty-alerts/`, `GET /api/families/dashboard/`, `POST /api/families/warranty-alerts/generate/`, `POST /api/families/maintenance-alerts/generate/`, plus `GET` detail and `PUT` on `/assets/<pk>/`, `/maintenance/<pk>/`, `/expenses/<pk>/`, and `GET` detail on `/notifications/<pk>/`.

---

## 7. Implementation Notes & Limitations

1. **In-App Notifications Only:** Notifications live in SQLite (`family_notification`) and display inside the app inbox; email delivery is not implemented (`MAILERS` in `settings.py` is an inactive console placeholder).
2. **Immediate vs. Scheduled Reminders:** Asset creation/editing triggers immediate warranty sync (`30_days`, `expired`, stale cleanup) and maintenance task creation triggers an immediate `created` stage alert; scheduled reminders (`manage.py send_home_reminders`) and `.../generate/` endpoints evaluate `0–30`-day warranties (`30_days`) and maintenance stages (`30_days`, `7_days`, `3_days`, `1_day`, `due_today`, `overdue`).
3. **Rule-Based Overview Insights:** React computes `homeInsights` client-side via deterministic `useMemo` thresholds over fetched tasks, assets, and expenses—there is no backend AI/ML API.
4. **No Profile Picture Uploads:** `User.profile_picture` exists on the database model only; registration rejects `profile_picture` JSON/multipart fields and neither `ProfileSerializer` nor `FamilyMemberSerializer` exposes image URLs.
