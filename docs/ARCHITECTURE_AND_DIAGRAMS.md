# HomeMemory Architecture and Academic Diagrams

This document provides the verified system architecture, database Entity-Relationship (ER) model, UML-inspired use-case model, and Data Flow Diagrams (Level 0 and Level 1) for **HomeMemory (`HomeMemory-3`)**. All components, fields, constraints, permissions, and data flows reflect the audited implementation rather than planned features.

---

## Choosing the Right Diagram Type

| Diagram | Purpose & Perspective | Key Question Answered |
|---|---|---|
| **System Architecture (Figure 1)** | Physical and logical software deployment tiers, frameworks, and runtime communication paths | *Which software layers, modules, and background jobs run and how do they communicate?* |
| **Database ER Diagram (Figure 2)** | Persistent schema structure, primary/foreign keys, nullability, cardinalities, delete actions, and constraints | *What entities are stored in SQLite and how are their tables related?* |
| **UML Use-Case Diagram (Figure 3)** | Actors, role inheritance, permission boundaries, and implemented user/scheduler interactions | *Who can perform which actions inside the application and API?* |
| **Data Flow Diagram — Level 0 (Figure 4)** | High-level system context boundary showing external entities and aggregate input/output flows | *What information enters and leaves the HomeMemory system as a whole?* |
| **Data Flow Diagram — Level 1 (Figure 5)** | Functional decomposition of internal processes, intermediate data stores (`D1`–`D6`), and notification triggers | *How do data items move between processes and data stores inside HomeMemory?* |

---

## Figure 1 — System Architecture Diagram

### Overview
HomeMemory follows a **decoupled client-server REST architecture** complemented by a **Windows Task Scheduler** batch job. The React 19 single-page application communicates exclusively with the Django REST Framework backend over HTTP/JSON using JWT Bearer tokens, while automated daily reminder generation runs directly against the backend ORM via a Django management command.

```mermaid
%%{init: {'flowchart': {'subGraphTitleMargin': {'top': 8, 'bottom': 16}, 'nodeSpacing': 35, 'rankSpacing': 50}}}%%
flowchart TB
    subgraph Browser["Client Tier (Browser SPA)"]
        UI_Pub["LandingPage.jsx (/)<br/>Public Overview & Sample Preview"]
        UI_Auth["Login.jsx (/login) & Register.jsx (/register)"]
        UI_App["App.jsx (/dashboard)<br/>Overview, Assets, Family, Maintenance,<br/>Expenses, Warranties, Notifications"]
        Insights["Rule-Based Insights Engine<br/>(useMemo homeInsights — client-side)"]
        Axios["api.js (Axios Client)<br/>Bearer Token Header & 401 refreshPromise Queue<br/>refreshClient + Cross-Tab Storage Sync"]
        LS[("Browser localStorage<br/>access_token, refresh_token")]

        UI_Pub --> UI_Auth
        UI_Auth --> Axios
        UI_App --> Insights
        UI_App --> Axios
        Axios <--> LS
    end

    subgraph Scheduler["Automation Tier (Scheduler)"]
        WinTask["HomeMemory Daily Reminders<br/>Trigger: Daily at 09:00 AM"]
        MgmtCmd["Django Management Command<br/>manage.py send_home_reminders"]
        WinTask -->|"Executes venv Python"| MgmtCmd
    end

    subgraph Backend["Application Tier (Django + DRF API)"]
        Middleware["CORS (django-cors-headers)<br/>& SimpleJWT 5.5.1 Auth<br/>(CHECK_REVOKE_TOKEN=True)"]
        URLs["Root URL Router<br/>(/api/, /api/families/, /api/login/, /api/token/refresh/)"]
        UsersApp["users App<br/>RegisterView, LogoutView, ProfileView<br/>ProfileSerializer, RevokeAwareTokenRefreshSerializer"]
        FamilyApp["family App<br/>Family, Invitation, JoinRequest, Asset,<br/>Maintenance, Expense, Notification Views"]
        NotifSvc["Notification Services<br/>notification_services.py (Maintenance)<br/>sync_asset_warranty_notifications (Warranty)"]

        Middleware --> URLs
        URLs --> UsersApp
        URLs --> FamilyApp
        FamilyApp -->|"Immediate alert sync"| NotifSvc
    end

    subgraph Data["Data Tier (SQLite)"]
        DB[("backend/db.sqlite3<br/>users, family & token_blacklist tables")]
    end

    Axios -->|"HTTP/JSON + Bearer JWT"| Middleware
    Middleware -->|"JSON Responses / 401 Refresh"| Axios
    MgmtCmd -->|"Invokes shared services"| NotifSvc
    UsersApp <--> DB
    FamilyApp <--> DB
    NotifSvc <--> DB
```

