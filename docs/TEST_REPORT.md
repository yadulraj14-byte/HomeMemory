# HomeMemory Backend Test & Verification Report

This document records the automated backend testing architecture, coverage breakdown, execution commands, and verified results for **HomeMemory (`HomeMemory-3`)** at commit `cf625b5` on branch `master`.

---

## 1. Introduction

- **Project:** HomeMemory (`HomeMemory-3`) — Family Home Asset, Maintenance, Warranty, and Expense Management System
- **Context:** Python Full Stack Internship Final Main Project, Softronics Institute
- **Scope:** Automated verification of the Django REST Framework backend (`users` and `family` applications), Django system checks, migration consistency checks, and read-only SQLite database integrity verification after testing.

---

## 2. Testing Environment

| Component | Verified Value |
|---|---|
| **Operating System** | Windows (PowerShell) |
| **Python Runtime** | `3.14.7` (virtual environment: `backend\env`) |
| **Django** | `6.1.2` |
| **Django REST Framework** | `3.18.3` |
| **JWT Library** | `djangorestframework-simplejwt` `5.5.1` (with `token_blacklist`) |
| **CORS Middleware** | `django-cors-headers` `4.9.0` |
| **Image Handling Library** | `Pillow` `12.3.0` |
| **Test Database** | SQLite shared in-memory database (`file:memorydb_default?mode=memory&cache=shared`) |
| **Live Development Database** | SQLite (`backend\db.sqlite3`, untouched during tests) |
| **Verified Commit Baseline** | `cf625b5` (`master`) |

---

## 3. Testing Approach

All automated backend tests use Django REST Framework's `APITestCase` across two dedicated test modules:
- `backend/users/tests.py` (`37` tests across `6` test classes)
- `backend/family/tests.py` (`56` tests across `9` test classes)

When the test runner starts, Django creates an isolated in-memory SQLite database (`memorydb_default`), runs every migration across `contenttypes`, `auth`, `users`, `admin`, `family`, `sessions`, and `token_blacklist`, executes each test case inside isolated transactions, and destroys the in-memory database upon completion. As a result, live user, family, asset, maintenance, expense, invitation, and notification records in `backend\db.sqlite3` are never modified.

---

## 4. Test Coverage by Feature

