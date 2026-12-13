import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.db import Base, get_db
from app.main import app
from app import submissions
from app.config import settings
from app.seed import seed_catalog
from app.models import User
from app.security import hash_password


@pytest.fixture
def env(monkeypatch):
    test_url = os.getenv("TEST_DATABASE_URL")
    if test_url:
        from sqlalchemy.engine import make_url

        if not (make_url(test_url).database or "").endswith("_test"):
            raise RuntimeError("TEST_DATABASE_URL must point to a disposable database ending in _test")
        engine = create_engine(test_url)
        Base.metadata.drop_all(engine)
    else:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    def db_dep():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = db_dep
    from app import observability

    monkeypatch.setattr(observability, "SessionLocal", factory)
    monkeypatch.setattr(settings, "testing", True)
    monkeypatch.setattr(settings, "judge0_url", "https://judge.test")
    monkeypatch.setattr(settings, "openai_api_key", "")
    monkeypatch.setattr(settings, "ai_model", "")
    monkeypatch.setattr(submissions, "enqueue", lambda sid: None)
    with factory() as db:
        seed_catalog(db)
        for handle, role in [
            ("alice", "student"),
            ("bob", "student"),
            ("teacher", "faculty"),
            ("otherteacher", "faculty"),
            ("recruiter", "recruiter"),
            ("otherrecruiter", "recruiter"),
            ("admin", "admin"),
        ]:
            db.add(
                User(
                    email=f"{handle}@example.com",
                    handle=handle,
                    name=handle.title(),
                    role=role,
                    password_hash=hash_password("ValidPassword!42"),
                )
            )
        db.commit()

    def client(handle="alice"):
        c = TestClient(app, headers={"X-Code-Arena": "1", "Origin": "http://localhost:3000"})
        response = c.post("/api/auth/login", json={"email": f"{handle}@example.com", "password": "ValidPassword!42"})
        assert response.status_code == 200, response.text
        return c

    yield factory, client
    app.dependency_overrides.clear()
    if test_url:
        Base.metadata.drop_all(engine)
    engine.dispose()
