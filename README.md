# ClinicFlow

ClinicFlow is a healthcare operations assessment project for appointment booking and patient queue management. It pairs a Next.js web interface with a Django REST API and PostgreSQL.

## Project scope

The application supports a focused clinic workflow: find a time slot, book or cancel an appointment, check in a booked patient, and move that patient through a daily doctor queue. Role checks are enforced by the backend.

ClinicFlow is an assessment application, not a production-validated clinical system. Diagnostic, billing, notification, and analytics modules are not implemented.

## Implemented

- Email-based accounts with `ADMIN`, `RECEPTIONIST`, `DOCTOR`, and `PATIENT` roles.
- Branches, patient and doctor profiles, doctor schedules, appointment slots, and appointments.
- Available-slot filtering by date, doctor, and branch; patient self-booking; staff booking on behalf of patients; cancellation before check-in.
- PostgreSQL-backed prevention of double booking and queue serial duplication.
- Receptionist check-in, daily queue listing, call-next, and queue status transitions.
- Server-side role, branch, and patient ownership checks.
- A Next.js dashboard with appointment and queue screens, plus a same-origin API proxy.
- Idempotent fictional demo-data command.

## Not implemented

- Patient directory or patient CRUD API.
- Self-service account registration, password reset, or a dedicated login/token endpoint. The UI authenticates using DRF HTTP Basic authentication.
- Diagnostics, billing, notifications, analytics, real-time updates, and appointment reminders.
- Production deployment automation or a checked-in hosting manifest.

## Roles and permissions

| Role | Implemented access |
|---|---|
| Admin | View appointments and queues across branches; book for a patient; check in and manage queue entries. |
| Receptionist | Work with appointments and queues at assigned branches; book for a patient; check in patients and update queue statuses. |
| Doctor | View own appointments and queues; call next and update own queue entries. Cannot book appointments. |
| Patient | Book for their own linked profile; view and cancel their own appointments; view their own queue status. |

The API is authoritative for access control. The frontend is not a security boundary.

## Technology

| Area | Technology |
|---|---|
| Frontend | Next.js 16.5.3, React 19.3.1, TypeScript 5.9.3, Tailwind CSS 4.3.3, App Router |
| Backend | Python 3.14.6 in the local environment, Django 5.2.20, Django REST Framework 3.16.1 |
| Database | PostgreSQL 17 via Docker Compose; psycopg 3 |
| API authentication | DRF HTTP Basic and Session authentication defaults |

## Live links

These deployment URLs were supplied for the assessment and are listed here as provided; this README does not independently establish their current availability or deployment configuration.