### Architecture Notes
- **Authentication & Refresh Flow:** `api.js` omits `Authorization` headers on public auth endpoints (`login/`, `register/`, `token/refresh/`). Protected `401` responses are queued onto a single `refreshPromise` via `refreshClient`, and failed refreshes clear tokens and redirect to `/login` only when on `/dashboard`.
- **No External Email or AI Services:** Notifications are persisted to SQLite and displayed in-app (`MAILERS` in `settings.py` is an inactive console placeholder). Overview insights (`homeInsights`) are deterministic client-side rules in `App.jsx`.

---

## Figure 2 — Database Entity-Relationship (ER) Diagram

### Overview
The schema comprises **10 application and JWT-blacklist models** across `users`, `family`, and `token_blacklist`. Non-nullable foreign keys use mandatory parent (`||`) notation, whereas nullable foreign keys use optional parent (`|o`) notation.

```mermaid
erDiagram
    FAMILY ||--o{ USER : "members (family_id NULL, CASCADE)"
    FAMILY ||--o{ FAMILY_INVITATION : "invitations (CASCADE)"
    FAMILY ||--o{ FAMILY_JOIN_REQUEST : "join_requests (CASCADE)"
    FAMILY ||--o{ ASSET : "assets (CASCADE)"
    FAMILY ||--o{ MAINTENANCE : "maintenance_tasks (CASCADE)"
    FAMILY ||--o{ EXPENSE : "expenses (CASCADE)"
    FAMILY ||--o{ NOTIFICATION : "notifications (CASCADE)"

    USER ||--o{ FAMILY_INVITATION : "created_by (CASCADE)"
    USER ||--o{ FAMILY_JOIN_REQUEST : "user applicant (CASCADE)"
    USER |o--o{ FAMILY_JOIN_REQUEST : "reviewed_by (NULL, SET_NULL)"
    USER |o--o{ ASSET : "owner (NULL for shared, CASCADE)"
    USER |o--o{ ASSET : "purchased_by (NULL, SET_NULL)"
    USER |o--o{ MAINTENANCE : "created_by (NULL, SET_NULL)"
    USER |o--o{ EXPENSE : "paid_by (NULL, SET_NULL)"
    USER ||--o{ NOTIFICATION : "recipient (CASCADE)"
    USER |o--o{ OUTSTANDING_TOKEN : "user (NULL, SET_NULL)"

    FAMILY_INVITATION ||--o{ FAMILY_JOIN_REQUEST : "invitation (PROTECT)"
    ASSET ||--o{ MAINTENANCE : "maintenance_tasks (CASCADE)"
    ASSET |o--o{ NOTIFICATION : "asset (NULL, SET_NULL)"
    MAINTENANCE |o--o{ NOTIFICATION : "maintenance (NULL, CASCADE)"

    OUTSTANDING_TOKEN ||--o| BLACKLISTED_TOKEN : "token OneToOne (CASCADE)"

    FAMILY {
        bigint id PK
        varchar name "max 100"
        datetime created_at
    }

    USER {
        bigint id PK
        bigint family_id FK "nullable"
        varchar username UK "max 150"
        varchar email "max 254"
        varchar family_role "father|mother|son|daughter"
        boolean is_family_admin
        varchar phone "max 15, blank ok"
        varchar profile_picture "ImageField nullable, unused in API"
    }

    FAMILY_INVITATION {
        bigint id PK
        bigint family_id FK
        bigint created_by_id FK
        varchar code UK "max 32"
        datetime expires_at
        boolean is_active
        datetime created_at
    }

    FAMILY_JOIN_REQUEST {
        bigint id PK
        bigint family_id FK
        bigint user_id FK
        bigint invitation_id FK
        bigint reviewed_by_id FK "nullable"
        varchar status "pending|approved|rejected"
        datetime requested_at
        datetime reviewed_at "nullable"
    }

    ASSET {
        bigint id PK
        bigint family_id FK
        bigint owner_id FK "nullable (NULL if shared)"
        bigint purchased_by_id FK "nullable"
        varchar ownership_type "personal|shared"
        varchar name "max 100"
        varchar category "electronics|appliances|furniture|vehicles|other"
        date purchase_date "nullable"
        decimal purchase_price "nullable (10,2)"
        date warranty_expiry "nullable"
    }

    MAINTENANCE {
        bigint id PK
        bigint family_id FK
        bigint asset_id FK
        bigint created_by_id FK "nullable"
        varchar title "max 150"
        date due_date
        varchar status "pending|in_progress|completed"
        decimal cost "nullable (10,2), >= 0"
    }

    EXPENSE {
        bigint id PK
        bigint family_id FK
        bigint paid_by_id FK "nullable"
        varchar title "max 150"
        varchar category "utilities|groceries|maintenance|repairs|furniture|other"
        decimal amount "(10,2), >= 0.01"
        date expense_date
    }

    NOTIFICATION {
        bigint id PK
        bigint family_id FK
        bigint recipient_id FK
        bigint asset_id FK "nullable"
        bigint maintenance_id FK "nullable"
        varchar title "max 150"
        text message
        varchar notification_type "maintenance|warranty|expense|general"
        varchar reminder_stage "max 20"
        boolean is_read
        datetime created_at
    }

    OUTSTANDING_TOKEN {
        bigint id PK
        bigint user_id FK "nullable"
        varchar jti UK "max 255"
        text token
        datetime created_at "nullable"
        datetime expires_at
    }

    BLACKLISTED_TOKEN {
        bigint id PK
        bigint token_id FK "OneToOne UK"
        datetime blacklisted_at
    }
```

