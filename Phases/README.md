# HRFlow AI

## Project overview
HRFlow AI is a dummy-company, AI-powered Human Resource Management System (HRMS) for Coderize Technologies Pvt. Ltd., Pune, Maharashtra, India.

The application combines conventional HR workflows with AI assistance and event-driven automation. It is a realistic working demo, not a production payroll, banking, identity-provider, or legal-document system.

## Product goals
- Reduce repetitive HR administration.
- Give employees self-service access to their own HR information.
- Let managers handle team approvals and performance workflows.
- Let HR manage the employee lifecycle, payroll runs, documents, and automation.
- Provide an AI assistant that can answer policy questions and perform permitted actions through secure backend tools.
- Make all automated actions observable, auditable, retryable, and safe against duplicate execution.

## Proposed stack
- Frontend: Angular + TypeScript
- Backend: Python + FastAPI
- Database: PostgreSQL
- ORM and migrations: SQLAlchemy + Alembic
- Background jobs: Celery + Redis
- AI: provider-agnostic LLM API with tool calling
- Policy knowledge: RAG over approved HR policy documents
- PDF documents: HTML templates with WeasyPrint, or ReportLab where appropriate
- Tests: Pytest and Angular testing tools
- Local development: Docker Compose

## Company seed-data assumptions
- 50 employees, including 5 managers and 2 HR administrators
- 10 interns
- Departments: Engineering, QA, HR, Sales, Marketing
- One Super Admin
- All names, contact details, salary figures, and records are synthetic.

## User roles
1. Super Admin
2. HR Admin
3. Manager
4. Employee / Intern

## Development approach
Build frontend and backend together, module by module. Each module should include its database model, migration, schemas, service, API endpoints, Angular screens, authorization, tests, and documentation.

## Important constraints
- Never use real employee or financial data.
- Never expose passwords, API keys, or secrets.
- Do not let an LLM calculate or decide authoritative payroll, leave balances, permissions, or performance ratings.
- AI may prepare and recommend; deterministic backend services validate and execute.
- Require explicit approval for sensitive actions such as issuing official letters, approving payroll, changing salary, bulk email, and access revocation.
- Enforce authorization in backend services and endpoints. Hiding a frontend control is not security.