- Frontend: [https://clinicflow-client.vercel.app](https://clinicflow-client.vercel.app)
- Backend: [https://clinicflowserver.vercel.app](https://clinicflowserver.vercel.app)
- Health check: [https://clinicflowserver.vercel.app/api/health/](https://clinicflowserver.vercel.app/api/health/)

## Architecture

- **Frontend** renders the dashboard and booking/queue forms. Its Next.js route handler at `/api/[...path]` forwards requests to the backend and forwards the request’s `Authorization` header. The backend URL is configured server-side with `CLINICFLOW_API_URL`.
- **Backend** provides authenticated DRF endpoints, serializers, role and branch checks, and transactional booking/queue operations. `config/settings/development.py` is used by `manage.py`; WSGI and ASGI entry points default to production settings.
- **Database** stores accounts, clinic data, appointments, queue entries, and serial counters. The local Compose file runs PostgreSQL only.

Database relationships are shown in [docs/erd.md](docs/erd.md). Initial architecture notes are in [docs/architecture.md](docs/architecture.md).

## Repository layout

```text
clinicflow/
├── backend/
│   ├── apps/accounts/       # Custom email-based user model
│   ├── apps/clinics/        # Clinic, appointment, and queue models/APIs/tests
│   ├── apps/health/         # Database-backed health endpoint
│   ├── config/              # Django URL, ASGI, WSGI, and settings modules
│   └── requirements.txt
├── frontend/
│   └── src/app/             # Next.js App Router UI and API proxy
├── docs/
│   ├── api.md
│   ├── architecture.md
│   └── erd.md
├── docker-compose.yml       # PostgreSQL service only
├── .env.example
└── README.md
```

Existing migrations are under `backend/apps/accounts/migrations/` and `backend/apps/clinics/migrations/`.

## Prerequisites

- Python 3.10 or newer (the checked local environment used Python 3.14.6).
- Node.js 20.9 or newer and npm.
- Docker Engine/Desktop with the Compose plugin.

## Environment variables

Copy `.env.example` to `.env` for local development. Values in `.env.example` are placeholders for local use, not production credentials.

| Variable | Used by | Purpose |
|---|---|---|
| `POSTGRES_DB` | Docker Compose | Local database name. |
| `POSTGRES_USER` | Docker Compose | Local database user. |
| `POSTGRES_PASSWORD` | Docker Compose | Local database password. Replace for any shared environment. |
| `POSTGRES_PORT` | Docker Compose | Host port mapped to PostgreSQL’s container port 5432. |
| `DATABASE_URL` | Django | PostgreSQL connection URL. Local host default uses `localhost`. |
| `DJANGO_SECRET_KEY` | Django | Secret key; required by production settings. Set a private random value outside local development. |
| `DJANGO_ALLOWED_HOSTS` | Django production | Comma-separated host names; required by production settings. |
| `DJANGO_SECURE_SSL_REDIRECT` | Django production | Defaults to `true` in production settings; use `false` only for local HTTP development. |
| `CLINICFLOW_API_URL` | Next.js proxy | Backend origin; defaults to `http://127.0.0.1:8000` locally. |

The repository-root `.env` is not automatically loaded by Django. The shell commands below export it before running Django.

## Local setup

### 1. Start PostgreSQL

From the repository root:

```sh
cp .env.example .env
docker compose up -d db
docker compose ps
```

### 2. Set up and start Django

From the repository root:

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

The API listens at `http://127.0.0.1:8000/`. Check database connectivity at `http://127.0.0.1:8000/api/health/`.

### 3. Set up and start Next.js

In another terminal, from the repository root:

```sh
cd frontend
npm install
CLINICFLOW_API_URL=http://127.0.0.1:8000 npm run dev
```

Open `http://localhost:3000`. The frontend proxy sends API requests to the configured backend origin.

## Migrations, demo data, and demo login

After activating the backend virtual environment and exporting `.env` as above:

```sh
cd backend
python manage.py migrate
python manage.py seed_demo
```

`seed_demo` uses idempotent lookups to create fictional branches, doctor and receptionist accounts, patient accounts, schedules, and future appointment slots when missing. It does not change the pre-existing administrator or existing appointments. It also creates `admin@clinicflow.demo` as a separate demo admin when absent.

The command prints its temporary development password to the terminal. Password values are intentionally not recorded in this README. The seeded login emails are:

| Role | Demo email(s) |
|---|---|
| Admin | `admin@clinicflow.demo` |
| Receptionist | `reception.dhanmondi@clinicflow.demo`, `reception.gulshan@clinicflow.demo` |
| Doctor | `dr.rahman@clinicflow.demo`, `dr.hossain@clinicflow.demo`, `dr.sultana@clinicflow.demo` |
| Patient | `patient01@clinicflow.demo` through `patient05@clinicflow.demo` |

Use the temporary password printed by the seed command only in a local development environment. Do not use demo credentials in a deployed or shared environment.

## API documentation

See [docs/api.md](docs/api.md) for endpoint methods, filters, role requirements, and request examples. Key workflow endpoints are:

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/slots/?date=YYYY-MM-DD&branch=ID&doctor=ID` | List available slots. |
| `GET`, `POST` | `/api/appointments/` | List accessible appointments or create a booking. |
| `POST` | `/api/appointments/{id}/cancel/` | Cancel before patient check-in. |
| `POST` | `/api/appointments/{id}/check_in/` | Check in a booked appointment. |
| `GET` | `/api/queues/?doctor=ID&branch=ID&queue_date=YYYY-MM-DD` | List accessible daily queue entries. |
| `POST` | `/api/queues/call_next/` | Call the next waiting patient. |
| `PATCH` | `/api/queues/{id}/` | Apply an allowed queue status transition. |
| `GET` | `/api/health/` | Check API and database connectivity. |

Authenticated routes accept HTTP Basic or Django session authentication. Patients need a linked patient profile. Patient booking derives the profile from the authenticated user; staff booking supplies patient and branch IDs, with receptionist branch assignment checked server-side.

## Tests and checks

From the repository root, activate the venv and export `.env` as in local setup, then:

```sh
cd backend
python manage.py test apps.accounts apps.clinics
python manage.py check
python manage.py makemigrations --check --dry-run
```

The app labels are provided explicitly because the Django apps live in the `apps` namespace. Frontend checks run from `frontend/`:

```sh
npm run lint
npm run build
```

## Deployment notes

The supplied frontend URL is on Vercel. The Next.js API proxy needs `CLINICFLOW_API_URL` configured to the backend origin in that deployment environment. Django’s production settings require `DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS`, use secure session/CSRF cookies, trust `X-Forwarded-Proto`, and redirect to HTTPS by default. Configure `DATABASE_URL` for the deployed PostgreSQL database.

The repository contains no Vercel, Docker backend, or other hosting manifest. The backend runtime and process wiring for the supplied deployment link are therefore not documented here as verified configuration. The local Compose setup starts PostgreSQL only; Django runs as a local process.

## Security and known limitations

- `.env`, virtual environments, and dependency/build directories are excluded by `.gitignore`; never commit real secrets or patient data.
- HTTP Basic credentials are used by the frontend for API requests and retained for the browser session. A production identity flow and credential lifecycle have not been implemented.
- The seeded accounts and data are fictional and intended only for local assessment demos.
- There is no patient directory endpoint. Patient information appears only in API responses where the requesting role is permitted to access it.
- No deployment manifest or independently verified deployment status is present in the repository.
- No clinical safety, privacy, or production-readiness assessment is claimed.

## Future improvements

- Add a dedicated identity/session flow and password recovery.
- Add a permission-scoped patient directory API if required by the product.
- Add automated end-to-end and concurrency tests against a deployed-like environment.
- Document and automate the backend hosting/runtime configuration.
- Add operational monitoring and backups for a real deployment.
