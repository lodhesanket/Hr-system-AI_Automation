from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, DbSession, require_roles
from app.models import (
    Company,
    Employee,
    LeaveApproval,
    LeaveBalance,
    LeaveRequest,
    LeaveTransaction,
    LeaveType,
    Notification,
    User,
)
from app.schemas import (
    LeaveBalanceResponse,
    LeaveDecision,
    LeaveRequestCreate,
    LeaveRequestResponse,
    LeaveTypeCreate,
    LeaveTypeResponse,
)
from app.services import audit

router = APIRouter(prefix="/leave", tags=["leave"])


def company_today(db: Session) -> date:
    company = db.scalar(select(Company).order_by(Company.name).limit(1))
    timezone_name = company.timezone if company else "Asia/Kolkata"
    return datetime.now(timezone.utc).astimezone(ZoneInfo(timezone_name)).date()


def get_or_create_balance(
    db: Session,
    employee_id: UUID,
    leave_type: LeaveType,
    year: int,
) -> LeaveBalance:
    balance = db.scalar(
        select(LeaveBalance)
        .where(
            LeaveBalance.employee_id == employee_id,
            LeaveBalance.leave_type_id == leave_type.id,
            LeaveBalance.period_year == year,
        )
        .with_for_update()
    )
    if balance is None:
        entitlement = Decimal(leave_type.annual_entitlement)
        balance = LeaveBalance(
            employee_id=employee_id,
            leave_type_id=leave_type.id,
            period_year=year,
            opening_balance=Decimal(0),
            accrued=entitlement,
            used=Decimal(0),
            pending=Decimal(0),
            available=entitlement,
        )
        db.add(balance)
        db.flush()
    return balance


def make_request_response(
    db: Session,
    leave_request: LeaveRequest,
    employee: Employee,
    leave_type: LeaveType,
) -> LeaveRequestResponse:
    approval = db.scalar(
        select(LeaveApproval).where(LeaveApproval.leave_request_id == leave_request.id)
    )
    return LeaveRequestResponse(
        id=leave_request.id,
        employee_id=employee.id,
        employee_name=f"{employee.first_name} {employee.last_name}",
        leave_type_id=leave_type.id,
        leave_type=leave_type.name,
        start_date=leave_request.start_date,
        end_date=leave_request.end_date,
        total_days=leave_request.total_days,
        reason=leave_request.reason,
        status=leave_request.status,
        submitted_at=leave_request.submitted_at,
        manager_comments=approval.comments if approval else None,
    )


def notify_user(
    db: Session,
    user_id: UUID | None,
    *,
    type: str,
    title: str,
    body: str,
) -> None:
    if user_id is not None:
        db.add(Notification(user_id=user_id, type=type, title=title, body=body))


def load_leave_request(db: Session, request_id: UUID) -> tuple[LeaveRequest, Employee, LeaveType]:
    result = db.execute(
        select(LeaveRequest, Employee, LeaveType)
        .join(Employee, Employee.id == LeaveRequest.employee_id)
        .join(LeaveType, LeaveType.id == LeaveRequest.leave_type_id)
        .where(LeaveRequest.id == request_id)
        .with_for_update()
    ).first()
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")
    return result


def can_view_request(user: User, employee: Employee) -> bool:
    roles = {role.code for role in user.roles}
    return (
        bool(roles.intersection({"super_admin", "hr_admin"}))
        or (user.employee is not None and employee.id == user.employee.id)
        or (
            "manager" in roles
            and user.employee is not None
            and employee.manager_id == user.employee.id
        )
    )


@router.get("/types", response_model=list[LeaveTypeResponse])
def leave_types(user: CurrentUser, db: DbSession) -> list[LeaveTypeResponse]:
    del user
    rows = db.scalars(
        select(LeaveType).where(LeaveType.is_active.is_(True)).order_by(LeaveType.name)
    ).all()
    return [LeaveTypeResponse.model_validate(row) for row in rows]


@router.post("/types", response_model=LeaveTypeResponse, status_code=status.HTTP_201_CREATED)
def create_leave_type(
    body: LeaveTypeCreate,
    user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))],
    db: DbSession,
) -> LeaveTypeResponse:
    if db.scalar(
        select(LeaveType).where(
            (LeaveType.code == body.code) | (LeaveType.name == body.name.strip())
        )
    ):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Leave type code or name already exists")
    leave_type = LeaveType(
        code=body.code,
        name=body.name.strip(),
        annual_entitlement=body.annual_entitlement,
        carry_forward_allowed=body.carry_forward_allowed,
        requires_document=body.requires_document,
        is_active=True,
    )
    db.add(leave_type)
    db.flush()
    audit(db, action="leave.type_created", resource_type="leave_type", actor=user, resource_id=str(leave_type.id))
    db.commit()
    return LeaveTypeResponse.model_validate(leave_type)


