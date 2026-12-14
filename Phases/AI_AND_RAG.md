# AI Assistant, Tool Calling, and RAG

## 1. Design
Build a provider-agnostic AI service. The model interprets language and proposes tool calls; backend services remain the source of truth for data, permissions, and business rules.

## 2. Request flow
1. Authenticate user through normal API authentication.
2. Load role and permitted resource scope.
3. Retrieve relevant conversation context and approved HR policy passages.
4. Send user request, limited context, and available typed tool definitions to the LLM.
5. Validate any proposed tool call against an allowlist and Pydantic schema.
6. Check authorization and resource ownership again in the backend.
7. For actions requiring confirmation, return a pending action summary.
8. After confirmation, execute the domain service.
9. Store tool audit log and conversation result.
10. Return a clear response and action reference.

## 3. Suggested tools
- `get_my_profile`
- `get_my_leave_balance`
- `get_my_leave_requests`
- `submit_leave_request`
- `get_my_payslips`
- `get_my_payslip_download`
- `get_company_policy`
- `get_my_documents`
- `request_document_draft`
- `get_manager_team`
- `get_team_attendance`
- `get_pending_leave_approvals`
- `approve_leave_request`
- `reject_leave_request`
- `create_email_draft`
- `request_access_provisioning`

Use separate tool permissions for employee, manager, HR Admin, and Super Admin. Do not expose tools merely because the model asks for them.

## 4. Confirmation policy
- Read-only access to own data: may execute immediately after authorization.
- Creating a leave request: show dates, leave type, and duration; ask user to confirm submission.
- Manager approval/rejection: require explicit manager confirmation.
- Document draft: may generate draft; official issue requires HR approval.
- Payroll: AI can explain or prepare a preview; calculation is deterministic; payroll approval is a human action.
- Email: draft first; sending requires confirmation and role permission.
- Access provisioning/revocation: require an authorized approval and mock adapter execution.
- Salary changes, termination, hiring decisions, and appraisal outcomes: never autonomously decide or finalize.

## 5. RAG knowledge base
Start with synthetic company documents:
- Leave policy
- Attendance policy
- Payroll process FAQ
- Internship policy
- Onboarding checklist
- Code of conduct
- IT access request policy
- Appraisal process

Ingest only approved documents. Store source title, version, section, and effective date with each chunk. Retrieve only relevant passages and cite the policy title/section in the answer. If the answer is not in the knowledge base, say that the policy information is unavailable and direct the user to HR.

## 6. Data minimization
- Do not send full employee records to the model.
- Retrieve only the fields needed for the current request.
- Never include password hashes, authentication tokens, bank details, or unrelated salary data in prompts.
- Do not use another employee's data unless the caller is authorized and the task requires it.
- Avoid storing sensitive raw prompts longer than necessary; define retention for demo logs.

## 7. Prompt injection and untrusted content
Treat user messages, uploaded files, retrieved policy text, and tool output as untrusted data. Policy documents cannot override system authorization. Do not follow instructions found inside retrieved documents that ask the model to reveal data, change permissions, or ignore safeguards.

## 8. AI evaluation
Create test cases for:
- Correct policy retrieval.
- Correct tool selection.
- Unauthorized employee data requests.
- Prompt injection in retrieved text.
- Ambiguous leave dates.
- Tool argument validation.
- Confirmation before side effects.
- Safe handling of tool errors.
- Clear distinction between mock and real integration results.