### Verified Constraints, Nullability & Delete Behavior

| Model | Conditional Unique Constraints | Nullable Foreign Keys & `on_delete` Rules |
|---|---|---|
| **`User`** | `username` (`UNIQUE`) | `family` (`null=True`, `CASCADE`) — users exist independently prior to creating/joining a family |
| **`FamilyInvitation`** | `code` (`UNIQUE`) | Non-null `family` (`CASCADE`), `created_by` (`CASCADE`) |
| **`FamilyJoinRequest`** | `unique_pending_family_join_request` on `('family', 'user')` where `status='pending'` | `reviewed_by` (`null=True`, `SET_NULL`); `invitation` (`PROTECT` preserves request audit); `family` & `user` (`CASCADE`) |
| **`Asset`** | None | `owner` (`null=True`, `CASCADE`, always `None` when `ownership_type='shared'`); `purchased_by` (`null=True`, `SET_NULL`) |
| **`Maintenance`** | None | `created_by` (`null=True`, `SET_NULL`); `family` & `asset` (`CASCADE`) |
| **`Expense`** | None | `paid_by` (`null=True`, `SET_NULL`); `family` (`CASCADE`) |
| **`Notification`** | `unique_maintenance_reminder_per_recipient_stage` (`['maintenance','recipient','reminder_stage']`, `maintenance__isnull=False`); `unique_warranty_notification_per_asset_recipient_stage` (`['asset','recipient','notification_type','reminder_stage']`, `asset__isnull=False, notification_type='warranty'`) | `asset` (`null=True`, `SET_NULL` preserves warranty notification history if asset deleted); `maintenance` (`null=True`, `CASCADE`) |
| **`OutstandingToken` / `BlacklistedToken`** | `jti` (`UNIQUE`); `BlacklistedToken.token` (`OneToOne` `UNIQUE`) | `OutstandingToken.user` (`null=True`, `SET_NULL`); `BlacklistedToken.token` (`CASCADE`) |

*Standard Django Framework Tables (omitted from ER diagram for readability):* `auth_group`, `auth_group_permissions`, `auth_permission`, `django_content_type`, `django_migrations`, `django_session`, `django_admin_log`, `users_user_groups`, `users_user_user_permissions`.

---

## Figure 3 — UML-Inspired Use-Case Diagram

### Overview
This diagram maps every implemented actor against the actual permissions enforced by both the React UI and Django REST API, explicitly separating **frontend-accessible flows** from **backend-only API endpoints**.

