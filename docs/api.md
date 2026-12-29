# API guide

The API is served at `http://127.0.0.1:8000/api/`. All endpoints except `/health/` require Django REST Framework authentication. The frontend uses HTTP Basic authentication over its same-origin Next.js proxy; direct API clients can use Basic auth or Django session auth. Use only fictional demo accounts locally.

## Appointments

| Method and path | Access | Request / behavior |
|---|---|---|
| `GET /api/slots/?date=YYYY-MM-DD&branch=ID&doctor=ID` | Authenticated | Filters are optional. Returns available slot objects with `id`, `doctor`, `doctor_name`, `branch`, `branch_name`, `start_at`, `end_at`, and `is_available`. |
| `GET /api/appointments/` | Authenticated | Returns appointments scoped to the account's role and permissions. Each includes nested `slot_detail`. |
| `POST /api/appointments/` | Patient, receptionist, admin | Patient body: `{"slot": 12, "reason": "Consultation"}`; their profile is derived from the authenticated account. Staff body: `{"slot": 12, "patient": 5, "branch": 2, "reason": "Consultation"}`. Receptionists must be assigned to the branch. |
| `POST /api/appointments/{id}/cancel/` | Appointment owner or permitted staff | Cancels a booked appointment. |
| `POST /api/appointments/{id}/check_in/` | Receptionist assigned to slot branch or admin | Creates a queue entry and assigns a serial. Duplicate check-ins return `409`. |

Example with a demo receptionist:

```sh
curl -u 'reception.gulshan@clinicflow.demo:ClinicDemo2026!' \
  -H 'Content-Type: application/json' \
  -d '{"slot": 12, "patient": 5, "branch": 2, "reason": "Consultation"}' \
  http://127.0.0.1:8000/api/appointments/
```

## Queue

| Method and path | Access | Request / behavior |
|---|---|---|
| `GET /api/queues/?doctor=ID&branch=ID&queue_date=YYYY-MM-DD` | Authenticated | Returns a raw JSON array of queue entries scoped to admin, assigned receptionist, own doctor, or own patient. Entries include serial, patient name, doctor, branch, date, and status. |
| `POST /api/queues/call_next/` | Admin, assigned receptionist, doctor | Body: `{"doctor": 2, "branch": 2, "date": "2026-12-30"}`. Doctors are restricted to their own doctor profile. Returns the next waiting entry with status `CALLED`. |
| `PATCH /api/queues/{id}/` | Admin, assigned receptionist, owning doctor | Body: `{"status": "IN_CONSULTATION"}`. Allowed statuses are `CALLED`, `IN_CONSULTATION`, `COMPLETED`, and `SKIPPED`. |
| `GET /api/health/` | Public | Returns API and database health. |

Authentication uses DRF's configured HTTP Basic and Session authentication. For local UI startup, the proxy target can be set with `CLINICFLOW_API_URL` (default `http://127.0.0.1:8000`).
