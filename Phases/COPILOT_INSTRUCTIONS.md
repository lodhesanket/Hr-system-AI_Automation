# Copilot Instructions for HRFlow AI

You are implementing HRFlow AI, a complete dummy-company HRMS with AI assistance and workflow automation.

## Read these files first
1. `README.md`
2. `PRODUCT_REQUIREMENTS.md`
3. `ARCHITECTURE.md`
4. `DATABASE_DESIGN.md`
5. `API_SPECIFICATION.md`
6. `AI_AND_RAG.md`
7. `AUTOMATION_WORKFLOWS.md`
8. `SECURITY_AND_APPROVALS.md`
9. `UI_UX_GUIDELINES.md`
10. `IMPLEMENTATION_ROADMAP.md`
11. `DUMMY_DATA.md`

## General engineering rules
- Inspect the existing repository before changing it. Preserve working code and established conventions.
- If the repository is empty, create the structure described in `ARCHITECTURE.md`.
- Implement in small, testable increments. Do not generate the entire application in one giant change.
- Use clear names, type hints, validation, and consistent error handling.
- Add meaningful comments where logic is non-obvious. Avoid comments that merely repeat the code.
- Keep business logic in service/domain layers, not route handlers or Angular components.
- Use database migrations for schema changes. Do not rely on automatic table creation in application startup.
- Use environment variables for secrets and configuration. Provide `.env.example` with placeholders only.
- Never commit `.env`, tokens, passwords, private keys, or real personal information.
- Add unit and integration tests for every business-critical feature.
- Use UTC timestamps in storage and convert to the user's timezone in the UI.
- Use decimal/numeric types for monetary values. Never use floating-point arithmetic for payroll.
- Use database transactions for multi-step business operations.
- Add pagination, filtering, sorting, and sensible limits to list endpoints.
- Add audit records for sensitive actions.
- Make background jobs idempotent and safe to retry.
- Validate all AI tool arguments with typed schemas and re-check permissions on the server.
- Never allow an AI model to bypass business rules or call arbitrary code/SQL.
- Do not invent successful external integrations. Use clearly labelled mock adapters for the dummy project.

## Required workflow for each feature
1. Review the relevant specification.
2. Explain the implementation plan briefly.
3. Implement database model and migration.
4. Implement schemas and service/business logic.
5. Implement API routes and authorization.
6. Implement frontend screens and API integration.
7. Add tests and seed/demo data where applicable.
8. Run tests and lint/type checks available in the repository.
9. Summarize changed files, commands run, test results, and known limitations.

## Work sequencing
Follow `IMPLEMENTATION_ROADMAP.md`. Start with Phase 1 only. Do not jump ahead to advanced AI agents before authentication, roles, core data models, and audit foundations exist.

## Acceptance standard
A feature is not complete merely because its UI exists. It must work end-to-end, enforce permissions on the backend, handle errors, have tests, and be documented.
