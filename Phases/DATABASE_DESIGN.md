# Database Design

Use PostgreSQL, SQLAlchemy, and Alembic. This is a logical starting schema; refine constraints and indexes during implementation.

## Conventions
- Use UUID primary keys for core entities.
- Use `created_at` and `updated_at` timestamps.
- Use UTC timestamps.
- Use `NUMERIC`/Decimal for money.
- Use foreign keys and database constraints.
- Prefer soft deactivation for employee and user records where historical references must remain.
- Store file metadata and storage keys, not large file bytes, unless the chosen storage design requires otherwise.

## Authentication and authorization
### `users`
- id, email, password_hash, employee_id nullable, is_active, last_login_at, created_at

### `roles`
- id, code, name

### `permissions`
- id, code, description

### `user_roles`
- user_id, role_id

### `role_permissions`
- role_id, permission_id

## Organization
### `companies`
- id, name, legal_name, address, timezone, currency, email_domain

### `departments`
- id, company_id, name, code, department_head_employee_id nullable

### `designations`
- id, title, level, description

## Employee records
### `employees`
- id, employee_code, user_id nullable, company_id, department_id, designation_id, manager_id nullable
- first_name, last_name, work_email, personal_email nullable, phone nullable
- employment_type, employment_status, joining_date, confirmation_date nullable, exit_date nullable
- date_of_birth nullable, address fields nullable

### `employee_documents`
- id, employee_id, document_type, file_name, storage_key, status, uploaded_by, created_at

### `employment_history`
- id, employee_id, event_type, effective_date, old_value JSONB nullable, new_value JSONB nullable, changed_by

## Attendance
### `attendance_records`
- id, employee_id, work_date, check_in_at nullable, check_out_at nullable, total_minutes, status, source, correction_reason nullable, corrected_by nullable

Unique constraint: employee_id + work_date.

## Leave
### `leave_types`
- id, code, name, annual_entitlement, carry_forward_allowed, requires_document

### `leave_balances`
- id, employee_id, leave_type_id, period_year, opening_balance, accrued, used, pending, available

Unique constraint: employee_id + leave_type_id + period_year.

### `leave_requests`
- id, employee_id, leave_type_id, start_date, end_date, total_days, reason, status, submitted_at, cancelled_at nullable

### `leave_approvals`
- id, leave_request_id, approver_user_id, decision, comments nullable, decided_at nullable

### `leave_transactions`
- id, employee_id, leave_type_id, leave_request_id nullable, transaction_type, days, balance_after, created_at

## Payroll
### `salary_structures`
- id, employee_id, effective_from, effective_to nullable, currency, pay_frequency, base_salary, allowances JSONB, deductions JSONB, created_by, approved_by nullable

### `payroll_runs`
- id, period_start, period_end, status, currency, gross_total, deduction_total, net_total, prepared_by, approved_by nullable, approved_at nullable

### `payroll_items`
- id, payroll_run_id, employee_id, working_days, paid_days, gross_pay, deductions, net_pay, calculation_snapshot JSONB

### `payslips`
- id, payroll_item_id, employee_id, period_label, storage_key, generated_at, published_at nullable

## Documents
### `document_templates`
- id, code, name, version, body, is_active, created_by

### `generated_documents`
- id, employee_id, template_id, template_version, document_type, storage_key, status, generated_by, approved_by nullable, issued_at nullable

## Performance
### `appraisal_cycles`
- id, name, start_date, end_date, status

### `performance_reviews`
- id, cycle_id, employee_id, manager_id, self_review JSONB nullable, manager_feedback JSONB nullable, rating nullable, status, approved_by nullable

### `employee_goals`
- id, employee_id, cycle_id, title, description, target_date, status, progress

## Recruitment
### `job_openings`
- id, title, department_id, description, status, opened_at, closed_at nullable

### `candidates`
- id, job_opening_id, name, email, phone nullable, current_stage, notes nullable

### `interviews`
- id, candidate_id, scheduled_at, interviewer_user_id, feedback nullable, status

## Onboarding and offboarding
### `checklist_templates`
- id, code, name, employment_type, process_type, is_active

### `checklist_template_items`
- id, template_id, title, description, owner_role, is_required

### `employee_checklists`
- id, employee_id, process_type, status, started_at, completed_at nullable

### `employee_checklist_items`
- id, checklist_id, template_item_id nullable, title, status, assigned_to nullable, completed_at nullable

### `access_requests`
- id, employee_id, action, systems JSONB, status, requested_by, approved_by nullable, executed_at nullable, adapter_result JSONB nullable

## Automation and AI
### `domain_events`
- id, event_type, aggregate_type, aggregate_id, payload JSONB, idempotency_key, status, created_at, processed_at nullable

### `automation_rules`
- id, code, name, trigger_type, configuration JSONB, is_enabled, created_by

### `automation_runs`
- id, rule_id, event_id nullable, status, attempt_count, started_at, completed_at nullable, error_message nullable

### `ai_conversations`
- id, user_id, title, created_at, updated_at

### `ai_messages`
- id, conversation_id, role, content, tool_name nullable, tool_result JSONB nullable, created_at

### `ai_tool_logs`
- id, user_id, conversation_id, tool_name, arguments JSONB, result_status, authorization_decision, created_at

## Notifications and audit
### `notifications`
- id, user_id, type, title, body, read_at nullable, created_at

### `email_logs`
- id, recipient, subject, template_code, adapter, status, provider_message_id nullable, error_message nullable, created_at

### `audit_logs`
- id, actor_user_id nullable, action, resource_type, resource_id, before_data JSONB nullable, after_data JSONB nullable, reason nullable, ip_address nullable, created_at

## Essential indexes and constraints
- Unique users.email and employees.employee_code.
- Unique attendance employee/date.
- Index employees.department_id, manager_id, employment_status.
- Index leave_requests.employee_id/status and date range.
- Index payroll_runs.period_start/period_end/status.
- Index domain_events.status/created_at and unique idempotency_key.
- Index automation_runs.rule_id/status.
- Apply row/resource authorization in services; indexes do not replace authorization.
