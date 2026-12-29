# ClinicFlow API guide

Local API origin: `http://127.0.0.1:8000/api/`.

All endpoints require Django REST Framework authentication except `GET /api/health/`. The installed DRF defaults provide HTTP Basic and Session authentication. The frontend sends Basic credentials through the same-origin Next.js proxy. Use fictional seed accounts only in isolated local development.

## Authentication and authorization

The backend enforces role and object scope on every protected operation:

| Role | API scope |
|---|---|
| Admin | All branches; can book for a patient and operate queues. |
| Receptionist | Assigned branches; can book for a patient, check in and operate queue entries there. |
| Doctor | Own appointments and queues; can call next and update own queue entries. Cannot book. |
| Patient | Own appointments and queue status; patient booking derives the patient profile from the authenticated user. |

There is no dedicated token/login endpoint. For command-line examples, provide credentials interactively or through local shell variables; do not paste a real password into shared commands or documentation.

## Appointment endpoints

| Method and path | Access | Behavior |
|---|---|---|
| `GET /api/slots/?date=YYYY-MM-DD&branch=ID&doctor=ID` | Authenticated | Filters are optional. Returns available slots that do not have an active booking. A slot object includes `id`, `doctor`, `doctor_name`, `branch`, `branch_name`, `start_at`, `end_at` and `is_available`. |
| `GET /api/appointments/` | Authenticated | Returns appointments scoped to the authenticated role and user/branch. Appointment responses include nested `slot_detail`. |
| `POST /api/appointments/` | Patient, receptionist, admin | Patient body: `{"slot": 12, "reason": "Consultation"}`. Patient identity is derived from authentication. Staff body: `{"slot": 12, "patient": 5, "branch": 2, "reason": "Consultation"}`. Receptionist assignment and slot/branch match are checked server-side. |
| `POST /api/appointments/{id}/cancel/` | Owner or permitted staff | Cancels a booked appointment only when it has not been checked in. Returns HTTP 400 when cancellation is no longer allowed. |
| `POST /api/appointments/{id}/check_in/` | Admin or receptionist assigned to branch | Checks in a booked appointment and creates a queue entry. Duplicate check-in returns HTTP 409. |

Example booking request. Define local shell variables before running; the values below are placeholders, not credentials:

```sh
curl --user "${CLINICFLOW_EMAIL}:${CLINICFLOW_PASSWORD}" \
  -H 'Content-Type: application/json' \
  -d '{"slot": 12, "patient": 5, "branch": 2, "reason": "Consultation"}' \
  http://127.0.0.1:8000/api/appointments/
```

For a patient account, omit `patient` and `branch`; the server derives the patient profile. The selected slot must belong to the submitted branch for staff bookings.

## Queue endpoints

| Method and path | Access | Behavior |
|---|---|---|
| `GET /api/queues/?doctor=ID&branch=ID&queue_date=YYYY-MM-DD` | Authenticated | Returns a raw JSON array scoped to the role. Entries expose `serial_number`, `patient_name`, `doctor`, `branch`, `queue_date`, `status` and appointment information. |
| `POST /api/queues/call_next/` | Admin, assigned receptionist, doctor | Body: `{"doctor": 2, "branch": 2, "date": "2026-12-30"}`. A doctor is forced to their own doctor profile. Returns the next waiting entry with status `CALLED`. Returns HTTP 404 with `{"detail":"No waiting patients."}` when the queue has no waiting entry. |
| `PATCH /api/queues/{id}/` | Admin, assigned receptionist, owning doctor | Body: `{"status": "IN_CONSULTATION"}`. Only the transition graph below is accepted. |

Queue status transitions:

```text
WAITING            -> CALLED | SKIPPED
CALLED              -> IN_CONSULTATION | SKIPPED
IN_CONSULTATION     -> COMPLETED
COMPLETED, SKIPPED  -> terminal
```

## Health endpoint

| Method and path | Access | Response |
|---|---|---|
| `GET /api/health/` | Public | Returns API status and whether a database query succeeds, for example `{"status":"ok","database":"connected"}`. |

## Local request notes

The Next.js proxy uses `CLINICFLOW_API_URL`, defaulting locally to `http://127.0.0.1:8000`. See the [root README](../README.md) for setup, seed command and test commands. The repository does not include a generated OpenAPI/Swagger schema.