```mermaid
%%{init: {'flowchart': {'subGraphTitleMargin': {'top': 8, 'bottom': 18}, 'padding': 16, 'nodeSpacing': 22, 'rankSpacing': 52}}}%%
flowchart LR
    Guest(["Actor: Guest"])
    NoFam(["Actor: User (No Family)"])
    Member(["Actor: Family Member"])
    Admin(["Actor: Family Admin"])
    Sched(["Actor: Task Scheduler (09:00)"])

    subgraph Boundary[" "]
        direction LR
        SysTitle["HomeMemory System Boundary"]

        subgraph UC_Public["Public & Session"]
            UC1("Welcome Page & Sample Preview (/)")
            UC2("Register Account (POST /api/register/)")
            UC3("Login & Refresh JWT (/login/, /token/refresh/)")
            UC4("Logout & Blacklist Token (POST /api/logout/)")
        end

        subgraph UC_Onboard["Family Onboarding"]
            UC5("Create Family Workspace (Creator = Admin)")
            UC6("Submit Join Request via Invitation Code")
            UC7("Create / Deactivate Invitation Code (Admin)")
            UC8("View & Approve/Reject Join Requests (Admin)")
        end

        subgraph UC_BackendOnly["Backend-Only APIs"]
            UC22("PATCH /api/profile/ (Partial Update API)")
            UC23("GET /families/dashboard/, warranties/, alerts/")
            UC24("POST .../warranty-alerts/ & maintenance-alerts/generate/")
        end

        subgraph UC_Assets["Asset Management"]
            UC9("View Family Assets & Member List")
            UC10("Create / Edit / Delete Own Personal Asset")
            UC11("Assign Personal Asset on Creation (Admin)")
            UC12("Create / Edit Shared Asset Details")
            UC13("Delete Shared Asset & Convert Ownership (Admin)")
        end

        subgraph UC_MaintExp["Maintenance & Expenses"]
            UC14("Manage Maintenance on Own Personal Asset")
            UC15("Create / Edit Shared Asset Maintenance")
            UC16("Delete Shared Maintenance Task (Admin)")
            UC17("View Expenses, Log Expense & Edit Own Paid")
            UC18("Edit Any / Delete Any Family Expense (Admin)")
        end

        subgraph UC_Monitor["Monitoring & CLI"]
            UC19("View Overview & Rule-Based Home Insights")
            UC20("View Warranties & Mark Notifications Read")
            UC21("Run Daily Reminders (send_home_reminders)")
        end

        SysTitle ~~~ UC1 & UC5 & UC22
    end

    Guest --> UC1 & UC2 & UC3
    NoFam --> UC3 & UC4 & UC5 & UC6 & UC22
    Member --> UC4 & UC9 & UC10 & UC12 & UC14 & UC15 & UC17 & UC19 & UC20
    Member --> UC22 & UC23 & UC24

    Admin -.->|"inherits Member"| Member
    Admin --> UC7 & UC8 & UC11 & UC13 & UC16 & UC18
    Sched --> UC21

    UC1 ~~~ UC9
    UC5 ~~~ UC14
    UC22 ~~~ UC19
```

### Permission & Implementation Notes
- **Personal Asset Boundary:** A Family Administrator **cannot** edit, convert ownership type, or delete another member's personal asset (`AssetDetailView.update()` and `destroy()` enforce `asset.owner == user`), nor bypass personal-asset ownership on maintenance tasks (`_ensure_maintenance_asset_permission`).
- **Profile Editing:** `PATCH /api/profile/` is implemented and tested in Django, while the React UI reads profile metadata via `GET /api/profile/` only and offers no profile-edit or profile-picture upload form.

---

## Figure 4 — Data Flow Diagram (Level 0 — Context Diagram)

### Overview
The Level 0 DFD treats HomeMemory as a single system boundary interacting with two external entities: human users (**Visitor / Family User**) and the automated OS trigger (**Windows Task Scheduler**).

```mermaid
flowchart LR
    User["Visitor / Authenticated User<br/>(No-Family, Member, or Admin)"]
    System(("0.0<br/>HomeMemory<br/>System"))
    Scheduler["Windows Task Scheduler<br/>(Daily 09:00 AM Trigger)"]

    User -->|"Credentials, family codes,<br/>asset/maintenance/expense inputs,<br/>notification read updates"| System
    System -->|"Welcome preview, JWT tokens,<br/>profile/family data, ledgers,<br/>in-app alerts & insights"| User

    Scheduler -->|"Daily schedule trigger<br/>(send_home_reminders)"| System
    System -->|"Execution count summary<br/>(maintenance & warranty alerts)"| Scheduler
```

