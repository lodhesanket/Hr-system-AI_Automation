from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def normalize_email(value: str) -> str:
    try:
        return validate_email(value, test_environment=True).normalized
    except EmailNotValidError as exc:
        raise ValueError("Invalid email address") from exc


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def validate_login_email(cls, value: str) -> str:
        return normalize_email(value)


class UserSummary(BaseModel):
    id: UUID
    email: str
    roles: list[str]
    employee_id: UUID | None
    first_name: str | None = None
    last_name: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserSummary


class CompanyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    legal_name: str
    address: str
    timezone: str
    currency: str


class DepartmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    code: str


class EmployeeResponse(BaseModel):
    id: UUID
    employee_code: str
    first_name: str
    last_name: str
    work_email: str
    department: str
    designation: str
    manager_id: UUID | None
    employment_type: str
    employment_status: str
    joining_date: date


class EmployeeProfileResponse(EmployeeResponse):
    personal_email: str | None
    phone: str | None
    address: str | None
    exit_date: date | None


class AuditResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    actor_user_id: UUID | None
    action: str
    resource_type: str
    resource_id: str | None
    outcome: str
    created_at: datetime


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    code: str = Field(min_length=2, max_length=30, pattern=r"^[A-Z0-9_-]+$")


class DesignationCreate(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    level: str = Field(min_length=2, max_length=40)
    description: str | None = Field(default=None, max_length=300)


class DesignationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    level: str
    description: str | None


class EmployeeCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    work_email: str
    personal_email: str | None = None
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=300)
    company_id: UUID
    department_id: UUID
    designation_id: UUID
    manager_id: UUID | None = None
    employment_type: Literal["permanent", "contract", "intern"]
    joining_date: date

    @field_validator("work_email")
    @classmethod
    def validate_work_email(cls, value: str) -> str:
        return normalize_email(value)

    @field_validator("personal_email")
    @classmethod
    def validate_personal_email(cls, value: str | None) -> str | None:
        return normalize_email(value) if value else value


class EmployeeUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=80)
    last_name: str | None = Field(default=None, min_length=1, max_length=80)
    personal_email: str | None = None
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=300)
    department_id: UUID | None = None
    designation_id: UUID | None = None
    manager_id: UUID | None = None
    employment_type: Literal["permanent", "contract", "intern"] | None = None
    employment_status: Literal["active", "inactive", "on_leave", "exited"] | None = None
    joining_date: date | None = None
    exit_date: date | None = None

    @field_validator("personal_email")
    @classmethod
    def validate_personal_email(cls, value: str | None) -> str | None:
        return normalize_email(value) if value else value


class AttendanceActionResponse(BaseModel):
    id: UUID
    work_date: date
    check_in_at: datetime | None
    check_out_at: datetime | None
    total_minutes: int
    status: str


class AttendanceMonthResponse(BaseModel):
    year: int
    month: int
    total_minutes: int
    present_days: int
    records: list[AttendanceActionResponse]


class AttendanceCorrection(BaseModel):
    status: Literal["present", "absent", "half_day", "leave"]
    total_minutes: int = Field(ge=0, le=1440)
    reason: str = Field(min_length=5, max_length=500)

    @model_validator(mode="after")
    def validate_minutes(self) -> "AttendanceCorrection":
        if self.status in {"absent", "leave"} and self.total_minutes != 0:
            raise ValueError("Absent and leave records must have zero work minutes")
        if self.status == "present" and self.total_minutes == 0:
            raise ValueError("Present records must have positive work minutes")
        return self


class LeaveTypeCreate(BaseModel):
    code: str = Field(min_length=2, max_length=40, pattern=r"^[a-z0-9_-]+$")
    name: str = Field(min_length=2, max_length=100)
    annual_entitlement: Decimal = Field(gt=0, le=Decimal("366"))
    carry_forward_allowed: bool = False
    requires_document: bool = False


class LeaveTypeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    annual_entitlement: Decimal
    carry_forward_allowed: bool
    requires_document: bool


