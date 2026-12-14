# Product Requirements Document

## 1. Product summary
HRFlow AI is an integrated HR management platform for a fictional software company. It serves HR staff, managers, employees, and interns through role-specific dashboards and workflows.

## 2. Business objectives
- Reduce manual employee administration.
- Centralize employee records and HR documents.
- Automate repeatable reminders and notifications.
- Improve visibility into leave, attendance, payroll, and onboarding.
- Provide secure, contextual HR self-service through AI.

## 3. Scope
### In scope
1. Authentication and role-based access control.
2. Organization and department management.
3. Employee and intern lifecycle management.
4. Attendance management.
5. Leave policies, balances, requests, and approvals.
6. Payroll preparation, calculations, payroll approval, and payslip generation.
7. Document templates and generated letters.
8. Performance reviews and appraisal workflows.
9. Recruitment pipeline (basic demo scope).
10. Onboarding and offboarding checklists.
11. Email and in-app notifications.
12. Automation rules, run history, retry, and failure handling.
13. AI HR assistant with policy retrieval and approved backend tools.
14. HR analytics and audit logs.

### Out of scope for the dummy project
- Real bank transfers or payment processing.
- Real identity-provider provisioning or revocation.
- Legally binding e-signatures.
- Production tax, statutory payroll, or jurisdiction-specific compliance calculations.
- Real employee data or real external HR integrations.
- Autonomous hiring, termination, salary decisions, or performance ratings.

## 4. User roles
### Super Admin
Manages application configuration, users, roles, permissions, company settings, and audit visibility.

### HR Admin
Manages employees, departments, leave policies, payroll preparation, documents, onboarding, offboarding, and HR reports.

### Manager
Views assigned team members, reviews team attendance, approves or rejects leave requests, and submits performance feedback.

### Employee / Intern
Views own profile, attendance, leave balance, leave requests, payslips, documents, notifications, and AI assistant.

## 5. Functional requirements
### Dashboard
- Display role-specific KPIs.
- Show pending approvals and recent activity.
- Show upcoming joining dates, internship expiries, birthdays, and anniversaries using synthetic data.
- Provide shortcuts to common actions.

### Employee management
- Create, view, update, and deactivate employee records.
- Assign department, designation, manager, employment type, joining date, and status.
- Store synthetic contact and emergency-contact information.
- Maintain employee document metadata and employment history.
- Generate a unique employee code.

### Attendance
- Record check-in and check-out in demo mode.
- Calculate daily work duration using deterministic logic.
- Allow HR to correct attendance with a reason and audit record.
- Show monthly attendance summaries.

### Leave
- Configure leave types and annual entitlements.
- Maintain leave balances and transactions.
- Submit, cancel, approve, or reject requests according to policy.
- Prevent overlapping requests and invalid date ranges.
- Recalculate balances transactionally after approval.
- Notify the employee and manager.

### Payroll
- Configure synthetic salary structures and components.
- Prepare payroll for a defined pay period.
- Calculate gross pay, deductions, and net pay deterministically.
- Require HR approval before finalizing a payroll run.
- Generate individual PDF payslips after approval.
- Restrict payslip access to the employee and authorized HR roles.

### Documents
- Manage versioned templates.
- Generate drafts from verified employee and company data.
- Support internship offer, internship completion, appointment, appraisal, experience, relieving, and promotion letters.
- Require HR approval before issuing official documents.
- Record template version, generated file, issuer, approval, and issue date.

### Performance
- Configure appraisal cycles.
- Collect employee self-review and manager feedback.
- Allow AI to summarize written feedback, not assign authoritative ratings.
- Require human review and approval for final outcomes and increments.

### Recruitment
- Manage job openings, candidates, interview stages, and notes using synthetic data.
- Do not use AI to automatically reject or rank candidates in the demo.

### Onboarding and offboarding
- Generate checklists based on employment type.
- Track completion and responsible owner.
- Simulate account provisioning and revocation with mock adapters.
- Require authorized approval for access changes.
- Record every step.

### Notifications
- Support in-app notifications and email adapter interface.
- Use a mock email adapter by default in local development.
- Store delivery status, template, recipient, and error details.
- Do not send emails to real recipients in demo mode.

### AI assistant
- Answer questions from approved HR policy documents.
- Retrieve only information the authenticated user is allowed to access.
- Offer permitted actions through typed backend tools.
- Explain actions before execution and ask for confirmation where required.
- Show action status and reference ID.
- Refuse unauthorized requests without leaking protected information.

### Automation center
- List available workflows and enabled/disabled state.
- Show triggers, execution history, status, errors, and retries.
- Support safe retry and deduplication.
- Allow authorized HR/Admin users to enable or disable supported rules.

### Analytics
- Provide employee headcount, department distribution, leave usage, attendance summaries, payroll totals, internship status, and automation success/failure metrics.
- Enforce data visibility based on role.

## 6. Non-functional requirements
- Secure password hashing and short-lived access tokens.
- Backend authorization on every protected operation.
- Input validation and safe error responses.
- Audit logging for sensitive operations.
- Idempotent background jobs.
- Database transactions for financial and leave updates.
- Accessible, responsive UI.
- Structured application logs.
- Automated tests for critical business rules.
- Clear demo labels for simulated integrations.

## 7. Definition of done
A feature is done only when its database, migration, API, permissions, UI, tests, error handling, and documentation are complete.
