# HealthTrack – Patient Symptom Tracker

HealthTrack is a small web app where a patient records symptoms with a severity from 1 to 10, reviews their history, sees how severity changes over the last 30 days, and exports the history as a CSV file to share with a healthcare provider.

It was built as a take-home assessment. All patient data is fictional.

> **Not for real patient data.** There is no authentication: a patient ID is only a label for grouping records, not a credential. Anyone who can reach the API can read or add records for any ID. Storing real health information would need the changes listed under [Before production use](#before-production-use).

## Features

- Record a symptom with a description and a severity from 1 (mild) to 10 (severe).
- Symptom history table, oldest entry first, with the numeric severity always shown next to a colour indicator.
- Line chart of the daily average severity over the last 30 days. Days without entries are gaps, not zeros.
- Summary of total logs, plus the average and highest severity over the last 30 days. All values are calculated from stored records.
- Switch between patients (for example `P001` and `P002`) without seeing the previous patient's data.
- Validation on both frontend and backend, with readable error messages.
- Loading, success, empty and error states, with a retry button when data fails to load.
- CSV export of a patient's history.

## Technology stack

| Layer    | Tools |
|----------|-------|
| Frontend | React 19, Vite 8, Tailwind CSS 4, Recharts 3, Lucide icons, native `fetch` |
| Backend  | Python 3.11+, FastAPI, SQLAlchemy 2, Pydantic 2, Uvicorn |
| Database | SQLite (a single file, `backend/healthtrack.db`) |
| Testing  | Pytest with FastAPI's `TestClient`, using an in-memory SQLite database |

## Architecture

```
Browser (React, :5173) ── fetch / JSON ──► FastAPI (:8000) ──► SQLAlchemy ──► SQLite
```

- **Frontend:** `App.jsx` holds the selected patient and the loaded data. It renders four components: `SummaryCards`, `SymptomForm`, `SeverityChart` and `SymptomTable`. Only `services/api.js` talks to the backend, and it turns every failure into an `ApiError` with a type (`network`, `validation` or `server`), so components can show friendly messages.
- **Backend:** each file has one job.
  - `routes.py` handles HTTP only.
  - `schemas.py` holds all validation rules (Pydantic).
  - `services.py` holds the database queries and the trend calculation.
  - `models.py` defines the table.
  - `database.py` sets up the engine and session.
  - `main.py` wires it together: CORS, error handlers and table creation on startup.
- **Data flow after saving a symptom:** the form sends `POST /api/symptoms`. On success it calls `onSaved`, which makes `App` fetch the history and the trends again, so the table, chart and summary all update together.

## Project structure

```
healthtrack/
├── backend/
│   ├── app/
│   │   ├── main.py        # App setup, CORS, error handlers
│   │   ├── database.py    # Engine, session, get_db dependency
│   │   ├── models.py      # SymptomLog table, constraints, index
│   │   ├── schemas.py     # Request/response validation
│   │   ├── routes.py      # API endpoints
│   │   └── services.py    # Queries and trend analytics
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_symptoms.py
│   │   └── test_analytics.py
│   ├── seed.py
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/    # SummaryCards, SymptomForm, SeverityChart, SymptomTable
│   │   ├── services/      # api.js (backend calls), exportCsv.js
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
└── README.md
```

Small differences from the suggested structure:
- `index.html` is required by Vite.
- `pytest.ini` lets `pytest` import the `app` package.
- `exportCsv.js` holds the optional CSV feature.
- Tailwind 4 needs no config file.

## Setup (Windows, PowerShell)

Requirements: Python 3.11 or newer, Node.js 20.19+ or 22.12+, and Git.

### Backend (terminal 1)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

If activation fails with "running scripts is disabled on this system", run the following once, then activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

The API runs at http://localhost:8000. The interactive Swagger docs are at http://localhost:8000/docs.

### Frontend (terminal 2)

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

On macOS or Linux, the only difference is activating the environment with `source .venv/bin/activate`.

### Configuration

Each setting has a default that works locally, so no `.env` file is needed.

| Variable | Default | Used by |
|----------|---------|---------|
| `DATABASE_URL` | `sqlite:///<backend folder>/healthtrack.db` | backend |
| `FRONTEND_ORIGIN` | `http://localhost:5173` | backend CORS |
| `VITE_API_BASE_URL` | `http://localhost:8000` | frontend |

## Database and seed data

The table is created automatically when the backend starts. The database file `backend/healthtrack.db` is ignored by Git.

To load demo data, run this from the `backend` folder with the virtual environment active:

```powershell
python seed.py
```

This adds 11 entries for `P001` and 6 for `P002`, all dated relative to today. The data includes several entries on the same day and one entry 45 days old, which shows the 30-day filtering.

Running the script again skips any patient that already has records, so it never creates duplicates. To start over, stop the backend, delete `healthtrack.db`, and run the script again.

New databases are **not** seeded automatically.

## API

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/symptoms` | Save a symptom. Returns `201` with `{ "message", "symptom" }`. |
| `GET` | `/api/patients/{patient_id}/symptoms` | List one patient's symptoms, oldest first, with ties broken by `id`. Returns `[]` if there are none. |
| `GET` | `/api/patients/{patient_id}/trends` | 30 daily entries `{ day, average_severity, entry_count }` and a `summary`. |
| `GET` | `/api/health` | Health check. |

Example request:

```json
POST /api/symptoms
{ "patient_id": "P001", "description": "Headache since morning", "severity": 6 }
```

**Validation rules:**
- Patient ID: 1–20 letters, numbers, `-` or `_`, with surrounding spaces trimmed.
- Description: required, not only whitespace, and at most 500 characters.
- Severity: a JSON integer from 1 to 10. `6.5`, `6.0`, `true` and `"6"` are rejected.
- Timestamp: the client cannot set it. The backend generates it.

**Error responses:**
- **422 (invalid input):** `{ "detail": "...", "errors": [{ "field": "severity", "message": "..." }] }`
- **500 (database failure):** a generic message. The real error is logged on the server and never returned to the client.

## Running the tests

From `backend` with the virtual environment active:

```powershell
pytest -v
```

Each test gets its own empty in-memory SQLite database, so the tests never touch `healthtrack.db`.

**What the 46 tests cover:**
- Successful creation and the server-generated timestamp.
- Every validation rule: empty or whitespace description, missing fields, invalid patient IDs, severity of 0, 11, decimal, boolean or string, boundary values 1 and 10, oversized descriptions, and malformed JSON.
- The database CHECK constraint, by bypassing the API.
- A generic 500 response on database failure.
- Retrieval of five records with distinct timestamps.
- Sorting, including records inserted out of order and identical timestamps.
- Patient isolation and empty histories.
- Trends:
  - daily averaging (6, 4 and 8 average to 6)
  - the 30-day boundary
  - gap days returned as `null`
  - grouping by UTC date
  - empty results and the summary values

## Key technical decisions

- **SQLite:** zero setup, a single file, and it persists across restarts. It's enough for one user running the app locally. SQLAlchemy keeps the code portable if the database changes later.
- **FastAPI:** request validation comes from Pydantic type hints, error responses are consistent, and Swagger docs are generated automatically, with little boilerplate.
- **SQLAlchemy:**
  - All queries are parameterised, so user input never becomes SQL text.
  - The model declares CHECK constraints (severity from 1 to 10, no blank text) and an index on `(patient_id, timestamp, id)`. The index matches the "one patient, oldest first" query.
  - Tables are created with `create_all()`. For a single table, migrations (Alembic) would add more setup than value.
- **Validation in both places:**
  - The frontend checks input before sending, so the patient gets instant feedback without a round trip.
  - The backend is the actual safeguard, because the API can be called without the UI.
  - Severity uses Pydantic's strict mode, so `true` or `6.0` can't quietly become `1` or `6`.
- **UTC everywhere:**
  - The backend creates timestamps in UTC and returns them with a `Z` suffix. SQLite stores no timezone, so the response schema re-attaches UTC.
  - The table shows times in the browser's local timezone.
  - The chart groups by UTC calendar date. For someone far from UTC, an entry late in the evening can count toward the next day on the chart. That is a deliberate, documented simplification.
- **Separate analytics function:**
  - `calculate_daily_averages()` in `services.py` is a pure function: it takes logs and an end date, and returns 30 daily entries. That keeps it easy to unit-test with fixed dates.
  - Days without entries return `null`, not `0`, because zero would read as "no symptoms", which is a different claim than "nothing recorded". Recharts draws `null` as a gap.
  - The 30-day summary averages individual entries, not the daily averages, so a day with three entries counts three times.
- **No stale data when switching patients:**
  - Every fetch is cancelled with an `AbortController` when the patient changes.
  - The loaded data stores which patient it belongs to, and the UI only renders it when that matches the selected patient.
- **No authentication:** it was out of scope for the assessment. Adding it properly would mean accounts, sessions or tokens, and per-patient authorisation. That is a big piece of work, and a half-built version would give a false sense of security.
- **Plain text output:** descriptions are rendered with React's default escaping (no `dangerouslySetInnerHTML`). The CSV export puts a `'` before any value starting with `=`, `+`, `-` or `@`, so spreadsheet apps can't run it as a formula.

## Assumptions and limitations

- Patient IDs are case-sensitive: `P001` and `p001` are different patients.
- Records can't be edited or deleted through the app.
- The chart and the 30-day statistics use UTC calendar days (see above).
- SQLite with a single file is fine for one local user, but it isn't designed for many concurrent writers.
- The frontend has no automated tests. I checked it manually in a browser (see AI usage below).
- `npm run build` warns that the JavaScript bundle is over 500 kB before compression. That comes mostly from Recharts, and it's about 190 kB gzipped, which is acceptable for this app.

### Before production use

- Authentication, plus authorisation that ties each patient to their own records only.
- HTTPS, encryption at rest, audit logging, and compliance review (for example HIPAA or GDPR, depending on the region).
- A server database such as PostgreSQL, with migrations (Alembic).
- Rate limiting, structured logging and monitoring.
- Real configuration management for secrets and allowed origins.
- Frontend tests (for example Vitest and Testing Library) and end-to-end tests in CI.

## AI usage

AI assistance was permitted for this assessment. This section records how it was used.

**Tool:** Claude Code (Anthropic), running in a cloud session.

**What the AI did:**
- Proposed the architecture and the phased plan.
- Wrote the backend: models, schemas, routes, services and seed script.
- Wrote all backend tests.
- Wrote the frontend: all components, the API layer and CSV export.
- Wrote this README.
- Made the Git commits in that session, so they are authored as "Claude".

**Bugs found and fixed while building, all by the AI during its own checks:**
- Malformed JSON was reported with a character position as the field name. It now reports `body`.
- One analytics test used the wrong window boundary date. The test was fixed; the code was correct.
- On mobile, the severity badge in the history table was clipped. The date column now wraps on small screens.
- When loading failed, the chart and history cards were left completely empty. They now show a short placeholder.
- The test client dependency was switched from `httpx` to `httpx2` after a deprecation warning from Starlette.

**Verification that actually ran (by the AI, on Linux in the cloud session, not on Windows):**
- `pytest`: 46 passed.
- **Mutation check:** removing `strict=True` from severity made the three strict-type tests fail, which confirms they test something real.
- `npm run build` succeeded.
- **curl checks against the running server:** a valid POST returned 201, invalid input returned 422, and a record was still present after restarting the backend.
- CORS only allows `http://localhost:5173`. A request from another origin was rejected.
- The seed script was run twice; the second run added nothing.
- **Playwright browser checks:**
  - submit, with the table, chart and summary updating
  - form validation messages
  - a failed save with the backend stopped, keeping the entered values
  - a failed load showing the Retry button, which worked once the backend was back
  - switching between P001, P002 and an empty patient
  - HTML in a description shown as plain text
  - CSV contents, including escaping
  - no horizontal overflow at a 390 px mobile width

**My own contributions and review (to be completed by me):**
- [ ] Which files I reviewed line by line:
- [ ] What I changed myself after reviewing:
- [ ] Which suggestions I rejected or modified, and why:
- [ ] Manual checks I ran myself on Windows (setup, tests, browser checks):
