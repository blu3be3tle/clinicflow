<div align="center">

# ClinicFlow

**A focused clinic operations workflow for appointment booking and daily patient queues.**

[Live application](https://clinicflow-client.vercel.app/) · [Backend](https://clinicflowserver.vercel.app/) · [Health check](https://clinicflowserver.vercel.app/api/health/) · [API guide](docs/api.md) · [Data model](docs/erd.md)

![Next.js](https://img.shields.io/badge/Next.js-16.5.3-000000?logo=nextdotjs&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2.20-092E20?logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5.9.3-3178C6?logo=typescript&logoColor=white)

</div>

---

## Overview

ClinicFlow is a full-stack technical assessment project for a small clinic workflow. It lets staff and patients work with appointments, then lets receptionists check booked patients into a doctor’s daily queue. The API enforces role, branch, and patient ownership rules, while PostgreSQL constraints protect booking and queue uniqueness.

This is an assessment application. It has not been evaluated or approved for production clinical use.

## Project scope

**Implemented:** account roles and clinic records; appointment slot discovery, booking and cancellation; receptionist check-in; daily queue listing, call-next and status transitions; server-side access control; fictional demo-data seeding; a Next.js interface for the implemented workflows.

**Not implemented:** patient directory/CRUD, account registration or password recovery, diagnostics, billing, notifications, analytics, reminders, and real-time queue updates. There is no checked-in backend hosting manifest.

## Live links

| Resource | Link |
|---|---|
| Frontend | [clinicflow-client.vercel.app](https://clinicflow-client.vercel.app/) |
| Backend origin | [clinicflowserver.vercel.app](https://clinicflowserver.vercel.app/) |
| API/database health | [GET /api/health/](https://clinicflowserver.vercel.app/api/health/) |

The frontend responded with HTTP 200 and the health endpoint returned `{"status":"ok","database":"connected"}` during the documentation review. The backend root path is not an API landing page. The repository does not establish how the deployed backend process is hosted; do not infer a Supabase or Docker backend from these links.

## Screenshots

No application screenshots are checked into this repository, so none are shown here.

## Features

| Area | Implemented workflow |
|---|---|
| Appointments | Filter available slots by date, doctor and branch; book; list accessible appointments; cancel before check-in. |
| Queue | Check in a booked appointment; assign a daily serial; list queue; call the next waiting patient; advance allowed statuses. |
| Access control | Enforce role, assigned-branch, doctor ownership and patient ownership rules in the Django API. |
| Demo data | `seed_demo` creates fictional branches, users, profiles, schedules and future slots idempotently. |
| Frontend | Dashboard, appointment and queue views, plus a same-origin API proxy. Patient roster management is not implemented. |

## Roles and permissions

| Role | Access |
|---|---|
| Admin | Cross-branch appointment and queue access; can book for a patient and manage queues. |
| Receptionist | Appointment and queue operations at assigned branches; can book for patients and check them in. |
| Doctor | Own appointments and queues; can call next and update own queue entries; cannot book. |
| Patient | Book for their linked profile and view/manage their own appointments and queue status. |

Authorization is enforced by backend querysets and operation checks. Frontend state is not an authorization boundary.

## Technology

| Layer | Implementation |
|---|---|
| Web | Next.js 16.5.3, React 19.3.1, TypeScript 5.9.3, Tailwind CSS 4.3.3, App Router |
| API | Python 3.14.6 in the checked local environment, Django 5.2.20, Django REST Framework 3.16.1 |
| Data | PostgreSQL 17, psycopg 3.3.11 |
| Local infrastructure | Docker Compose PostgreSQL service only |
| Authentication | Django REST Framework HTTP Basic and Session authentication defaults |

## Architecture

The browser sends same-origin `/api/*` requests to a Next.js route handler. That handler forwards requests and the `Authorization` header to Django. Django serializers and API views validate input, scope data by role and branch, and coordinate writes with PostgreSQL transactions and constraints.

```mermaid
flowchart LR
    U[Browser user] -->|UI and same-origin /api/*| N[Next.js App Router]
    N -->|Server-side proxy; forwards Authorization| D[Django REST Framework]
    D -->|Models, validation, access checks, transactions| P[(PostgreSQL)]
    H[Health endpoint] -->|SELECT 1| P
```

### Appointment-to-queue workflow

```mermaid
flowchart LR
    A[Find available slot] --> B[Book appointment]
    B --> C{Booked?}
    C -->|Receptionist or admin| D[Check in]
    D --> E[Create queue entry and assign serial]
    E --> F[Call next: WAITING to CALLED]
    F --> G[IN_CONSULTATION]
    G --> H[COMPLETED]
    B -->|Before check-in| X[Cancel appointment]
    D -. cancellation is rejected after check-in .-> X
```

See [architecture notes](docs/architecture.md) and the [entity relationship diagram](docs/erd.md).

### Data integrity decisions

- Active appointment bookings are unique per slot through a conditional database constraint. Booking uses a transaction and row lock.
- An appointment can have at most one queue entry; queue serials are unique per doctor, branch and date.
- Queue serial allocation uses a locked per-doctor/branch/date counter. Queue status changes validate the permitted transition while locking the entry.
- Cancellation and check-in lock the appointment, so cancellation is rejected after a queue entry exists.
- Slot overlap prevention is not represented by a database exclusion constraint; avoid creating overlapping slots for one doctor manually.

## Repository layout

```text
clinicflow/
├── backend/
│   ├── apps/accounts/       # Custom email-based User model
│   ├── apps/clinics/        # Branch, staff, patient, doctor, appointment and queue APIs/models/tests
│   ├── apps/health/         # Database-backed health endpoint
│   ├── config/              # Django settings and URL/ASGI/WSGI configuration
│   └── requirements.txt
├── frontend/
│   ├── src/app/             # App Router views and same-origin API proxy
│   └── package.json
├── docs/                    # API guide, architecture and ERD
├── docker-compose.yml       # PostgreSQL only
├── .env.example
└── README.md
```

## Local development

### Prerequisites

- Python 3.10 or newer (the checked local environment uses Python 3.14.6).
- Node.js 20.9 or newer and npm.
- Docker Engine/Desktop with the Compose plugin.

### 1. Configure and start PostgreSQL

From the repository root:

```sh
cp .env.example .env
docker compose up -d db
docker compose ps
```

The Compose file starts PostgreSQL only and persists its data in a named volume.

### 2. Install and start Django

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

The local API is at `http://127.0.0.1:8000/`; the database health endpoint is `http://127.0.0.1:8000/api/health/`.

### 3. Install and start Next.js

In another terminal, from the repository root:

```sh
cd frontend
npm install
CLINICFLOW_API_URL=http://127.0.0.1:8000 npm run dev
```

Open `http://localhost:3000`. The proxy defaults to `http://127.0.0.1:8000` when `CLINICFLOW_API_URL` is unset.

## Environment variables

`.env.example` contains local placeholders. The root `.env` file is not loaded automatically by Django; the commands above export it into the backend process environment.

| Variable | Consumer | Purpose |
|---|---|---|
| `POSTGRES_DB` | Docker Compose | Local database name. |
| `POSTGRES_USER` | Docker Compose | Local database user. |
| `POSTGRES_PASSWORD` | Docker Compose | Local database password; replace outside an isolated local environment. |
| `POSTGRES_PORT` | Docker Compose | Host port mapped to PostgreSQL port 5432. |
| `DATABASE_URL` | Django | Database connection URL. |
| `DJANGO_SECRET_KEY` | Django production settings | Private Django signing key; required in production. |
| `DJANGO_ALLOWED_HOSTS` | Django production settings | Comma-separated allowed host names; required in production. |
| `DJANGO_SECURE_SSL_REDIRECT` | Django production settings | HTTPS redirect toggle; production defaults to enabled. |
| `CLINICFLOW_API_URL` | Next.js API proxy | Backend origin; defaults locally to `http://127.0.0.1:8000`. |

Never use the example values as production secrets. Keep private deployment values in the relevant hosting environment, not Git.

## Demo data and accounts

Run migrations and seed fictional demo data from `backend/`:

```sh
python manage.py migrate
python manage.py seed_demo
```

The command is designed to be idempotent and does not overwrite existing user accounts or appointments. It creates a separate demo admin when absent; it does not replace the existing administrator. The command prints a temporary development password to its local terminal. Passwords are intentionally not published here.

| Role | Demo login email(s) |
|---|---|
| Admin | `admin@clinicflow.demo` |
| Receptionist | `reception.dhanmondi@clinicflow.demo`, `reception.gulshan@clinicflow.demo` |
| Doctor | `dr.rahman@clinicflow.demo`, `dr.hossain@clinicflow.demo`, `dr.sultana@clinicflow.demo` |
| Patient | `patient01@clinicflow.demo` through `patient05@clinicflow.demo` |

Use only the password printed by your own local seed run. These accounts are for isolated development/demo data, not production or shared environments.

## API and data model

- [API guide](docs/api.md) — endpoints, request fields, role access and examples.
- [Entity relationship diagram](docs/erd.md) — current core data model and key constraints.
- [Architecture](docs/architecture.md) — component boundaries and request/write flows.

All API endpoints require DRF authentication except `GET /api/health/`. Key endpoints:

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/slots/` | List available slots; filter with `date`, `branch`, `doctor`. |
| `GET`, `POST` | `/api/appointments/` | List authorized appointments or book a slot. |
| `POST` | `/api/appointments/{id}/cancel/` | Cancel a booked appointment before check-in. |
| `POST` | `/api/appointments/{id}/check_in/` | Create a queue entry for a booked appointment. |
| `GET` | `/api/queues/` | List authorized queue entries by doctor, branch and date. |
| `POST` | `/api/queues/call_next/` | Call the next waiting patient. |
| `PATCH` | `/api/queues/{id}/` | Advance a queue entry through an allowed status transition. |

## Tests and checks

Backend commands, from `backend/` with the virtual environment active and database environment exported:

```sh
python manage.py test apps.accounts apps.clinics
python manage.py check
python manage.py makemigrations --check --dry-run
```

Frontend commands, from `frontend/`:

```sh
npm run lint
npm run build
```

The clinic suite contains workflow and permission tests. Concurrent request behavior and end-to-end browser flows are not covered by automated tests. A previous local run showed the clinic tests passing, followed by a test-database teardown error while the database was accessed through Supavisor; use a direct PostgreSQL connection when evaluating teardown-sensitive runs.

## Deployment notes

The provided frontend link is on Vercel and requires `CLINICFLOW_API_URL` to point to the backend origin in the frontend deployment environment. Django production settings use `DATABASE_URL`, require `DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS`, and configure HTTPS-related behavior. The repository contains no backend hosting manifest, so the deployed backend process configuration cannot be reproduced from this repository. Local Docker Compose runs PostgreSQL only.

## Known limitations and security notes

- The frontend uses HTTP Basic authentication and stores the authorization value in browser `sessionStorage`; there is no dedicated token/session lifecycle or password recovery UI.
- There is no patient roster API or patient CRUD interface.
- No automated concurrency or browser end-to-end suite is present.
- Slot overlap is not protected by a database exclusion constraint.
- Demo accounts and their temporary password are development-only. Never use them with real patient data or production services.
- Deployment URLs and a passing health check do not constitute a production security, privacy, reliability, or clinical-safety assessment.

## Future improvements

- Add a dedicated authentication/session lifecycle and password recovery.
- Add concurrency and browser end-to-end coverage against PostgreSQL.
- Add slot overlap validation and a permission-scoped patient directory if required.
- Document and automate the backend hosting/runtime configuration.
- Add operational monitoring, backup and recovery procedures for an appropriately reviewed deployment.
