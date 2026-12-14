from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AccessRequest,
    AutomationRule,
    AutomationRun,
    ChecklistTemplate,
    ChecklistTemplateItem,
    DocumentTemplate,
    DomainEvent,
    Employee,
    EmployeeChecklist,
    EmployeeChecklistItem,
    EmployeeDocument,
    MockEmailLog,
    Notification,
    Role,
    User,
    user_roles,
)
from app.services import audit


def send_mock_email(db: Session, *, recipient_email: str, subject: str, body: str) -> MockEmailLog:
    row = MockEmailLog(recipient_email=recipient_email, subject=subject, body=body, status="sent")
    db.add(row)
    return row


def execute_mock_access_adapter(request: AccessRequest, employee: Employee) -> dict:
    return {
        "adapter": "mock_iam_v1",
        "action": request.action,
        "employee_code": employee.employee_code,
        "systems": request.systems,
        "status": "completed",
        "executed_at": datetime.now(timezone.utc).isoformat(),
    }


def notify_hr_admins(db: Session, *, notif_type: str, title: str, body: str) -> None:
    hr_users = db.scalars(
        select(User)
        .join(user_roles, User.id == user_roles.c.user_id)
        .join(Role, Role.id == user_roles.c.role_id)
        .where(Role.code.in_(["hr_admin", "super_admin"]), User.is_active.is_(True))
        .distinct()
    ).all()
    for hr_user in hr_users:
        db.add(Notification(user_id=hr_user.id, type=notif_type, title=title, body=body))


def _create_checklist_for_employee(db: Session, employee: Employee, process_type: str) -> EmployeeChecklist | None:
    existing = db.scalar(
        select(EmployeeChecklist).where(
            EmployeeChecklist.employee_id == employee.id,
            EmployeeChecklist.process_type == process_type,
        )
    )
    if existing is not None:
        return existing

    template = db.scalar(
        select(ChecklistTemplate).where(
            ChecklistTemplate.process_type == process_type,
            ChecklistTemplate.employment_type == employee.employment_type,
            ChecklistTemplate.is_active.is_(True),
        )
    )
    if template is None:
        template = db.scalar(
            select(ChecklistTemplate).where(
                ChecklistTemplate.process_type == process_type,
                ChecklistTemplate.employment_type == "all",
                ChecklistTemplate.is_active.is_(True),
            )
        )
    if template is None:
        return None

    checklist = EmployeeChecklist(employee_id=employee.id, process_type=process_type, status="in_progress")
    db.add(checklist)
    db.flush()
    items = db.scalars(select(ChecklistTemplateItem).where(ChecklistTemplateItem.template_id == template.id)).all()
    for item in items:
        db.add(
            EmployeeChecklistItem(
                checklist_id=checklist.id,
                template_item_id=item.id,
                title=item.title,
                status="pending",
            )
        )
    return checklist


def _draft_letter_if_missing(db: Session, employee: Employee, kind: str, title: str) -> None:
    existing = db.scalar(
        select(EmployeeDocument).where(
            EmployeeDocument.employee_id == employee.id,
            EmployeeDocument.title == title,
        )
    )
    if existing is not None:
        return
    template = db.scalar(select(DocumentTemplate).where(DocumentTemplate.kind == kind, DocumentTemplate.is_active.is_(True)))
    if template is None:
        return
    text = (
        template.body.replace("{{employee_name}}", f"{employee.first_name} {employee.last_name}")
        .replace("{{employee_code}}", employee.employee_code)
        .replace("{{date}}", datetime.now(timezone.utc).date().isoformat())
    )
    db.add(EmployeeDocument(employee_id=employee.id, template_id=template.id, title=title, body=text, status="draft"))


