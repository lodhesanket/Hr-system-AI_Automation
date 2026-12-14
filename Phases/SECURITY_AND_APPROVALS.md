# Security, Privacy, and Approval Rules

## 1. Authentication
- Hash passwords with a modern password hashing algorithm such as Argon2id.
- Use short-lived access tokens and secure refresh-token handling.
- Never log passwords, tokens, or secrets.
- Provide account activation and password reset flows suitable for a demo.

## 2. Authorization
- Enforce role-based permissions in FastAPI.
- Also enforce resource ownership and manager-team scope.
- Employees can access only their own profile, leave, attendance, payslips, and documents.
- Managers can access only their assigned team and authorized approval tasks.
- HR Admin has HR operational permissions, but sensitive administrative actions should still be audited.
- Super Admin manages configuration and access.
- Never rely on Angular route guards or hidden buttons as the security control.

## 3. Approval matrix
| Action | Policy |
|---|---|
| View own leave balance | Automatic after authentication |
| View own payslip | Automatic after authorization |
| Submit leave request | User confirmation |
| Approve/reject team leave | Manager confirmation and scope check |
| Generate document draft | Automatic for authorized user |
| Issue official letter | HR approval |
| Calculate payroll preview | Automatic deterministic calculation |
| Approve/finalize payroll | Authorized HR approval |
| Send bulk email | HR confirmation and authorization |
| Provision access | Authorized approval; mock adapter |
| Revoke access | Authorized approval; mock adapter |
| Change salary | Authorized approval and audit |
| Terminate employment | Human decision and approved workflow |
| Appraisal outcome | Human decision and approval |

## 4. Audit requirements
Record actor, action, resource, timestamp, outcome, and relevant before/after changes for:
- Role and permission changes.
- Employee record changes.
- Salary changes.
- Payroll calculation and approval.
- Leave decisions and balance transactions.
- Document approval and issue.
- Access provisioning/revocation.
- Offboarding.
- AI tool execution and authorization decisions.

Avoid copying unnecessary personal or financial data into logs.

## 5. Payroll safeguards
- Use Decimal and NUMERIC.
- Keep salary structures effective-dated.
- Store a calculation snapshot for each payroll item.
- Prevent editing an approved payroll run; use a controlled correction process.
- Never claim a bank transfer has occurred. The dummy project only calculates and publishes payslips.

## 6. File security
- Store generated documents outside public web roots.
- Use authorized download endpoints or short-lived signed URLs.
- Validate file type and size for uploads.
- Do not trust filenames or MIME types supplied by a browser.
- Do not expose storage keys directly.

## 7. Demo environment
- Use synthetic data only.
- Use mock email and mock identity adapters by default.
- Clearly mark generated letters and payslips as DEMO where appropriate.
- Do not send real external emails unless a developer explicitly configures and tests a provider.
- Do not store real bank account details.
