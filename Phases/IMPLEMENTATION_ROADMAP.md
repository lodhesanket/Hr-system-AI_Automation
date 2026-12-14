# Implementation Roadmap

Develop frontend and backend together, completing one vertical slice at a time.

## Phase 1: Foundation
Deliver:
- Repository setup and Angular/FastAPI applications.
- Docker Compose for PostgreSQL and Redis.
- Environment configuration and `.env.example`.
- SQLAlchemy session and Alembic migrations.
- Company, department, designation, user, role, permission, and employee base models.
- Login, token refresh, logout, and current-user endpoint.
- Backend RBAC and resource-scope foundation.
- Role-specific Angular layouts and route guards.
- Synthetic company seed data.
- Audit-log foundation.
- Health-check endpoint and basic tests.

Acceptance:
- Four roles can log in with seeded demo accounts.
- Each role sees the correct navigation.
- Backend denies unauthorized API requests.
- Employee cannot read another employee's private data.
- Migrations and seed command run from a clean database.
- Frontend and backend run locally using documented commands.

## Phase 2: Core HR
- Employee directory and employee profile.
- Departments and designations.
- Attendance check-in/out and monthly summary.
- Leave types, balances, requests, manager approval.
- Notifications for leave events.
Acceptance: end-to-end employee and manager leave flow passes tests.

## Phase 3: Payroll and documents
- Salary structures and effective dates.
- Payroll period and deterministic calculation.
- Payroll preview and approval.
- Payslip PDF generation and secure download.
- Document templates, draft generation, approval, and issue.
Acceptance: employee can only access their own payslips and documents.

## Phase 4: Automation engine
- Domain events and event handlers.
- Celery workers and scheduler.
- Mock email adapter.
- Onboarding and offboarding workflows.
- Internship-expiry reminders.
- Automation center and run history.
Acceptance: events execute once despite retries and failures are observable.

## Phase 5: AI assistant
- Provider adapter.
- Conversation storage.
- Policy document ingestion and retrieval.
- Typed tool registry and tool schemas.
- Permission-aware tool execution.
- Confirmation flow for side effects.
Acceptance: employee can ask own leave balance and submit a confirmed leave request; unauthorized requests are denied.

## Phase 6: Advanced AI
- Specialized agent prompts or routing by domain.
- Document drafting.
- Performance feedback summaries.
- HR policy question answering with source references.
- AI action history and evaluation tests.
Acceptance: AI never makes final payroll, hiring, termination, or appraisal decisions.

## Phase 7: Reporting
- Headcount and department reports.
- Attendance and leave analytics.
- Payroll summaries.
- Internship and lifecycle reports.
- Automation success/failure metrics.
Acceptance: all reports enforce role and data scope.

## Phase 8: Hardening and deployment
- End-to-end tests.
- Security review.
- Dependency and configuration review.
- Structured logging and monitoring.
- Docker production configuration.
- Backup and restore documentation.
- Deployment guide.
Acceptance: reproducible deployment and documented known limitations.

## First coding task
Start Phase 1 only. Inspect the repository and report whether it is empty or already contains code. Then propose the exact files to create/change. Implement the foundation in small steps and run tests before moving to Phase 2.
