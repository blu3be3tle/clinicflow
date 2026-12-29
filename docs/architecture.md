# ClinicFlow architecture

ClinicFlow is a monorepo containing a Next.js browser application, a Django REST API, and a PostgreSQL database. The backend owns validation, authorization, and workflow integrity; the frontend presents the workflows and forwards API requests.

## Components and responsibilities

| Component | Responsibility |
|---|---|
| `frontend/` | Next.js App Router interface for appointments and queue operations. The catch-all route handler at `src/app/api/[...path]/route.ts` proxies same-origin API requests and forwards `Authorization`. |
| `backend/apps/accounts/` | Custom email-based user model and account roles. |
| `backend/apps/clinics/` | Branches, patient and doctor profiles, branch assignments, schedules, slots, appointments, queue counters, queue entries, serializers, API views, permissions and tests. |
| `backend/apps/health/` | Public database-backed health endpoint. |
| PostgreSQL | Persists clinic and workflow data; local development is provided by the `db` service in Docker Compose. |

The frontend proxy target is `CLINICFLOW_API_URL`; its local default is `http://127.0.0.1:8000`. The browser uses HTTP Basic credentials through the proxy. DRF also supports Session authentication through its defaults. The API is the security boundary; frontend presentation state does not grant access.

## Request flow

```mermaid
flowchart LR
    B[Browser] -->|Same-origin /api/* request| N[Next.js route handler]
    N -->|Forward path, body and Authorization| A[Django REST Framework]
    A --> S[Serializers and server-side role/branch checks]
    S --> T[Transactional clinic operation]
    T --> D[(PostgreSQL)]
    H[GET /api/health/] -->|SELECT 1| D
```

## Appointment and queue flow

```mermaid
sequenceDiagram
    actor User
    participant UI as Next.js UI
    participant API as Django API
    participant DB as PostgreSQL
    User->>UI: Select branch, doctor, date and slot
    UI->>API: GET /api/slots/ with filters
    API->>DB: Read available slots not actively booked
    DB-->>UI: Matching slots
    User->>UI: Submit booking
    UI->>API: POST /api/appointments/
    API->>DB: Lock slot; validate patient/branch; insert booking
    DB-->>UI: Booked appointment
    User->>UI: Receptionist/admin checks in
    UI->>API: POST /api/appointments/{id}/check_in/
    API->>DB: Lock appointment and counter; insert queue entry
    User->>UI: Call next, then update status
    UI->>API: POST call_next / PATCH queue entry
    API->>DB: Lock eligible queue row and validate transition
```

## Integrity and authorization

- Booking runs in a transaction, locks the selected slot and relies on a conditional unique constraint so one slot has at most one active appointment.
- Cancellation and check-in lock the appointment row. Check-in creates one queue entry; cancellation is rejected once that entry exists.
- Queue serial assignment locks a counter scoped to doctor, branch and queue date. Database constraints enforce one queue entry per appointment and a unique serial in that scope.
- `call_next` locks the oldest waiting entry with `skip_locked` where supported by the database backend. Status updates lock the entry and validate the transition graph.
- Admin access spans branches. Receptionist access is limited to assigned branches. Doctors are limited to their own clinic work. Patients are limited to their own appointment and queue records.
- Slot overlap is not prevented by a database exclusion constraint. Schedule/slot consistency for manually created data remains an operational concern.

## Configuration and deployment boundary

`docker-compose.yml` starts PostgreSQL only; Django and Next.js run as local processes during development. Django development settings are used by `manage.py`. Production WSGI/ASGI entry points use production settings, which require `DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS` and use HTTPS-related settings.

The frontend deployment URL is supplied as a Vercel URL. `CLINICFLOW_API_URL` must be configured in the frontend environment to target the backend. No backend hosting manifest or deployment process definition is checked into this repository, and no Supabase-specific configuration was found. The live health endpoint returned HTTP 200 during the documentation review; this does not verify the authenticated workflow or establish the backend hosting architecture.

## Related documentation

- [API guide](api.md)
- [Entity relationship diagram](erd.md)
- [Root README](../README.md)