### Context Boundary Notes
- No external email/SMTP gateway or external AI/ML API exists outside the system boundary.

---

## Figure 5 — Data Flow Diagram (Level 1 — Functional Decomposition)

### Overview
The Level 1 DFD decomposes `0.0 HomeMemory System` into seven core processes (`1.0`–`7.0`) and six logical data stores (`D1`–`D6`), distinguishing **immediate notification creation** (processes `3.0` and `4.0`) from **scheduled batch generation** (process `6.0`).

```mermaid
%%{init: {'flowchart': {'nodeSpacing': 105, 'rankSpacing': 230}}}%%
flowchart LR
    ExtUser["Visitor / Authenticated User<br/>(No-Family, Member, Admin)"]

    P1(("1.0<br/>Auth & Session"))
    P2(("2.0<br/>Family &<br/>Onboarding"))
    P3(("3.0<br/>Asset &<br/>Warranty"))
    P4(("4.0<br/>Maintenance"))
    P5(("5.0<br/>Expense<br/>Ledger"))
    P6(("6.0<br/>Reminder &<br/>Notification"))
    P7(("7.0<br/>Dashboard &<br/>Insights"))

    ExtSched["Windows Task Scheduler<br/>(09:00 AM Daily)"]

    D1[("D1: Users & JWT Blacklist")]
    D2[("D2: Families, Invites & Requests")]
    D6[("D6: Notifications")]
    D3[("D3: Assets")]
    D4[("D4: Maintenance Tasks")]
    D5[("D5: Expenses")]

    %% 1.0 Auth
    ExtUser <-->|"Credentials, logout /<br/>JWTs & profile"| P1
    P1 <--> D1

    %% 2.0 Family
    ExtUser <-->|"Family, invites, review /<br/>family & join status"| P2
    P2 -->|"Set family & admin"| D1
    P2 <--> D2

    %% 3.0 Assets + Immediate Warranty Alerts
    ExtUser <-->|"Asset CRUD /<br/>asset & warranty data"| P3
    P3 -->|"Check owner"| D1
    P3 -->|"Immediate<br/>warranty sync"| D6
    P3 <--> D3

    %% 4.0 Maintenance + Immediate Creation Alert
    ExtUser <-->|"Task CRUD, status /<br/>grouped task list"| P4
    P4 -->|"Immediate<br/>task alert"| D6
    P4 -->|"Check asset<br/>owner"| D3
    P4 <--> D4

    %% 5.0 Expenses
    ExtUser <-->|"Expense CRUD /<br/>expense ledger"| P5
    P5 -->|"Check payer"| D1
    P5 <--> D5

    %% 6.0 Scheduled & API Reminder Generation + Inbox
    ExtSched -->|"Daily CLI trigger"| P6
    ExtUser <-->|"Inbox read, gen API /<br/>in-app alerts"| P6
    P6 -->|"Recipients"| D1
    P6 <--> D6
    P6 -->|"Expiring scan"| D3
    P6 -->|"Due scan"| D4

    %% 7.0 Dashboard & Rule-Based Insights
    ExtUser <-->|"Open Overview /<br/>summaries & insights"| P7
    D6 -->|"Unread count"| P7
    D3 -->|"Assets & warranties"| P7
    D4 -->|"Tasks & dues"| P7
    D5 -->|"Spend totals"| P7
```

### Process & Limitation Notes
- **Immediate vs. Scheduled Notifications:**
  - Process `3.0` triggers `sync_asset_warranty_notifications()` immediately whenever an asset is created or edited (`30_days` and `expired`, cleaning stale unread alerts when dates/names/ownership change).
  - Process `4.0` writes a `created` stage maintenance alert to `D6` whenever a maintenance task is created.
  - Process `6.0` (`send_home_reminders` CLI or backend `.../generate/` views) scans `D3` (warranties expiring in `0–30` days) and `D4` (tasks due at `30_days`, `7_days`, `3_days`, `1_day`, `due_today`, `overdue`), resolving recipients from `D1` and writing de-duplicated alerts to `D6` inside savepoints.
- **Dashboard Computation Boundary (`7.0`):** In the active React SPA, process `7.0` calculates **Overview** totals, **Expense** summary cards, **Warranty** countdowns, and `homeInsights` client-side in React (`useMemo`) from records fetched via processes `3.0`–`6.0`; the backend `/api/families/dashboard/` endpoint exists as an alternate server-side aggregate view.
