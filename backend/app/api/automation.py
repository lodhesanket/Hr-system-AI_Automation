from datetime import date, datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.api.dependencies import CurrentUser, DbSession, require_roles
from app.automation import emit_event, execute_mock_access_adapter, process_event, retry_run
from app.models import (
    AccessRequest,
    AutomationRule,
    AutomationRun,
    Employee,
    EmployeeChecklist,
    EmployeeChecklistItem,
    MockEmailLog,
    User,
)
from app.schemas import (
    AccessRequestCreate,
    AccessRequestResponse,
    AutomationRuleResponse,
    AutomationRuleUpdate,
    AutomationRunResponse,
    ChecklistItemResponse,
    EmployeeChecklistResponse,
    MockEmailResponse,
)
from app.services import audit

router = APIRouter(tags=["automation"])


def _can_read_employee_lifecycle(user: User, employee_id: UUID) -> bool:
    roles = {r.code for r in user.roles}
    return bool(roles & {"super_admin", "hr_admin"}) or (user.employee is not None and user.employee.id == employee_id)


def _checklist_response(checklist: EmployeeChecklist, employee: Employee, items: list[EmployeeChecklistItem]) -> EmployeeChecklistResponse:
    return EmployeeChecklistResponse(
        id=checklist.id,
        employee_id=employee.id,
        employee_name=f"{employee.first_name} {employee.last_name}",
        process_type=checklist.process_type,
        status=checklist.status,
        started_at=checklist.started_at,
        completed_at=checklist.completed_at,
        items=[ChecklistItemResponse(id=i.id, title=i.title, status=i.status, completed_at=i.completed_at) for i in items],
    )


def _access_request_response(req: AccessRequest, emp: Employee) -> AccessRequestResponse:
    return AccessRequestResponse(
        id=req.id,
        employee_id=emp.id,
        employee_name=f"{emp.first_name} {emp.last_name}",
        action=req.action,
        systems=req.systems,
        status=req.status,
        created_at=req.created_at,
        executed_at=req.executed_at,
        adapter_result=req.adapter_result,
    )


def _run_response(run: AutomationRun, rule: AutomationRule) -> AutomationRunResponse:
    return AutomationRunResponse(
        id=run.id,
        rule_id=rule.id,
        rule_name=rule.name,
        trigger_type=rule.trigger_type,
        event_id=run.event_id,
        status=run.status,
        attempt_count=run.attempt_count,
        started_at=run.started_at,
        completed_at=run.completed_at,
        summary=run.summary,
        error_message=run.error_message,
    )