| Feature Area | Verified Behaviours Covered | Total Tests |
|---|---|---:|
| **Registration & Dead-Field Rejection** | Successful registration, password hashing & exclusion from responses, email normalization (strip/lowercase) and case-insensitive uniqueness, Django `AUTH_PASSWORD_VALIDATORS`, required/role validation, ignoring malformed/expired `Authorization` headers, strict rejection of protected/escalation fields and non-string/null values, and rejection of `profile_picture` in both JSON and `multipart` requests | 10 |
| **Login, JWT & Refresh Security** | Valid login token issuance, `401` on wrong password/unknown username/inactive user, `400` on missing fields, valid refresh flow, `401` on invalid/malformed/expired/access-as-refresh tokens, and Bearer header validation | 10 |
| **Logout & Session Revocation** | Refresh-token blacklisting on `POST /api/logout/`, blocking blacklisted token reuse, preventing cross-user token blacklisting (`403`), rejecting missing/invalid/expired/access tokens (`400`/`401`), and password-change revocation (`RevokeAwareTokenRefreshSerializer`) | 5 |
| **Profile Read & Update API** | Unauthenticated rejection, HTTP `405` on `PUT`/`POST`/`DELETE`, no-family vs. family admin/member responses, partial single/multi/empty `PATCH` updates, validation on email/phone/lengths/types, and atomic rejection of read-only fields | 7 |
| **Family Workspace Boundaries** | Unauthenticated `401` across family routes, empty lists for users without a family, atomic family creation elevating creator to `is_family_admin=True`, blocking multi-family creation, and cross-family isolation on family & member lists | 5 |
| **Invitations & Join Requests** | Admin-only `7`-day secure invitation creation (`32`-char code) & deactivation, join-request code string/whitespace validation (`code` and `invitation_code`), invalid/expired/inactive rejection, sequential & concurrent duplicate `IntegrityError` recovery (`400`), stale pending exclusion (`user__family__isnull=True`) without mutating rows, atomic approval/rejection, and no-mutation on failed operations | 21 |
| **Personal & Shared Asset Permissions** | Family-wide asset listing, personal vs. shared creation rules (admin-only initial assignment to another member), owner-only personal edit/delete (blocking admin bypass), shared-asset member edits vs. admin-only delete, ownership conversion rules, shared non-null `owner` rejection, and date/cross-family validation | 7 |
| **Maintenance Permissions & Reassignment** | Owner-only personal asset maintenance create/edit/complete/delete (no admin bypass), shared-asset member create/edit vs. admin-only delete, dual-asset permission verification when reassigning `asset`, cross-family/no-family isolation, and reminder/dashboard integration | 7 |
| **Expense Permissions & Dashboard Totals** | Family member listing/creation, intra-family payer validation, payer-or-admin updates, admin-only expense deletion, cross-family/no-family isolation, and `/api/families/dashboard/` expense total accuracy | 5 |
| **Notifications & Read-Status Isolation** | Recipient-only newest-first listing, read/unread `PATCH` updates (`is_read` only), atomic HTTP `400` rejection when modifying protected notification fields, `POST`/`DELETE` disabled (`405`), and backend deduplication | 5 |
| **Warranty & Maintenance Reminders Reliability** | Immediate upcoming/expired warranty alerts (`personal` vs. `shared`), idempotency across API generation & `send_home_reminders`, same-named asset separation, rename/expiry-change/renewal sync, personal/shared conversion recipient cleanup, `SET_NULL` history retention on asset deletion, all maintenance reminder stages (`30_days`, `7_days`, `3_days`, `1_day`, `due_today`, `overdue`), and `IntegrityError` savepoint recovery under concurrent generation | 11 |
| **Total Automated Backend Tests** | — | **93** |

---

## 5. Test Classes and Responsibilities

### `backend/users/tests.py` (`6` classes, `37` tests)

| Class Name | Tests | Primary Responsibility |
|---|---:|---|
| `RegistrationTests` | 10 | User signup validation, email normalization/uniqueness, password validators, privilege-escalation protection, header isolation, and JSON/multipart `profile_picture` rejection |
| `LoginTests` | 5 | JWT login credential verification (`POST /api/login/`) for valid, invalid, unknown, inactive, and incomplete payloads |
| `JWTAuthenticationAndRefreshTests` | 5 | Refresh token exchange (`POST /api/token/refresh/`), token type enforcement, and Bearer access-token validation |
| `LogoutAndSessionRevocationTests` | 5 | Refresh-token blacklisting (`POST /api/logout/`), cross-user logout protection, and password-change token revocation |
| `ProfileTests` | 7 | `GET` and `PATCH` behavior on `/api/profile/`, `PUT` `405` rejection, type/length validation, and immutable field protection |
| `FamilyBoundaryTests` | 5 | Family onboarding guardrails, no-family isolation, family creation atomicity, and cross-family list isolation |

### `backend/family/tests.py` (`9` classes, `56` tests)

| Class Name | Tests | Primary Responsibility |
|---|---:|---|
| `MaintenancePermissionTests` | 7 | Personal-asset maintenance exclusivity (no admin bypass), shared-asset permissions, asset reassignment checks, and isolation |
| `ExpensePermissionTests` | 5 | Household expense creation/editing permissions, admin-only deletion, isolation, and dashboard totals |
| `AssetPermissionTests` | 7 | Personal vs. shared asset CRUD, admin conversion/creation assignment rules, non-null shared owner rejection, and field validations |
| `NotificationPermissionTests` | 5 | Recipient-only notification visibility, `is_read`-only `PATCH` enforcement, disabled `POST`/`DELETE`, and deduplication |
| `WarrantyNotificationTests` | 6 | Warranty notification synchronization on create/update/delete, rename/date/ownership reconciliation, DB constraint safety, and scheduler idempotency |
| `FamilyJoinRequestInputValidationTests` | 4 | Type validation and whitespace trimming for `code` / `invitation_code` in `FamilyJoinRequestCreateView` |
| `FamilyInvitationWorkflowTests` | 5 | Admin-only 7-day invitation generation, deactivation, permission checks, and blocked reuse after deactivation |
| `FamilyJoinRequestWorkflowAndSecurityTests` | 12 | Pending listing, stale request hiding, atomic approval/rejection, concurrency `IntegrityError` handling, and rollback safety |
| `MaintenanceNotificationReliabilityTests` | 5 | Shared maintenance notification service stages, savepoint `IntegrityError` recovery in API and CLI command, and query efficiency |

