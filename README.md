# HealthTrack – Patient Symptom Tracker

HealthTrack is a small web app where a patient records symptoms with a severity from 1 to 10, reviews their history, sees how severity changes over the last 30 days, and exports the history as a CSV file to share with a healthcare provider.

It was built as a take-home assessment. All patient data is fictional.

> **Not for real patient data.** There is no authentication: a patient ID is only a label for grouping records, not a credential. Anyone who can reach the API can read or add records for any ID. Storing real health information would need the changes listed under [Before production use](#before-production-use).

## Features

- Record a symptom with a description and a severity from 1 (mild) to 10 (severe), picked on a colour scale.
- A patient summary band showing the latest severity as a ring gauge and how long ago the last entry was logged.
- Symptom history table, oldest entry first, with the number always shown on a colour-coded severity chip. The newest entry is in view, and a just-saved entry is briefly highlighted.
- Search the history, and export it as CSV.
- Animated line chart of the daily average severity, with a 7, 14 or 30-day range. Days without entries are gaps, not zeros.
- Summary of total entries, plus the average and highest severity over the last 30 days. All values come from stored records.
- A factual 7-day sentence, for example "Your average recorded severity over the last 7 days was 4.2, from 3 entries."
- Switch between patients (for example `P001` and `P002`) without seeing the previous patient's data.
- Validation on both frontend and backend, with readable error messages.
- Loading, success, empty and error states, with a Retry button when data fails to load.

## Technology stack

| Layer    | Tools |
|----------|-------|
| Frontend | Streamlit 1.68 (including its built-in ECharts chart), requests, custom HTML/CSS |
| Backend  | Python 3.11+, FastAPI, SQLAlchemy 2, Pydantic 2, Uvicorn |
| Database | SQLite (a single file, `backend/healthtrack.db`) |
| Testing  | Pytest, FastAPI's `TestClient`, Streamlit's `AppTest` |

## Architecture

```
Browser ──► Streamlit app (:8501) ── HTTP / JSON ──► FastAPI (:8000) ──► SQLAlchemy ──► SQLite
```

- **Frontend (`frontend/`):** a Streamlit app. Streamlit runs the Python script on the server and sends the page to the browser, so the app calls the API from Python (server to server).
  - `streamlit_app.py`: page layout and state, including the patient picker, form, chart and history.
  - `api.py`: the only code that talks to the backend. It turns every failure into an `ApiError` with a kind (`network`, `validation` or `server`), so the page can show friendly messages.
  - `components.py`: builds the summary band, stat cards and history table as HTML. All user-entered text is escaped.
  - `charts.py`: the ECharts trend options.
  - `styles.py`: the page CSS.
  - `severity.py`: the 1–10 colour scale.
  - `export.py`: CSV export.
- **Backend (`backend/app/`):** each file has one job.
  - `routes.py` handles HTTP only.
  - `schemas.py` holds all validation rules (Pydantic).
  - `services.py` holds the database queries and the trend calculation.
  - `models.py` defines the table.
  - `database.py` sets up the engine and session.
  - `main.py` wires it together: CORS, error handlers and table creation on startup.
- **After saving a symptom:**
  1. The Save button turns into a disabled "Saving…" button, so the entry can't be sent twice.
  2. The app sends `POST /api/symptoms`.
  3. On success the form is cleared and the page reruns.
  4. The rerun fetches the history and trends again, so the table, chart and summary update together.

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
│   ├── tests/             # API and analytics tests
│   ├── seed.py            # Demo data
│   └── requirements.txt
├── frontend/
│   ├── streamlit_app.py   # Page layout and state
│   ├── api.py             # Backend calls
│   ├── components.py      # HTML for summary, stats and history
│   ├── charts.py          # ECharts trend options
│   ├── styles.py          # Page CSS
│   ├── severity.py        # Severity colour scale
│   ├── export.py          # CSV export
│   ├── tests/             # UI and helper tests
│   └── requirements.txt
├── .streamlit/config.toml # Theme, port, localhost-only
├── requirements.txt       # Installs backend + frontend
├── pytest.ini             # Runs all tests from the project root
├── run.py                 # Sets up and starts both servers
├── start-windows.bat      # Double-click launcher for Windows
└── README.md
```

## Setup

Requirements: Python 3.11 or newer. Node.js is not needed.

### Quick start (Windows)

Double-click **`start-windows.bat`** in the project folder. It:
1. creates `.venv` and installs everything
2. loads the demo patients (skipping any that already have data)
3. starts the API and the app
4. opens http://localhost:8501

Close that window or press Ctrl+C in it to stop both servers.

From a terminal, the same thing on any operating system is:

```powershell
python run.py --seed
```

Leave out `--seed` to start with your existing data only.
- **Port already in use:** if port 8000 or 8501 is taken, for example by an earlier HealthTrack window, the launcher stops and tells you instead of starting a second copy.
- **API stops on its own:** the app keeps running and shows its connection error and Retry button.

### Manual setup (two terminals)

From the project folder, set up once:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If activation fails with "running scripts is disabled on this system", run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and try again. On macOS or Linux, activate with `source .venv/bin/activate`.

**Terminal 1, the API.** It runs at http://localhost:8000, with Swagger docs at http://localhost:8000/docs.

```powershell
cd backend
uvicorn app.main:app --reload
```

**Terminal 2, the app:** run this from the project folder, then open http://localhost:8501.

```powershell
streamlit run frontend/streamlit_app.py
```

### Configuration

Each setting has a default that works locally, so no `.env` file is needed.

| Variable | Default | Used by |
|----------|---------|---------|
| `DATABASE_URL` | `sqlite:///<backend folder>/healthtrack.db` | backend |
| `FRONTEND_ORIGINS` | `http://localhost:8501,http://127.0.0.1:8501` | backend CORS |
| `HEALTHTRACK_API_URL` | `http://localhost:8000` | frontend |

## Database and seed data

The table is created automatically when the backend starts. The database file `backend/healthtrack.db` is ignored by Git.

To load demo data manually, run this from the `backend` folder with the virtual environment active:

```powershell
python seed.py
```

This adds 11 entries for `P001` and 6 for `P002`, all dated relative to today. The data includes several entries on the same day and one entry 45 days old, which shows the 30-day filtering.

Running the script again skips any patient that already has records, so it never creates duplicates. To start over, stop the backend, delete `healthtrack.db`, and seed again.

The API never seeds a new database by itself. Only `seed.py`, or the launcher's `--seed` option, adds demo data.

## API

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/symptoms` | Save a symptom. Returns `201` with `{ "message", "symptom" }`. |
| `GET` | `/api/patients/{patient_id}/symptoms` | List one patient's symptoms, oldest first, with ties broken by `id`. Returns `[]` if there are none. |
| `GET` | `/api/patients/{patient_id}/trends` | 30 daily entries `{ day, average_severity, entry_count }`, plus a `summary`. |
| `GET` | `/api/health` | Health check. |

The trends `summary` contains:
- `total_logs`
- `average_severity_30d` and `max_severity_30d`
- `average_severity_7d` and `entries_7d`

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

From the project folder, with the virtual environment active:

```powershell
pytest -v
```

The tests never touch `healthtrack.db` and need no running server:
- Backend tests use a fresh in-memory SQLite database for each test.
- UI tests replace the API with an in-memory fake.

**The 68 tests cover:**
- **API (`backend/tests/test_symptoms.py`):**
  - successful creation, with a server-generated timestamp
  - every validation rule: empty or whitespace description, missing fields, invalid patient IDs, severity of 0, 11, negative, decimal, boolean or string, boundaries 1 and 10, oversized descriptions, malformed JSON
  - the database CHECK constraint, by bypassing the API
  - a generic 500 response on database failure
  - five records with distinct timestamps
  - sorting, including records inserted out of order and identical timestamps
  - patient isolation and empty histories
  - CORS only allowing the frontend origin
- **Analytics (`backend/tests/test_analytics.py`):**
  - daily averaging (6, 4 and 8 average to 6)
  - rounding
  - the exact 30-day window and its boundary
  - days without records returned as `null`
  - grouping by UTC date
  - the 7-day window
  - summary values and empty results
- **UI (`frontend/tests/test_streamlit_app.py`, using Streamlit's `AppTest`):**
  - the selected patient's record loads
  - empty and whitespace submissions show errors and save nothing
  - a valid save sends trimmed text, clears the form, refreshes the stats and history, and highlights the new row
  - a failed save keeps the entered values
  - a failed load shows Retry, and Retry recovers
  - switching patient shows only that patient's data
  - an invalid patient ID is rejected
  - an empty patient shows empty states
- **Components (`frontend/tests/test_components.py`):**
  - HTML escaping of descriptions
  - one date per day in the history
  - the summary band, and the "time since" wording
  - chart options keeping missing days as gaps
  - CSS that Streamlit's sanitiser won't strip
  - CSV escaping and formula protection

## Key technical decisions

- **SQLite:** zero setup, a single file, and it persists across restarts. It's enough for one user running the app locally. SQLAlchemy keeps the code portable if the database changes later.
- **FastAPI:** request validation comes from Pydantic type hints, error responses are consistent, and Swagger docs are generated automatically, with little boilerplate.
- **SQLAlchemy:**
  - All queries are parameterised, so user input never becomes SQL text.
  - The model declares CHECK constraints (severity from 1 to 10, no blank text) and an index on `(patient_id, timestamp, id)`. The index matches the "one patient, oldest first" query.
  - Tables are created with `create_all()`. For a single table, migrations (Alembic) would add more setup than value.
- **Streamlit for the frontend:**
  - The frontend was first built with React and Vite (the earlier commits are in the git history). I replaced it with Streamlit so the whole project is Python, with one dependency list and one virtual environment, and no Node.js setup.
  - The trade-off is less control over the UI. Every interaction reruns the script, so the app keeps state (form values, the "saving" flag, the selected patient) in `st.session_state`.
  - Streamlit's standard widgets are used for input: the form, patient picker, range toggle and search. The summary band, stat cards and history table are custom HTML and CSS, built by small functions in `components.py` that can be unit-tested.
  - Streamlit sanitises HTML. It strips inline `<svg>` and drops a style block containing `<` followed by a letter. So the CSS avoids both, and a test guards against reintroducing them.
- **Keeping the API separate from Streamlit:** Streamlit could read SQLite directly, but going through the API means:
  - the validation, error handling and tests for the data rules stay in one place
  - any other client would get the same behaviour
- **Validation in both places:**
  - The Streamlit page checks input before sending, for quick feedback.
  - The API is the actual safeguard, because it can be called without the UI.
  - Severity uses Pydantic's strict mode, so `true` or `6.0` can't quietly become `1` or `6`.
- **UTC everywhere:**
  - The backend creates timestamps in UTC and returns them with a `Z` suffix. SQLite stores no timezone, so the response schema re-attaches UTC.
  - The table shows times in the computer's local timezone.
  - The chart groups by UTC calendar date. For someone far from UTC, an entry late in the evening can count toward the next day on the chart. That is a deliberate, documented simplification.
- **Separate analytics function:**
  - `calculate_daily_averages()` in `services.py` is a pure function: it takes logs and an end date, and returns 30 daily entries. That keeps it easy to unit-test with fixed dates.
  - Days without entries return `null`, not `0`, because zero would read as "no symptoms", which is a different claim than "nothing recorded".
  - ECharts draws `null` days as gaps (`connectNulls: false`). `showAllSymbol` keeps isolated days visible, because by default ECharts hides points that fall between axis labels.
  - The summary averages individual entries, not the daily averages, so a day with three entries counts three times.
- **No stale data when switching patients:** each rerun fetches the selected patient's data fresh, and nothing is cached between patients.
- **No double saves:** once Save is clicked, the button is disabled until the request finishes. On success the form is cleared, so a repeated click has nothing left to send.
- **Colour and type:**
  - The severity scale runs from soft yellow to deep red, getting darker at every step, so a higher number always looks heavier. It's in the same family as ColorBrewer's YlOrRd scale, and it reads at a glance as a pain scale.
  - The same scale colours the selector, chips, stat bars, gauge and chart line.
  - Every chip and button shows the number, so meaning never depends on colour alone.
  - Each step's text colour was checked for at least 4.5:1 contrast.
  - Deep sea-teal is used for the summary band and buttons.
  - The font is Atkinson Hyperlegible Next, which was designed for readers with low vision. It loads from Google Fonts, so it needs internet access and Google sees the request. Offline, the app falls back to the default font.
- **Motion:**
  - Sections ease in, the gauge and bars fill, the chart draws itself, and a saved row flashes.
  - All of this is switched off when the operating system's "reduce motion" setting is on.
- **No authentication:** it was out of scope for the assessment. Adding it properly would mean accounts, sessions or tokens, and per-patient authorisation. That is a big piece of work, and a half-built version would give a false sense of security.
- **Plain text output and safe exports:**
  - Descriptions are shown as plain text (Streamlit's dataframe doesn't render HTML).
  - The CSV export puts a `'` before any value starting with `=`, `+`, `-` or `@`, so spreadsheet apps can't run it as a formula.
- **Localhost only:** both servers listen only on this computer. Streamlit's default would also expose the app to the local network.

## Assumptions and limitations

- **Deviation from the brief:** the assessment brief specified a React + Vite + Tailwind + Recharts frontend. This version uses Streamlit instead (see Key technical decisions), and the React version remains in the git history.
- Patient IDs are case-sensitive: `P001` and `p001` are different patients.
- Records can't be edited or deleted through the app.
- The chart and the 30-day statistics use UTC calendar days (see above).
- SQLite with a single file is fine for one local user, but it isn't designed for many concurrent writers.
- The history scrolls inside its own box. The box starts at the bottom, so the newest entries are in view.

### Before production use

- Authentication, plus authorisation that ties each patient to their own records only.
- HTTPS, encryption at rest, audit logging, and compliance review (for example HIPAA or GDPR, depending on the region).
- A server database such as PostgreSQL, with migrations (Alembic).
- Rate limiting, structured logging and monitoring.
- Real configuration management for secrets and allowed origins.
- End-to-end browser tests in CI.

## AI usage

AI assistance was permitted for this assessment. This section records how it was used.

**Tool:** Claude Code (Anthropic), running in a cloud session.

**What the AI did:**
- Proposed the architecture and the phased plan.
- Wrote the backend: models, schemas, routes, services and seed script.
- Wrote all the tests.
- Wrote the first frontend in React, its later redesign, and then the Streamlit replacement.
- Wrote the launcher and this README.
- Made the Git commits in that session, so they are authored as "Claude".

**Changes made at my request after reviewing earlier versions:**
- Replaced the dashboard's original look with a less templated design.
- Added more interactivity: chart range, search, and save feedback.
- Replaced the React frontend with Streamlit.
- Asked for a better-looking, more dynamic Streamlit UI and a better colour palette. This led to the summary band, the custom history and stat cards, the ECharts chart, and the yellow-to-red scale.

**Bugs found while running it on Windows:**
- The Vite dev server silently moved to port 5174 when 5173 was busy, so CORS blocked every request. Vite was pinned to 5173, and later the launcher was made to stop with a clear message when a port is busy.

**Bugs found and fixed by the AI during its own checks:**
- Malformed JSON was reported with a character position as the field name. It now reports `body`.
- One analytics test used the wrong window boundary date. The test was fixed; the code was correct.
- In the first Streamlit chart (Altair), points were joined across days with no entries. pandas represents missing values as `NaN`, not `None`, so gap detection never matched. That chart was later replaced by ECharts, which handles `null` gaps natively.
- In the first Streamlit version, the history table's height hid the newest entry.
- In the restyled version, no custom CSS took effect at all. A probe app showed that Streamlit drops a style block containing `<` followed by a letter (from the `@property` syntax), and strips inline SVG. The CSS was rewritten without either, with a test to prevent regressions.
- ECharts hid 7 of 9 chart points (its default for crowded category axes). This was fixed with `showAllSymbol`.
- Numbers on the severity buttons were clipped to an ellipsis by default padding. This was fixed in CSS.
- The launcher stopped the whole app when the API stopped, so the app's error handling could never be seen. It now keeps the app running and prints a warning.
- Streamlit listened on all network interfaces by default. It is now restricted to localhost.
- The test client dependency was switched from `httpx` to `httpx2` after a deprecation warning from Starlette.

**Verification that actually ran (by the AI, on Linux in the cloud session, not on Windows):**
- `pytest`: 68 passed (51 backend, 17 frontend).
- **Mutation check:** removing `strict=True` from severity made the strict-type tests fail, which confirms they check something real.
- **Launcher on a clean copy (no `.venv`, no database):** it installed everything, seeded the data and started both servers. Ctrl+C stopped both, and a second start was refused while a port was busy.
- **Browser checks with Playwright against the running app (final version):**
  - a save: the form cleared, the stats became 12 entries, a 5.5 average and a highest of 9, the gauge showed 9, and the new row was highlighted
  - HTML in a description shown as plain text
  - the CSV download, with all 12 rows
  - switching to P002 with no P001 rows shown
  - with the backend stopped: a load error with Retry, no stale rows, and data still present once the backend restarted
  - no horizontal overflow at a 390 px mobile width
  - the chart showing every recorded day, with gaps between them
- Earlier versions also had curl checks: 201 for a valid POST, 422 for invalid input, and data still present after a backend restart.

**My own contributions and review (to be completed by me):**
- [ ] Which files I reviewed line by line:
- [ ] What I changed myself after reviewing:
- [ ] Which suggestions I rejected or modified, and why:
- [ ] Manual checks I ran myself on Windows (setup, tests, browser checks):
