# Initial architecture

ClinicFlow starts as a small monorepo with a browser application, a modular API, and one relational database. The initial foundation keeps local setup direct while leaving clear boundaries for later assessment work.

## Components

- **Frontend (`frontend/`)**: Next.js with TypeScript, the App Router, a `src/` directory, and Tailwind CSS. It currently contains a minimal application shell and does not implement operational workflows.
- **Backend (`backend/`)**: Django and Django REST Framework. `config/` owns project configuration; `apps/` is the package for independently organized business applications. The health app is the only app currently registered.
- **Database**: PostgreSQL, started locally through Docker Compose. Django reads its connection from `DATABASE_URL`.
- **Local infrastructure**: `docker-compose.yml` starts only PostgreSQL and persists its data in a named volume.

## Request path

The browser-facing Next.js app is served on port 3000. The Django API is served separately on port 8000; its initial anonymous endpoint, `GET /api/health/`, confirms API and database availability. Future frontend data access can target the API without coupling the UI to database details.

## Configuration and security

Environment-specific values are supplied through environment variables. `.env.example` contains local placeholders; `.env` is ignored by Git. Development settings enable local debugging, while production settings require a secret key and allowed hosts and enable secure session and CSRF cookies.

The REST framework defaults to authenticated access, with the health endpoint explicitly public. This establishes an authorization default without implementing authentication flows.

## Growth path

New business domains can be added under `backend/apps/` and registered in settings when needed. Keep domain behavior in those Django apps, expose it through versionable API routes, and keep shared infrastructure in the project configuration. Add supporting services only when a concrete requirement calls for them.