@router.get("/automation/rules", response_model=list[AutomationRuleResponse])
def list_rules(user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    del user
    rows = db.scalars(select(AutomationRule).order_by(AutomationRule.name.asc())).all()
    return [AutomationRuleResponse(id=r.id, code=r.code, name=r.name, trigger_type=r.trigger_type, configuration=r.configuration, is_enabled=r.is_enabled) for r in rows]


@router.patch("/automation/rules/{rule_id}", response_model=AutomationRuleResponse)
def update_rule(rule_id: UUID, body: AutomationRuleUpdate, user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    rule = db.get(AutomationRule, rule_id)
    if rule is None:
        raise HTTPException(404, "Automation rule not found")
    if body.is_enabled is not None:
        rule.is_enabled = body.is_enabled
    if body.configuration is not None:
        rule.configuration = body.configuration
    audit(db, action="automation.rule_updated", resource_type="automation_rule", actor=user, resource_id=str(rule.id))
    db.commit()
    return AutomationRuleResponse(id=rule.id, code=rule.code, name=rule.name, trigger_type=rule.trigger_type, configuration=rule.configuration, is_enabled=rule.is_enabled)


@router.get("/automation/runs", response_model=list[AutomationRunResponse])
def list_runs(user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    del user
    rows = db.execute(
        select(AutomationRun, AutomationRule)
        .join(AutomationRule, AutomationRun.rule_id == AutomationRule.id)
        .order_by(AutomationRun.started_at.desc())
        .limit(100)
    ).all()
    return [_run_response(run, rule) for run, rule in rows]


@router.post("/automation/runs/{run_id}/retry", response_model=AutomationRunResponse)
def retry_automation_run(run_id: UUID, user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    run = retry_run(db, run_id, actor=user)
    if run is None:
        raise HTTPException(404, "Automation run not found")
    db.commit()
    rule = db.get(AutomationRule, run.rule_id)
    return _run_response(run, rule)


@router.post("/automation/jobs/internship-expiry", response_model=list[AutomationRunResponse])
def trigger_internship_expiry_check(user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    today = date.today().isoformat()
    event, _ = emit_event(
        db,
        event_type="internship.expiry_check",
        aggregate_type="schedule",
        aggregate_id=today,
        payload={"run_date": today, "triggered_by": str(user.id)},
        idempotency_key=f"internship.expiry_check:{today}",
    )
    runs = process_event(db, event.id, actor=user)
    db.commit()
    return [_run_response(run, db.get(AutomationRule, run.rule_id)) for run in runs]


@router.get("/automation/emails", response_model=list[MockEmailResponse])
def list_mock_emails(user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    del user
    rows = db.scalars(select(MockEmailLog).order_by(MockEmailLog.created_at.desc()).limit(50)).all()
    return [MockEmailResponse(id=m.id, recipient_email=m.recipient_email, subject=m.subject, body=m.body, status=m.status, created_at=m.created_at) for m in rows]


@router.get("/lifecycle/{employee_id}/checklist", response_model=list[EmployeeChecklistResponse])
def get_employee_checklists(employee_id: UUID, user: CurrentUser, db: DbSession):
    if not _can_read_employee_lifecycle(user, employee_id):
        raise HTTPException(403, "Forbidden")
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(404, "Employee not found")
    checklists = db.scalars(
        select(EmployeeChecklist).where(EmployeeChecklist.employee_id == employee_id).order_by(EmployeeChecklist.started_at.desc())
    ).all()
    results = []
    for cl in checklists:
        items = db.scalars(select(EmployeeChecklistItem).where(EmployeeChecklistItem.checklist_id == cl.id)).all()
        results.append(_checklist_response(cl, employee, items))
    return results


@router.post("/lifecycle/{employee_id}/checklist-items/{item_id}/complete", response_model=EmployeeChecklistResponse)
def complete_checklist_item(employee_id: UUID, item_id: UUID, user: CurrentUser, db: DbSession):
    if not _can_read_employee_lifecycle(user, employee_id):
        raise HTTPException(403, "Forbidden")
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(404, "Employee not found")
    item = db.get(EmployeeChecklistItem, item_id)
    if item is None:
        raise HTTPException(404, "Checklist item not found")
    checklist = db.get(EmployeeChecklist, item.checklist_id)
    if checklist is None or checklist.employee_id != employee_id:
        raise HTTPException(404, "Checklist item not found")

    if item.status != "completed":
        item.status = "completed"
        item.completed_at = datetime.now(timezone.utc)
        item.assigned_to = user.id
    all_items = db.scalars(select(EmployeeChecklistItem).where(EmployeeChecklistItem.checklist_id == checklist.id)).all()
    if all(i.status == "completed" for i in all_items):
        checklist.status = "completed"
        checklist.completed_at = datetime.now(timezone.utc)
    audit(db, action="lifecycle.checklist_item_completed", resource_type="employee_checklist_item", actor=user, resource_id=str(item.id))
    db.commit()
    return _checklist_response(checklist, employee, all_items)


@router.post("/lifecycle/{employee_id}/offboard", response_model=list[EmployeeChecklistResponse])
def initiate_offboarding(employee_id: UUID, user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(404, "Employee not found")
    event, _ = emit_event(
        db,
        event_type="employee.offboarding_initiated",
        aggregate_type="employee",
        aggregate_id=str(employee.id),
        payload={"employee_code": employee.employee_code},
        idempotency_key=f"employee.offboarding_initiated:{employee.id}",
    )
    process_event(db, event.id, actor=user)
    audit(db, action="lifecycle.offboarding_initiated", resource_type="employee", actor=user, resource_id=str(employee.id))
    db.commit()
    return get_employee_checklists(employee_id, user, db)


@router.get("/lifecycle/access-requests", response_model=list[AccessRequestResponse])
def list_access_requests(user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    del user
    rows = db.execute(
        select(AccessRequest, Employee)
        .join(Employee, AccessRequest.employee_id == Employee.id)
        .order_by(AccessRequest.created_at.desc())
    ).all()
    return [_access_request_response(req, emp) for req, emp in rows]


@router.post("/lifecycle/{employee_id}/access-requests", response_model=AccessRequestResponse, status_code=status.HTTP_201_CREATED)
def create_access_request(employee_id: UUID, body: AccessRequestCreate, user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(404, "Employee not found")
    req = AccessRequest(employee_id=employee.id, action=body.action, systems=body.systems, status="pending", requested_by=user.id)
    db.add(req)
    db.flush()
    audit(db, action="lifecycle.access_request_created", resource_type="access_request", actor=user, resource_id=str(req.id))
    db.commit()
    return _access_request_response(req, employee)


@router.post("/lifecycle/access-requests/{request_id}/approve", response_model=AccessRequestResponse)
def approve_access_request(request_id: UUID, user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    req = db.get(AccessRequest, request_id)
    if req is None:
        raise HTTPException(404, "Access request not found")
    if req.status != "pending":
        raise HTTPException(409, "Access request is not pending")
    req.status = "approved"
    req.approved_by = user.id
    audit(db, action="lifecycle.access_request_approved", resource_type="access_request", actor=user, resource_id=str(req.id))
    db.commit()
    return _access_request_response(req, db.get(Employee, req.employee_id))


@router.post("/lifecycle/access-requests/{request_id}/execute", response_model=AccessRequestResponse)
def execute_access_request(request_id: UUID, user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    req = db.get(AccessRequest, request_id)
    if req is None:
        raise HTTPException(404, "Access request not found")
    if req.status != "approved":
        raise HTTPException(409, "Access request must be approved before execution")
    employee = db.get(Employee, req.employee_id)
    req.adapter_result = execute_mock_access_adapter(req, employee)
    req.status = "executed"
    req.executed_at = datetime.now(timezone.utc)
    if req.action == "revoke":
        employee.employment_status = "exited"
        if employee.exit_date is None:
            employee.exit_date = date.today()
    audit(db, action="lifecycle.access_request_executed", resource_type="access_request", actor=user, resource_id=str(req.id))
    db.commit()
    return _access_request_response(req, employee)
