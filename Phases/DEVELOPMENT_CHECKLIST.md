# Development Checklist

## Foundation
- [x] Inspect existing repository.
- [x] Create Angular application.
- [x] Create FastAPI application.
- [x] Add Docker Compose for PostgreSQL and Redis.
- [x] Add environment configuration and `.env.example`.
- [x] Configure SQLAlchemy and Alembic.
- [x] Create organization and identity models.
- [x] Add JWT authentication.
- [x] Add backend RBAC and resource ownership checks.
- [x] Add role-specific Angular layouts and route guards.
- [x] Add deterministic synthetic seed data.
- [x] Add audit-log foundation.
- [x] Add health checks and tests.

## Core HR
- [x] Employee management.
- [x] Department and designation management.
- [x] Attendance.
- [x] Leave policies and balances.
- [x] Leave requests and approvals.
- [x] Notifications.

## Payroll and documents
- [ ] Salary structures.
- [ ] Payroll calculation using Decimal.
- [ ] Payroll approval.
- [ ] Payslip PDF generation.
- [ ] Document templates.
- [ ] Letter draft generation.
- [ ] HR approval and document issue.

## Automation
- [ ] Domain events.
- [ ] Celery worker.
- [ ] Scheduler.
- [ ] Mock email adapter.
- [ ] Onboarding workflow.
- [ ] Internship-expiry workflow.
- [ ] Payroll workflow.
- [ ] Offboarding workflow.
- [ ] Automation run history and retries.

## AI
- [ ] LLM provider adapter.
- [ ] Conversation history.
- [ ] HR policy RAG.
- [ ] Typed tool registry.
- [ ] Role-aware tool authorization.
- [ ] Action confirmation.
- [ ] AI tool audit logs.
- [ ] Prompt-injection and unauthorized-access tests.

## Reporting and release
- [ ] HR analytics.
- [ ] Role-scoped reports.
- [ ] End-to-end tests.
- [ ] Security review.
- [ ] Logging and monitoring.
- [ ] Deployment documentation.
