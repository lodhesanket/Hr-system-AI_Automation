import os
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models import (
    AutomationRule,
    ChecklistTemplate,
    ChecklistTemplateItem,
    Company,
    Department,
    Designation,
    Employee,
    LeaveBalance,
    LeaveType,
    Permission,
    Role,
    SalaryStructure,
    User,
    DocumentTemplate,
)

ROLE_PERMISSIONS = {
    "super_admin": [
        "organization:read",
        "organization:manage",
        "employees:read_all",
        "users:manage",
        "audit:read",
    ],
    "hr_admin": [
        "organization:read",
        "organization:manage",
        "employees:read_all",
        "audit:read",
    ],
    "manager": ["organization:read", "employees:read_team"],
    "employee": ["organization:read", "employees:read_self"],
}
ROLE_NAMES = {
    "super_admin": "Super Admin",
    "hr_admin": "HR Admin",
    "manager": "Manager",
    "employee": "Employee / Intern",
}
LEAVE_TYPES = [
    ("annual", "Annual Leave", 18, True, False),
    ("sick", "Sick Leave", 10, False, False),
    ("personal", "Personal Leave", 5, False, False),
]
DEPARTMENTS = [
    ("Engineering", "ENG"),
    ("QA", "QA"),
    ("HR", "HR"),
    ("Sales", "SAL"),
    ("Marketing", "MKT"),
]
MANAGER_DESIGNATIONS = {
    "ENG": "Engineering Manager",
    "QA": "QA Manager",
    "HR": "HR Manager",
    "SAL": "Sales Manager",
    "MKT": "Marketing Manager",
}
FIRST_NAMES = [
    "Aarav", "Aditi", "Akash", "Ananya", "Arjun", "Diya", "Ishaan", "Kavya", "Mira", "Neel",
    "Nisha", "Pranav", "Riya", "Rohan", "Sana", "Vihaan", "Zoya", "Dev", "Ira", "Kabir",
]
LAST_NAMES = [
    "Demo", "Sample", "Test", "Example", "Fiction", "Mock", "Synthetic", "Placeholder", "Sandbox", "Fable",
]


def get_or_create(db: Session, model, defaults: dict, **filters):
    instance = db.scalar(select(model).filter_by(**filters))
    if instance is None:
        instance = model(**{**defaults, **filters})
        db.add(instance)
        db.flush()
    return instance


