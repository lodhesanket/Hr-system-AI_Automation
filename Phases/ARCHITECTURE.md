# Technical Architecture

## 1. Architectural style
Use a modular monolith for the initial project. Keep business domains separated internally while deploying the API as one application and workers as separate processes. Avoid microservices until there is a demonstrated need.

## 2. System components
- Angular SPA: role-specific user interface.
- FastAPI application: authentication, APIs, business rules, and AI tool endpoints.
- PostgreSQL: persistent application data.
- Redis: Celery broker and optional cache.
- Celery workers: asynchronous emails, PDF generation, reminders, and workflow tasks.
- Scheduler: triggers scheduled tasks such as internship-expiry reminders and payroll-period checks.
- AI provider adapter: provider-independent interface for model requests and tool calling.
- Document renderer: generates PDF from approved templates and structured data.
- Email adapter: mock email implementation by default; SMTP/provider adapter can be added later.

## 3. Request flow
1. Angular sends request with access token.
2. FastAPI validates token and loads user identity.
3. Permission layer checks role, ownership, and resource scope.
4. API calls domain service.
5. Domain service validates business rules and uses a database transaction.
6. Important domain event is recorded in an outbox/event table.
7. Worker processes event and performs idempotent side effects.
8. Audit and notification records are written.
9. Angular displays final state.

## 4. Suggested repository structure
```text
hrflow-ai/
  frontend/
    hrflow-angular/
  backend/
    app/
      main.py
      core/
        config.py
        security.py
        permissions.py
        logging.py
      database/
        session.py
        base.py
      models/
      schemas/
      api/
      modules/
        organization/
        employees/
        attendance/
        leave/
        payroll/
        documents/
        performance/
        recruitment/
        onboarding/
        offboarding/
        notifications/
      ai/
        orchestrator.py
        provider.py
        agents/
        tools/
        prompts/
        rag/
      automation/
        events.py
        handlers.py
        workflows/
        scheduler.py
      services/
    workers/
    migrations/
    tests/
    requirements.txt
  infra/
    docker/
  docs/
  docker-compose.yml
  .env.example
  README.md
```

## 5. Backend module conventions
Each business module should contain, where appropriate:
- `models.py`: SQLAlchemy models.
- `schemas.py`: Pydantic request/response schemas.
- `repository.py`: database queries.
- `service.py`: business logic and transactions.
- `routes.py`: FastAPI endpoints.
- `permissions.py`: resource-level access rules.
- `tests/`: unit and API tests.

Do not create empty abstractions without a concrete use. Keep the structure consistent.

## 6. Frontend conventions
- `core`: authentication, route guards, interceptors, global configuration.
- `shared`: reusable components, pipes, directives, and UI primitives.
- `layouts`: Admin, Manager, Employee layouts.
- `features`: business modules.
- `services`: typed API clients.
- Use reactive forms and typed interfaces.
- Keep API calls out of presentation components where practical.
- Implement loading, empty, success, and error states.

## 7. API versioning
Use `/api/v1/...` for REST endpoints.

## 8. Events and reliability
Use a transactional outbox pattern for important events where practical. Persist event records in the same database transaction as the business change. Workers should process events with unique idempotency keys. Failed jobs should retry with bounded exponential backoff and move to a failed/dead-letter state after configured attempts.

## 9. Configuration
Use environment variables for database URL, Redis URL, JWT secret, LLM provider configuration, email adapter settings, and document storage path. Supply `.env.example` with non-secret placeholders.

## 10. Demo integrations
Use mock email and mock identity/access adapters by default. Clearly label simulated operations in UI and logs. Never claim a real account was provisioned or an email was delivered when only a mock action occurred.
