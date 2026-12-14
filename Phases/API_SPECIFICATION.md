# API Specification

Base path: `/api/v1`

All protected endpoints require authentication. Enforce permissions and resource ownership on the backend. Use consistent response schemas and pagination.

## Authentication
- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- `GET /auth/me`

## Organization
- `GET /companies/current`
- `GET /departments`
- `POST /departments` (Super Admin / HR Admin)
- `GET /designations`

## Employees
- `GET /employees`
- `POST /employees` (HR Admin)
- `GET /employees/{employee_id}`
- `PATCH /employees/{employee_id}` (authorized HR)
- `POST /employees/{employee_id}/deactivate` (authorized HR)
- `GET /employees/{employee_id}/documents`
- `POST /employees/{employee_id}/documents`

Employees may only access their own record unless their role and scope permit more.

## Attendance
- `POST /attendance/check-in`
- `POST /attendance/check-out`
- `GET /attendance/me`
- `GET /attendance/team` (Manager, scoped team)
- `GET /attendance/reports` (HR Admin)
- `POST /attendance/{record_id}/correction` (HR Admin, reason required)

## Leave
- `GET /leave/types`
- `GET /leave/balance/me`
- `POST /leave/requests`
- `GET /leave/requests/me`
- `GET /leave/requests/{request_id}`
- `POST /leave/requests/{request_id}/cancel`
- `GET /leave/approvals/pending` (Manager, scoped team)
- `POST /leave/requests/{request_id}/approve`
- `POST /leave/requests/{request_id}/reject`

Approval endpoints must verify that the caller is an authorized approver for that employee.

## Payroll
- `GET /payroll/my-payslips`
- `GET /payroll/my-payslips/{payslip_id}/download`
- `POST /payroll/runs` (HR Admin)
- `GET /payroll/runs`
- `GET /payroll/runs/{run_id}`
- `POST /payroll/runs/{run_id}/calculate`
- `POST /payroll/runs/{run_id}/submit-for-approval`
- `POST /payroll/runs/{run_id}/approve` (authorized HR approver)
- `POST /payroll/runs/{run_id}/publish`

Use Decimal and deterministic calculation services. Do not expose another employee's payslip.

## Documents
- `GET /documents/templates`
- `POST /documents/templates` (authorized HR)
- `POST /documents/generate` (creates draft)
- `GET /documents/{document_id}`
- `POST /documents/{document_id}/approve`
- `POST /documents/{document_id}/issue`
- `GET /employees/{employee_id}/documents`

Official documents require an approval and an audit record before issue.

## Performance
- `GET /performance/cycles`
- `POST /performance/cycles` (HR Admin)
- `GET /performance/my-reviews`
- `POST /performance/reviews/{review_id}/self-review`
- `POST /performance/reviews/{review_id}/manager-feedback`
- `POST /performance/reviews/{review_id}/approve` (authorized HR)

## Recruitment
- CRUD endpoints for job openings, candidates, and interviews.
- Restrict candidate data to authorized recruitment/HR roles.

## Onboarding and offboarding
- `GET /lifecycle/{employee_id}/checklist`
- `POST /lifecycle/{employee_id}/checklist-items/{item_id}/complete`
- `POST /lifecycle/{employee_id}/access-requests`
- `POST /access-requests/{request_id}/approve`
- `POST /access-requests/{request_id}/execute` (mock adapter in demo)

## Notifications and automation
- `GET /notifications`
- `POST /notifications/{notification_id}/read`
- `GET /automation/rules` (authorized HR/Admin)
- `PATCH /automation/rules/{rule_id}` (authorized HR/Admin)
- `GET /automation/runs` (authorized HR/Admin)
- `POST /automation/runs/{run_id}/retry` (authorized HR/Admin)

## AI
- `POST /ai/chat`
- `GET /ai/conversations`
- `GET /ai/conversations/{conversation_id}`
- `POST /ai/actions/{action_id}/confirm`

The AI endpoint must use the authenticated identity from the token. Never accept a client-supplied employee ID as proof of identity.

## Standard response conventions
- Return appropriate HTTP status codes.
- Use structured validation errors.
- Use 401 for unauthenticated, 403 for unauthorized, 404 for unavailable/not-visible resources, 409 for conflicting state, and 422 for invalid input.
- Include request/correlation IDs in logs.
- Never return stack traces, secrets, password hashes, or internal provider credentials.
