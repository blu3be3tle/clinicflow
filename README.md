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

2. Create the backend environment, install packages, and apply migrations:

   ```sh
   python3 -m venv backend/.venv
   source backend/.venv/bin/activate
   pip install -r backend/requirements.txt
   set -a
   source .env
   set +a
   cd backend
   python manage.py migrate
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

- Backend checks: `cd backend && python manage.py check`
- Backend migrations: `cd backend && python manage.py migrate`
- Frontend lint: `cd frontend && npm run lint`
- Frontend production build: `cd frontend && npm run build`
- PostgreSQL status: `docker compose ps`

The development settings are selected by default. For deployment, set `DJANGO_SETTINGS_MODULE=config.settings.production`, provide a secure `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, and production `DATABASE_URL`, and serve behind HTTPS. Do not commit `.env` files or production secrets.

## Appointment API

All appointment endpoints require an authenticated account. Patient accounts need a linked `Patient` profile. Patients can see and cancel only their own appointments; administrators can list appointments across patients. Authentication uses DRF's configured session/basic authentication.

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/slots/` | List available slots. Optional `branch`, `doctor`, and `date=YYYY-MM-DD` filters. |
| `POST` | `/api/appointments/` | Book a slot using `{"slot": 1, "reason": "Consultation"}`. |
| `GET` | `/api/appointments/` | List appointments accessible to the signed-in user. |
| `POST` | `/api/appointments/{id}/cancel/` | Cancel a booked appointment. |

Booking locks the slot row in a transaction and PostgreSQL enforces a conditional unique constraint on active bookings. Cancelled appointments remain in history and release the slot for rebooking. Slot timestamps are timezone-aware and use the configured Django timezone.

## Demo data

With PostgreSQL running and the backend virtual environment active, run `python manage.py seed_demo` from `backend/`. The command is idempotent: it creates the three demo branches, staff, patients, schedules and future available slots if missing. It does not alter existing accounts, bookings, or the administrator account.

Demo accounts all use the temporary development password `ClinicDemo2026!`:

- Doctors: `dr.rahman@clinicflow.demo`, `dr.hossain@clinicflow.demo`, `dr.sultana@clinicflow.demo`
- Receptionists: `reception.dhanmondi@clinicflow.demo`, `reception.gulshan@clinicflow.demo`
- Patients: `patient01@clinicflow.demo` through `patient05@clinicflow.demo`
- Administrator: use the existing administrator account; the seed command does not create or change it.
