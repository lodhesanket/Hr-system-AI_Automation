import calendar
from datetime import date, datetime, timezone
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, DbSession, require_roles
from app.models import AttendanceRecord, Company, Employee, User
from app.schemas import AttendanceActionResponse, AttendanceCorrection, AttendanceMonthResponse
from app.services import audit

router = APIRouter(prefix="/attendance", tags=["attendance"])


def local_now(db: Session) -> datetime:
    company = db.scalar(select(Company).order_by(Company.name).limit(1))
    timezone_name = company.timezone if company else "Asia/Kolkata"
    return datetime.now(timezone.utc).astimezone(ZoneInfo(timezone_name))


def month_window(year: int, month: int) -> tuple[date, date]:
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def action_response(record: AttendanceRecord) -> AttendanceActionResponse:
    return AttendanceActionResponse(
        id=record.id,
        work_date=record.work_date,
        check_in_at=record.check_in_at,
        check_out_at=record.check_out_at,
        total_minutes=record.total_minutes,
        status=record.status,
    )


def month_data(db: Session, employee_id: UUID, year: int, month: int) -> AttendanceMonthResponse:
    start, end = month_window(year, month)
    records = db.scalars(
        select(AttendanceRecord)
        .where(
            AttendanceRecord.employee_id == employee_id,
            AttendanceRecord.work_date.between(start, end),
        )
        .order_by(AttendanceRecord.work_date)
    ).all()
    return AttendanceMonthResponse(
        year=year,
        month=month,
        total_minutes=sum(record.total_minutes for record in records),
        present_days=sum(record.status in {"present", "half_day"} for record in records),
        records=[action_response(record) for record in records],
    )


@router.post("/check-in", response_model=AttendanceActionResponse, status_code=status.HTTP_201_CREATED)
def check_in(
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> AttendanceActionResponse:
    if user.employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No employee record is linked to this user")
    now = datetime.now(timezone.utc)
    work_date = local_now(db).date()
    record = db.scalar(
        select(AttendanceRecord)
        .where(
            AttendanceRecord.employee_id == user.employee.id,
            AttendanceRecord.work_date == work_date,
        )
        .with_for_update()
    )
    if record is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Attendance has already been started for today")
    record = AttendanceRecord(
        employee_id=user.employee.id,
        work_date=work_date,
        check_in_at=now,
        status="present",
        source="self_service",
    )
    db.add(record)
    db.flush()
    audit(
        db,
        action="attendance.checked_in",
        resource_type="attendance",
        actor=user,
        resource_id=str(record.id),
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return action_response(record)


@router.post("/check-out", response_model=AttendanceActionResponse)
def check_out(
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> AttendanceActionResponse:
    if user.employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No employee record is linked to this user")
    work_date = local_now(db).date()
    record = db.scalar(
        select(AttendanceRecord)
        .where(
            AttendanceRecord.employee_id == user.employee.id,
            AttendanceRecord.work_date == work_date,
        )
        .with_for_update()
    )
    if record is None or record.check_in_at is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Check in before checking out")
    if record.check_out_at is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Attendance has already been checked out")
    now = datetime.now(timezone.utc)
    check_in_at = record.check_in_at
    if check_in_at.tzinfo is None:
        check_in_at = check_in_at.replace(tzinfo=timezone.utc)
    total_minutes = int((now - check_in_at).total_seconds() // 60)
    if total_minutes <= 0:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Check-out time must be after check-in")
    record.check_out_at = now
    record.total_minutes = total_minutes
    audit(
        db,
        action="attendance.checked_out",
        resource_type="attendance",
        actor=user,
        resource_id=str(record.id),
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return action_response(record)


@router.get("/me", response_model=AttendanceMonthResponse)
def my_attendance(
    user: CurrentUser,
    db: DbSession,
    year: int | None = Query(default=None, ge=2000, le=2200),
    month: int | None = Query(default=None, ge=1, le=12),
) -> AttendanceMonthResponse:
    if user.employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No employee record is linked to this user")
    current = local_now(db)
    return month_data(db, user.employee.id, year or current.year, month or current.month)


@router.get("/team")
def team_attendance(
    user: Annotated[User, Depends(require_roles("manager"))],
    db: DbSession,
    year: int | None = Query(default=None, ge=2000, le=2200),
    month: int | None = Query(default=None, ge=1, le=12),
) -> list[dict]:
    if user.employee is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Manager must have a linked employee record")
    current = local_now(db)
    selected_year, selected_month = year or current.year, month or current.month
    start, end = month_window(selected_year, selected_month)
    rows = db.execute(
        select(AttendanceRecord, Employee)
        .join(Employee, Employee.id == AttendanceRecord.employee_id)
        .where(
            Employee.manager_id == user.employee.id,
            AttendanceRecord.work_date.between(start, end),
        )
        .order_by(AttendanceRecord.work_date.desc(), Employee.employee_code)
    ).all()
    return [
        {
            "id": str(record.id),
            "employee_id": str(employee.id),
            "employee_code": employee.employee_code,
            "employee_name": f"{employee.first_name} {employee.last_name}",
            "work_date": record.work_date.isoformat(),
            "check_in_at": record.check_in_at.isoformat() if record.check_in_at else None,
            "check_out_at": record.check_out_at.isoformat() if record.check_out_at else None,
            "total_minutes": record.total_minutes,
            "status": record.status,
        }
        for record, employee in rows
    ]


@router.get("/reports")
def attendance_reports(
    user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))],
    db: DbSession,
    year: int | None = Query(default=None, ge=2000, le=2200),
    month: int | None = Query(default=None, ge=1, le=12),
) -> list[dict]:
    current = local_now(db)
    selected_year, selected_month = year or current.year, month or current.month
    start, end = month_window(selected_year, selected_month)
    rows = db.execute(
        select(AttendanceRecord, Employee)
        .join(Employee, Employee.id == AttendanceRecord.employee_id)
        .where(AttendanceRecord.work_date.between(start, end))
        .order_by(AttendanceRecord.work_date.desc(), Employee.employee_code)
        .limit(1000)
    ).all()
    return [
        {
            "id": str(record.id),
            "employee_id": str(employee.id),
            "employee_code": employee.employee_code,
            "employee_name": f"{employee.first_name} {employee.last_name}",
            "work_date": record.work_date.isoformat(),
            "total_minutes": record.total_minutes,
            "status": record.status,
        }
        for record, employee in rows
    ]


@router.post("/{record_id}/correction", response_model=AttendanceActionResponse)
def correct_attendance(
    record_id: UUID,
    body: AttendanceCorrection,
    request: Request,
    user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))],
    db: DbSession,
) -> AttendanceActionResponse:
    record = db.get(AttendanceRecord, record_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attendance record not found")
    before_status = record.status
    before_minutes = record.total_minutes
    record.status = body.status
    record.total_minutes = body.total_minutes
    record.source = "hr_correction"
    record.correction_reason = body.reason
    record.corrected_by = user.id
    audit(
        db,
        action="attendance.corrected",
        resource_type="attendance",
        actor=user,
        resource_id=str(record.id),
        ip_address=request.client.host if request.client else None,
        reason=f"{body.reason} (previous status={before_status}, minutes={before_minutes})",
    )
    db.commit()
    return action_response(record)