def _handle_onboarding(db: Session, event: DomainEvent, rule: AutomationRule) -> str:
    employee = db.get(Employee, UUID(event.aggregate_id))
    if employee is None:
        raise ValueError("Employee record not found for onboarding")

    checklist = _create_checklist_for_employee(db, employee, "onboarding")
    _draft_letter_if_missing(db, employee, "offer", "Offer letter")

    existing_req = db.scalar(
        select(AccessRequest).where(
            AccessRequest.employee_id == employee.id,
            AccessRequest.action == "provision",
        )
    )
    if existing_req is None:
        systems = rule.configuration.get("default_systems", ["email", "slack", "hrms"])
        db.add(AccessRequest(employee_id=employee.id, action="provision", systems=systems, status="pending"))

    send_mock_email(
        db,
        recipient_email=employee.work_email,
        subject=f"Welcome to Coderize Technologies, {employee.first_name}!",
        body=f"Hi {employee.first_name},\n\nYour onboarding checklist ({employee.employee_code}) has been initialized.",
    )
    notify_hr_admins(
        db,
        notif_type="onboarding.started",
        title=f"Onboarding started for {employee.first_name} {employee.last_name}",
        body=f"Offer letter draft and access provisioning request created for {employee.employee_code}.",
    )
    checklist_note = "checklist created" if checklist else "no checklist template"
    return f"Onboarding initialized for {employee.employee_code} ({checklist_note}, offer draft, access request, welcome email)."


def _handle_offboarding(db: Session, event: DomainEvent, rule: AutomationRule) -> str:
    employee = db.get(Employee, UUID(event.aggregate_id))
    if employee is None:
        raise ValueError("Employee record not found for offboarding")

    _create_checklist_for_employee(db, employee, "offboarding")
    _draft_letter_if_missing(db, employee, "experience", "Experience letter")

    existing_req = db.scalar(
        select(AccessRequest).where(
            AccessRequest.employee_id == employee.id,
            AccessRequest.action == "revoke",
        )
    )
    if existing_req is None:
        systems = rule.configuration.get("default_systems", ["email", "slack", "vpn", "hrms"])
        db.add(AccessRequest(employee_id=employee.id, action="revoke", systems=systems, status="pending"))

    notify_hr_admins(
        db,
        notif_type="offboarding.started",
        title=f"Offboarding initiated for {employee.first_name} {employee.last_name}",
        body=f"Exit checklist, experience letter draft, and access revocation request created for {employee.employee_code}.",
    )
    return f"Offboarding initialized for {employee.employee_code} (exit checklist, experience draft, revocation request)."


def _handle_internship_expiry(db: Session, event: DomainEvent, rule: AutomationRule) -> str:
    windows = rule.configuration.get("reminder_days", [14, 3])
    default_duration_days = int(rule.configuration.get("default_duration_days", 90))
    today = date.today()
    interns = db.scalars(
        select(Employee).where(Employee.employment_type == "intern", Employee.employment_status == "active")
    ).all()
    reminded = 0
    for intern in interns:
        end_date = intern.exit_date or (intern.joining_date + timedelta(days=default_duration_days))
        days_left = (end_date - today).days
        if days_left < 0:
            continue
        matched_window = next((w for w in sorted(windows) if days_left <= w), None)
        if matched_window is None:
            continue
        marker = f"internship.expiry:{intern.id}:{end_date.isoformat()}:w{matched_window}"
        if db.scalar(select(DomainEvent).where(DomainEvent.idempotency_key == marker)):
            continue
        db.add(
            DomainEvent(
                event_type="internship.reminder_sent",
                aggregate_type="employee",
                aggregate_id=str(intern.id),
                payload={"employee_code": intern.employee_code, "end_date": end_date.isoformat(), "window_days": matched_window},
                idempotency_key=marker,
                status="processed",
                processed_at=datetime.now(timezone.utc),
            )
        )
        notify_hr_admins(
            db,
            notif_type="internship.expiry",
            title=f"Internship ending soon: {intern.first_name} {intern.last_name}",
            body=f"{intern.employee_code} internship ends on {end_date.isoformat()} ({days_left} days remaining).",
        )
        if intern.manager_id:
            manager = db.get(Employee, intern.manager_id)
            if manager and manager.user_id:
                db.add(
                    Notification(
                        user_id=manager.user_id,
                        type="internship.expiry",
                        title=f"Intern {intern.first_name} {intern.last_name} ending soon",
                        body=f"Internship ends on {end_date.isoformat()}. Please prepare completion feedback.",
                    )
                )
        send_mock_email(
            db,
            recipient_email=intern.work_email,
            subject="Internship completion reminder",
            body=f"Hi {intern.first_name},\n\nYour internship is scheduled to conclude on {end_date.isoformat()}.",
        )
        reminded += 1
    return f"Checked {len(interns)} active interns; sent {reminded} new reminder(s)."


