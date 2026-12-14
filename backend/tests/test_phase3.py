from datetime import date


def headers(login_as, client, email):
    return {"Authorization": f"Bearer {login_as(client, email)['access_token']}"}


def test_payroll_is_calculated_approved_and_employee_scoped(client, login_as):
    hr = headers(login_as, client, "staff01@example.test")
    employee = headers(login_as, client, "staff08@example.test")
    employee_id = login_as(client, "staff08@example.test")["user"]["employee_id"]
    structure = client.post("/api/v1/payroll/salary-structures", headers=hr, json={
        "employee_id": employee_id, "effective_from": "2026-01-01", "basic": "30000", "hra": "12000", "allowance": "3000", "deduction": "2000"
    })
    assert structure.status_code == 201, structure.text
    assert len(client.get("/api/v1/payroll/salary-structures", headers=hr).json()) >= 1
    assert client.get("/api/v1/payroll/salary-structures", headers=employee).status_code == 403
    period = client.post("/api/v1/payroll/periods", headers=hr, json={"year": 2026, "month": 12})
    assert period.status_code == 201, period.text
    assert len(client.get("/api/v1/payroll/periods", headers=hr).json()) == 1
    assert next(p["net"] for p in period.json()["payslips"] if p["employee_id"] == employee_id) == "43000.00"
    assert client.get("/api/v1/payroll/payslips/me", headers=employee).json() == []
    assert client.post(f"/api/v1/payroll/periods/{period.json()['id']}/approve", headers=hr).status_code == 200
    slips = client.get("/api/v1/payroll/payslips/me", headers=employee)
    assert len(slips.json()) == 1
    pdf = client.get(f"/api/v1/payroll/payslips/{slips.json()[0]['id']}/download", headers=employee)
    assert pdf.status_code == 200 and pdf.headers["content-type"].startswith("application/pdf")


def test_documents_are_employee_scoped_and_require_approval(client, login_as):
    hr = headers(login_as, client, "staff01@example.test")
    employee = headers(login_as, client, "staff08@example.test")
    employee_id = login_as(client, "staff08@example.test")["user"]["employee_id"]
    templates = client.get("/api/v1/payroll/document-templates", headers=hr)
    assert templates.status_code == 200 and templates.json()
    draft = client.post("/api/v1/payroll/documents", headers=hr, json={"employee_id": employee_id, "template_id": templates.json()[0]["id"], "title": "Offer letter"})
    assert draft.status_code == 201
    assert len(client.get("/api/v1/payroll/documents", headers=hr).json()) == 1
    assert client.get("/api/v1/payroll/documents", headers=employee).status_code == 403
    assert client.get("/api/v1/payroll/documents/me", headers=employee).json() == []
    assert client.post(f"/api/v1/payroll/documents/{draft.json()['id']}/approve", headers=hr).status_code == 200
    assert client.post(f"/api/v1/payroll/documents/{draft.json()['id']}/issue", headers=hr).status_code == 200
    documents = client.get("/api/v1/payroll/documents/me", headers=employee)
    assert len(documents.json()) == 1
    assert client.get(f"/api/v1/payroll/documents/{documents.json()[0]['id']}/download", headers=employee).status_code == 200
