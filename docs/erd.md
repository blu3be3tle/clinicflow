# ClinicFlow entity relationship diagram

```mermaid
erDiagram
    USER ||--o| PATIENT : profile
    USER ||--o| DOCTOR : profile
    USER ||--o{ STAFF_BRANCH_ASSIGNMENT : assigned
    BRANCH ||--o{ STAFF_BRANCH_ASSIGNMENT : includes
    DOCTOR ||--o{ DOCTOR_SCHEDULE : scheduled
    BRANCH ||--o{ DOCTOR_SCHEDULE : hosts
    DOCTOR ||--o{ APPOINTMENT_SLOT : offers
    BRANCH ||--o{ APPOINTMENT_SLOT : hosts
    APPOINTMENT_SLOT ||--o{ APPOINTMENT : booked_as
    PATIENT ||--o{ APPOINTMENT : books
    APPOINTMENT ||--o| QUEUE_ENTRY : checked_in_as
    DOCTOR ||--o{ QUEUE_ENTRY : serves
    BRANCH ||--o{ QUEUE_ENTRY : queues
    DOCTOR ||--o{ QUEUE_COUNTER : serializes
    BRANCH ||--o{ QUEUE_COUNTER : serializes

    USER {
      int id PK
      string email UK
      string role
    }
    BRANCH {
      int id PK
      string code UK
      string name
    }
    PATIENT {
      int id PK
      int user_id FK
      string medical_record_number UK
      string full_name
    }
    DOCTOR {
      int id PK
      int user_id FK
      string license_number UK
      string specialization
    }
    APPOINTMENT_SLOT {
      int id PK
      int doctor_id FK
      int branch_id FK
      datetime start_at
      datetime end_at
      boolean is_available
    }
    APPOINTMENT {
      int id PK
      int patient_id FK
      int slot_id FK
      string status
      text reason
    }
    STAFF_BRANCH_ASSIGNMENT {
      int id PK
      int user_id FK
      int branch_id FK
    }
    QUEUE_ENTRY {
      int id PK
      int appointment_id FK
      int doctor_id FK
      int branch_id FK
      date queue_date
      int serial_number
      string status
    }
    QUEUE_COUNTER {
      int id PK
      int doctor_id FK
      int branch_id FK
      date queue_date
      int next_serial
    }
```
