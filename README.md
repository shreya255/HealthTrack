# HealthTrack 🩺

**A gentle, modern symptom tracker built to make rough days easier to log—and long-term patterns easier to share with your doctor.**

![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-186%20passing-2EA043)

> **TL;DR:** Patients sign in (email/password or optional Google OAuth), log `1–10` symptoms with conditions and medications, explore ECharts trends and a 26-week progress calendar, and export a PDF doctor report or CSV. Pure Python (**FastAPI + Streamlit + SQLite**) with **186 tests**.

---

## How it flows

1. **Log in & check in ([`auth.py`](frontend/views/auth.py), [`dashboard.py`](frontend/views/dashboard.py)):** Sign in, log `1–10` symptoms with optional condition, type, body area, duration, and notes.
2. **See trends & progress ([`charts.py`](frontend/charts.py), [`calendar_view.py`](frontend/views/calendar_view.py)):** View 30-day stats, `7/14/30/90`-day ECharts trends with medication markers, and a 26-week heatmap.
3. **Track conditions & doses ([`conditions.py`](frontend/views/conditions.py), [`medications.py`](frontend/views/medications.py)):** Manage multiple conditions and log medication doses over the last 90 days.
4. **Export for a doctor ([`report.py`](frontend/views/report.py), [`export.py`](frontend/export.py)):** Download a server-side PDF report (`fpdf2`) or formula-safe CSV.

```mermaid
flowchart LR
    subgraph UI["Frontend · Streamlit (:8501)"]
        pages["views/ (Auth, Dashboard, Calendar, Meds, Conditions, Report)"] --> client["api.py + state.py"]
    end

    subgraph API["Backend · FastAPI (:8000)"]
        routes["auth_routes.py & routes.py"] --> logic["services.py & report.py"]
        routes -. "auth & validation" .-> guard["security.py & schemas.py"]
    end

    subgraph DB["Data · SQLite"]
        orm["database.py & models.py"] --> sqlite[("healthtrack.db")]
    end

    patient([Patient Browser]) --> pages
    client -- "HTTP + Bearer token" --> routes
    logic --> orm
```

```text
Patient Browser
  └──► Frontend · Streamlit (:8501)  [frontend/streamlit_app.py]
         ├── views/      (Auth, Dashboard, Calendar, Medications, Conditions, Report)
         ├── state.py    (holds Bearer token in st.session_state)
         └── api.py ──HTTP + Bearer──► Backend · FastAPI (:8000)  [backend/app/main.py]
                                         ├── auth_routes.py & routes.py  (endpoints + ownership checks)
                                         ├── security.py & schemas.py    (scrypt/Google auth + Pydantic)
                                         ├── services.py & report.py     (analytics + fpdf2 PDF export)
                                         └── database.py & models.py ──► SQLite (backend/healthtrack.db)
```

**How the layers talk:**
- **Frontend (`frontend/`)** renders the UI and keeps the session token in `st.session_state`. Every action goes through `api.py`—the UI never reads or writes SQLite directly.
- **Backend (`backend/app/`)** verifies the bearer token (`security.py`), validates input (`schemas.py`), checks patient ownership, and runs business logic (`services.py`) or PDF generation (`report.py`).
- **Database (`models.py`)** persists everything in a single local SQLite file (`healthtrack.db`) with foreign keys and `CHECK` constraints enforced on every write.

<details>
<summary><strong>Files in this repo</strong></summary>

| File / Folder | What it does |
|---|---|
| [`run.py`](run.py), [`start-windows.bat`](start-windows.bat) | Creates `.venv`, installs [`requirements.txt`](requirements.txt), optionally seeds demo data, and starts both servers. |
| [`backend/app/`](backend/app/) | FastAPI app (`main.py`), SQLite/SQLAlchemy models (`models.py`, `database.py`), `scrypt`/Google auth (`security.py`, `auth_routes.py`), CRUD/analytics (`routes.py`, `schemas.py`, `services.py`), and PDF builder (`report.py`). |
| [`backend/seed.py`](backend/seed.py) | Seeds demo accounts `alex@healthtrack.test` (`P001`) and `sam@healthtrack.test` (`P002`). |
| [`frontend/`](frontend/) | Streamlit app (`streamlit_app.py`), pages (`views/`), typed API client (`api.py`, `state.py`), ECharts/themes (`charts.py`, `theme.py`), and CSV export (`export.py`). |
| [`backend/tests/`](backend/tests/), [`frontend/tests/`](frontend/tests/) | **186** isolated unit, API (`TestClient`), and Streamlit (`AppTest`) tests. |

