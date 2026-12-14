from datetime import date, timedelta

from app.automation import emit_event, process_event
from app.database.session import get_db
from app.main import app
from app.models import Employee


def headers(login_as, client, email):
    return {"Authorization": f"Bearer {login_as(client, email)['access_token']}"}


def test_onboarding_offboarding_and_access_requests(client, login_as):
    hr = headers(login_as, client, "staff01@example.test")
    employee_hdrs = headers(login_as, client, "staff08@example.test")

    assert client.get("/api/v1/automation/rules", headers=employee_hdrs).status_code == 403
    assert client.get("/api/v1/automation/runs", headers=employee_hdrs).status_code == 403

    company_id = client.get("/api/v1/companies/current", headers=hr).json()["id"]
    dept_id = client.get("/api/v1/departments", headers=hr).json()[0]["id"]
    desig_id = client.get("/api/v1/designations", headers=hr).json()[0]["id"]

    created = client.post(
        "/api/v1/employees",
        headers=hr,
        json={
            "first_name": "Neha",
            "last_name": "Demo",
            "work_email": "neha.onboard@example.test",
            "company_id": company_id,
            "department_id": dept_id,
            "designation_id": desig_id,
            "employment_type": "permanent",
            "joining_date": date.today().isoformat(),
        },
    )
    assert created.status_code == 201, created.text
    emp_id = created.json()["id"]

    checklists = client.get(f"/api/v1/lifecycle/{emp_id}/checklist", headers=hr)
    assert checklists.status_code == 200
    assert len(checklists.json()) == 1
    assert checklists.json()[0]["process_type"] == "onboarding"
    assert len(checklists.json()[0]["items"]) >= 3

    first_item = checklists.json()[0]["items"][0]["id"]
    done = client.post(f"/api/v1/lifecycle/{emp_id}/checklist-items/{first_item}/complete", headers=hr)
    assert done.status_code == 200
    assert done.json()["items"][0]["status"] == "completed"

    access_reqs = client.get("/api/v1/lifecycle/access-requests", headers=hr).json()
    prov = next(r for r in access_reqs if r["employee_id"] == emp_id and r["action"] == "provision")
    assert client.post(f"/api/v1/lifecycle/access-requests/{prov['id']}/approve", headers=hr).status_code == 200
    executed = client.post(f"/api/v1/lifecycle/access-requests/{prov['id']}/execute", headers=hr)
    assert executed.status_code == 200 and executed.json()["status"] == "executed"

    emails = client.get("/api/v1/automation/emails", headers=hr).json()
    assert any(m["recipient_email"] == "neha.onboard@example.test" for m in emails)

    offboarded = client.post(f"/api/v1/lifecycle/{emp_id}/offboard", headers=hr)
    assert offboarded.status_code == 200
    assert any(cl["process_type"] == "offboarding" for cl in offboarded.json())

    access_reqs = client.get("/api/v1/lifecycle/access-requests", headers=hr).json()
    revoke = next(r for r in access_reqs if r["employee_id"] == emp_id and r["action"] == "revoke")
    assert client.post(f"/api/v1/lifecycle/access-requests/{revoke['id']}/approve", headers=hr).status_code == 200
    assert client.post(f"/api/v1/lifecycle/access-requests/{revoke['id']}/execute", headers=hr).status_code == 200

    emp_detail = client.get(f"/api/v1/employees/{emp_id}", headers=hr).json()
    assert emp_detail["employment_status"] == "exited"


def test_idempotency_retry_and_internship_expiry(client, login_as):
    hr = headers(login_as, client, "staff01@example.test")
    db_gen = app.dependency_overrides[get_db]()
    db_session = next(db_gen)

    intern = db_session.query(Employee).filter(Employee.employment_type == "intern").first()
    assert intern is not None
    intern.exit_date = date.today() + timedelta(days=5)
    db_session.commit()

    first_job = client.post("/api/v1/automation/jobs/internship-expiry", headers=hr)
    assert first_job.status_code == 200
    assert "sent 1 new reminder" in first_job.json()[0]["summary"]

    second_job = client.post("/api/v1/automation/jobs/internship-expiry", headers=hr)
    assert second_job.status_code == 200
    assert "sent 1 new reminder" in second_job.json()[0]["summary"]

    event, created_first = emit_event(
        db_session,
        event_type="employee.created",
        aggregate_type="employee",
        aggregate_id=str(intern.id),
        payload={"simulate_failure": True},
        idempotency_key=f"test.retry:{intern.id}",
    )
    assert created_first is True
    _, created_second = emit_event(
        db_session,
        event_type="employee.created",
        aggregate_type="employee",
        aggregate_id=str(intern.id),
        payload={"simulate_failure": True},
        idempotency_key=f"test.retry:{intern.id}",
    )
    assert created_second is False

    runs = process_event(db_session, event.id)
    db_session.commit()
    assert len(runs) == 1
    assert runs[0].status == "failed"
    assert runs[0].attempt_count == 1

    retried = client.post(f"/api/v1/automation/runs/{runs[0].id}/retry", headers=hr)
    assert retried.status_code == 200
    assert retried.json()["status"] == "completed"
    assert retried.json()["attempt_count"] == 2