@router.get("/balance/me", response_model=list[LeaveBalanceResponse])
def my_leave_balance(
    user: CurrentUser,
    db: DbSession,
    year: int | None = Query(default=None, ge=2000, le=2200),
) -> list[LeaveBalanceResponse]:
    if user.employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No employee record is linked to this user")
    period_year = year or company_today(db).year
    rows = db.execute(
        select(LeaveBalance, LeaveType)
        .join(LeaveType, LeaveType.id == LeaveBalance.leave_type_id)
        .where(
            LeaveBalance.employee_id == user.employee.id,
            LeaveBalance.period_year == period_year,
            LeaveType.is_active.is_(True),
        )
        .order_by(LeaveType.name)
    ).all()
    return [
        LeaveBalanceResponse(
            leave_type_id=leave_type.id,
            code=leave_type.code,
            name=leave_type.name,
            period_year=balance.period_year,
            opening_balance=balance.opening_balance,
            accrued=balance.accrued,
            used=balance.used,
            pending=balance.pending,
            available=balance.available,
        )
        for balance, leave_type in rows
    ]


@router.post("/requests", response_model=LeaveRequestResponse, status_code=status.HTTP_201_CREATED)
def submit_leave_request(
    body: LeaveRequestCreate,
    user: CurrentUser,
    db: DbSession,
) -> LeaveRequestResponse:
    if user.employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No employee record is linked to this user")
    employee = db.scalar(
        select(Employee).where(Employee.id == user.employee.id).with_for_update()
    )
    if employee is None or employee.employment_status != "active":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Only active employees may request leave")
    if employee.manager_id is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A manager must be assigned before requesting leave")
    if body.start_date < company_today(db):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Leave cannot start in the past")
    leave_type = db.scalar(
        select(LeaveType).where(LeaveType.id == body.leave_type_id, LeaveType.is_active.is_(True))
    )
    if leave_type is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave type not found")
    overlap = db.scalar(
        select(LeaveRequest.id).where(
            LeaveRequest.employee_id == employee.id,
            LeaveRequest.status.in_(("pending", "approved")),
            LeaveRequest.start_date <= body.end_date,
            LeaveRequest.end_date >= body.start_date,
        )
    )
    if overlap is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Leave dates overlap another pending or approved request")
    total_days = Decimal((body.end_date - body.start_date).days + 1)
    balance = get_or_create_balance(db, employee.id, leave_type, body.start_date.year)
    if balance.available < total_days:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Insufficient available leave balance")
    balance.pending += total_days
    balance.available -= total_days
    leave_request = LeaveRequest(
        employee_id=employee.id,
        leave_type_id=leave_type.id,
        start_date=body.start_date,
        end_date=body.end_date,
        total_days=total_days,
        reason=body.reason.strip(),
        status="pending",
    )
    db.add(leave_request)
    db.flush()
    manager = db.get(Employee, employee.manager_id)
    notify_user(
        db,
        manager.user_id if manager else None,
        type="leave_request",
        title="Leave request needs review",
        body=f"{employee.first_name} {employee.last_name} requested {total_days} day(s) of {leave_type.name}.",
    )
    audit(db, action="leave.requested", resource_type="leave_request", actor=user, resource_id=str(leave_request.id))
    db.commit()
    return make_request_response(db, leave_request, employee, leave_type)


@router.get("/requests/me", response_model=list[LeaveRequestResponse])
def my_leave_requests(user: CurrentUser, db: DbSession) -> list[LeaveRequestResponse]:
    if user.employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No employee record is linked to this user")
    rows = db.execute(
        select(LeaveRequest, Employee, LeaveType)
        .join(Employee, Employee.id == LeaveRequest.employee_id)
        .join(LeaveType, LeaveType.id == LeaveRequest.leave_type_id)
        .where(LeaveRequest.employee_id == user.employee.id)
        .order_by(LeaveRequest.submitted_at.desc())
    ).all()
    return [make_request_response(db, request, employee, leave_type) for request, employee, leave_type in rows]


@router.get("/requests/{request_id}", response_model=LeaveRequestResponse)
def get_leave_request(
    request_id: UUID,
    user: CurrentUser,
    db: DbSession,
) -> LeaveRequestResponse:
    leave_request, employee, leave_type = load_leave_request(db, request_id)
    if not can_view_request(user, employee):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")
    return make_request_response(db, leave_request, employee, leave_type)