---

## 6. Execution Commands

All commands were executed from `F:\ya\antigravity-project\HomeMemory-3\backend` using the project's virtual environment interpreter (`.\env\Scripts\python.exe`, equivalent to running `python manage.py ...` with `(env)` activated):

```powershell
.\env\Scripts\python.exe manage.py check
.\env\Scripts\python.exe manage.py makemigrations --check --dry-run
.\env\Scripts\python.exe manage.py test -v 2
```

---

## 7. Test Execution Results

| Metric | Verified Result |
|---|---|
| **Tests Discovered** | `93` |
| **Tests Executed** | `93` |
| **Passed** | `93` |
| **Failed** | `0` |
| **Errored** | `0` |
| **Skipped** | `0` |
| **Execution Duration** | `317.209s` |
| **Overall Suite Outcome** | **`OK`** (exit code `0`) |

---

## 8. Additional Verification

### Django System & Migration Checks
- `manage.py check`: **`System check identified no issues (0 silenced).`** (exit code `0`)
- `manage.py makemigrations --check --dry-run`: **`No changes detected`** (exit code `0`)

### Live SQLite Database Integrity & Row-Count Comparison
Checked read-only against `backend\db.sqlite3` before and after running the full backend test suite:

| Check / Table | Before Test Run | After Test Run |
|---|---|---|
| `PRAGMA integrity_check` | `ok` | `ok` |
| `family_family` | `12` | `12` |
| `users_user` | `27` | `27` |
| `family_asset` | `30` | `30` |
| `family_maintenance` | `17` | `17` |
| `family_expense` | `5` | `5` |
| `family_notification` | `66` | `66` |
| `family_familyinvitation` | `27` | `27` |
| `family_familyjoinrequest` | `15` | `15` |
| `django_migrations` | `45` | `45` |

All table row counts matched identically before and after test execution, confirming the test suite operated exclusively on Django's isolated in-memory test database.

---

## 9. Known Testing Limitations

1. **No Automated Frontend Test Suite:** Passing all `93` backend tests verifies Django REST API behaviour only and does **not** constitute automated frontend test coverage. `frontend/package.json` configures linting (`npm run lint` via `oxlint`) and production bundling (`npm run build` via `vite`), without automated Jest, Vitest, or Playwright tests. *(Frontend workflows were checked manually/in browser during earlier QA stages, separately from this automated backend run.)*
2. **No Code-Coverage Tooling Measured:** Line and branch coverage percentages were not measured because `coverage` / `coverage.py` is not part of `backend/requirements.txt`.
3. **SQLite Test Backend:** Automated tests execute against SQLite (`memorydb_default`). Production database engines such as PostgreSQL were not exercised.
4. **No Email Delivery Testing:** Email notification delivery is not tested because notifications are in-app database alerts only (`MAILERS` in `settings.py` is an inactive console placeholder).

---

## 10. Conclusion

At commit `cf625b5`, all **93 automated backend tests** across all **15 test classes** in `users` (`37`) and `family` (`56`) executed cleanly and **passed (`93/93 OK` in `317.209s`)** with zero failures, errors, or skips. Django's system check reported zero issues, migration consistency checks detected zero pending migrations, and the live SQLite database remained intact and unmodified throughout verification.
