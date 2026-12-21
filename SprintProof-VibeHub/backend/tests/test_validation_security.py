import pytest


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": ""},
        {"name": "x" * 161},
        {"name": "ok", "status": "nonsense"},
        {"name": "ok", "start_date": "2026-02-10", "end_date": "2026-02-01"},
        {"name": "ok", "start_date": "not-a-date"},
    ],
)
def test_project_validation_rejects_bad_input(clients, payload):
    assert clients["pm"].post("/api/projects", json=payload).status_code == 422


def test_user_password_policy_and_email_validation(clients):
    base = {"email": "a@example.com", "name": "A", "role": "qa"}
    assert clients["pm"].post("/api/users", json={**base, "password": "short"}).status_code == 422
    assert (
        clients["pm"]
        .post(
            "/api/users",
            json={**base, "email": "not-an-email", "password": "Longpass-123"},
        )
        .status_code
        == 422
    )
    assert (
        clients["pm"].post("/api/users", json={**base, "role": "admin", "password": "Longpass-123"}).status_code == 422
    )


def test_sql_injection_strings_are_treated_as_plain_text(clients, project):
    base = f"/api/projects/{project}"
    evil = "'; DROP TABLE requirements; --"
    r = clients["ba"].post(f"{base}/requirements", json={"title": evil})
    assert r.status_code == 201 and r.json()["title"] == evil
    found = clients["ba"].get(f"{base}/requirements", params={"q": "' OR '1'='1"})
    assert found.status_code == 200 and found.json() == []
    assert len(clients["ba"].get(f"{base}/requirements", params={"q": "DROP TABLE"}).json()) == 1
    assert clients["ba"].get(f"{base}/requirements").status_code == 200  # table still exists


def test_login_with_injection_payload_fails_cleanly(users):
    from fastapi.testclient import TestClient

    from app.main import app

    r = TestClient(app).post("/api/auth/login", json={"email": "pm@example.com", "password": "' OR '1'='1"})
    assert r.status_code == 401


def test_script_tags_are_stored_and_returned_as_inert_json_text(clients, project):
    payload = "<script>alert(1)</script>"
    r = clients["ba"].post(f"/api/projects/{project}/requirements", json={"title": payload})
    assert r.headers["content-type"].startswith("application/json")
    assert r.json()["title"] == payload  # output escaping is the frontend's job; React escapes text by default


def test_security_headers_present(clients):
    r = clients["pm"].get("/api/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"


def test_unknown_ids_return_404_not_500(clients, project):
    base = f"/api/projects/{project}"
    for path in (
        "/requirements/999",
        "/test-cases/999",
        "/test-runs/999",
        "/epics/999",
    ):
        assert clients["pm"].get(base + path).status_code in (404, 405)
    assert clients["pm"].get("/api/projects/999").status_code == 404


def test_cors_does_not_allow_unknown_origin(clients):
    r = clients["pm"].get("/api/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in r.headers


def test_database_constraints_enforced_below_the_api(users):
    """Constraints live in PostgreSQL itself, not only in validation code."""
    from datetime import date

    import pytest as _pytest
    from sqlalchemy.exc import IntegrityError

    from app.db import SessionLocal
    from app.models import Project, ProjectMember

    with SessionLocal() as db:
        db.add(
            Project(
                name="bad dates",
                created_by=users["pm"].id,
                start_date=date(2026, 5, 2),
                end_date=date(2026, 5, 1),
            )
        )
        with _pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
        p = Project(name="ok", created_by=users["pm"].id)
        db.add(p)
        db.flush()
        db.add_all([ProjectMember(project_id=p.id, user_id=users["ba"].id)] * 1)
        db.flush()
        db.add(ProjectMember(project_id=p.id, user_id=users["ba"].id))
        with _pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
