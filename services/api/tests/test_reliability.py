"""Cross-component security and reliability checks for v4.1."""

import asyncio
from datetime import timedelta
import pytest
from fastapi import HTTPException
from sqlalchemy import select, func
from redis.exceptions import ConnectionError as RedisConnectionError
from app import main, boundaries, observability
from app.boundaries import Boundaries, MAX_BODY
from app.cache import CatalogCache, catalog_cache
from app.config import settings, Settings
from app.db import utcnow
from app.models import Notification, Session, ErrorEvent, AuditEvent, Submission
from app.security import RateLimiter, limiter
from app.worker import process_submission, maintenance
from test_platform import submit


def sql(client, **kw):
    return submit(
        client,
        problem_id=21,
        language="sql",
        source="SELECT id, city, amount FROM shipments WHERE status = 'delivered' ORDER BY id;",
        **kw,
    ).json()["id"]


def test_password_change_rotates_session_and_revokes_other_devices(env):
    factory, clients = env
    alice, other, bob = clients(), clients(), clients("bob")
    token = alice.cookies.get("arena_session")
    assert alice.get("/api/account/security").json()["active_sessions"] == 2
    assert (
        alice.post(
            "/api/account/password", json={"current_password": "WrongPassword!42", "new_password": "NewPassword!42"}
        ).status_code
        == 400
    )
    assert other.get("/api/me").status_code == 200
    assert (
        alice.post(
            "/api/account/password", json={"current_password": "ValidPassword!42", "new_password": "NewPassword!42"}
        ).status_code
        == 204
    )
    assert alice.cookies.get("arena_session") != token
    assert alice.get("/api/me").status_code == 200 and other.get("/api/me").status_code == 401
    assert bob.get("/api/me").status_code == 200
    assert (
        alice.post("/api/auth/login", json={"email": "alice@example.com", "password": "ValidPassword!42"}).status_code
        == 401
    )
    assert (
        alice.post("/api/auth/login", json={"email": "alice@example.com", "password": "NewPassword!42"}).status_code
        == 200
    )
    with factory() as db:
        assert (
            db.scalar(
                select(func.count()).select_from(AuditEvent).where(AuditEvent.action == "account.password_changed")
            )
            == 1
        )


def test_revoke_others_and_limit_active_sessions(env):
    factory, clients = env
    alice, other, bob = clients(), clients(), clients("bob")
    assert alice.post("/api/account/logout-others", json={}).status_code == 204
    assert alice.get("/api/account/security").json()["active_sessions"] == 1
    assert other.get("/api/me").status_code == 401 and bob.get("/api/me").status_code == 200
    for _ in range(10):
        clients()
    assert alice.get("/api/me").status_code == 401
    with factory() as db:
        assert db.scalar(select(func.count()).select_from(Session)) == 11


def test_notifications_follow_verdict_commit_are_private_and_idempotent(env):
    factory, clients = env
    alice, bob = clients(), clients("bob")
    sid = sql(alice)
    assert alice.get("/api/notifications").json()["unread"] == 0
    process_submission(sid, factory)
    process_submission(sid, factory)
    inbox = alice.get("/api/notifications").json()
    assert inbox["unread"] == 1 and len(inbox["items"]) == 1
    n = inbox["items"][0]
    assert n["href"] == "/submissions/" + sid and "accepted" in n["message"]
    assert bob.get("/api/notifications").json()["items"] == []
    assert bob.post(f"/api/notifications/{n['id']}/read", json={}).status_code == 404
    assert alice.post(f"/api/notifications/{n['id']}/read", json={}).status_code == 204
    assert alice.get("/api/notifications").json()["unread"] == 0
    process_submission(sql(alice, mode="run"), factory)
    assert len(alice.get("/api/notifications").json()["items"]) == 1
    process_submission(sql(alice), factory)
    assert alice.get("/api/notifications?limit=1").json()["has_more"]
    assert alice.post("/api/notifications/read-all", json={}).status_code == 204
    assert alice.get("/api/notifications").json()["unread"] == 0


def test_retention_preserves_recent_events_and_submission_history(env):
    factory, clients = env
    sid = sql(clients())
    process_submission(sid, factory)
    with factory() as db:
        db.scalar(select(Notification)).created_at = utcnow() - timedelta(days=91)
        for name, days in [("old", 31), ("recent", 1)]:
            db.add(
                ErrorEvent(
                    id=name,
                    component="api",
                    operation="GET /api/dashboard",
                    error_type="RuntimeError",
                    created_at=utcnow() - timedelta(days=days),
                )
            )
        db.commit()
    maintenance(factory)
    with factory() as db:
        assert db.scalar(select(func.count()).select_from(Notification)) == 0
        assert db.get(ErrorEvent, "old") is None and db.get(ErrorEvent, "recent") is not None
        assert db.get(Submission, sid).verdict == "ACCEPTED"


