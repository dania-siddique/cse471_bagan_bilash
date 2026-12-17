"""Shared test setup.

The environment variables MUST be set before `app` is imported, because
app/config.py reads them at import time. So the tests use a throw-away
database and upload folder, never your real bagan_bilash.db.
"""
import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="bagan_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_tmp / 'test.db').as_posix()}"
os.environ["UPLOAD_DIR"] = str(_tmp / "uploads")
os.environ["DELIVERY_MINUTES"] = "3"
os.environ["GUIDE_WEB_LOOKUP"] = "0"   # never call Wikipedia from tests; tests fake it

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402
from app.security import hash_password  # noqa: E402
from app.services import wiki  # noqa: E402
from app.services.plant_guide import ensure_default_guides  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    """Every test starts with empty tables."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as s:
        ensure_default_guides(s)   # the 12 starter guides, like a real first start
    wiki._cache.clear()
    yield


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


def make_user(username: str, password: str = "secret123", admin: bool = False) -> User:
    with SessionLocal() as s:
        user = User(username=username, email=f"{username}@test.com",
                    password_hash=hash_password(password), is_admin=admin)
        s.add(user)
        s.commit()
        s.refresh(user)
        return user


def login_client(username: str, password: str = "secret123") -> TestClient:
    """A browser-like client that is logged in (it keeps the session cookie)."""
    client = TestClient(app)
    r = client.post("/login", data={"login": username, "password": password}, follow_redirects=False)
    assert r.status_code == 303, r.text
    return client


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def alice():
    make_user("alice")
    return login_client("alice")


@pytest.fixture
def bob():
    make_user("bob")
    return login_client("bob")


@pytest.fixture
def admin():
    make_user("boss", admin=True)
    return login_client("boss")
