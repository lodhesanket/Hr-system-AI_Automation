from datetime import datetime, timedelta, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies import CurrentUser, DbSession, require_roles
from app.automation import emit_event, process_event
from app.core.config import get_settings
from app.core.security import (
    hash_refresh_token,
    new_refresh_token,
    create_access_token,
    verify_password,
)
from app.models import Company, Department, Designation, Employee, RefreshToken, User
from app.schemas import (
    CompanyResponse,
    DepartmentCreate,
    DepartmentResponse,
    DesignationCreate,
    DesignationResponse,
    EmployeeCreate,
    EmployeeProfileResponse,
    EmployeeResponse,
    EmployeeUpdate,
    LoginRequest,
    TokenResponse,
    UserSummary,
)
from app.services import audit

router = APIRouter()
COOKIE_NAME = "hrflow_refresh"
COOKIE_PATH = "/api/v1/auth"


def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def user_summary(user: User) -> UserSummary:
    employee = user.employee
    return UserSummary(
        id=user.id,
        email=user.email,
        roles=sorted(role.code for role in user.roles),
        employee_id=employee.id if employee else None,
        first_name=employee.first_name if employee else None,
        last_name=employee.last_name if employee else None,
    )


def create_session(db: Session, user: User, response: Response, request: Request) -> TokenResponse:
    settings = get_settings()
    raw_refresh = new_refresh_token()
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_days)
    db.add(
        RefreshToken(
            token_hash=hash_refresh_token(raw_refresh),
            user_id=user.id,
            expires_at=expires_at,
        )
    )
    access_token, expires_in = create_access_token(user.id)
    response.set_cookie(
        key=COOKIE_NAME,
        value=raw_refresh,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path=COOKIE_PATH,
        max_age=settings.refresh_token_days * 24 * 60 * 60,
    )
    audit(db, action="auth.session_created", resource_type="user", actor=user, resource_id=str(user.id), ip_address=client_ip(request))
    return TokenResponse(access_token=access_token, expires_in=expires_in, user=user_summary(user))


@router.post("/auth/login", response_model=TokenResponse)
def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    db: DbSession,
) -> TokenResponse:
    user = db.scalar(
        select(User)
        .options(selectinload(User.roles), selectinload(User.employee))
        .where(User.email == body.email.lower())
    )
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        audit(
            db,
            action="auth.login_failed",
            resource_type="user",
            outcome="denied",
            ip_address=client_ip(request),
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    user.last_login_at = datetime.now(timezone.utc)
    result = create_session(db, user, response, request)
    db.commit()
    return result


@router.post("/auth/refresh", response_model=TokenResponse)
def refresh(
    request: Request,
    response: Response,
    db: DbSession,
) -> TokenResponse:
    raw_token = request.cookies.get(COOKIE_NAME)
    if not raw_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh session required")
    stored = db.scalar(
        select(RefreshToken)
        .options(selectinload(RefreshToken.user).selectinload(User.roles), selectinload(RefreshToken.user).selectinload(User.employee))
        .where(RefreshToken.token_hash == hash_refresh_token(raw_token))
    )
    now = datetime.now(timezone.utc)
    expires_at = stored.expires_at
    if stored is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if stored is None or expires_at <= now or not stored.user.is_active:
        response.delete_cookie(COOKIE_NAME, path=COOKIE_PATH, httponly=True, secure=get_settings().cookie_secure, samesite="strict")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh session is invalid or expired")
    if stored.revoked_at is not None:
        db.query(RefreshToken).filter(RefreshToken.user_id == stored.user_id).update(
            {RefreshToken.revoked_at: now}, synchronize_session=False
        )
        audit(db, action="auth.refresh_replay_detected", resource_type="user", actor=stored.user, resource_id=str(stored.user_id), outcome="denied", ip_address=client_ip(request))
        db.commit()
        response.delete_cookie(COOKIE_NAME, path=COOKIE_PATH, httponly=True, secure=get_settings().cookie_secure, samesite="strict")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh session has been revoked")
    stored.revoked_at = now
    result = create_session(db, stored.user, response, request)
    db.commit()
    return result


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: DbSession) -> Response:
    raw_token = request.cookies.get(COOKIE_NAME)
    if raw_token:
        stored = db.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw_token))
        )
        if stored and stored.revoked_at is None:
            stored.revoked_at = datetime.now(timezone.utc)
            audit(
                db,
                action="auth.logout",
                resource_type="user",
                actor=stored.user,
                resource_id=str(stored.user_id),
                ip_address=client_ip(request),
            )
            db.commit()
    response.delete_cookie(
        COOKIE_NAME,
        path=COOKIE_PATH,
        httponly=True,
        secure=get_settings().cookie_secure,
        samesite="strict",
    )
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/auth/me", response_model=UserSummary)
def me(user: CurrentUser) -> UserSummary:
    return user_summary(user)


@router.get("/companies/current", response_model=CompanyResponse)
def current_company(user: CurrentUser, db: DbSession) -> CompanyResponse:
    del user
    company = db.scalar(select(Company).order_by(Company.name).limit(1))
    if company is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company is not configured")
    return CompanyResponse.model_validate(company)


