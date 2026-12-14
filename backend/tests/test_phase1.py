def test_health_and_login_seeded_roles(client, login_as):
    assert client.get("/health").json() == {"status": "ok", "database": "ok"}
    for email, expected_role in [
        ("admin@example.test", "super_admin"),
        ("staff01@example.test", "hr_admin"),
        ("staff03@example.test", "manager"),
        ("staff08@example.test", "employee"),
        ("intern01@example.test", "employee"),
    ]:
        payload = login_as(client, email)
        assert expected_role in payload["user"]["roles"]
        assert "hrflow_refresh" in client.cookies
        assert payload["access_token"]


def test_refresh_rotates_and_logout_revokes_session(client, login_as):
    login_as(client, "staff08@example.test")
    old_refresh = client.cookies["hrflow_refresh"]

    refreshed = client.post("/api/v1/auth/refresh")

    assert refreshed.status_code == 200
    assert client.cookies["hrflow_refresh"] != old_refresh
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_employee_scope_and_manager_team_scope(client, login_as):
    employee = login_as(client, "staff08@example.test")
    own = client.get("/api/v1/employees/me", headers={"Authorization": f"Bearer {employee['access_token']}"})
    visible = client.get("/api/v1/employees", headers={"Authorization": f"Bearer {employee['access_token']}"})
    assert own.status_code == 200
    assert len(visible.json()) == 1
    assert visible.json()[0]["id"] == own.json()["id"]

    manager = login_as(client, "staff03@example.test")
    team = client.get("/api/v1/employees", headers={"Authorization": f"Bearer {manager['access_token']}"})
    assert team.status_code == 200
    assert team.json()
    assert all(item["manager_id"] == manager["user"]["employee_id"] for item in team.json())


def test_employee_cannot_read_other_employee_private_record(client, login_as):
    user = login_as(client, "staff08@example.test")
    response = client.get(
        "/api/v1/employees/00000000-0000-0000-0000-000000000001",
        headers={"Authorization": f"Bearer {user['access_token']}"},
    )
    assert response.status_code == 404


def test_authentication_audit_and_unauthorized_access(client, login_as):
    assert client.get("/api/v1/auth/me").status_code == 401
    admin = login_as(client, "staff01@example.test")
    headers = {"Authorization": f"Bearer {admin['access_token']}"}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    assert client.get("/api/v1/audit-logs", headers=headers).status_code == 200
    assert client.get("/api/v1/audit-logs", headers=headers).json()
    employee = login_as(client, "staff08@example.test")
    forbidden = client.get(
        "/api/v1/audit-logs",
        headers={"Authorization": f"Bearer {employee['access_token']}"},
    )
    assert forbidden.status_code == 403

