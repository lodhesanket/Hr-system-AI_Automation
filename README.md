# HRFlow AI

HRFlow AI is a synthetic-company HRMS demo with the **Phase 1 foundation** and **Phase 2 Core HR workflows** implemented. Payroll, documents, AI, and automation remain future phases.

## Phase 1 contents

- Angular 20 application with sign-in, role-specific navigation, protected routes, and company/employee views.
- FastAPI API with short-lived JWT access tokens and rotating, revocable HttpOnly refresh cookies.
- PostgreSQL schema managed by Alembic for company, department, designation, users, roles, permissions, employees, refresh sessions, and audit events.
- Backend role checks and employee self/team scope enforcement.
- Deterministic synthetic seed data and a health endpoint.
- Docker Compose configuration for PostgreSQL, Redis, and the API.

## Phase 2 Core HR

- Employee search, filtering, profile updates, and employee activation management.
- Department and designation management.
- Attendance check-in/check-out, team views, reporting, and HR corrections.
- Leave types and balances, leave requests, manager decisions, and cancellation.
- In-app notifications for leave workflow updates.
- Role-scoped access for employees, managers, HR, and administrators.

## Start locally (PowerShell)

1. Copy `.env.example` to `.env`. For anything other than a local demo, set a private random `JWT_SECRET` of at least 32 characters and a unique `DEMO_PASSWORD`. Never commit `.env`.
2. Start the database and Redis:

   ```powershell
   docker compose up -d postgres redis
   ```

3. Install Python 3.12 if needed, then install backend dependencies and initialize the database:

   ```powershell
   Set-Location backend
   uv sync --extra test
   uv run alembic upgrade head
   uv run python -m app.database.seed
   uv run uvicorn app.main:app --reload
   ```

4. In a second terminal, install and start Angular:

   ```powershell
   Set-Location frontend\hrflow-angular
   npm install
   npm start
   ```

   The Angular development proxy forwards `/api` and `/health` to `http://localhost:8000`.

5. Open `http://localhost:4200`. API health is at `http://localhost:8000/health`; interactive API documentation is at `http://localhost:8000/docs`.

To run the entire stack with Docker, copy `.env.example` to `.env` and run `docker compose up --build`. The API container runs migrations and the idempotent demo seed before starting.

On Windows, start the backend and Angular dev server in separate Command Prompt windows with `start-backend.bat` from the workspace root. Administrator privileges are not required.

## Demo accounts

All seeded users share the local-only password configured by `DEMO_PASSWORD` (default: `LocalDemo123!`):

- Super Admin: `admin@example.test`
- HR Admin: `staff01@example.test`, `staff02@example.test`
- Manager: `staff03@example.test` through `staff07@example.test`
- Employee: `staff08@example.test` through `staff50@example.test`
- Intern: `intern01@example.test` through `intern10@example.test`

The seed command refuses to run with `APP_ENV=production`. Never reuse demo credentials outside a local demo.

## Validation

```powershell
Set-Location backend
uv run pytest
uv run alembic upgrade head
Set-Location ..\frontend\hrflow-angular
npm run build
```

## Current limitations

- Redis is provisioned for later phases but not yet used by the API.
- The Super Admin account is not linked to an employee record.
- The Phase 2 workflows are demo functionality and do not include payroll or document management.
- This is a demo foundation, not a production-ready identity or HR/payroll system.
- AI/RAG, Celery automation, email, and external integrations are not implemented.

