from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import app.api.attendance as attendance_api


def auth_headers(login_as, client, email):
    user = login_as(client, email)
    return {"Authorization": f"Bearer {user['access_token']}"}, user


def future_dates():
    today = date.today()
    start = today + timedelta(days=5)
    if start.year != today.year:
        start = date(today.year + 1, 5, 5)
    return start.isoformat(), (start + timedelta(days=2)).isoformat()


def test_employee_directory_and_organization_admin(client, login_as):
    hr_headers, _ = auth_headers(login_as, client, "staff01@example.test")
    employee_headers, _ = auth_headers(login_as, client, "staff08@example.test")
    manager_headers, manager = auth_headers(login_as, client, "staff03@example.test")

    directory = client.get("/api/v1/employees?page=1&page_size=10", headers=hr_headers)
    assert directory.status_code == 200
    assert len(directory.json()) == 10
    assert client.get("/api/v1/employees", headers=employee_headers).json()[0]["work_email"] == "staff08@example.test"
    assert all(
        row["manager_id"] == manager["user"]["employee_id"]
        for row in client.get("/api/v1/employees", headers=manager_headers).json()
    )

    department = client.post(
        "/api/v1/departments",
        headers=hr_headers,
        json={"name": "Product Operations", "code": "PROD"},
    )
    assert department.status_code == 201
    assert client.post(
        "/api/v1/departments",
        headers=hr_headers,
        json={"name": "Duplicate", "code": "PROD"},
    ).status_code == 409

    designation = client.post(
        "/api/v1/designations",
        headers=hr_headers,
        json={"title": "Product Analyst", "level": "individual"},
    )
    assert designation.status_code == 201
    company = client.get("/api/v1/companies/current", headers=hr_headers).json()
    employee = client.post(
        "/api/v1/employees",
        headers=hr_headers,
        json={
            "first_name": "New",
            "last_name": "Hire",
            "work_email": "newhire@example.test",
            "company_id": company["id"],
            "department_id": department.json()["id"],
            "designation_id": designation.json()["id"],
            "manager_id": manager["user"]["employee_id"],
            "employment_type": "permanent",
            "joining_date": date.today().isoformat(),
        },
    )
    assert employee.status_code == 201
    assert employee.json()["employee_code"] == "HRF-0051"
    assert client.patch(
        f"/api/v1/employees/{employee.json()['id']}",
        headers=hr_headers,
        json={"phone": "+0000000000"},
    ).status_code == 200
    assert client.post(
        f"/api/v1/employees/{employee.json()['id']}/deactivate",
        headers=hr_headers,
    ).json()["employment_status"] == "inactive"
    assert client.post(
        "/api/v1/departments",
        headers=employee_headers,
        json={"name": "Blocked", "code": "BLOCK"},
    ).status_code == 403


