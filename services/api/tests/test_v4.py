import json
from datetime import timedelta
import httpx
import pytest
from sqlalchemy import select
from fastapi import HTTPException
from app.db import utcnow, iso
from app.models import AssessmentAttempt, AssessmentInvite, AuditEvent, Submission, ProblemVersion
from app.config import settings
from app.worker import process_submission
from app import coaching, operations
from app.coaching import generate_hint
from app.schemas import HintInput
from test_platform import submit, AcceptAdapter

SQL = "SELECT id, city, amount FROM shipments WHERE status = 'delivered' ORDER BY id;"


def create(client, ids=None, **kw):
    return client.post(
        "/api/assessments",
        json={
            "title": "Backend screening",
            "organization": "Campus Recruiting",
            "description": "Solve the provided problems before the timer ends.",
            "duration_minutes": 30,
            "opens_at": iso(utcnow() - timedelta(minutes=1)),
            "closes_at": iso(utcnow() + timedelta(days=2)),
            "problem_ids": ids or [21],
            **kw,
        },
    )


def invite(owner, aid, label="Candidate one"):
    r = owner.post(f"/api/assessments/{aid}/invites", json={"label": label})
    assert r.status_code == 201, r.text
    return r.json()


def claim(owner, student, aid):
    token = invite(owner, aid)["token"]
    r = student.post("/api/assessments/join", json={"token": token})
    assert r.status_code == 200, r.text
    detail = student.get("/api/assessments/" + aid).json()
    return detail["attempt"]["id"]


def private_question(owner):
    body = {
        "slug": "private-sum",
        "title": "Private Sum",
        "difficulty": "Easy",
        "topics": ["Arrays"],
        "visibility": "private",
        "statement": "Read two integers from standard input and print their sum.",
        "constraints": "Values are between 1 and 100.",
        "starter": {"python": "print(sum(map(int, input().split())))"},
        "hints": ["Use addition."],
        "tests": [
            {"stdin": "1 2", "expected": "3", "sample": True},
            {"stdin": "7 8", "expected": "15", "sample": False},
        ],
    }
    r = owner.post("/api/admin/problems", json=body)
    assert r.status_code == 201, r.text
    return r.json(), body


def test_assessment_invite_timer_scoring_and_reviewer_access(env):
    factory, clients = env
    owner, student, stranger = clients("recruiter"), clients(), clients("bob")
    a = create(owner).json()
    assert stranger.get("/api/assessments/" + a["id"]).status_code == 404
    invitation = invite(owner, a["id"])
    assert student.post("/api/assessments/join", json={"token": invitation["token"]}).status_code == 200
    assert stranger.post("/api/assessments/join", json={"token": invitation["token"]}).status_code == 409
    detail = student.get("/api/assessments/" + a["id"]).json()
    assert detail["problems"] == [] and "invites" not in detail and "report" not in detail
    tid = detail["attempt"]["id"]
    assert submit(student, 21, SQL, language="sql", assessment_attempt_id=tid).status_code == 403
    first = student.post(f"/api/assessment-attempts/{tid}/start").json()
    second = student.post(f"/api/assessment-attempts/{tid}/start").json()
    assert first["expires_at"] == second["expires_at"]
    for _ in range(2):
        r = submit(student, 21, SQL, language="sql", assessment_attempt_id=tid)
        assert r.status_code == 202, r.text
        process_submission(r.json()["id"], factory)
    review = owner.get("/api/assessments/" + a["id"]).json()["report"][0]
    assert (review["score"], review["solved"], review["pending"]) == (100, 1, 0)
    assert owner.get("/api/submissions/" + r.json()["id"]).json()["source"] == SQL
    assert clients("otherrecruiter").get("/api/submissions/" + r.json()["id"]).status_code == 403
    assert stranger.get(f"/api/assessment-attempts/{tid}/submissions").status_code == 403
    assert student.get("/api/dashboard").json()["solved"] == 0
    assert student.post(f"/api/assessment-attempts/{tid}/finish").json()["state"] == "Finished"
    assert submit(student, 21, SQL, language="sql", assessment_attempt_id=tid).status_code == 403
    assert student.get("/api/assessments/" + a["id"]).json()["problems"] == []
    assert owner.get(f"/api/assessments/{a['id']}/report.csv").status_code == 200
    with factory() as db:
        stored = db.get(AssessmentInvite, invitation["id"])
        assert stored.token_hash != invitation["token"] and len(stored.token_hash) == 64