@router.get("/departments", response_model=list[DepartmentResponse])
def departments(user: CurrentUser, db: DbSession) -> list[DepartmentResponse]:
    del user
    rows = db.scalars(select(Department).order_by(Department.name)).all()
    return [DepartmentResponse.model_validate(row) for row in rows]


@router.post("/departments", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
def create_department(
    body: DepartmentCreate,
    user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))],
    db: DbSession,
) -> DepartmentResponse:
    company = db.scalar(select(Company).order_by(Company.name).limit(1))
    if company is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Company is not configured")
    if db.scalar(
        select(Department).where(
            Department.company_id == company.id,
            (Department.code == body.code) | (Department.name == body.name),
        )
    ):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department name or code already exists")
    department = Department(company_id=company.id, name=body.name.strip(), code=body.code)
    db.add(department)
    db.flush()
    audit(db, action="organization.department_created", resource_type="department", actor=user, resource_id=str(department.id))
    db.commit()
    return DepartmentResponse.model_validate(department)


@router.get("/designations", response_model=list[DesignationResponse])
def designations(user: CurrentUser, db: DbSession) -> list[DesignationResponse]:
    del user
    rows = db.scalars(select(Designation).order_by(Designation.title)).all()
    return [DesignationResponse.model_validate(row) for row in rows]


@router.post("/designations", response_model=DesignationResponse, status_code=status.HTTP_201_CREATED)
def create_designation(
    body: DesignationCreate,
    user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))],
    db: DbSession,
) -> DesignationResponse:
    if db.scalar(select(Designation).where(Designation.title == body.title.strip())):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Designation already exists")
    designation = Designation(
        title=body.title.strip(),
        level=body.level.strip(),
        description=body.description,
    )
    db.add(designation)
    db.flush()
    audit(db, action="organization.designation_created", resource_type="designation", actor=user, resource_id=str(designation.id))
    db.commit()
    return DesignationResponse.model_validate(designation)


def next_employee_code(db: Session) -> str:
    codes = db.scalars(select(Employee.employee_code).where(Employee.employee_code.like("HRF-%"))).all()
    sequence = max((int(code.removeprefix("HRF-")) for code in codes if code.removeprefix("HRF-").isdigit()), default=0) + 1
    return f"HRF-{sequence:04d}"


@router.post("/employees", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
def create_employee(
    body: EmployeeCreate,
    user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))],
    db: DbSession,
) -> EmployeeResponse:
    company = db.get(Company, body.company_id)
    department = db.get(Department, body.department_id)
    designation = db.get(Designation, body.designation_id)
    if company is None or department is None or department.company_id != company.id or designation is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid company, department, or designation")
    if db.scalar(select(Employee).where(Employee.work_email == body.work_email)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Work email is already in use")
    if body.manager_id is not None:
        manager = db.get(Employee, body.manager_id)
        if manager is None or manager.company_id != company.id or manager.employment_status != "active":
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Manager must be an active employee in this company")
    employee = Employee(
        employee_code=next_employee_code(db),
        company_id=company.id,
        department_id=department.id,
        designation_id=designation.id,
        manager_id=body.manager_id,
        first_name=body.first_name.strip(),
        last_name=body.last_name.strip(),
        work_email=body.work_email,
        personal_email=body.personal_email,
        phone=body.phone,
        address=body.address,
        employment_type=body.employment_type,
        employment_status="active",
        joining_date=body.joining_date,
    )
    db.add(employee)
    db.flush()
    audit(db, action="employee.created", resource_type="employee", actor=user, resource_id=str(employee.id))
    event, _ = emit_event(
        db,
        event_type="employee.created",
        aggregate_type="employee",
        aggregate_id=str(employee.id),
        payload={"employee_code": employee.employee_code, "employment_type": employee.employment_type},
        idempotency_key=f"employee.created:{employee.id}",
    )
    process_event(db, event.id, actor=user)
    db.commit()
    employee = db.scalar(
        select(Employee)
        .options(selectinload(Employee.department), selectinload(Employee.designation))
        .where(Employee.id == employee.id)
    )
    return employee_response(employee)


@router.patch("/employees/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: UUID,
    body: EmployeeUpdate,
    user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))],
    db: DbSession,
) -> EmployeeResponse:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    changes = body.model_dump(exclude_unset=True)
    if "personal_email" in changes and changes["personal_email"] and db.scalar(
        select(Employee).where(
            Employee.personal_email == changes["personal_email"],
            Employee.id != employee.id,
        )
    ):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Personal email is already in use")
    if "department_id" in changes and changes["department_id"] is not None:
        department = db.get(Department, changes["department_id"])
        if department is None or department.company_id != employee.company_id:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Department must belong to this employee's company")
    if "designation_id" in changes and changes["designation_id"] is not None:
        if db.get(Designation, changes["designation_id"]) is None:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Designation does not exist")
    if "manager_id" in changes and changes["manager_id"] is not None:
        manager = db.get(Employee, changes["manager_id"])
        if manager is None or manager.id == employee.id or manager.company_id != employee.company_id or manager.employment_status != "active":
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Manager must be a different active employee in this company")
    for key, value in changes.items():
        setattr(employee, key, value)
    db.flush()
    audit(
        db,
        action="employee.updated",
        resource_type="employee",
        actor=user,
        resource_id=str(employee.id),
        reason="Changed fields: " + ", ".join(sorted(changes)),
    )
    db.commit()
    employee = db.scalar(
        select(Employee)
        .options(selectinload(Employee.department), selectinload(Employee.designation))
        .where(Employee.id == employee_id)
    )
    return employee_response(employee)


