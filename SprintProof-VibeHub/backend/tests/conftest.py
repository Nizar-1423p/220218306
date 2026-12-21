import os

# Tests always run against a dedicated database, never the dev one.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://sprintproof:devpass@localhost:5433/sprintproof_test",
)

os.environ["BCRYPT_ROUNDS"] = "4"  # fast hashing in tests only

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from alembic import command
from app.db import SessionLocal, engine
from app.main import app
from app.models import Role, User
from app.routers.auth import reset_throttle
from app.security import hash_password

PASSWORD = "Test-Pass-123!"


@pytest.fixture(scope="session", autouse=True)
def migrated():
    """Build the schema through the real Alembic migration, so migrations are tested too."""
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    cfg = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(os.path.dirname(__file__), "..", "alembic"))
    command.upgrade(cfg, "head")
    yield


@pytest.fixture(autouse=True)
def clean():
    reset_throttle()
    yield
    with engine.begin() as conn:
        tables = conn.execute(
            text("select tablename from pg_tables where schemaname='public' and tablename <> 'alembic_version'")
        ).scalars()
        conn.execute(text("TRUNCATE " + ", ".join(tables) + " RESTART IDENTITY CASCADE"))


def make_user(email: str, role: Role, name: str | None = None, active: bool = True) -> User:
    with SessionLocal() as db:
        user = User(
            email=email,
            name=name or email.split("@")[0],
            role=role,
            password_hash=hash_password(PASSWORD),
            is_active=active,
        )
        db.add(user)
        db.commit()
        return user


def login(email: str) -> TestClient:
    client = TestClient(app)
    r = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return client


@pytest.fixture()
def users():
    return {
        "pm": make_user("pm@example.com", Role.pm),
        "ba": make_user("ba@example.com", Role.ba),
        "qa": make_user("qa@example.com", Role.qa),
        "outsider": make_user("outsider@example.com", Role.qa),
    }


@pytest.fixture()
def clients(users):
    return {k: login(u.email) for k, u in users.items()}


@pytest.fixture()
def project(clients, users):
    """A project with pm, ba and qa as members (outsider is not a member)."""
    r = clients["pm"].post("/api/projects", json={"name": "Alpha", "status": "active"})
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    for key in ("ba", "qa"):
        assert clients["pm"].post(f"/api/projects/{pid}/members", json={"user_id": users[key].id}).status_code == 201
    return pid