</details>

<details>
<summary><strong>Database &amp; API schema</strong></summary>

Defined in [`backend/app/models.py`](backend/app/models.py) (SQLite/SQLAlchemy) and [`backend/app/schemas.py`](backend/app/schemas.py) (Pydantic validation):

```text
users (1) ──< sessions
  │
  ├──< conditions (unique per patient_id + name)
  │       │
  ├──< symptom_logs (condition_id SET NULL on condition delete)
  │
  └──< medications  (condition_id SET NULL on condition delete)
```

| Table | Key Columns &amp; Constraints |
|---|---|
| `users` | `id` (PK), `patient_id` (unique, `<=20`), `email` (unique), `name`, `password_hash`, `created_at` |
| `sessions` | `id` (PK), `user_id` (FK → `users.id` `CASCADE`), `token_hash` (unique SHA-256), `created_at`, `expires_at` |
| `conditions` | `id` (PK), `patient_id` (FK → `users.patient_id` `CASCADE`), `name`, `severity` (`1–10`, optional), `created_at`; unique `(patient_id, name)` |
| `symptom_logs` | `id` (PK), `patient_id` (FK `CASCADE`), `description` (`<=500`), `severity` (`1–10`), `timestamp`, `condition_id` (FK `SET NULL`), `body_area`, `symptom_type`, `duration_minutes` (`>=0`), `notes` (`<=1000`), `updated_at`; `CHECK` constraints + index `(patient_id, timestamp, id)` |
| `medications` | `id` (PK), `patient_id` (FK `CASCADE`), `name`, `dose`, `taken_at`, `condition_id` (FK `SET NULL`), `notes`; index `(patient_id, taken_at, id)` |

</details>

---

## Setup & run

Requires **Python 3.11+**.

```powershell
python run.py --seed
```

On Windows, you can also double-click [`start-windows.bat`](start-windows.bat). Opens `http://localhost:8501` (`Ctrl+C` stops both servers).

- **Demo accounts:** `alex@healthtrack.test`, `sam@healthtrack.test`, and `test@healthtrack.test` (password comes from `HEALTHTRACK_DEMO_PASSWORD` or is generated into `backend/demo_password.txt`).
- **Useful flags:** `python run.py --no-browser` · `python run.py --setup-google` (saves `.streamlit/secrets.toml` for Google OAuth; redirect URI `http://localhost:8501/oauth2callback`).
- **Manual two-terminal run:**
  ```powershell
  python -m venv .venv; .venv\Scripts\Activate.ps1; pip install -r requirements.txt
  cd backend; python seed.py; uvicorn app.main:app --reload   # Terminal 1 (:8000, Swagger at /docs)
  streamlit run frontend/streamlit_app.py                    # Terminal 2 (:8501)
  ```
- **Run tests (186 tests):** `pytest -v` (uses in-memory SQLite and a fake API).

---

## Key decisions

- **Pure Python (FastAPI + Streamlit + SQLite):** Zero-config local stack (replaced an earlier React/Vite frontend in git history), with SQLite foreign keys enabled per connection and `CHECK` constraints on severity, description, and duration.
- **Strict API & auth boundary:** Streamlit never touches SQLite directly; FastAPI enforces ownership (`403`/`404`), hashes passwords with salted `scrypt`, stores 12-hour bearer tokens as SHA-256 hashes, and verifies Google ID tokens server-side (`google-auth`) without auto-linking password accounts.
- **Two-layer validation & readable errors:** Forms validate locally while FastAPI/Pydantic enforces rules and translates `422` errors into plain sentences via `readable_message()`.
- **Gap-aware UTC analytics & accessible UI:** `calculate_daily_averages` returns `null` for unlogged days; lavender/deep-plum themes maintain ≥4.5:1 contrast; all HTML is escaped and CSV cells neutralize formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`).
- **Local demo scope:** No HTTPS, rate limiting, migrations (delete old `backend/healthtrack.db` if upgrading), or compliance review—not for real patient data. Password users log out on browser refresh; Google users stay signed in via cookie.

---

## AI usage

- **Tool used:** **Google Antigravity**.
- **What was built:** Backend API, SQLite models, seed script, frontend UI, launcher, `186`-test suite, Google OAuth, and light/dark themes.
- **Verified locally on Windows:** Ran `pytest -q` (**186 passed**) in a Python 3.12.10 virtual environment.