def test_private_bank_never_leaks_and_assessments_freeze_versions(env):
    factory, clients = env
    owner, student, other = clients("recruiter"), clients(), clients("otherrecruiter")
    p, body = private_question(owner)
    assert student.get("/api/problems?limit=100").json()["total"] == 24
    assert student.get("/api/problems/private-sum").status_code == 404
    assert other.get("/api/problems/private-sum").status_code == 404
    assert owner.get("/api/problems/private-sum").status_code == 200
    assert not any(q["id"] == p["id"] for q in other.get("/api/assessment-bank").json()["items"])
    assert create(other, [p["id"]]).status_code == 422
    assert submit(student, p["id"]).status_code == 404
    assert student.get("/api/problems/private-sum/hints").status_code == 403
    a = create(owner, [p["id"]]).json()
    tid = claim(owner, student, a["id"])
    assert student.get("/api/problems/private-sum?attempt=" + tid).status_code == 403
    body["title"] = "Revised Private Sum"
    body["tests"][1]["expected"] = "999"
    assert owner.put("/api/admin/problems/" + str(p["id"]), json=body).status_code == 200
    student.post(f"/api/assessment-attempts/{tid}/start")
    snapshot = student.get("/api/problems/private-sum?attempt=" + tid).json()
    assert snapshot["title"] == "Private Sum" and snapshot["current_version"] == 1
    assert snapshot["samples"] == [{"stdin": "1 2", "expected": "3"}]
    assert "999" not in json.dumps(snapshot) and "tests" not in snapshot
    r = submit(student, p["id"], assessment_attempt_id=tid)
    assert r.status_code == 202, r.text
    with factory() as db:
        assert db.get(ProblemVersion, r.json()["version_id"]).version == 1
    process_submission(r.json()["id"], factory, AcceptAdapter())
    assert owner.get("/api/submissions/" + r.json()["id"]).json()["problem_title"] == "Private Sum"
    teacher = clients("teacher")
    assert (
        teacher.post(
            "/api/contests",
            json={
                "title": "Public contest",
                "description": "No private questions allowed here",
                "starts_at": iso(utcnow()),
                "ends_at": iso(utcnow() + timedelta(days=1)),
                "problem_ids": [p["id"]],
            },
        ).status_code
        == 422
    )
    assert p["id"] not in [r["id"] for r in student.get("/api/dashboard").json()["recommendations"]]


def test_recruiter_role_and_revocation_boundaries(env):
    _, clients = env
    owner, student = clients("recruiter"), clients()
    assert create(student).status_code == 403
    assert create(clients("teacher")).status_code == 403
    assert owner.post("/api/classrooms", json={"title": "Unauthorized classroom"}).status_code == 403
    a = create(owner).json()
    token = invite(owner, a["id"])
    student.post("/api/assessments/join", json={"token": token["token"]})
    tid = student.get("/api/assessments/" + a["id"]).json()["attempt"]["id"]
    student.post(f"/api/assessment-attempts/{tid}/start")
    other = clients("otherrecruiter")
    assert student.get("/api/problems/delivered-shipments/hints").status_code == 403
    assert other.post(f"/api/assessments/{a['id']}/invites/{token['id']}/revoke").status_code == 403
    assert owner.post(f"/api/assessments/{a['id']}/invites/{token['id']}/revoke").status_code == 200
    assert student.get("/api/assessments/" + a["id"]).json()["attempt"]["state"] == "Revoked"
    assert student.get("/api/assessments").json()["invitations"][0]["state"] == "Revoked"
    assert student.get("/api/problems/delivered-shipments/hints").status_code == 200
    assert submit(student, 21, SQL, language="sql", assessment_attempt_id=tid).status_code == 403
    assert student.get("/api/problems/delivered-shipments?attempt=" + tid).status_code == 403


