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