@pytest.mark.parametrize(
    "chunks,length,expected",
    [([b"a" * (MAX_BODY // 2 + 1)] * 2, "1", 413), ([b"abc"], "1", 400), ([b""], "-1", 400), ([b""], "0", 204)],
)
def test_actual_body_limits_before_application(chunks, length, expected, monkeypatch):
    calls, output = [], []
    monkeypatch.setattr(boundaries, "event", lambda *a, **kw: None)

    async def endpoint(scope, receive, send):
        calls.append(True)
        await send({"type": "http.response.start", "status": 204, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    async def run():
        messages = [{"type": "http.request", "body": c, "more_body": i < len(chunks) - 1} for i, c in enumerate(chunks)]

        async def receive():
            return messages.pop(0)

        async def send(message):
            output.append(message)

        scope = {
            "type": "http",
            "method": "POST",
            "path": "/api/test",
            "headers": [(b"x-code-arena", b"1"), (b"content-length", length.encode())],
        }
        await Boundaries(endpoint)(scope, receive, send)

    asyncio.run(run())
    assert output[0]["status"] == expected and bool(calls) == (expected == 204)
    headers = dict(output[0]["headers"])
    assert headers[b"cache-control"] == b"no-store" and len(headers[b"x-request-id"]) == 32


def test_errors_are_correlated_sanitized_and_admin_only(env, monkeypatch):
    _, clients = env
    alice, admin = clients(), clients("admin")
    logged = []
    monkeypatch.setattr(observability.logger, "info", logged.append)

    def broken(*args):
        raise RuntimeError("SECRET-password-token-source")

    monkeypatch.setattr(main, "dashboard", broken)
    result = alice.get(
        "/api/dashboard?password=SECRET-password-token-source", headers={"X-Request-ID": "client-controlled"}
    )
    assert result.status_code == 500 and "SECRET" not in result.text
    reference = result.headers["X-Request-ID"]
    assert reference != "client-controlled" and result.json()["request_id"] == reference
    assert "SECRET" not in "".join(logged) and "password=" not in "".join(logged)
    ops = admin.get("/api/admin/operations").json()
    assert ops["errors_24h"] == 1 and ops["errors"][0]["id"] == reference and ops["alerts"]
    assert ops["errors"][0]["operation"] == "GET /api/dashboard"
    assert alice.get("/api/admin/operations").status_code == 403
    invalid = alice.post(
        "/api/account/password", json={"current_password": "SECRET", "new_password": "x", "secret": "SECRET"}
    )
    assert invalid.status_code == 422 and "SECRET" not in invalid.text
    assert all("input" not in e for e in invalid.json()["detail"])


def test_catalog_cache_only_public_data_and_invalidation(env, monkeypatch):
    _, clients = env
    alice, owner, teacher = clients(), clients("recruiter"), clients("teacher")
    from test_v4 import private_question

    _, body = private_question(owner)
    monkeypatch.setattr(settings, "testing", False)
    monkeypatch.setattr(limiter, "check", lambda *a, **kw: None)
    catalog_cache.invalidate()
    try:
        first, second = alice.get("/api/problems"), alice.get("/api/problems")
        assert first.headers["X-Catalog-Cache"] == "miss" and second.headers["X-Catalog-Cache"] == "hit"
        assert first.json() == second.json() and all(p["visibility"] == "public" for p in second.json()["items"])
        assert second.headers["Cache-Control"] == "no-store"
        body.update(slug="new-public-sum", title="Public Sum", visibility="public")
        assert teacher.post("/api/admin/problems", json=body).status_code == 201
        fresh = alice.get("/api/problems")
        assert fresh.headers["X-Catalog-Cache"] == "miss"
        assert fresh.json()["total"] == first.json()["total"] + 1
    finally:
        catalog_cache.invalidate()


def test_cache_bound_expiry_and_safe_redis_failure(monkeypatch):
    monkeypatch.setattr(settings, "testing", False)
    monkeypatch.setattr(settings, "queue_mode", "local")
    cache = CatalogCache()
    monkeypatch.setattr("app.cache.time.monotonic", lambda: 100)
    cache.get_or_load(["one"], lambda: {"value": 1})
    assert cache.get_or_load(["one"], lambda: {"value": 2}) == ({"value": 1}, "hit")
    monkeypatch.setattr("app.cache.time.monotonic", lambda: 401)
    assert cache.get_or_load(["one"], lambda: {"value": 2}) == ({"value": 2}, "miss")
    for n in range(130):
        cache.get_or_load([n], lambda: {})
    assert len(cache.local) == 128

    def unavailable():
        raise RedisConnectionError("secret-redis-url")

    monkeypatch.setattr(settings, "queue_mode", "celery")
    monkeypatch.setattr(cache, "client", unavailable)
    assert cache.get_or_load([], lambda: {"items": []}) == ({"items": []}, "bypass")


def test_rate_windows_and_fail_closed_redis_outage(monkeypatch):
    monkeypatch.setattr(settings, "testing", False)
    monkeypatch.setattr(settings, "environment", "development")
    monkeypatch.setattr("app.security.time.time", lambda: 100)
    limiter = RateLimiter()
    limiter.check("account", 1, 60)
    limiter.check("account", 1, 3600)
    with pytest.raises(HTTPException) as error:
        limiter.check("account", 1, 60)
    assert error.value.status_code == 429 and 1 <= int(error.value.headers["Retry-After"]) <= 60
    monkeypatch.setattr("app.security.time.time", lambda: 121)
    limiter.check("account", 1, 60)
    with pytest.raises(HTTPException):
        limiter.check("account", 1, 3600)

    class Unavailable:
        def eval(self, *args):
            raise RedisConnectionError("secret-redis-url")

    limiter.redis = Unavailable()
    monkeypatch.setattr(settings, "environment", "production")
    with pytest.raises(HTTPException) as error:
        limiter.check("account")
    assert error.value.status_code == 503 and "secret" not in error.value.detail


def test_production_rejects_insecure_defaults():
    config = Settings(
        environment="production",
        queue_mode="celery",
        web_origin="https://arena.example",
        secure_cookies=True,
        database_url="postgresql+psycopg://arena:local-development-change-me@db/codearena",
    )
    with pytest.raises(RuntimeError, match="unique database password"):
        config.validate()
    config.database_url = "postgresql+psycopg://arena:unique-test-password-with-32-chars@db/codearena"
    config.validate()


def test_worker_failure_reference_and_retry_update_one_notification(env, monkeypatch):
    from app import operations
    from test_platform import AcceptAdapter

    factory, clients = env
    alice, admin = clients(), clients("admin")
    monkeypatch.setattr(operations, "enqueue", lambda sid: None)

    class Broken:
        def run(self, *args):
            raise RuntimeError("private source and provider key")

    sid = submit(alice).json()["id"]
    process_submission(sid, factory, Broken())
    inbox = alice.get("/api/notifications").json()
    assert inbox["unread"] == 1 and "judge error" in inbox["items"][0]["message"]
    ops = admin.get("/api/admin/operations").json()
    assert ops["errors"][0]["component"] == "worker"
    assert "private source" not in str(ops)
    assert admin.post(f"/api/admin/jobs/{sid}/retry", json={}).status_code == 200
    process_submission(sid, factory, AcceptAdapter())
    final = alice.get("/api/notifications").json()
    assert len(final["items"]) == 1 and "accepted" in final["items"][0]["message"]


def test_lost_worker_lease_cannot_publish_result_or_notification(env):
    from test_platform import AcceptAdapter

    factory, clients = env
    alice = clients()
    sid = submit(alice).json()["id"]

    class LostLease(AcceptAdapter):
        def run(self, *args):
            with factory() as db:
                db.get(Submission, sid).lease_token = "replacement-worker"
                db.commit()
            return super().run(*args)

    process_submission(sid, factory, LostLease())
    assert alice.get("/api/submissions/" + sid).json()["verdict"] == "RUNNING"
    assert alice.get("/api/notifications").json()["items"] == []


def test_local_judge_is_explicit_and_development_only():
    local = Settings(environment="development", queue_mode="local", local_judge=True, judge0_url="")
    local.validate()
    assert local.judge_configured
    for key, value in [("environment", "production"), ("queue_mode", "celery"), ("judge0_url", "https://judge.test")]:
        original = getattr(local, key)
        setattr(local, key, value)
        with pytest.raises(RuntimeError, match="Local judging"):
            local.validate()
        setattr(local, key, original)