WORKFLOW_HANDLERS = {
    "employee.created": _handle_onboarding,
    "employee.offboarding_initiated": _handle_offboarding,
    "internship.expiry_check": _handle_internship_expiry,
}


def emit_event(
    db: Session,
    *,
    event_type: str,
    aggregate_type: str,
    aggregate_id: str,
    payload: dict,
    idempotency_key: str,
) -> tuple[DomainEvent, bool]:
    existing = db.scalar(select(DomainEvent).where(DomainEvent.idempotency_key == idempotency_key))
    if existing is not None:
        return existing, False
    event = DomainEvent(
        event_type=event_type,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        payload=payload,
        idempotency_key=idempotency_key,
        status="pending",
    )
    db.add(event)
    db.flush()
    return event, True


def _execute_rule_for_event(db: Session, rule: AutomationRule, event: DomainEvent, *, existing_run: AutomationRun | None = None, actor: User | None = None) -> AutomationRun:
    completed_run = db.scalar(
        select(AutomationRun).where(
            AutomationRun.rule_id == rule.id,
            AutomationRun.event_id == event.id,
            AutomationRun.status == "completed",
        )
    )
    if completed_run is not None:
        return completed_run

    run = existing_run
    if run is None:
        run = AutomationRun(rule_id=rule.id, event_id=event.id, status="running", attempt_count=1)
        db.add(run)
        db.flush()
    else:
        run.attempt_count += 1
        run.status = "running"
        run.error_message = None

    handler = WORKFLOW_HANDLERS.get(event.event_type)
    try:
        if handler is None:
            summary = f"No handler registered for {event.event_type}."
        elif event.payload.get("simulate_failure") and run.attempt_count == 1:
            raise RuntimeError("Simulated transient adapter failure")
        else:
            summary = handler(db, event, rule)
        run.status = "completed"
        run.completed_at = datetime.now(timezone.utc)
        run.summary = summary
        audit(db, action="automation.run_completed", resource_type="automation_run", actor=actor, resource_id=str(run.id))
    except Exception as exc:
        run.status = "failed"
        run.completed_at = datetime.now(timezone.utc)
        run.error_message = str(exc)[:500]
        audit(db, action="automation.run_failed", resource_type="automation_run", actor=actor, resource_id=str(run.id), outcome="failure", reason=run.error_message)
    return run


def process_event(db: Session, event_id: UUID, *, actor: User | None = None) -> list[AutomationRun]:
    event = db.get(DomainEvent, event_id)
    if event is None:
        return []
    rules = db.scalars(
        select(AutomationRule).where(
            AutomationRule.trigger_type == event.event_type,
            AutomationRule.is_enabled.is_(True),
        )
    ).all()
    runs = [_execute_rule_for_event(db, rule, event, actor=actor) for rule in rules]
    if all(r.status == "completed" for r in runs):
        event.status = "processed"
        event.processed_at = datetime.now(timezone.utc)
    else:
        event.status = "failed"
    db.flush()
    return runs


def retry_run(db: Session, run_id: UUID, *, actor: User | None = None) -> AutomationRun | None:
    run = db.get(AutomationRun, run_id)
    if run is None:
        return None
    if run.status == "completed":
        return run
    rule = db.get(AutomationRule, run.rule_id)
    event = db.get(DomainEvent, run.event_id) if run.event_id else None
    if rule is None or event is None:
        return run
    updated = _execute_rule_for_event(db, rule, event, existing_run=run, actor=actor)
    if updated.status == "completed":
        event.status = "processed"
        event.processed_at = datetime.now(timezone.utc)
    return updated