class LeaveRequestCreate(BaseModel):
    leave_type_id: UUID
    start_date: date
    end_date: date
    reason: str = Field(min_length=5, max_length=2000)

    @model_validator(mode="after")
    def validate_date_range(self) -> "LeaveRequestCreate":
        if self.end_date < self.start_date:
            raise ValueError("End date must be on or after start date")
        if self.start_date.year != self.end_date.year:
            raise ValueError("A leave request must stay within one calendar year")
        return self


class LeaveDecision(BaseModel):
    comments: str | None = Field(default=None, max_length=1000)


class LeaveBalanceResponse(BaseModel):
    leave_type_id: UUID
    code: str
    name: str
    period_year: int
    opening_balance: Decimal
    accrued: Decimal
    used: Decimal
    pending: Decimal
    available: Decimal


class LeaveRequestResponse(BaseModel):
    id: UUID
    employee_id: UUID
    employee_name: str
    leave_type_id: UUID
    leave_type: str
    start_date: date
    end_date: date
    total_days: Decimal
    reason: str
    status: str
    submitted_at: datetime
    manager_comments: str | None = None


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    type: str
    title: str
    body: str
    read_at: datetime | None
    created_at: datetime

class SalaryStructureCreate(BaseModel):
    employee_id: UUID
    effective_from: date
    basic: Decimal = Field(gt=0)
    hra: Decimal = Field(default=Decimal("0"), ge=0)
    allowance: Decimal = Field(default=Decimal("0"), ge=0)
    deduction: Decimal = Field(default=Decimal("0"), ge=0)

class SalaryStructureResponse(SalaryStructureCreate):
    id: UUID
    employee_name: str | None = None

class PayrollPeriodCreate(BaseModel):
    year: int = Field(ge=2020, le=2100)
    month: int = Field(ge=1, le=12)

class PayslipResponse(BaseModel):
    id: UUID
    employee_id: UUID
    employee_name: str
    year: int
    month: int
    basic: Decimal
    hra: Decimal
    allowance: Decimal
    deduction: Decimal
    gross: Decimal
    net: Decimal

class PayrollPeriodResponse(BaseModel):
    id: UUID
    year: int
    month: int
    status: str
    payslips: list[PayslipResponse] = []

class DocumentTemplateCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    kind: Literal["offer", "experience", "salary_certificate"]
    body: str = Field(min_length=20, max_length=20000)

class DocumentTemplateResponse(DocumentTemplateCreate):
    id: UUID

class DocumentDraftCreate(BaseModel):
    employee_id: UUID
    template_id: UUID
    title: str = Field(min_length=2, max_length=200)

class EmployeeDocumentResponse(BaseModel):
    id: UUID
    employee_id: UUID
    employee_name: str | None = None
    title: str
    status: str
    created_at: datetime
    issued_at: datetime | None


class ChecklistItemResponse(BaseModel):
    id: UUID
    title: str
    status: str
    completed_at: datetime | None


class EmployeeChecklistResponse(BaseModel):
    id: UUID
    employee_id: UUID
    employee_name: str
    process_type: str
    status: str
    started_at: datetime
    completed_at: datetime | None
    items: list[ChecklistItemResponse]


class AccessRequestCreate(BaseModel):
    action: Literal["provision", "revoke"]
    systems: list[str] = Field(min_length=1)


class AccessRequestResponse(BaseModel):
    id: UUID
    employee_id: UUID
    employee_name: str
    action: str
    systems: list[str]
    status: str
    created_at: datetime
    executed_at: datetime | None
    adapter_result: dict | None = None


class AutomationRuleUpdate(BaseModel):
    is_enabled: bool | None = None
    configuration: dict | None = None


class AutomationRuleResponse(BaseModel):
    id: UUID
    code: str
    name: str
    trigger_type: str
    configuration: dict
    is_enabled: bool


class AutomationRunResponse(BaseModel):
    id: UUID
    rule_id: UUID
    rule_name: str
    trigger_type: str
    event_id: UUID | None
    status: str
    attempt_count: int
    started_at: datetime
    completed_at: datetime | None
    summary: str | None = None
    error_message: str | None = None


class MockEmailResponse(BaseModel):
    id: UUID
    recipient_email: str
    subject: str
    body: str
    status: str
    created_at: datetime

