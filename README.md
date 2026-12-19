# HealthTrack – Patient Symptom Tracker

HealthTrack is a web app for recording symptoms and tracking them over time. Patients:
- log in to their own record
- record symptoms with a severity from 1 to 10, plus optional details
- link symptoms to one or more conditions
- log medication doses
- see a trend chart and a progress calendar
- download a PDF report to bring to a doctor

It was built as a take-home assessment. All demo data is fictional.

> **Not for real patient data.** Accounts are protected by hashed passwords and expiring session tokens, but this is a local demo. It has no HTTPS, rate limiting, audit log or compliance review. See [Before production use](#before-production-use).

## Features

- **Accounts:**
  - register and log in with email and password, or with **Google** (optional, once configured)
  - log out from the sidebar
  - every API endpoint checks that the record belongs to the logged-in patient
- **Symptom entries:**
  - a description and a 1–10 severity, picked on a colour scale
  - optional details: condition, symptom type, body area, duration and notes
  - entries can be edited or deleted; deleting asks for confirmation
- **Conditions:** track several diseases or problems (for example migraine and back pain) and filter the dashboard and calendar by one.
- **Dashboard:**
  - summary band with the latest severity
  - 30-day statistics and medication dose count
  - trend chart (7, 14, 30 or 90 days) with medication doses marked
  - searchable history with CSV export
- **Progress calendar:**
  - heatmap of daily average severity over 26 weeks
  - monthly averages, with a factual sentence comparing this month with last month
  - a day picker that lists what was recorded on any date
- **Medications:** log name, dose, time taken and condition, and see the last 90 days with the most-taken medicines.
- **Doctor report:** a PDF for any period of up to a year, optionally for one condition. It covers statistics, the daily chart, every entry with details, and doses taken.
- **Friendly, modern look:**
  - a greeting, soft pastel "bento" tiles with icons, rounded cards and pill buttons, and the rounded Nunito font
  - pain-scale faces (😊 🙂 😐 😣 😫) next to every severity number
- **Light and dark mode:** lavender and deep-plum palettes, with contrast checked by tests. It follows the system setting, and can be changed in the app menu (Settings).

## Technology stack

| Layer    | Tools |
|----------|-------|
| Frontend | Streamlit 1.68 (including its ECharts charts), requests, custom HTML/CSS |
| Backend  | Python 3.11+, FastAPI, SQLAlchemy 2, Pydantic 2, Uvicorn, fpdf2 (PDF) |
| Database | SQLite (one file, `backend/healthtrack.db`) |
| Testing  | Pytest, FastAPI's `TestClient`, Streamlit's `AppTest` |

## Architecture

```
Browser ──► Streamlit app (:8501) ── HTTP + Bearer token ──► FastAPI (:8000) ──► SQLAlchemy ──► SQLite
```

**Backend (`backend/app/`):**
- `models.py`: the tables:
  - `users`
  - `sessions`
  - `conditions`
  - `symptom_logs`
  - `medications`
- `security.py`: password hashing, session tokens, and the `get_current_user` dependency.
- `schemas.py`: all validation rules.
- `auth_routes.py`: register, login, logout and "me".
- `routes.py`: records, with an ownership check on every endpoint.
- `services.py`: database work and analytics. It contains no HTTP code; its errors become 404 or 409 responses in `main.py`.
- `report.py`: draws the PDF.

**Frontend (`frontend/`):**
- `streamlit_app.py`: shows only the login page until you're signed in, then the navigation.
- `views/`: one module per page (login, dashboard, calendar, medications, conditions, report).
- `api.py`: the only code that calls the backend. It turns every failure into an `ApiError` with a kind (`network`, `auth`, `validation`, `conflict`, `not_found` or `server`).
- `state.py`: keeps the token in the session. If the API reports that the session has expired, it returns you to the login page.
- `components.py`: builds HTML. All user text is escaped.
- `charts.py`: ECharts options.
- `progress.py`: monthly calculations.
- `theme.py`: palettes and CSS.

## Data model

| Table | Key columns |
|-------|-------------|
| `users` | `patient_id` (unique, like `P001`), `email` (unique), `name`, `password_hash` |
| `sessions` | `user_id`, `token_hash` (unique), `expires_at` |
| `conditions` | `patient_id`, `name` (unique per patient) |
| `symptom_logs` | `patient_id`, `description`, `severity` (1–10), `timestamp` (UTC), `condition_id`, `symptom_type`, `body_area`, `duration_minutes`, `notes`, `updated_at` |
| `medications` | `patient_id`, `name`, `dose`, `taken_at` (UTC), `condition_id`, `notes` |

**Constraints:**
- CHECK constraints: severity from 1 to 10, no blank descriptions, and a duration of at least 0.
- Foreign keys are switched on for SQLite.
- Deleting a condition keeps its symptoms and doses; their link is set to NULL.
- Indexes on `(patient_id, timestamp, id)` and `(patient_id, taken_at, id)` match the "one patient, oldest first" queries.

## Project structure

```
healthtrack/
├── backend/
│   ├── app/          # main, database, models, schemas, security, auth_routes, routes, services, report
│   ├── tests/        # API, auth, records and analytics tests
│   ├── seed.py       # fictional demo accounts and data
│   └── requirements.txt
├── frontend/
│   ├── streamlit_app.py
│   ├── views/        # auth, dashboard, calendar_view, medications, conditions, report, entry_forms
│   ├── api.py, state.py, components.py, charts.py, progress.py, theme.py, severity.py, export.py
│   ├── tests/        # AppTest UI tests and unit tests
│   └── requirements.txt
├── .streamlit/config.toml   # light and dark themes, port, localhost only
├── requirements.txt         # installs backend + frontend
├── pytest.ini               # runs every test from the project root
├── run.py                   # sets up and starts both servers
└── start-windows.bat        # double-click launcher for Windows
```

## Setup

Requirements: Python 3.11 or newer. Node.js is not needed.

### Quick start (Windows)

Double-click **`start-windows.bat`**. It:
1. creates `.venv` and installs everything
2. creates the demo accounts
3. prints the demo login
4. starts both servers
5. opens http://localhost:8501

Close that window or press Ctrl+C in it to stop both servers.

The same thing on any operating system:

```powershell
python run.py --seed
```

**Launcher behaviour:**
- **Port already in use:** if port 8000 or 8501 is taken, for example by an earlier HealthTrack window, the launcher stops and tells you.
- **API stops on its own:** the app keeps running and shows its connection error and Retry button.

### Demo accounts

The seed script creates `alex@healthtrack.test` (P001) and `sam@healthtrack.test` (P002), each with conditions, symptoms and medications.

The demo password is not stored in the repository:
- **If `HEALTHTRACK_DEMO_PASSWORD` is set:** the script uses it.
- **Otherwise:** it generates a random password, saves it to `backend/demo_password.txt` (ignored by Git) and prints it.

You can also register a new account on the login page.

### Manual setup (two terminals)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If activation is blocked, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once. On macOS or Linux, activate with `source .venv/bin/activate`.

```powershell
cd backend
python seed.py
uvicorn app.main:app --reload
```

The API is at http://localhost:8000, with Swagger docs at `/docs`.

In a second terminal, from the project folder:

```powershell
streamlit run frontend/streamlit_app.py
```

### Google login (optional)

Without this setup, the login page simply shows email and password only.

**1. Create a Google OAuth client.** This is free, and takes about 5 minutes:
1. Go to https://console.cloud.google.com/ and create a project (or pick one).
2. Open **APIs & Services → OAuth consent screen**:
   - choose **External**
   - enter an app name and your email address
   - under **Test users**, add the Google accounts that should be able to log in
3. Open **APIs & Services → Credentials → Create credentials → OAuth client ID**:
   - application type: **Web application**
   - under **Authorized redirect URIs**, add exactly `http://localhost:8501/oauth2callback`
4. Copy the **Client ID** and the **Client secret**.

**2. Save them for HealthTrack.** From the project folder:

```powershell
python run.py --setup-google
```

It asks for the client ID and secret, generates a random cookie secret, and writes `.streamlit/secrets.toml`. That file is ignored by Git, so never commit it. `.streamlit/secrets.example.toml` shows the format if you prefer to write it by hand.

**3. Start the app as usual with `python run.py`.** The launcher prints `Google login: on` and passes the client ID to the API, which needs it to check Google's tokens.

**If you start the servers by hand** instead of through the launcher, set `GOOGLE_CLIENT_ID` for the API first:

```powershell
$env:GOOGLE_CLIENT_ID = "your-client-id.apps.googleusercontent.com"
```

**How it works:**
1. "Continue with Google" calls Streamlit's built-in `st.login("google")`, which sends you to Google's sign-in page.
2. When you come back, the app passes Google's ID token to `POST /api/auth/google`.
3. The API verifies the token itself with Google's `google-auth` library: the signature against Google's public keys, the issuer, the expiry, and that the token was issued for this client ID. It also requires a verified email.
4. It then finds or creates the account and returns a normal HealthTrack session token.

**Accounts by sign-in method:**
- A Google account can't log in with a password.
- A Google login for an email that already has a password account is refused, with a message to use the password (see Key technical decisions).

**Bonus:** Streamlit keeps the Google sign-in in a cookie, so a browser refresh signs Google users straight back in, unlike password logins.

### Upgrading from the earlier version

This version adds tables and columns, and there is no migration tool. If `backend/healthtrack.db` was created by the first version, the API refuses to start and says so. Delete the file and run `python run.py --seed` again.

### Configuration

Every setting has a default that works locally, so no `.env` file is needed.

| Variable | Default | Used by |
|----------|---------|---------|
| `DATABASE_URL` | `sqlite:///<backend folder>/healthtrack.db` | backend |
| `FRONTEND_ORIGINS` | `http://localhost:8501,http://127.0.0.1:8501` | backend CORS |
| `HEALTHTRACK_API_URL` | `http://127.0.0.1:8000` (not `localhost`, which is slow on Windows) | frontend |
| `HEALTHTRACK_DEMO_PASSWORD` | random, see above | seed script |
| `GOOGLE_CLIENT_ID` | empty, so Google login is off (the launcher sets it from `.streamlit/secrets.toml`) | backend |

## API

Every endpoint except register, login and health needs an `Authorization: Bearer <token>` header. Record endpoints return 403 for another patient's ID, and 404 for another patient's entries, doses or conditions.

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/auth/register` | Create an account. Returns `201` with `{ token, user }`. |
| `POST` | `/api/auth/login` | Returns `{ token, user }`. A wrong email and a wrong password give the same 401 message. |
| `POST` | `/api/auth/google` | `{ id_token }`: a Google ID token. It is verified, then `{ token, user }` is returned. Errors: 401 (the token can't be verified), 409 (unverified email, or the email has a password account), 503 (not configured). |
| `POST` | `/api/auth/logout` | Ends the session (`204`). |
| `GET` | `/api/auth/me` | The logged-in user. |
| `POST` | `/api/symptoms` | Save a symptom, with optional details. Returns `201` with `{ message, symptom }`. |
| `GET` | `/api/patients/{id}/symptoms` | Oldest first, ties broken by id. Optional `condition_id`, `start` and `end`. |
| `PATCH` | `/api/symptoms/{id}` | Change only the fields sent. Sending `null` clears an optional field. |
| `DELETE` | `/api/symptoms/{id}` | Delete an entry. |
| `GET` | `/api/patients/{id}/trends` | Daily averages for `days` days (7–366, default 30) and a summary. Optional `condition_id`. |
| `GET`, `POST` | `/api/conditions` | List or add conditions. A duplicate name, ignoring case, returns `409`. |
| `DELETE` | `/api/conditions/{id}` | Delete a condition; linked records are kept. |
| `GET`, `POST` | `/api/medications` | List doses (optional `start` and `end`) or log one. A time in the future is rejected. |
| `DELETE` | `/api/medications/{id}` | Delete a dose. |
| `GET` | `/api/patients/{id}/report` | PDF report. Optional `start`, `end` (up to one year; default the last 30 days) and `condition_id`. |
| `GET` | `/api/health` | Health check. |

**Validation rules:**
- **Severity:** a JSON integer from 1 to 10. `6.5`, `6.0`, `true` and `"6"` are rejected.
- **Description:** required and at most 500 characters.
- **Notes:** at most 1000 characters.
- **Duration:** a whole number of minutes from 0 to 30 days.
- **Symptom type and body area:** must come from fixed lists.
- **Account email:** must be a valid email address.
- **Account password:** at least 8 characters.

**Responses for `POST /api/symptoms`:**

A valid entry returns **201**:

```json
{ "message": "Symptom recorded successfully.", "symptom": { "id": 14, "description": "Headache since morning", "severity": 6, "...": "..." } }
```

Invalid input returns **422**. Each error names the field, with a sentence that can be shown to a patient as-is:

```json
{ "detail": "Some of the submitted values are invalid.",
  "errors": [{ "field": "description", "message": "Description must not be empty." },
             { "field": "severity", "message": "Severity must be a whole number from 1 to 10." }] }
```

**Other messages:**
- "Severity is required." and "Description is required." when a field is missing.
- "Description must be 500 characters or fewer."
- "Body area must be one of: Head, Chest, …"
- "The request body is not valid JSON."

`readable_message()` in `main.py` turns Pydantic's technical messages (for example "Input should be greater than or equal to 1") into these sentences.

**Other errors:**
- **401:** not logged in.
- **403:** another patient's record.
- **404:** not found.
- **409:** duplicate.
- **500:** a database error. The response is generic and the real error is only logged.

## Running the tests

From the project folder, with the virtual environment active:

```powershell
pytest -v
```

The tests never touch `healthtrack.db` and need no running server:
- Backend tests use a fresh in-memory database for each test, with foreign keys on.
- UI tests replace the API with an in-memory fake.

**The 185 tests cover:**
- **Accounts and security (`test_auth.py`):**
  - registration and login
  - salted hashes for passwords and tokens
  - validation of registration details
  - duplicate emails
  - the same error for a wrong email and a wrong password
  - every endpoint requiring login
  - invalid and expired tokens
  - logout
  - patients unable to read or write each other's records
- **Google login (`test_google_login.py`, `test_google_ui.py`), with Google's verification replaced by a fake:**
  - account creation, and the same account on the next login
  - the session working for records
  - unverified emails, tokens that fail verification, empty tokens
  - refusing to take over a password account
  - no password login for Google accounts
  - the 503 when not configured
  - the button only appearing when configured
  - signing in after returning from Google
  - a refused login explained once, not retried
  - a missing `expose_tokens` setting explained
- **Records (`test_records.py`):**
  - the details fields and their validation
  - linking only your own conditions
  - partial edits, and invalid edits
  - delete
  - editing or deleting another patient's entry returning 404
  - conditions: ordering, case-insensitive duplicates, and deleting a condition without losing its symptoms
  - medications: the default time, rejecting future times, privacy
  - the trend `days` range and condition filter
  - the PDF report
- **Original API rules (`test_symptoms.py`, `test_analytics.py`):**
  - every severity and description rule
  - the exact success message and the readable error message for each kind of invalid input
  - the database CHECK constraint
  - the generic 500 response
  - sorting
  - the 30-day and 7-day analytics with gaps and UTC days
  - CORS
- **UI (`test_streamlit_app.py`, `test_views.py`):**
  - the login page, a wrong password, a successful login
  - registration checks
  - the dashboard record
  - empty and failed saves keeping your values
  - saving with details clearing the form and highlighting the new row
  - Retry after a load failure
  - the condition filter
  - an expired session returning you to login
  - logout
  - the calendar, conditions, medications and report pages
- **Units (`test_components.py`):**
  - HTML escaping and tags
  - the chart, calendar and monthly options
  - monthly progress across a year boundary
  - the progress sentence
  - palette contrast (4.5:1 or better in both themes, and on every severity chip)
  - CSS that Streamlit's sanitiser won't strip
  - CSV export

## Key technical decisions

- **SQLite and SQLAlchemy:**
  - SQLite needs zero setup and persists in one file, which suits one local user.
  - SQLAlchemy keeps queries parameterised and portable.
  - Foreign keys are switched on per connection, because SQLite ignores them by default.
- **FastAPI and Pydantic:** validation comes from type hints, errors are consistent, and the Swagger docs are generated automatically.
- **Accounts:**
  - **Passwords:** hashed with salted `scrypt` from Python's standard library. It is memory-hard, which makes guessing passwords slow, and it adds no new dependency.
  - **Sessions:** each session is a random token. Only its SHA-256 hash is stored, so a leaked database does not leak live sessions, and sessions expire after 12 hours.
  - **Failed logins:**
    - A wrong email and a wrong password give the same message.
    - An unknown email still runs a password check, so response time doesn't reveal which emails are registered.
- **Google login:**
  - **Built-in support:** it uses Streamlit's built-in OpenID Connect support (`st.login`) instead of hand-written OAuth redirects.
  - **No trusting the frontend:** the API never trusts the frontend's word that someone signed in. It verifies Google's signed ID token itself, including that the token was issued for this app's client ID.
  - **Refused account links:** a Google login for an email that already has a password account is refused rather than linked. Password accounts never verify their email address, so automatic linking would let someone register your email with a password first and then share your account.
  - **Google-only accounts:** they store a marker instead of a password hash. It can never match a password, and checking it takes the same time as a real check.
- **Authorisation:**
  - The patient ID in a URL or request body must belong to the logged-in user.
  - Entries, doses and conditions are looked up together with their owner. Someone else's record is a plain 404, so the API doesn't confirm that it exists.
- **Streamlit frontend:**
  - The first frontend was React and Vite (it's in the git history). It was replaced with Streamlit, so the whole project is Python, with one dependency list.
  - Each page is a module in `views/`.
  - State lives in `st.session_state`.
  - Custom HTML and CSS are used where Streamlit's widgets look generic.
- **Validation in two places:** the pages check input for quick feedback, and the API is the real safeguard.
- **UTC:**
  - Timestamps are stored and returned in UTC.
  - Lists show local time.
  - Charts, the calendar and reports group by UTC calendar day, and say so.
- **Analytics as pure functions:**
  - `calculate_daily_averages` returns `null` for days with no entries, so the charts show gaps instead of zeros.
  - Monthly progress is in `progress.py`. It only states facts ("down 1.4 from 5.6 last month") and never gives advice.
- **PDF on the server:**
  - `fpdf2` draws the report, including its chart, without a plotting library.
  - The download button only requests the PDF when it's clicked.
- **Colour:**
  - Severity uses one light-to-dark yellow-to-red scale everywhere, and the number is always shown.
  - Pain-scale faces (like the faces scale used in clinics) make the scale friendlier. They are hidden from screen readers and never replace the number.
  - Lavender (light) and deep-plum (dark) palettes, with pastel tiles in both.
  - Nunito, a soft rounded typeface, for a friendly but readable look.
  - Tests enforce 4.5:1 text contrast, including the dark-mode button text, which is dark because white on light purple measured 2.6:1.
- **Security basics:**
  - CORS is limited to the Streamlit origin.
  - Both servers listen only on localhost.
  - User text is always HTML-escaped.
  - The CSV export protects against spreadsheet formulas.
  - No secrets or fixed passwords are in the repository.

## Assumptions and limitations

- **Deviations from the assessment brief:**
  - The brief specified a React, Vite, Tailwind and Recharts frontend, and said **not** to build login. This version uses Streamlit and has accounts.
  - Both changes were made at my request, after the required features were complete. The React version is in the git history.
- **Sessions:** refreshing the browser logs out password users, because Streamlit keeps the token in session state rather than a cookie. Google users are signed back in from Streamlit's Google cookie.
- **Google login is only partly verified:** a real sign-in with a real Google client was not tested, because it needs your Google Cloud credentials. Everything up to Google's sign-in page was checked, as described under AI usage. Google's ID tokens last about an hour, so a returning Google user may be asked to continue with Google again.
- **Login protection:** there is no rate limiting or account lockout, and no password reset or email verification.
- **Schema changes:** there are no migrations. The schema is created with `create_all()`, and an old database is detected and rejected with instructions.
- **Report fonts:** the PDF uses built-in fonts. Characters outside Latin-1 (for example emoji) are replaced with `?`.
- **Fonts in the app:** the app font loads from Google Fonts. Offline, it falls back to the default font.
- **Dates:** the calendar and charts use UTC days.

### Before production use

- HTTPS, secure cookies or token storage, rate limiting, account lockout, password reset and email verification.
- Encryption at rest, audit logging, data export and deletion for patients, and compliance review (for example HIPAA or GDPR).
- PostgreSQL with Alembic migrations.
- Structured logging, monitoring, and end-to-end tests in CI.

## AI usage

AI assistance was permitted for this assessment. This section records how it was used.

**Tool:** Claude Code (Anthropic), running in a cloud session.

**What the AI did:**
- Proposed the architecture and the plan.
- Wrote the backend, the seed script, all tests, both frontends (React, then Streamlit), the launcher and this README.
- Made the Git commits in its session. I later set myself as their author; this section is the record of what the AI did.

**Changes made at my request after reviewing earlier versions:**
- A less templated design, and more interactivity.
- Replacing React with Streamlit.
- A better-looking UI and colour palette.
- Login, several conditions per patient, a progress calendar, light and dark themes, purple instead of green, editing and deleting entries, richer entry details, a medication log and a doctor report.
- Faster API calls on Windows, readable API error messages, and Google login.
- A cuter, more modern design.

**Found while running on Windows:** the Vite dev server moved to port 5174 when 5173 was busy, so CORS blocked every request. It was fixed then; the React frontend has since been replaced.

**Bugs found and fixed by the AI during its own checks:**
- **Earlier versions:**
  - malformed JSON reported a character position as the field name
  - pandas `NaN` broke chart gaps
  - the history table hid the newest row
  - custom CSS was silently dropped by Streamlit's sanitiser
  - ECharts hid most points by default
  - severity numbers were clipped on narrow buttons
  - the launcher stopped the app when the API stopped
- **This version:**
  - The test fixture inserted a symptom before its user when foreign keys were on.
  - The PDF download failed because Streamlit runs a deferred download outside the user's session, so the token is now captured when the page renders.
  - The condition filter showed nothing selected, because `None` can't be a selected pill.
  - Dark-mode primary buttons had white text at 2.6:1 contrast.

**Verification that actually ran (by the AI, on Linux in the cloud session, not on Windows):**
- `pytest`: 185 passed (132 backend, 53 frontend).
- **Redesign:** screenshots in light mode, dark mode and at phone width (390 px, no sideways scrolling), plus the calendar and medications pages.
- **Google login:**
  - A token signed with a forged key was rejected by the real `google-auth` verifier, which checks against Google's public keys.
  - With a dummy client ID, clicking "Continue with Google" reached Google's real sign-in page with the correct client ID and redirect URI. Google then answered `invalid_client`, as expected for a dummy ID.
  - `run.py --setup-google` wrote a valid, git-ignored secrets file, and rejected a malformed client ID.
  - **Not tested:** a full sign-in with a real Google account.
- **curl against a running API:** a valid entry returned 201 with "Symptom recorded successfully."; an empty description and severity 15 returned 422 with the readable messages above.
- **Mutation check:** removing the ownership check made the two isolation tests fail.
- **Fresh `git clone`:**
  - the launcher installed everything, seeded both demo accounts and started both servers
  - the tests passed there
  - Ctrl+C stopped both servers
- **Playwright browser flow on that clone, as a new user:**
  1. registration, including the weak-password message
  2. adding a condition
  3. saving an entry with all details, and the highlighted row
  4. editing it in the dialog
  5. logging a dose
  6. downloading the PDF
  7. deleting the entry after confirmation
  8. logging out
- **Demo account check:** the demo account Sam saw only Sam's own entries.
- **Dark mode:** screenshots in both themes, and the computed button colours checked.
- **PDF:** the demo report was rendered to an image and checked visually.
- **Old database:** a database from the first version was rejected at startup with the expected message.

**My own contributions and review (to be completed by me):**
- [ ] Which files I reviewed line by line:
- [ ] What I changed myself after reviewing:
- [ ] Which suggestions I rejected or modified, and why:
- [ ] Manual checks I ran myself on Windows (setup, tests, browser checks):