def seed(db: Session, demo_password: str) -> None:
    company = get_or_create(
        db,
        Company,
        {
            "legal_name": "Coderize Technologies Pvt. Ltd.",
            "address": "Pune, Maharashtra, India",
            "timezone": "Asia/Kolkata",
            "currency": "INR",
            "email_domain": "example.test",
        },
        name="Coderize Technologies",
    )
    departments = {
        code: get_or_create(
            db, Department, {"company_id": company.id, "name": name}, company_id=company.id, code=code
        )
        for name, code in DEPARTMENTS
    }
    designation_data = [
        ("Software Engineer", "individual"),
        ("Quality Engineer", "individual"),
        ("HR Specialist", "individual"),
        ("Sales Associate", "individual"),
        ("Marketing Associate", "individual"),
        ("Engineering Manager", "manager"),
        ("QA Manager", "manager"),
        ("HR Manager", "manager"),
        ("Sales Manager", "manager"),
        ("Marketing Manager", "manager"),
        ("HR Administrator", "administrator"),
        ("Intern", "intern"),
    ]
    designations = {
        title: get_or_create(
            db,
            Designation,
            {"level": level, "description": "Synthetic Phase 1 demo designation"},
            title=title,
        )
        for title, level in designation_data
    }
    permissions = {
        code: get_or_create(
            db, Permission, {"description": code.replace(":", " ").replace("_", " ").title()}, code=code
        )
        for codes in ROLE_PERMISSIONS.values()
        for code in codes
    }
    roles = {
        code: get_or_create(db, Role, {"name": name}, code=code)
        for code, name in ROLE_NAMES.items()
    }
    for role_code, permission_codes in ROLE_PERMISSIONS.items():
        role = roles[role_code]
        role.permissions = [permissions[code] for code in permission_codes]

    password_digest = hash_password(demo_password)
    staff: list[Employee] = []
    department_sequence = [code for _, code in DEPARTMENTS]
    for index in range(50):
        first_name = FIRST_NAMES[index % len(FIRST_NAMES)]
        last_name = LAST_NAMES[index // len(FIRST_NAMES)]
        department_code = department_sequence[index % len(department_sequence)]
        role_code = "hr_admin" if index < 2 else "manager" if index < 7 else "employee"
        designation = (
            "HR Administrator" if role_code == "hr_admin" else
            MANAGER_DESIGNATIONS[department_code] if role_code == "manager" else
            "Software Engineer" if department_code == "ENG" else
            "Quality Engineer" if department_code == "QA" else
            "HR Specialist" if department_code == "HR" else
            "Sales Associate" if department_code == "SAL" else "Marketing Associate"
        )
        email = f"staff{index + 1:02d}@example.test"
        user = get_or_create(
            db,
            User,
            {"password_hash": password_digest, "is_active": True},
            email=email,
        )
        if not any(role.code == role_code for role in user.roles):
            user.roles = [roles[role_code]]
        employee = get_or_create(
            db,
            Employee,
            {
                "user_id": user.id,
                "company_id": company.id,
                "department_id": departments[department_code].id,
                "designation_id": designations[designation].id,
                "first_name": first_name,
                "last_name": last_name,
                "work_email": email,
                "employment_type": "permanent",
                "employment_status": "active",
                "joining_date": date(2021 + index % 5, (index % 12) + 1, 1),
            },
            employee_code=f"HRF-{index + 1:04d}",
        )
        staff.append(employee)

    for index, employee in enumerate(staff):
        if index < 7:
            continue
        employee.manager_id = staff[2 + ((index - 7) % 5)].id

    for index in range(10):
        department_code = department_sequence[index % len(department_sequence)]
        email = f"intern{index + 1:02d}@example.test"
        user = get_or_create(
            db,
            User,
            {"password_hash": password_digest, "is_active": True},
            email=email,
        )
        user.roles = [roles["employee"]]
        get_or_create(
            db,
            Employee,
            {
                "user_id": user.id,
                "company_id": company.id,
                "department_id": departments[department_code].id,
                "designation_id": designations["Intern"].id,
                "manager_id": staff[2 + (index % 5)].id,
                "first_name": FIRST_NAMES[(index + 10) % len(FIRST_NAMES)],
                "last_name": LAST_NAMES[(index + 5) % len(LAST_NAMES)],
                "work_email": email,
                "employment_type": "intern",
                "employment_status": "active",
                "joining_date": date(2025, (index % 12) + 1, 1),
            },
            employee_code=f"INT-{index + 1:04d}",
        )

    leave_types = [
        get_or_create(
            db,
            LeaveType,
            {
                "name": name,
                "annual_entitlement": entitlement,
                "carry_forward_allowed": carry_forward,
                "requires_document": requires_document,
                "is_active": True,
            },
            code=code,
        )
        for code, name, entitlement, carry_forward, requires_document in LEAVE_TYPES
    ]
    for employee in db.scalars(select(Employee)).all():
        for leave_type in leave_types:
            get_or_create(
                db,
                LeaveBalance,
                {
                    "employee_id": employee.id,
                    "leave_type_id": leave_type.id,
                    "period_year": date.today().year,
                    "opening_balance": 0,
                    "accrued": leave_type.annual_entitlement,
                    "used": 0,
                    "pending": 0,
                    "available": leave_type.annual_entitlement,
                },
                employee_id=employee.id,
                leave_type_id=leave_type.id,
                period_year=date.today().year,
            )

    get_or_create(
        db,
        User,
        {"password_hash": password_digest, "is_active": True},
        email="admin@example.test",
    ).roles = [roles["super_admin"]]
    for name, kind, body in [
        ("Offer letter", "offer", "Dear {{employee_name}},\n\nWe are pleased to offer you employment with Coderize Technologies.\nEmployee code: {{employee_code}}\nDate: {{date}}"),
        ("Experience letter", "experience", "This certifies that {{employee_name}} ({{employee_code}}) has worked with Coderize Technologies.\nDate: {{date}}"),
        ("Salary certificate", "salary_certificate", "This is to certify the employment of {{employee_name}} ({{employee_code}}).\nDate: {{date}}"),
    ]:
        get_or_create(db, DocumentTemplate, {"kind": kind, "body": body, "is_active": True}, name=name)

    effective_date = date(2025, 1, 1)
    for employee in db.scalars(select(Employee)).all():
        if employee.employment_type == "intern":
            comp = {"basic": Decimal("15000.00"), "hra": Decimal("0.00"), "allowance": Decimal("3000.00"), "deduction": Decimal("0.00")}
        elif employee.employee_code.startswith("EMP-000") and int(employee.employee_code.split("-")[1]) <= 7:
            comp = {"basic": Decimal("60000.00"), "hra": Decimal("24000.00"), "allowance": Decimal("8000.00"), "deduction": Decimal("5000.00")}
        else:
            comp = {"basic": Decimal("35000.00"), "hra": Decimal("14000.00"), "allowance": Decimal("5000.00"), "deduction": Decimal("2500.00")}
        get_or_create(
            db,
            SalaryStructure,
            comp,
            employee_id=employee.id,
            effective_from=effective_date,
        )

    for code, name, emp_type, proc_type, item_titles in [
        (
            "ONBOARD_PERM",
            "Permanent Onboarding Checklist",
            "permanent",
            "onboarding",
            ["Verify identity & tax documents", "Issue offer letter", "Provision work email & HRMS access", "Schedule manager orientation"],
        ),
        (
            "ONBOARD_INTERN",
            "Intern Onboarding Checklist",
            "intern",
            "onboarding",
            ["Collect university NOC / ID", "Issue internship offer letter", "Provision sandbox & email access", "Assign mentor"],
        ),
        (
            "OFFBOARD_STD",
            "Standard Offboarding Checklist",
            "all",
            "offboarding",
            ["Complete knowledge transfer", "Return company laptop & badge", "Revoke system access", "Issue experience letter"],
        ),
    ]:
        tpl = get_or_create(
            db,
            ChecklistTemplate,
            {"name": name, "employment_type": emp_type, "process_type": proc_type, "is_active": True},
            code=code,
        )
        for title in item_titles:
            get_or_create(
                db,
                ChecklistTemplateItem,
                {"owner_role": "hr_admin", "is_required": True},
                template_id=tpl.id,
                title=title,
            )

    for code, name, trigger_type, config in [
        (
            "onboarding_new_employee",
            "New employee onboarding",
            "employee.created",
            {"default_systems": ["email", "slack", "hrms"]},
        ),
        (
            "offboarding_exit",
            "Employee offboarding workflow",
            "employee.offboarding_initiated",
            {"default_systems": ["email", "slack", "vpn", "hrms"]},
        ),
        (
            "internship_expiry_reminder",
            "Internship expiry reminder",
            "internship.expiry_check",
            {"reminder_days": [14, 3], "default_duration_days": 90},
        ),
    ]:
        get_or_create(
            db,
            AutomationRule,
            {"name": name, "trigger_type": trigger_type, "configuration": config, "is_enabled": True},
            code=code,
        )


def main() -> None:
    if os.getenv("APP_ENV", "development") == "production":
        raise RuntimeError("Demo seed data is disabled when APP_ENV=production")
    demo_password = os.getenv("DEMO_PASSWORD", "LocalDemo123!")
    if len(demo_password) < 12:
        raise ValueError("DEMO_PASSWORD must contain at least 12 characters")
    with SessionLocal() as db:
        seed(db, demo_password)
        db.commit()
    print("Seeded Coderize Technologies synthetic Phase 1 accounts.")


if __name__ == "__main__":
    main()

