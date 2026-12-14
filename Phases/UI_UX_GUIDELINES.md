# UI and UX Guidelines

## Design direction
Use a clean, professional light enterprise interface as the initial default:
- White and very light neutral surfaces.
- Deep navy or charcoal text.
- Blue as the primary accent.
- Subtle borders and restrained shadows.
- Clear typography and compact information density.
- Consistent spacing and accessible contrast.
- Avoid excessive gradients, oversized cards, and decorative icons.

Provide responsive layouts for desktop, tablet, and mobile. A dark theme can be added later without changing the component architecture.

## Application shell
- Left sidebar navigation.
- Top bar with page title, search, notifications, profile menu.
- Main content area with breadcrumbs where useful.
- Consistent page actions and filters.

## Role-specific navigation
### Super Admin
Dashboard, Users & Roles, Organization, Automation, Audit Logs, Settings.

### HR Admin
Dashboard, Employees, Attendance, Leave, Payroll, Documents, Performance, Recruitment, Onboarding, Offboarding, Automation, Reports.

### Manager
Dashboard, My Team, Attendance, Leave Approvals, Performance Reviews.

### Employee / Intern
My Dashboard, My Profile, Attendance, Apply for Leave, Leave Balance, Payslips, My Documents, Notifications, AI Assistant.

## Core screen requirements
- Dashboard: relevant KPIs, pending actions, recent activity, upcoming events.
- Employee directory: searchable table with filters and profile detail.
- Employee profile: overview, employment, manager, documents, attendance, leave, payroll access according to permission.
- Leave: balance cards, request form, history, approval queue.
- Payroll: pay-period selector, calculation preview, employee breakdown, approval state, payslip status.
- Documents: template list, preview, draft/approval/issued states.
- Automation center: rules, trigger, status, run history, failure and retry details.
- AI assistant: chat, suggested prompts, clear confirmation panel for actions, tool execution status.

## Interaction standards
- Every screen needs loading, empty, error, and success states.
- Use confirmation dialogs for consequential actions.
- Show clear status labels such as Draft, Pending Approval, Approved, Issued, Failed.
- Do not show controls the user cannot use, but still enforce permissions on the backend.
- Avoid displaying sensitive salary or personal information in dashboard previews.
- Make tables sortable and paginated.
- Use accessible labels and keyboard-friendly controls.