def test_assessment_expiry_and_other_user_attempt(env):
    factory, clients = env
    owner, student, other = clients("recruiter"), clients(), clients("bob")
    a = create(owner).json()
    tid = claim(owner, student, a["id"])
    assert other.post(f"/api/assessment-attempts/{tid}/start").status_code == 404
    student.post(f"/api/assessment-attempts/{tid}/start")
    with factory() as db:
        t = db.get(AssessmentAttempt, tid)
        t.expires_at = utcnow() - timedelta(seconds=1)
        db.commit()
    assert student.post(f"/api/assessment-attempts/{tid}/start").json()["state"] == "Expired"
    assert submit(student, 21, SQL, language="sql", assessment_attempt_id=tid).status_code == 403
    assert student.get("/api/assessments/" + a["id"]).json()["problems"] == []
    assert submit(student, 21, SQL, language="sql", assessment_attempt_id=tid, contest_id="anything").status_code == 422


def test_learning_progress_bookmarks_and_real_sql(env):
    factory, clients = env
    student = clients()
    paths = student.get("/api/learn").json()["paths"]
    assert sum(p["total"] for p in paths) == 24
    assert all(p["completed"] == 0 for p in paths)
    assert student.post("/api/learn/sql-essentials/enroll").json()["enrolled"]
    assert student.post("/api/learn/sql-essentials/enroll").status_code == 200
    assert student.post("/api/learn/not-real/enroll").status_code == 404
    assert student.put("/api/bookmarks/21").status_code == 200
    assert student.put("/api/bookmarks/21").status_code == 200
    assert len(student.get("/api/bookmarks").json()["items"]) == 1
    assert clients("bob").get("/api/bookmarks").json()["items"] == []
    sample = submit(student, 21, SQL, language="sql", mode="run").json()
    process_submission(sample["id"], factory)
    assert student.get("/api/learn").json()["paths"][0]["completed"] == 0
    result = submit(student, 21, SQL, language="sql").json()
    process_submission(result["id"], factory)
    path = student.get("/api/learn").json()["paths"][0]
    assert path["completed"] == 1 and path["next_slug"] == "city-volume"
    assert student.request("DELETE", "/api/bookmarks/21", json={}).status_code == 200
    assert student.get("/api/bookmarks").json()["items"] == []


def test_ai_coaching_requires_consent_and_blocks_assessments(env, monkeypatch):
    _, clients = env
    student, owner = clients(), clients("recruiter")
    body = {"source": SQL, "language": "sql", "goal": "debug", "consent": False}
    assert student.post("/api/problems/delivered-shipments/coach", json=body).status_code == 422
    body["consent"] = True
    assert student.post("/api/problems/delivered-shipments/coach", json=body).status_code == 503
    monkeypatch.setattr(settings, "openai_api_key", "test-key")
    monkeypatch.setattr(settings, "ai_model", "configured-test-model")
    calls = []
    monkeypatch.setattr(coaching, "generate_hint", lambda p, d: calls.append(p) or "Check your filter.")
    assert student.post("/api/problems/delivered-shipments/coach", json=body).json()["hint"] == "Check your filter."
    a = create(owner).json()
    tid = claim(owner, student, a["id"])
    student.post(f"/api/assessment-attempts/{tid}/start")
    assert student.get("/api/problems/delivered-shipments/hints").status_code == 403
    assert student.post("/api/problems/delivered-shipments/coach", json=body).status_code == 403
    assert len(calls) == 1


