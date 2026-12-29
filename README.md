# ClinicFlow

ClinicFlow is a full-stack foundation for a healthcare operations assessment. It is a monorepo with a Next.js frontend, a Django REST Framework API, and PostgreSQL for local development.

## Prerequisites

- Node.js 20.9 or newer and npm
- Python 3.10 or newer
- Docker with the Compose plugin

## Local setup

1. Create local environment values and start PostgreSQL:

   ```sh
   cp .env.example .env
   docker compose up -d db
   docker compose ps
   ```

2. Create the backend environment, install packages, apply migrations, and seed demo data:

   ```sh
   python3 -m venv backend/.venv
   source backend/.venv/bin/activate
   pip install -r backend/requirements.txt
   set -a
   source .env
   set +a
   cd backend
   python manage.py migrate
   python manage.py seed_demo
   python manage.py runserver
   ```

   The API health endpoint is available at `http://localhost:8000/api/health/`.

3. In another terminal, install and start the frontend:

   ```sh
   cd frontend
   npm install
   npm run dev
   ```

   Open `http://localhost:3000`.

## Useful commands

- Backend checks: `python manage.py check`
- Migration drift check: `python manage.py makemigrations --check --dry-run`
- Backend tests: `python manage.py test apps.accounts apps.clinics`
- Frontend lint: `npm run lint` (from `frontend/`)
- Frontend production build: `npm run build` (from `frontend/`)
- PostgreSQL status: `docker compose ps`

Environment values are read from the repository root `.env` file by the setup commands above. The frontend proxy defaults to `http://127.0.0.1:8000`; override it with `CLINICFLOW_API_URL` when starting the frontend.

The development settings are selected by default. For deployment, set `DJANGO_SETTINGS_MODULE=config.settings.production`, provide a secure `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, and production `DATABASE_URL`, and serve behind HTTPS. Do not commit `.env` files or production secrets.

## Appointment API

All appointment endpoints require an authenticated account. Patient accounts need a linked `Patient` profile. Patients can see and cancel only their own appointments; administrators can list appointments across patients. Authentication uses DRF's configured session/basic authentication.

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/slots/` | List available slots. Optional `branch`, `doctor`, and `date=YYYY-MM-DD` filters. |
| `POST` | `/api/appointments/` | Patient booking: `{"slot": 1, "reason": "Consultation"}`. Admin/receptionist booking also requires `patient` and `branch` IDs. |
| `GET` | `/api/appointments/` | List appointments accessible to the signed-in user. |
| `POST` | `/api/appointments/{id}/cancel/` | Cancel a booked appointment. |

Booking locks the slot row in a transaction and PostgreSQL enforces a conditional unique constraint on active bookings. Cancelled appointments remain in history and release the slot for rebooking. Slot timestamps are timezone-aware and use the configured Django timezone.

See [API usage and permissions](docs/api.md) for staff booking and queue requests.

## Demo data

With PostgreSQL running and the backend virtual environment active, run `python manage.py seed_demo` from `backend/`. The command is idempotent: it creates the three demo branches, staff, patients, schedules and future available slots if missing. It does not alter existing accounts, bookings, or the administrator account.

Demo accounts all use the temporary development password `ClinicDemo2026!`:

- Doctors: `dr.rahman@clinicflow.demo`, `dr.hossain@clinicflow.demo`, `dr.sultana@clinicflow.demo`
- Receptionists: `reception.dhanmondi@clinicflow.demo`, `reception.gulshan@clinicflow.demo`
- Patients: `patient01@clinicflow.demo` through `patient05@clinicflow.demo`
- Administrator: `admin@clinicflow.demo`

This is a **development-only** password and account set. The seed command creates this separate demo admin if absent; it leaves the pre-existing administrator unchanged. Never use these credentials outside local assessment development.

## Data model

See the [entity relationship diagram](docs/erd.md).
