# HomeMemory

HomeMemory is a full-stack web application for household asset management, preventive maintenance scheduling, warranty tracking, and shared family expense logging. It uses a decoupled architecture consisting of a **Django + Django REST Framework** backend API and a **React + Vite** single-page frontend.

---

## Internship Project Context

- **Institution:** Softronics Institute
- **Program:** Python Full Stack Internship (Final Main Project)
- **Active Repository:** `HomeMemory-3`

---

## Problem Statement

Households purchase numerous appliances, electronics, vehicles, and furnishings over time, yet warranty cards, purchase dates, servicing schedules, and repair costs are typically scattered across paper receipts, personal notes, and family chat threads. As a result:

- Periodic appliance servicing is forgotten until a breakdown occurs.
- Warranty expiry dates pass unnoticed without timely inspection or claim.
- Family members lack a shared view of household spending and who owns or maintains specific items.
- Shared versus personal items often create confusion over who can modify or delete records.

---

## Project Objectives

1. **Centralize household asset records** with ownership classification (`personal` vs. `shared`), purchase metadata, and warranty expiry dates.
2. **Coordinate family collaboration** under isolated family workspaces with invitation codes and administrator-reviewed join requests.
3. **Track preventive maintenance** grouped by asset, supporting status progression (`Pending`, `In Progress`, `Completed`) and clear personal/shared permissions.
4. **Log and summarize household expenses** with category breakdowns, monthly spend metrics, and payer attribution.
5. **Automate timely reminders** for upcoming/overdue maintenance and expiring warranties without duplicate notifications.
6. **Surface actionable Overview insights** through deterministic, rule-based checks across household records.

---

## Main Implemented Features

### 1. Public Welcome Page (`/`)
- Explains HomeMemory's workflow to first-time visitors without requiring authentication (`LandingPage.jsx`).
- Includes a clearly labeled **Sample Dashboard Preview** using fictional static data, plus direct navigation to Login (`/login`) and Sign Up (`/register`).
- Preserves existing authenticated sessions when visiting `/`.

### 2. Authentication, Registration & Session Security
- User registration (`POST /api/register/`) validates required fields, normalizes emails (strip + lowercase + case-insensitive duplicate check), enforces Django's configured password validators, sets default non-admin/no-family state, and rejects unsupported or privilege-escalation fields (`family`, `is_family_admin`, `is_staff`, `profile_picture`, etc.).
- JWT login (`POST /api/login/`) issues short-lived access tokens (`5` minutes default) and refresh tokens (`1` day default).
- Secure logout (`POST /api/logout/`) blacklists the user's refresh token using `rest_framework_simplejwt.token_blacklist`.
- Frontend Axios interceptors (`frontend/src/api.js`) attach Bearer tokens to protected calls, queue concurrent 401 refreshes onto a single refresh request, avoid unnecessary refresh attempts on public auth endpoints, and synchronize logout across browser tabs.
- Authenticated profile API (`GET` / `PATCH /api/profile/`) supports reading user/family details and partially updating `first_name`, `last_name`, `email`, and `phone` (PUT is disabled with HTTP `405`). *Note: The React UI currently uses `GET /api/profile/` to display account details and does not expose a profile edit form.*

### 3. Family Workspace Onboarding & Management
- Users without a family can create a new family workspace (`POST /api/families/`), automatically becoming its family administrator (`is_family_admin=True`).
- Family administrators can generate cryptographically random invitation codes (`secrets.token_urlsafe(24)`, 7-day validity) and deactivate active codes.
- Prospective members submit join requests using an invitation code; administrators view pending requests (automatically hiding stale pending requests from users who have since joined another family) and approve or reject them.

### 4. Asset Registry (`My assets`)
- Tracks household items across categories (`electronics`, `appliances`, `furniture`, `vehicles`, `other`) with brand, purchase date, purchase price, warranty expiry, purchaser attribution, and notes.
- Distinguishes **Personal** (`personal`, tied to an `owner`) and **Shared Family Asset** (`shared`, `owner=None`) items.
- Enforces ownership rules across both API and UI, including admin-only ownership-type conversion and preserving audit history cleanly.

