# HomeMemory Windows Setup Guide

This guide explains how to set up, configure, run, test, and schedule **HomeMemory (`HomeMemory-3`)** on Windows. It covers both running the existing local workspace and setting up the project from scratch on a fresh Windows machine.

---

## 1. Prerequisites & Verified Project Versions

Install the following tools before starting:

| Tool / Component | Verified Version in This Project | Purpose |
|---|---|---|
| **Operating System** | Windows (PowerShell / Command Prompt) | Local development and Windows Task Scheduler |
| **Python** | `3.14.7` (with `pip`) | Runs Django backend and virtual environment |
| **Node.js** | `v24.19.0` | Runs Vite development server and build scripts |
| **npm** | `11.17.0` | Installs frontend packages |
| **Git** *(recommended)* | Any recent Git for Windows | Version control and repository cloning |

### Verified Key Dependencies
- **Backend (`backend/requirements.txt`):** `Django==6.1.2`, `djangorestframework==3.18.3`, `djangorestframework-simplejwt==5.5.1`, `django-cors-headers==4.9.0`, `pillow==12.3.0`.
- **Frontend (locked/installed in `frontend/package-lock.json`):** `react` (`19.3.0`), `react-dom` (`19.3.0`), `axios` (`1.20.0`), `vite` (`8.3.4`), `@vitejs/plugin-react` (`6.1.2`), `oxlint` (`1.87.0`) *(declared as caret `^` minimums in `frontend/package.json`)*.

Verify Python and Node are installed by running in PowerShell:

```powershell
py --version
node --version
npm --version
```

---

## 2. Opening the Project in an Editor

1. Open **VS Code** (or your preferred editor).
2. Select **File -> Open Folder...** and choose the project root:
   ```text
   F:\ya\antigravity-project\HomeMemory-3
   ```
   *(If you cloned the repository into another folder, substitute your own project root path throughout this guide.)*
