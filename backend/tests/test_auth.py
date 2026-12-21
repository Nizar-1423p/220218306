from fastapi.testclient import TestClient

from app.main import app
from app.models import Role
from tests.conftest import PASSWORD, login, make_user


def test_login_success_sets_httponly_cookie_and_hides_hash(users):
    client = TestClient(app)
    r = client.post("/api/auth/login", json={"email": "pm@example.com", "password": PASSWORD})
    assert r.status_code == 200
    body = r.json()
    assert body["role"] == "pm" and "password_hash" not in body
    set_cookie = r.headers["set-cookie"].lower()
    assert "httponly" in set_cookie and "samesite=strict" in set_cookie


def test_wrong_password_and_unknown_user_give_same_error(users):
    client = TestClient(app)
    a = client.post("/api/auth/login", json={"email": "pm@example.com", "password": "nope"})
    b = client.post("/api/auth/login", json={"email": "ghost@example.com", "password": "nope"})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()


def test_inactive_user_cannot_login():
    make_user("off@example.com", Role.qa, active=False)
    r = TestClient(app).post("/api/auth/login", json={"email": "off@example.com", "password": PASSWORD})
    assert r.status_code == 401


def test_login_is_throttled_after_repeated_failures(users):
    client = TestClient(app)
    codes = [
        client.post("/api/auth/login", json={"email": "pm@example.com", "password": "bad"}).status_code
        for _ in range(9)
    ]
    assert codes[:8] == [401] * 8 and codes[8] == 429
    # even the right password is refused while throttled
    ok = client.post("/api/auth/login", json={"email": "pm@example.com", "password": PASSWORD})
    assert ok.status_code == 429


def test_me_requires_authentication_and_logout_clears_session(users):
    assert TestClient(app).get("/api/auth/me").status_code == 401
    client = login("qa@example.com")
    assert client.get("/api/auth/me").json()["email"] == "qa@example.com"
    assert client.post("/api/auth/logout").status_code == 204
    client.cookies.clear()
    assert client.get("/api/auth/me").status_code == 401


def test_tampered_or_garbage_token_is_rejected(users):
    client = TestClient(app)
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-token"}).status_code == 401
    good = login("pm@example.com").cookies.get("access_token")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {good[:-3]}abc"}).status_code == 401


def test_deactivated_user_loses_access_immediately(users, clients):
    assert clients["qa"].get("/api/auth/me").status_code == 200
    r = clients["pm"].patch(f"/api/users/{users['qa'].id}", json={"is_active": False})
    assert r.status_code == 200
    assert clients["qa"].get("/api/auth/me").status_code == 401


def test_every_api_route_except_login_health_docs_requires_auth(users):
    client = TestClient(app)
    open_paths = {
        "/api/auth/login",
        "/api/health",
        "/api/docs",
        "/api/openapi.json",
        "/api/auth/logout",
    }
    for route in app.routes:
        path = getattr(route, "path", "")
        if not path.startswith("/api") or path in open_paths:
            continue
        for method in route.methods - {"HEAD", "OPTIONS"}:
            url = path.replace("{project_id}", "1").replace("{user_id}", "1")
            import re

            url = re.sub(r"\{[^}]+\}", "1", url)
            r = client.request(method, url, json={})
            assert r.status_code == 401, f"{method} {path} -> {r.status_code}"