### 5. Preventive Maintenance (`Maintenance`)
- Groups maintenance tasks under their respective assets in an expandable/collapsible view, ordered with active tasks before completed tasks and sorted by due date.
- Supports search, status filtering, cost tracking (including zero-cost `₹0` tasks), status updates (`Pending`, `In Progress`, `Completed`), and preselected **Add Task** per asset.
- Enforces personal asset maintenance exclusivity (even family admins cannot modify another member's personal asset maintenance).

### 6. Household Expense Ledger (`Expenses`)
- Logs expenses across categories (`utilities`, `groceries`, `maintenance`, `repairs`, `furniture`, `other`) with `Decimal('0.01')` minimum validation, local date tracking, and intra-family payer attribution.
- Provides four live summary cards (**Total Spend**, **This Month**, **Top Category**, and **Filtered Spending / Average Spend**), search, category/payer filters, and sorting.

### 7. Warranties & Notifications (`Warranties`, `Notifications`)
- Dedicated warranty listing and 30-day expiry alert endpoint (`/api/families/warranty-alerts/`).
- Automatically synchronizes warranty notifications (`30_days`, `expired`) when eligible assets are created or updated, and cleans up stale unread warranty alerts when dates, names, or sharing change.
- User-scoped notification inbox supporting read/unread toggling (`PATCH /api/families/notifications/<id>/` with strict `is_read`-only validation) and manual alert generation buttons.

### 8. Rule-Based Home Insights (`Overview`)
- Computes **AI Home Insights** (`homeInsights` in `frontend/src/App.jsx`) using deterministic React `useMemo` rules over loaded family data:
  1. **Overdue Maintenance:** Flags non-completed tasks whose `dueDateRaw` is earlier than today.
  2. **Upcoming Maintenance:** Flags active tasks due within the next `0–7` days.
  3. **Warranties Expiring Soon:** Flags assets whose warranty expires within `0–30` days.
  4. **Household Expenditure Summary:** Summarizes tracked expense totals and record counts when spending is recorded.
  5. **Healthy Default:** Displays `"All Systems Operational"` when no urgent items exist.
- *Important accuracy note:* Home Insights is strictly rule-based and does **not** use a machine-learning model or external generative AI API.

---

## User Roles & Family-Based Access

Each `User` selects a family role (`father`, `mother`, `son`, `daughter`) and holds an optional `family` link plus `is_family_admin` privilege flag.

| Resource / Action | Regular Family Member | Family Admin (`is_family_admin=True`) | User Without a Family |
|---|---|---|---|
| **Family Creation / Joining** | Already belongs to one family | Manages invitations & pending join requests | Can create a family or submit a join request |
| **Personal Asset (Own)** | View, create, edit details, delete (cannot change ownership type or transfer owner) | View, create, edit details, delete, and convert own personal asset to shared (cannot transfer directly to another personal owner on edit) | No family asset access (empty list) |
| **Personal Asset (Another Member's)** | View only (cannot edit, convert, or delete; cannot assign on creation) | View only once created (cannot edit, convert, or delete; can assign a new personal asset to another member on creation) | Blocked |
| **Shared Asset** | View, create, edit details (cannot delete or convert to personal) | View, create, edit details, delete, and convert shared to personal (assigning a family owner) | Blocked |
| **Maintenance (Personal Asset)** | Asset owner only (create, edit, status, delete) | Asset owner only (no admin bypass) | Empty list / blocked |
| **Maintenance (Shared Asset)** | Create, edit, update status | Create, edit, update status, delete | Empty list / blocked |
| **Expenses** | View all family expenses, create (family payer), edit own (`paid_by`) | View all, create, edit any family expense, delete any family expense | Empty list / blocked |
| **Notifications** | View & update `is_read` on own notifications only | View & update `is_read` on own notifications only | Empty list |

Cross-family access is blocked across every family endpoint.

---

## Technology Stack

| Layer | Technology | Version (Verified) | Purpose |
|---|---|---|---|
| **Language (Backend)** | Python | `3.14.7` | Backend runtime |
| **Web Framework** | Django | `6.1.2` | ORM, migrations, management commands, admin |
| **REST API** | Django REST Framework | `3.18.3` | Serializers, generic API views, validation |
| **Authentication** | `djangorestframework-simplejwt` | `5.5.1` | JWT access/refresh tokens + blacklist |
| **CORS** | `django-cors-headers` | `4.9.0` | Cross-origin requests from Vite dev server |
| **Image Library** | Pillow | `12.3.0` | Required by Django `ImageField` schema & tests |
| **Database** | SQLite | Python built-in | Local development relational database |
| **Frontend Runtime** | Node.js / npm | `v24.19.0` / `11.17.0` | Frontend build & tooling |
| **UI Library** | React / React DOM | `19.3.0` (`^19.2.8` in `package.json`) | Component-based single-page interface |
| **Build Tool** | Vite (`@vitejs/plugin-react`) | `8.3.4` (`6.1.2`) | Dev server & production bundle (`^8.3.0` / `^6.1.1` in `package.json`) |
| **HTTP Client** | Axios | `1.20.0` | API communication & token refresh interceptors |
| **Linter** | Oxlint | `1.87.0` (`^1.81.0` in `package.json`) | Frontend static linting (`npm run lint`) |

---

## System Architecture Overview

HomeMemory separates presentation and business logic into two independent applications:

```text
+-----------------------------------+        HTTP / REST + JSON         +-------------------------------------+
|   React 19 + Vite SPA             |  ----------------------------->   |   Django 6.1.2 + DRF Backend        |
|   http://127.0.0.1:5173           |     Authorization: Bearer <JWT>   |   http://127.0.0.1:8000             |
|   - Public LandingPage (/)        |  <-----------------------------   |   - /api/ (users app)               |
|   - Login & Register UI           |     CORS via django-cors-headers  |   - /api/families/ (family app)     |
|   - Authenticated Dashboard       |                                   |   - /api/login/, /api/token/refresh/|
|   - Axios 401 Refresh Queue       |                                   |   - Shared notification_services.py |
|   - Rule-based Home Insights      |                                   +------------------+------------------+
+-----------------------------------+                                                      |
                                                                                           v
+-----------------------------------+     Daily CLI Execution           +-------------------------------------+
|   Windows Task Scheduler          |  ----------------------------->   |   SQLite Database                   |
|   "HomeMemory Daily Reminders"    |   manage.py send_home_reminders   |   backend/db.sqlite3                |
+-----------------------------------+                                   +-------------------------------------+
```

---

## Project Folder Structure

```text
HomeMemory-3/
├── .gitignore
├── HomeMemory_Presentation.pdf
├── README.md
├── docs/
│   └── SETUP_GUIDE.md
├── backend/
│   ├── .env.example
│   ├── manage.py
│   ├── requirements.txt
│   ├── homememory/                  # Django project configuration (settings, root URLs, ASGI/WSGI)
│   ├── users/                       # Custom User model, registration, JWT logout, profile API & tests
│   │   └── migrations/
│   └── family/                      # Family, Invitation, JoinRequest, Asset, Maintenance, Expense, Notification
│       ├── management/commands/
│       │   └── send_home_reminders.py
│       ├── migrations/
│       ├── notification_services.py # Shared concurrency-safe maintenance reminder generator
│       └── ...
└── frontend/
    ├── .env.example
    ├── .oxlintrc.json
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx / App.css        # Authenticated dashboard workspace & client routing
        ├── LandingPage.jsx / .css   # Public welcome page & fictional sample preview
        ├── Login.jsx / Login.css
        ├── Register.jsx / register.css
        ├── api.js                   # Axios client & JWT refresh/logout interceptors
        ├── components/FeedbackUI.jsx / .css
        └── utils/formatApiError.js
```

*Local runtime artifacts excluded by `.gitignore`:* `backend/env/`, `backend/db.sqlite3`, `database_backups/`, `backend/.env`, `frontend/node_modules/`, `frontend/dist/`, `frontend/.env`.

---

## Database Overview

HomeMemory currently uses **SQLite** (`backend/db.sqlite3`) as its development database.

- **User & Session Tables:** `users_user` (extends `AbstractUser` with `family`, `family_role`, `is_family_admin`, `phone`, `profile_picture`), plus Django auth tables and `token_blacklist` (`OutstandingToken`, `BlacklistedToken`).
- **Domain Tables (`family` app):**
  - `family_family` — Household workspace entity.
  - `family_familyinvitation` — Unique 32-character invitation codes with expiration and active state.
  - `family_familyjoinrequest` — Join workflow (`pending`, `approved`, `rejected`) protected by `unique_pending_family_join_request` (`UniqueConstraint` on `['family', 'user']` when `status='pending'`).
  - `family_asset` — Personal/shared household assets with warranty & purchase metadata.
  - `family_maintenance` — Asset-linked tasks (`pending`, `in_progress`, `completed`), due dates, and optional `cost`.
  - `family_expense` — Categorized spending records with `Decimal('0.01')` minimum validator.
  - `family_notification` — Recipient notifications protected by two conditional uniqueness constraints:
    - `unique_maintenance_reminder_per_recipient_stage` on `['maintenance', 'recipient', 'reminder_stage']` (`maintenance__isnull=False`)
    - `unique_warranty_notification_per_asset_recipient_stage` on `['asset', 'recipient', 'notification_type', 'reminder_stage']` (`asset__isnull=False`, `notification_type='warranty'`)

---

## Authentication & Security Overview

- **JWT & Blacklisting:** Configured via `SIMPLE_JWT` with `ACCESS_TOKEN_LIFETIME` (`5` min default), `REFRESH_TOKEN_LIFETIME` (`1` day default), `ROTATE_REFRESH_TOKENS=False`, `CHECK_REVOKE_TOKEN=True`, and `RevokeAwareTokenRefreshSerializer` (revokes tokens if user password hash changes or account becomes inactive). Logout blacklists submitted refresh tokens belonging to the authenticated user.
- **Environment Configuration:** `backend/homememory/settings.py` reads `backend/.env` via a standard-library loader without overriding OS variables. When `DJANGO_DEBUG=False`, Django raises `ImproperlyConfigured` if `DJANGO_SECRET_KEY` is missing or still uses a placeholder.
- **Strict Input Validation:** Serializers validate explicit field allowlists (including rejecting `profile_picture` JSON/multipart inputs during registration and rejecting protected-field modifications on `PATCH /api/profile/` and `PATCH /api/families/notifications/<id>/`).
- **CORS Restrictions:** `CORS_ALLOW_ALL_ORIGINS` defaults to `False` and origins are restricted via `DJANGO_CORS_ALLOWED_ORIGINS`.

---

## Reminder Scheduler Overview

Reminders are generated consistently across both manual API endpoints and the Django management command:

- **Command:** `python manage.py send_home_reminders` (supports optional `--family-id <id>`).
- **Maintenance Stages (`family/notification_services.py`):** Generates alerts for `pending` and `in_progress` tasks at `30_days`, `7_days`, `3_days`, `1_day`, `due_today`, and `overdue`. Personal-asset maintenance notifies only the asset owner; shared-asset maintenance notifies all family members. Each notification creation is wrapped in a `transaction.atomic()` savepoint with `IntegrityError` recovery.
- **Warranty Stage (`send_home_reminders.py` / `family/views.py`):** The scheduler scans assets expiring within `today` to `today + 30 days` (`30_days` stage). Immediate asset creation/editing also synchronizes `expired` warranty alerts and reconciles stale unread alerts if ownership, name, or expiry changes.
- **Windows Task Scheduler:** Verified on this development machine as task **`HomeMemory Daily Reminders`**, scheduled daily at **09:00 AM** invoking the project's virtual environment Python executable.

---

## Installation & Setup

Follow the step-by-step Windows setup instructions in **[docs/SETUP_GUIDE.md](docs/SETUP_GUIDE.md)**.

---

## Testing & Verification Status

### Backend Tests (Django `APITestCase`)
Run from `backend/` using the active virtual environment:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test -v 2
```

- **Verified Backend Status (Commit `b0ae3ac`):** `93` tests across `users` and `family` run cleanly and pass (`OK`), executing against Django's isolated in-memory test database without modifying `db.sqlite3`. System checks and migration dry-run checks both pass with zero issues/pending changes.

### Frontend Checks
Run from `frontend/`:

```powershell
npm run lint
npm run build
```

- Uses `oxlint` for linting and `vite build` for production bundle verification. *(Note: no automated unit test runner script is configured in `frontend/package.json`.)*

---

## Current Limitations & Future Enhancements

### Current Limitations
- **Development Database Only:** Configured for local SQLite rather than a production database engine such as PostgreSQL.
- **Rule-Based Insights Only:** Overview insights are deterministic thresholds (`useMemo`), not a trained AI/ML model.
- **No Profile Picture Uploads:** `User.profile_picture` exists on the database model only; `MEDIA_URL`/`MEDIA_ROOT`, upload endpoints, and UI avatar upload/rendering are intentionally omitted to avoid unvalidated file upload and media-serving risks. Users render initials and role avatars cleanly.
- **No Frontend Profile Edit Form:** `PATCH /api/profile/` is implemented and tested on the backend, while the frontend currently reads profile info via `GET /api/profile/`.
- **In-App Notification Delivery Only:** Notifications are stored and viewed as in-app database alerts only. Email sending is not implemented, and the `MAILERS` console placeholder in `settings.py` is not an active email delivery configuration.
- **Frontend Automated Tests:** Linting (`oxlint`) and builds (`vite build`) exist, whereas automated Jest/Vitest/Playwright UI tests are not yet added to `package.json`.

### Future Enhancements
- Migrate database backend to PostgreSQL for multi-user deployment.
- Add authenticated profile editing UI and secured/size-validated image storage if user avatars are added later.
- Connect optional SMTP email or Web Push delivery to the reminder scheduler.
- Add CSV/PDF export for household expense and maintenance reports.
- Add automated frontend component and end-to-end tests alongside CI checks.

---

## Project Status

- **Current State:** Complete local full-stack implementation, hardened security/permission controls, backend regression suite (`93` tests verified passing at commit `b0ae3ac`), environment templates, and technical documentation.
- **Intended Use:** Ready for final-year / internship project demonstration and local evaluation; additional production hardening (PostgreSQL, HTTPS reverse proxy, WSGI/ASGI process management, SMTP/object storage) would be required before public internet hosting.