def test_ai_provider_contract_excludes_hidden_data_and_disables_storage(env, monkeypatch):
    _, clients = env
    p = clients().get("/api/problems/delivered-shipments").json()
    monkeypatch.setattr(settings, "openai_api_key", "test-key")
    monkeypatch.setattr(settings, "ai_model", "configured-test-model")

    def handler(request):
        data = json.loads(request.content)
        assert str(request.url) == "https://api.openai.com/v1/responses"
        assert request.headers["Authorization"] == "Bearer test-key"
        assert data["store"] is False and data["max_output_tokens"] == 1500
        payload = json.loads(data["input"])
        assert set(payload["problem"]) == {"title", "statement", "constraints", "samples", "sql_schema"}
        assert "tests" not in payload["problem"] and "email" not in payload
        return httpx.Response(
            200,
            json={
                "status": "completed",
                "output": [{"type": "message", "content": [{"type": "output_text", "text": "Check the row filter."}]}],
            },
        )

    answer = generate_hint(p, HintInput(source=SQL, language="sql", consent=True), httpx.MockTransport(handler))
    assert answer == "Check the row filter."
    with pytest.raises(HTTPException) as error:
        generate_hint(
            p,
            HintInput(source=SQL, language="sql", consent=True),
            httpx.MockTransport(lambda r: httpx.Response(500, text="secret internal error")),
        )
    assert error.value.status_code == 503 and "secret" not in error.value.detail


def test_operations_role_retry_and_audit(env, monkeypatch):
    factory, clients = env
    student, admin = clients(), clients("admin")
    assert student.get("/api/admin/operations").status_code == 403
    assert clients("recruiter").get("/api/admin/operations").status_code == 403
    r = submit(student).json()
    with factory() as db:
        s = db.get(Submission, r["id"])
        s.verdict = "JUDGE_ERROR"
        s.attempts = 3
        db.commit()
    assert student.post("/api/admin/jobs/" + r["id"] + "/retry").status_code == 403
    calls = []
    monkeypatch.setattr(operations, "enqueue", lambda sid: calls.append(sid))
    result = admin.post("/api/admin/jobs/" + r["id"] + "/retry")
    assert result.status_code == 200 and calls == [r["id"]]
    assert admin.post("/api/admin/jobs/" + r["id"] + "/retry").status_code == 409
    process_submission(r["id"], factory, AcceptAdapter())
    ops = admin.get("/api/admin/operations").json()
    assert ops["counts"]["ACCEPTED"] == 1 and ops["failures"] == []
    assert "source" not in json.dumps(ops) and any(e["action"] == "job.retry" for e in ops["events"])
    assert student.get("/api/ready").json()["status"] == "ready"
    with factory() as db:
        assert db.scalar(select(AuditEvent).where(AuditEvent.action == "job.retry")).target == r["id"]


def test_assessment_opening_and_closing_windows(env):
    from app.models import Assessment

    factory, clients = env
    owner, student = clients("recruiter"), clients()
    future = create(owner, opens_at=iso(utcnow() + timedelta(hours=1))).json()
    tid = claim(owner, student, future["id"])
    assert student.post(f"/api/assessment-attempts/{tid}/start").status_code == 403
    with factory() as db:
        a = db.get(Assessment, future["id"])
        a.opens_at = utcnow() - timedelta(hours=1)
        a.closes_at = utcnow() - timedelta(seconds=1)
        db.commit()
    assert student.get("/api/assessments/" + future["id"]).json()["attempt"]["state"] == "Closed"
    closing = create(owner, closes_at=iso(utcnow() + timedelta(minutes=3))).json()
    tid2 = claim(owner, student, closing["id"])
    started = student.post(f"/api/assessment-attempts/{tid2}/start").json()
    assert started["expires_at"] == closing["closes_at"]