@router.post("/employees/{employee_id}/deactivate", response_model=EmployeeResponse)
def deactivate_employee(
    employee_id: UUID,
    user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))],
    db: DbSession,
) -> EmployeeResponse:
    employee = db.scalar(
        select(Employee)
        .options(selectinload(Employee.user), selectinload(Employee.department), selectinload(Employee.designation))
        .where(Employee.id == employee_id)
    )
    if employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    if employee.employment_status == "inactive":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Employee is already inactive")
    employee.employment_status = "inactive"
    if employee.user is not None:
        employee.user.is_active = False
    audit(db, action="employee.deactivated", resource_type="employee", actor=user, resource_id=str(employee.id))
    db.commit()
    return employee_response(employee)


def employee_response(employee: Employee) -> EmployeeResponse:
    return EmployeeResponse(
        id=employee.id,
        employee_code=employee.employee_code,
        first_name=employee.first_name,
        last_name=employee.last_name,
        work_email=employee.work_email,
        department=employee.department.name,
        designation=employee.designation.title,
        manager_id=employee.manager_id,
        employment_type=employee.employment_type,
        employment_status=employee.employment_status,
        joining_date=employee.joining_date,
    )


@router.get("/employees/me", response_model=EmployeeProfileResponse)
def my_employee(user: CurrentUser, db: DbSession) -> EmployeeProfileResponse:
    if user.employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No employee record is linked to this user")
    employee = db.scalar(
        select(Employee)
        .options(selectinload(Employee.department), selectinload(Employee.designation))
        .where(Employee.id == user.employee.id)
    )
    if employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee record not found")
    return EmployeeProfileResponse(
        **employee_response(employee).model_dump(),
        personal_email=employee.personal_email,
        phone=employee.phone,
        address=employee.address,
        exit_date=employee.exit_date,
    )


@router.get("/employees", response_model=list[EmployeeResponse])
def employees(
    user: CurrentUser,
    db: DbSession,
    search: str | None = Query(default=None, max_length=100),
    department_id: UUID | None = None,
    employment_status: str | None = Query(default=None, pattern=r"^(active|inactive|on_leave|exited)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
) -> list[EmployeeResponse]:
    roles = {role.code for role in user.roles}
    query = select(Employee).options(selectinload(Employee.department), selectinload(Employee.designation))
    if roles.intersection({"super_admin", "hr_admin"}):
        pass
    elif "manager" in roles and user.employee is not None:
        query = query.where(Employee.manager_id == user.employee.id)
    elif user.employee is not None:
        query = query.where(Employee.id == user.employee.id)
    else:
        return []
    if search:
        term = f"%{search.strip()}%"
        query = query.where(
            (Employee.first_name.ilike(term))
            | (Employee.last_name.ilike(term))
            | (Employee.work_email.ilike(term))
            | (Employee.employee_code.ilike(term))
        )
    if department_id is not None:
        query = query.where(Employee.department_id == department_id)
    if employment_status is not None:
        query = query.where(Employee.employment_status == employment_status)
    rows = db.scalars(
        query.order_by(Employee.employee_code).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return [employee_response(row) for row in rows]


@router.get("/employees/{employee_id}", response_model=EmployeeResponse)
def employee_by_id(employee_id: UUID, user: CurrentUser, db: DbSession) -> EmployeeResponse:
    employee = db.scalar(
        select(Employee)
        .options(selectinload(Employee.department), selectinload(Employee.designation))
        .where(Employee.id == employee_id)
    )
    if employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    role_codes = {role.code for role in user.roles}
    is_visible = (
        bool(role_codes.intersection({"super_admin", "hr_admin"}))
        or (user.employee is not None and employee.id == user.employee.id)
        or (
            "manager" in role_codes
            and user.employee is not None
            and employee.manager_id == user.employee.id
        )
    )
    if not is_visible:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    return employee_response(employee)


@router.get("/audit-logs")
def audit_logs(
    user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))],
    db: DbSession,
) -> list[dict]:
    from app.models import AuditLog

    rows = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(100)).all()
    return [
        {
            "id": str(row.id),
            "actor_user_id": str(row.actor_user_id) if row.actor_user_id else None,
            "action": row.action,
            "resource_type": row.resource_type,
            "resource_id": row.resource_id,
            "outcome": row.outcome,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]