@router.post("/requests/{request_id}/cancel", response_model=LeaveRequestResponse)
def cancel_leave_request(
    request_id: UUID,
    user: CurrentUser,
    db: DbSession,
) -> LeaveRequestResponse:
    leave_request, employee, leave_type = load_leave_request(db, request_id)
    if user.employee is None or employee.id != user.employee.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")
    if leave_request.status not in {"pending", "approved"}:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Only pending or approved leave requests can be cancelled")
    if leave_request.status == "approved" and leave_request.start_date < company_today(db):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Approved leave cannot be cancelled after it starts")
    balance = db.scalar(
        select(LeaveBalance)
        .where(
            LeaveBalance.employee_id == employee.id,
            LeaveBalance.leave_type_id == leave_type.id,
            LeaveBalance.period_year == leave_request.start_date.year,
        )
        .with_for_update()
    )
    if balance is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Leave balance is unavailable")
    days = Decimal(leave_request.total_days)
    if leave_request.status == "pending":
        balance.pending -= days
        balance.available += days
    else:
        balance.used -= days
        balance.available += days
        db.add(
            LeaveTransaction(
                employee_id=employee.id,
                leave_type_id=leave_type.id,
                leave_request_id=leave_request.id,
                transaction_type="approved_leave_cancelled",
                days=-days,
                balance_after=balance.available,
            )
        )
    leave_request.status = "cancelled"
    leave_request.cancelled_at = datetime.now(timezone.utc)
    manager = db.get(Employee, employee.manager_id) if employee.manager_id else None
    notify_user(
        db,
        manager.user_id if manager else None,
        type="leave_cancelled",
        title="Leave request cancelled",
        body=f"{employee.first_name} {employee.last_name} cancelled the {leave_type.name} request for {leave_request.start_date} to {leave_request.end_date}.",
    )
    audit(db, action="leave.cancelled", resource_type="leave_request", actor=user, resource_id=str(leave_request.id))
    db.commit()
    return make_request_response(db, leave_request, employee, leave_type)


@router.get("/approvals/pending", response_model=list[LeaveRequestResponse])
def pending_leave_approvals(
    user: Annotated[User, Depends(require_roles("manager"))],
    db: DbSession,
) -> list[LeaveRequestResponse]:
    if user.employee is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Manager must have a linked employee record")
    rows = db.execute(
        select(LeaveRequest, Employee, LeaveType)
        .join(Employee, Employee.id == LeaveRequest.employee_id)
        .join(LeaveType, LeaveType.id == LeaveRequest.leave_type_id)
        .where(
            Employee.manager_id == user.employee.id,
            LeaveRequest.status == "pending",
        )
        .order_by(LeaveRequest.submitted_at)
    ).all()
    return [make_request_response(db, request, employee, leave_type) for request, employee, leave_type in rows]


def decide_leave(
    request_id: UUID,
    body: LeaveDecision,
    user: User,
    db: Session,
    *,
    decision: str,
) -> LeaveRequestResponse:
    if user.employee is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Manager must have a linked employee record")
    leave_request, employee, leave_type = load_leave_request(db, request_id)
    if employee.manager_id != user.employee.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")
    if leave_request.status != "pending":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Leave request has already been decided")
    if decision == "rejected" and (body.comments is None or len(body.comments.strip()) < 5):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="A rejection reason of at least five characters is required")
    balance = db.scalar(
        select(LeaveBalance)
        .where(
            LeaveBalance.employee_id == employee.id,
            LeaveBalance.leave_type_id == leave_type.id,
            LeaveBalance.period_year == leave_request.start_date.year,
        )
        .with_for_update()
    )
    if balance is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Leave balance is unavailable")
    days = Decimal(leave_request.total_days)
    balance.pending -= days
    if decision == "approved":
        balance.used += days
        db.add(
            LeaveTransaction(
                employee_id=employee.id,
                leave_type_id=leave_type.id,
                leave_request_id=leave_request.id,
                transaction_type="approved_usage",
                days=days,
                balance_after=balance.available,
            )
        )
    else:
        db.add(
            LeaveTransaction(
                employee_id=employee.id,
                leave_type_id=leave_type.id,
                leave_request_id=leave_request.id,
                transaction_type="rejected_release",
                days=-days,
                balance_after=balance.available + days,
            )
        )
    balance.available = balance.opening_balance + balance.accrued - balance.used - balance.pending
    leave_request.status = decision
    db.add(
        LeaveApproval(
            leave_request_id=leave_request.id,
            approver_user_id=user.id,
            decision=decision,
            comments=body.comments.strip() if body.comments else None,
            decided_at=datetime.now(timezone.utc),
        )
    )
    notify_user(
        db,
        employee.user_id,
        type=f"leave_{decision}",
        title=f"Leave request {decision}",
        body=f"Your {leave_type.name} request for {leave_request.start_date} to {leave_request.end_date} was {decision}.",
    )
    audit(
        db,
        action=f"leave.{decision}",
        resource_type="leave_request",
        actor=user,
        resource_id=str(leave_request.id),
        reason=body.comments,
    )
    db.commit()
    return make_request_response(db, leave_request, employee, leave_type)


@router.post("/requests/{request_id}/approve", response_model=LeaveRequestResponse)
def approve_leave_request(
    request_id: UUID,
    body: LeaveDecision,
    user: Annotated[User, Depends(require_roles("manager"))],
    db: DbSession,
) -> LeaveRequestResponse:
    return decide_leave(request_id, body, user, db, decision="approved")


@router.post("/requests/{request_id}/reject", response_model=LeaveRequestResponse)
def reject_leave_request(
    request_id: UUID,
    body: LeaveDecision,
    user: Annotated[User, Depends(require_roles("manager"))],
    db: DbSession,
) -> LeaveRequestResponse:
    return decide_leave(request_id, body, user, db, decision="rejected")