3. You will need **two separate terminal tabs** in VS Code (`Ctrl + ~`):
   - **Terminal 1:** Backend (`backend\`)
   - **Terminal 2:** Frontend (`frontend\`)

---

## 3. Backend Virtual Environment Setup

Navigate into the backend folder:

```powershell
cd F:\ya\antigravity-project\HomeMemory-3\backend
```

- **If `backend\env` does not exist yet (fresh clone/setup):**
  ```powershell
  py -m venv env
  ```
- **Activate the virtual environment (PowerShell):**
  ```powershell
  .\env\Scripts\Activate.ps1
  ```
- **Or activate in Command Prompt (`cmd.exe`):**
  ```bat
  env\Scripts\activate.bat
  ```

When active, `(env)` appears at the start of your terminal prompt.

> **Tip:** If you prefer not to activate the shell permanently, you can invoke `.\env\Scripts\python.exe` directly from `backend\`.

---

## 4. Installing Backend Dependencies

With `(env)` active inside `backend\`:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

This installs the exact pinned runtime packages (`Django`, `djangorestframework`, `djangorestframework-simplejwt`, `django-cors-headers`, `pillow`) along with their transitive dependencies (`asgiref`, `PyJWT`, `sqlparse`, `tzdata`).

---

## 5. Configuring Backend Environment Variables

HomeMemory includes a built-in `.env` loader in `backend/homememory/settings.py`. It loads `backend\.env` automatically if present (without overriding OS environment variables), and falls back to safe local development defaults when `DJANGO_DEBUG=True`.

To customize settings locally, create `backend\.env` from the sanitized template:

```powershell
Copy-Item .env.example .env
```

Review `backend\.env.example`:

| Variable | Default / Example Value | Description |
|---|---|---|
| `DJANGO_SECRET_KEY` | `replace-with-local-dev-only-secret-key-not-for-production` | Django & JWT signing key. In local `DEBUG=True` mode, leaving `.env` absent uses an internal dev fallback key. When `DJANGO_DEBUG=False`, Django requires a non-placeholder key. |
| `DJANGO_DEBUG` | `True` | Enables debug mode locally (`True`/`False`). |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated hostnames allowed to serve Django. |
| `DJANGO_DB_NAME` | `db.sqlite3` | SQLite file path relative to `backend\`. |
| `DJANGO_TIME_ZONE` | `Asia/Kolkata` | Local timezone used for reminder scheduling and date checks. |
| `DJANGO_CORS_ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174` | Allowed frontend origins for CORS requests. |
| `DJANGO_CORS_ALLOW_ALL_ORIGINS` | `False` | Keep `False` unless explicitly testing open CORS locally. |
| `JWT_ACCESS_TOKEN_MINUTES` | `5` | Access token lifetime in minutes (minimum `1`). |
| `JWT_REFRESH_TOKEN_DAYS` | `1` | Refresh token lifetime in days (minimum `1`). |

> **Security Note:** Never commit `backend\.env`, real secret keys, passwords, or `backend\db.sqlite3` to Git. All of these are already excluded in `.gitignore`.

---

## 6. Running Django Migrations

Inside `backend\` with `(env)` active, verify pending migrations and apply them to SQLite (`backend\db.sqlite3`):

```powershell
python manage.py showmigrations
python manage.py migrate
```

On an already-initialized workspace, `migrate` reports that all migrations (`admin`, `auth`, `contenttypes`, `family`, `sessions`, `token_blacklist`, `users`) are up to date without altering existing records.

On a fresh clone where `backend\db.sqlite3` does not exist yet, running `python manage.py migrate` creates a new empty SQLite database schema and does **not** automatically populate sample or demo records.

---

## 7. Creating a Django Superuser (Optional / Fresh Setup)

If you are starting with a blank database or need access to the Django Admin panel (`/admin/`), create an admin account:

```powershell
python manage.py createsuperuser
```

Follow the prompts to choose a username, email, and password. *(For an existing project database that already contains user/demo accounts, skip this step unless you specifically need another admin.)*

---

## 8. Starting the Django Development Server

Inside `backend\` with `(env)` active:

```powershell
python manage.py runserver
```

Leave this terminal running. The backend listens on `http://127.0.0.1:8000/`.

---

## 9. Installing Frontend Dependencies

Open a **second terminal** and move into `frontend\`:

```powershell
cd F:\ya\antigravity-project\HomeMemory-3\frontend
npm install
```

This creates/updates `frontend\node_modules\` from `package-lock.json`.

---

## 10. Configuring Frontend Environment Variables

`frontend\src\api.js` reads `VITE_API_BASE_URL` and automatically falls back to `http://127.0.0.1:8000/api/` if no `.env` file is created.

If your backend runs on a non-default host or port, copy the template:

```powershell
Copy-Item .env.example .env.local
```

`frontend\.env.example` contains:

```ini
VITE_API_BASE_URL=http://127.0.0.1:8000/api/
```

Update `VITE_API_BASE_URL` in `.env.local` if needed, then restart the Vite dev server for changes to take effect.

---

## 11. Starting the Vite Development Server

Inside `frontend\`:

```powershell
npm run dev
```

Leave this terminal running alongside the Django terminal.

---

## 12. Application & API URLs

Once both servers are running:

| Service | URL | Notes |
|---|---|---|
| **Frontend Application** | `http://localhost:5173/` or `http://127.0.0.1:5173/` | Public Welcome Page at `/`, Login at `/login`, Sign Up at `/register`, Dashboard at `/dashboard` |
| **Backend Base URL** | `http://127.0.0.1:8000/` | Django server |
| **Django Admin Panel** | `http://127.0.0.1:8000/admin/` | Administrative database interface |
| **API Auth Endpoints** | `http://127.0.0.1:8000/api/register/`, `/api/login/`, `/api/token/refresh/`, `/api/logout/`, `/api/profile/` | User registration, JWT authentication, and profile API |
| **API Family Endpoints** | `http://127.0.0.1:8000/api/families/...` | Families, invitations, join requests, assets, maintenance, expenses, warranties, notifications |

---

## 13. Running Tests & Quality Checks

### Backend Checks & Test Suite
Inside `backend\` with `(env)` active:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test -v 2
```

- Tests run against Django's isolated in-memory SQLite database (`memorydb_default`) and leave `backend\db.sqlite3` untouched.
- You can also run targeted app suites (`python manage.py test users -v 2` or `python manage.py test family -v 2`).

### Frontend Lint & Build Verification
Inside `frontend\`:

```powershell
npm run lint
npm run build
```

---

## 14. Common Setup Errors & Solutions

| Issue | Cause | Solution |
|---|---|---|
| **`Activate.ps1 cannot be loaded because running scripts is disabled on this system`** | Windows PowerShell default script execution policy blocks `.ps1` activation scripts. | Run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned` in PowerShell, or activate using `env\Scripts\activate.bat` in Command Prompt, or run `.\env\Scripts\python.exe` directly. |
| **`ModuleNotFoundError: No module named 'django'` or `'rest_framework'`** | Using system Python instead of the `backend\env` virtual environment. | Navigate to `backend\`, activate `.\env\Scripts\Activate.ps1`, confirm `(env)` appears in the prompt, or run `.\env\Scripts\python.exe manage.py ...`. |
| **Frontend requests fail with CORS errors** | Browser origin (`localhost` vs `127.0.0.1` or a different Vite port like `5175`) is not listed in `DJANGO_CORS_ALLOWED_ORIGINS`. | Add the exact frontend origin (e.g. `http://localhost:5175`) to `DJANGO_CORS_ALLOWED_ORIGINS` in `backend\.env` and restart Django. |
| **`ImproperlyConfigured: A real, non-placeholder DJANGO_SECRET_KEY...`** | `DJANGO_DEBUG=False` is set while `DJANGO_SECRET_KEY` is missing or still uses the `.env.example` placeholder. | Either keep `DJANGO_DEBUG=True` for local development or generate a unique random key for `DJANGO_SECRET_KEY` in `backend\.env`. |
| **Port `8000` or `5173` already in use** | Another Django or Vite server instance is already running. | Stop the existing process, or start Django on another port (`python manage.py runserver 8001`) and set `VITE_API_BASE_URL=http://127.0.0.1:8001/api/` in `frontend\.env.local`. |
| **Login/API fails immediately in browser (`ERR_CONNECTION_REFUSED`)** | Django backend server is not running. | Ensure `python manage.py runserver` is active in the backend terminal before using `/login`, `/register`, or `/dashboard`. |

---

## 15. Reminder Scheduler Setup (`send_home_reminders`)

HomeMemory provides a Django management command to generate due/overdue maintenance alerts and 30-day expiring warranty notifications across all families:

```powershell
python manage.py send_home_reminders
```

To target a single family for testing:

```powershell
python manage.py send_home_reminders --family-id 1
```

### A. Verified Existing Configuration (Current Development Machine)
On this workstation, Windows Task Scheduler already has an active scheduled task configured and verified:

- **Task Name:** `HomeMemory Daily Reminders`
- **Status:** `Ready`
- **Trigger / Schedule:** Daily at **09:00 AM** (`DaysInterval = 1`, `StartWhenAvailable = true`, allowed to start on battery power)
- **Action Program:** `F:\ya\antigravity-project\HomeMemory-3\backend\env\Scripts\python.exe`
- **Action Arguments:** `manage.py send_home_reminders`
- **Working Directory (`Start in`):** `F:\ya\antigravity-project\HomeMemory-3\backend`

### B. Fresh Installation Procedure (New Windows Machine)
If you deploy or clone HomeMemory onto another Windows machine, create the scheduled task using **Windows Task Scheduler** (`taskschd.msc`):

1. Open **Task Scheduler** (`Win + R` -> type `taskschd.msc` -> Enter).
2. Click **Create Basic Task...**
3. Set **Name** to `HomeMemory Daily Reminders` and **Trigger** to **Daily** at `9:00 AM` (recur every `1` day).
4. Choose **Action: Start a program**:
   - **Program/script:** `<YOUR_PROJECT_PATH>\backend\env\Scripts\python.exe`
   - **Add arguments (optional):** `manage.py send_home_reminders`
   - **Start in (optional):** `<YOUR_PROJECT_PATH>\backend` *(required so `manage.py` and `backend\.env` resolve cleanly)*
5. Open the created task's **Properties -> Settings**, and enable **"Run task as soon as possible after a scheduled start is missed"** (`StartWhenAvailable`). If the machine may run on battery power, also adjust the **Conditions** tab (`Start the task only if the computer is on AC power`) as needed.
6. Test the task manually by right-clicking **HomeMemory Daily Reminders -> Run** and confirming **Last Run Result** is `0x0`.
