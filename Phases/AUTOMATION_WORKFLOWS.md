# Automation Workflows

## Principles
- Trigger automation from persisted domain events or scheduled jobs.
- Use idempotency keys to prevent duplicate side effects.
- Persist every run and outcome.
- Retry transient failures with bounded backoff.
- Do not silently retry non-idempotent external actions.
- Use mock email and access adapters by default.
- Require approvals for sensitive operations.

## Workflow 1: New employee onboarding
Trigger: `employee.created`
1. Generate employee code if not already generated.
2. Create onboarding checklist based on employment type.
3. Prepare appointment/offer letter draft.
4. Notify HR that the draft requires review.
5. After HR approval, issue the letter.
6. Create access provisioning request.
7. After approval, execute mock provisioning adapter.
8. Send welcome email through mock email adapter.
9. Record all results and failures.

## Workflow 2: Leave request
Trigger: `leave.requested`
1. Validate request and balance in the leave service.
2. Create approval task for the employee's manager.
3. Notify manager.
On `leave.approved`:
4. Update leave balance in a transaction.
5. Create leave transaction record.
6. Notify employee.
7. Update attendance/calendar view.
On `leave.rejected`:
8. Notify employee with manager's recorded reason.

## Workflow 3: Monthly payroll
Trigger: scheduled payroll period close or HR action.
1. Collect eligible employees and approved attendance/leave inputs.
2. Calculate payroll with deterministic Decimal-based service.
3. Create payroll preview.
4. HR reviews and submits for approval.
5. Authorized approver approves payroll run.
6. Generate payslip PDFs.
7. Publish payslips to employee self-service.
8. Notify each employee using mock email adapter.
9. Record run summary and audit details.

## Workflow 4: Internship expiry
Trigger: scheduled daily check.
1. Find active internships ending within configured reminder windows, for example 14 days and 3 days.
2. Avoid sending duplicate reminders for the same intern and reminder window.
3. Notify HR and assigned manager.
4. Create a completion checklist.
5. Manager submits feedback.
6. HR approves completion.
7. Generate internship completion certificate draft.
8. HR approves and issues certificate.

## Workflow 5: Appraisal
Trigger: appraisal cycle start or configured schedule.
1. Notify employees and managers.
2. Collect self-review and manager feedback.
3. AI may summarize text feedback.
4. Manager and HR review all summaries.
5. Authorized approver records final outcome.
6. Prepare appraisal letter draft.
7. HR approves and issues letter.

## Workflow 6: Offboarding
Trigger: authorized employee exit initiation.
1. Create exit checklist.
2. Collect asset and handover status.
3. Prepare final document drafts.
4. Create access revocation request.
5. Require authorized approval.
6. Execute mock revocation adapter.
7. Mark employee inactive only after required workflow checks.
8. Record audit trail and notifications.

## Workflow 7: Scheduled reminders
- Upcoming joining date.
- Missing onboarding documents.
- Internship expiry.
- Pending leave approvals.
- Upcoming appraisal deadlines.
- Payroll preparation deadline.
- Work anniversaries and birthdays, if enabled by company policy.

## Workflow observability
Each automation run should show:
- Workflow name and trigger.
- Related employee/resource.
- Started and completed timestamps.
- Current status.
- Attempt count.
- Result summary.
- Error details safe for HR/Admin.
- Retry action, if retry is safe and authorized.