def test_attendance_check_in_out_and_month_summary(client, login_as, monkeypatch):
    class AdvancingDateTime(datetime):
        clock = datetime.now(timezone.utc)

        @classmethod
        def now(cls, tz=None):
            cls.clock += timedelta(minutes=2)
            return cls.clock.astimezone(tz) if tz else cls.clock.replace(tzinfo=None)

    monkeypatch.setattr(attendance_api, "datetime", AdvancingDateTime)
    headers, _ = auth_headers(login_as, client, "staff08@example.test")
    assert client.post("/api/v1/attendance/check-out", headers=headers).status_code == 409

    checked_in = client.post("/api/v1/attendance/check-in", headers=headers)
    assert checked_in.status_code == 201
    assert client.post("/api/v1/attendance/check-in", headers=headers).status_code == 409
    checked_out = client.post("/api/v1/attendance/check-out", headers=headers)
    assert checked_out.status_code == 200
    assert checked_out.json()["total_minutes"] > 0

    summary = client.get("/api/v1/attendance/me", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["present_days"] == 1
    assert summary.json()["total_minutes"] == checked_out.json()["total_minutes"]
    assert client.get("/api/v1/attendance/reports", headers=headers).status_code == 403
    manager_headers, _ = auth_headers(login_as, client, "staff03@example.test")
    team = client.get("/api/v1/attendance/team", headers=manager_headers)
    assert team.status_code == 200
    assert any(record["employee_code"] == "HRF-0008" for record in team.json())
    hr_headers, _ = auth_headers(login_as, client, "staff01@example.test")
    report = client.get("/api/v1/attendance/reports", headers=hr_headers)
    assert report.status_code == 200
    record = next(item for item in report.json() if item["employee_code"] == "HRF-0008")
    corrected = client.post(
        f"/api/v1/attendance/{record['id']}/correction",
        headers=hr_headers,
        json={"status": "half_day", "total_minutes": 120, "reason": "Corrected per manager review"},
    )
    assert corrected.status_code == 200
    assert corrected.json()["status"] == "half_day"


def test_leave_request_manager_approval_balance_and_notifications(client, login_as):
    employee_headers, _ = auth_headers(login_as, client, "staff08@example.test")
    manager_headers, _ = auth_headers(login_as, client, "staff03@example.test")
    types = client.get("/api/v1/leave/types", headers=employee_headers).json()
    annual_leave = next(leave_type for leave_type in types if leave_type["code"] == "annual")
    start_date, end_date = future_dates()
    request_payload = {
        "leave_type_id": annual_leave["id"],
        "start_date": start_date,
        "end_date": end_date,
        "reason": "Family visit",
    }

    balances_before = client.get("/api/v1/leave/balance/me", headers=employee_headers).json()
    request = client.post("/api/v1/leave/requests", headers=employee_headers, json=request_payload)
    assert request.status_code == 201
    assert request.json()["status"] == "pending"
    assert Decimal(request.json()["total_days"]) == 3
    assert client.post("/api/v1/leave/requests", headers=employee_headers, json=request_payload).status_code == 409

    balances_pending = client.get("/api/v1/leave/balance/me", headers=employee_headers).json()
    annual_pending = next(item for item in balances_pending if item["code"] == "annual")
    assert Decimal(annual_pending["pending"]) == 3
    assert Decimal(annual_pending["available"]) == Decimal(
        next(item for item in balances_before if item["code"] == "annual")["available"]
    ) - 3

    pending = client.get("/api/v1/leave/approvals/pending", headers=manager_headers)
    assert pending.status_code == 200
    assert any(item["id"] == request.json()["id"] for item in pending.json())
    approved = client.post(
        f"/api/v1/leave/requests/{request.json()['id']}/approve",
        headers=manager_headers,
        json={"comments": "Approved for the requested dates."},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    balances_after = client.get("/api/v1/leave/balance/me", headers=employee_headers).json()
    annual_after = next(item for item in balances_after if item["code"] == "annual")
    assert Decimal(annual_after["pending"]) == 0
    assert Decimal(annual_after["used"]) == 3

    employee_notifications = client.get("/api/v1/notifications", headers=employee_headers).json()
    assert any(item["type"] == "leave_approved" for item in employee_notifications)
    manager_notifications = client.get("/api/v1/notifications", headers=manager_headers).json()
    request_notification = next(item for item in manager_notifications if item["type"] == "leave_request")
    assert client.post(
        f"/api/v1/notifications/{request_notification['id']}/read",
        headers=manager_headers,
    ).json()["read_at"] is not None


def test_leave_rejection_requires_reason_and_restores_balance(client, login_as):
    employee_headers, _ = auth_headers(login_as, client, "staff09@example.test")
    manager_headers, _ = auth_headers(login_as, client, "staff04@example.test")
    annual_leave = next(
        item for item in client.get("/api/v1/leave/types", headers=employee_headers).json()
        if item["code"] == "annual"
    )
    start_date, end_date = future_dates()
    request = client.post(
        "/api/v1/leave/requests",
        headers=employee_headers,
        json={
            "leave_type_id": annual_leave["id"],
            "start_date": start_date,
            "end_date": end_date,
            "reason": "Personal appointment",
        },
    ).json()
    assert client.post(
        f"/api/v1/leave/requests/{request['id']}/reject",
        headers=manager_headers,
        json={"comments": "No"},
    ).status_code == 422
    rejected = client.post(
        f"/api/v1/leave/requests/{request['id']}/reject",
        headers=manager_headers,
        json={"comments": "Team coverage is unavailable."},
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
    annual_balance = next(
        item for item in client.get("/api/v1/leave/balance/me", headers=employee_headers).json()
        if item["code"] == "annual"
    )
    assert Decimal(annual_balance["pending"]) == 0
    assert Decimal(annual_balance["used"]) == 0
    assert Decimal(annual_balance["available"]) == 18


def test_employee_can_cancel_future_approved_leave_and_restore_balance(client, login_as):
    employee_headers, _ = auth_headers(login_as, client, "staff10@example.test")
    manager_headers, _ = auth_headers(login_as, client, "staff05@example.test")
    annual_leave = next(
        item for item in client.get("/api/v1/leave/types", headers=employee_headers).json()
        if item["code"] == "annual"
    )
    start_date, _ = future_dates()
    request = client.post(
        "/api/v1/leave/requests",
        headers=employee_headers,
        json={
            "leave_type_id": annual_leave["id"],
            "start_date": start_date,
            "end_date": start_date,
            "reason": "Personal appointment",
        },
    ).json()
    approved = client.post(
        f"/api/v1/leave/requests/{request['id']}/approve",
        headers=manager_headers,
        json={"comments": "Approved."},
    )
    assert approved.status_code == 200
    cancelled = client.post(
        f"/api/v1/leave/requests/{request['id']}/cancel",
        headers=employee_headers,
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    annual_balance = next(
        item for item in client.get("/api/v1/leave/balance/me", headers=employee_headers).json()
        if item["code"] == "annual"
    )
    assert Decimal(annual_balance["used"]) == 0
    assert Decimal(annual_balance["available"]) == 18
