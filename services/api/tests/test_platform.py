import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from types import SimpleNamespace
import httpx
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db import utcnow, iso
from app.models import Submission, Contest, ProblemVersion, Assignment
from app.config import settings
from app.worker import process_submission
from app.judge import Judge0, JudgeUnavailable, encode, sql_case
from app.catalog import CATALOG


def submit(client, pid=1, source="print(11)", **kw):
    return client.post(
        "/api/submissions",
        headers={"Idempotency-Key": str(uuid.uuid4())},
        json={"problem_id": pid, "source": source, "language": "python", **kw},
    )


class AcceptAdapter:
    def run(self, source, language, case, version):
        return {
            "verdict": "ACCEPTED",
            "stdout": case["expected"],
            "error": case["stdin"],
            "runtime_ms": 7,
            "memory_kb": 1024,
        }


def test_registration_cannot_escalate_and_logout_invalidates(env):
    _, clients = env
    c = TestClient(app, headers={"X-Code-Arena": "1"})
    body = {
        "email": "new@example.com",
        "password": "StrongPassword!",
        "name": "New User",
        "handle": "newuser",
        "role": "admin",
    }
    assert c.post("/api/auth/register", json=body).status_code == 422
    body.pop("role")
    r = c.post("/api/auth/register", json=body)
    assert r.status_code == 201 and r.json()["role"] == "student"
    assert "HttpOnly" in r.headers["set-cookie"]
    token = c.cookies.get("arena_session")
    assert c.post("/api/auth/logout").status_code == 204
    c.cookies.set("arena_session", token)
    assert c.get("/api/me").status_code == 401


def test_authentication_and_cross_origin_boundaries(env):
    _, clients = env
    c = clients()
    assert c.post("/api/auth/logout", headers={"Origin": "https://attacker.example"}).status_code == 403
    assert c.post("/api/auth/logout", headers={"X-Code-Arena": ""}).status_code == 403
    assert c.get("/api/me").status_code == 200
    assert (
        c.post("/api/auth/login", json={"email": "alice@example.com", "password": "WrongPassword!"}).status_code == 401
    )


def test_catalog_never_serializes_hidden_tests(env):
    _, clients = env
    c = clients()
    p = c.get("/api/problems/array-total").json()
    assert p["samples"] == [{"stdin": "5\n2 7 -3 4 1\n", "expected": "11\n"}]
    assert "tests" not in p and "reference" not in p
    assert "-8" not in str(p["samples"])
    assert c.get("/api/problems?kind=sql").json()["total"] == 4


def test_submission_idempotency_and_collision(env, monkeypatch):
    factory, clients = env
    c = clients()
    published = []
    monkeypatch.setattr("app.submissions.enqueue", published.append)
    key = str(uuid.uuid4())
    body = {"problem_id": 1, "source": "print(11)", "language": "python"}
    a = c.post("/api/submissions", headers={"Idempotency-Key": key}, json=body)
    b = c.post("/api/submissions", headers={"Idempotency-Key": key}, json=body)
    assert a.status_code == 202 and a.json()["id"] == b.json()["id"]
    body["source"] = "print(12)"
    assert c.post("/api/submissions", headers={"Idempotency-Key": key}, json=body).status_code == 409
    assert published == [a.json()["id"]]


def test_pending_limit_is_per_student_and_allows_replays(env):
    _, clients = env
    alice = clients()
    headers = {"Idempotency-Key": str(uuid.uuid4())}
    body = {"problem_id": 1, "source": "print(11)", "language": "python"}
    first = alice.post("/api/submissions", headers=headers, json=body)
    for _ in range(4):
        assert submit(alice).status_code == 202
    assert submit(alice).status_code == 429
    replay = alice.post("/api/submissions", headers=headers, json=body)
    assert replay.json()["id"] == first.json()["id"]
    assert submit(clients("bob")).status_code == 202


def test_concurrent_first_submissions_respect_account_limit(env):
    factory, clients = env
    with factory() as db:
        if db.get_bind().dialect.name != "postgresql":
            pytest.skip("Submission admission relies on PostgreSQL row locks")
    sessions = [clients() for _ in range(7)]
    with ThreadPoolExecutor(max_workers=7) as pool:
        codes = sorted(response.status_code for response in pool.map(submit, sessions))
    assert codes == [202] * 5 + [429] * 2


def test_private_submission_and_hidden_output(env):
    factory, clients = env
    alice, bob = clients(), clients("bob")
    r = submit(alice).json()
    process_submission(r["id"], factory, AcceptAdapter())
    detail = alice.get("/api/submissions/" + r["id"]).json()
    assert detail["verdict"] == "ACCEPTED"
    assert detail["results"][0]["stdout"] == "11\n"
    for case in detail["results"][1:]:
        assert not {"stdout", "expected", "error", "stdin"}.intersection(case)
    assert bob.get("/api/submissions/" + r["id"]).status_code == 403


def test_duplicate_worker_delivery_does_not_award_twice(env):
    factory, clients = env
    c = clients()
    r = submit(c).json()
    process_submission(r["id"], factory, AcceptAdapter())
    process_submission(r["id"], factory, AcceptAdapter())
    with factory() as db:
        assert db.get(Submission, r["id"]).attempts == 1
    again = submit(c).json()
    process_submission(again["id"], factory, AcceptAdapter())
    progress = c.get("/api/dashboard").json()
    assert progress["points"] == 100 and progress["solved"] == 1 and progress["submissions"] == 2


def test_sample_runs_do_not_count_as_solves(env):
    factory, clients = env
    c = clients()
    r = submit(c, mode="run").json()
    process_submission(r["id"], factory, AcceptAdapter())
    detail = c.get("/api/submissions/" + r["id"]).json()
    assert detail["verdict"] == "ACCEPTED" and len(detail["results"]) == 1
    assert detail["earned_points"] == 0
    assert c.get("/api/dashboard").json()["solved"] == 0


def create_contest(teacher):
    return teacher.post(
        "/api/contests",
        json={
            "title": "Test Contest",
            "description": "A valid testing contest",
            "starts_at": iso(utcnow() - timedelta(hours=1)),
            "ends_at": iso(utcnow() + timedelta(hours=1)),
            "problem_ids": [1, 2],
        },
    )


def test_contest_enrollment_deadline_and_distinct_scoring(env):
    factory, clients = env
    c = clients()
    teacher = clients("teacher")
    cid = create_contest(teacher).json()["id"]
    assert submit(c, contest_id=cid).status_code == 403
    assert c.post("/api/contests/" + cid + "/join").status_code == 200
    for _ in range(2):
        r = submit(c, contest_id=cid).json()
        process_submission(r["id"], factory, AcceptAdapter())
    row = c.get("/api/contests/" + cid).json()["standings"][0]
    assert row["score"] == 100 and row["solved"] == 1
    assert submit(c, pid=3, contest_id=cid).status_code == 403
    assert c.get("/api/problems/array-total/hints").status_code == 403
    with factory() as db:
        db.get(Contest, cid).ends_at = utcnow() - timedelta(seconds=1)
        db.commit()
    assert submit(c, contest_id=cid).status_code == 403
    assert c.get("/api/problems/array-total/hints").status_code == 200


def test_classroom_access_and_assignment_grade(env):
    factory, clients = env
    t = clients("teacher")
    c = clients()
    bob = clients("bob")
    other = clients("otherteacher")
    group = t.post("/api/classrooms", json={"title": "Algorithms A1"}).json()
    cid = group["id"]
    assert c.get("/api/classrooms/" + cid).status_code == 403
    assert c.post("/api/classrooms/join", json={"code": group["join_code"]}).status_code == 200
    assert c.get("/api/classrooms/" + cid).json()["join_code"] is None
    assignment = t.post(
        f"/api/classrooms/{cid}/assignments",
        json={"title": "Array practice", "problem_ids": [1], "due_at": iso(utcnow() + timedelta(days=1))},
    ).json()
    aid = assignment["id"]
    assert submit(bob, assignment_id=aid).status_code == 403
    for _ in range(2):
        r = submit(c, assignment_id=aid).json()
        process_submission(r["id"], factory, AcceptAdapter())
    report = t.get("/api/assignments/" + aid + "/report").json()
    assert report["rows"][0]["score"] == 100 and report["rows"][0]["solved"] == 1
    assert c.get("/api/assignments/" + aid + "/report").status_code == 403
    assert other.get("/api/assignments/" + aid + "/report.csv").status_code == 403
    assert "Alice,alice,1,1,100" in t.get("/api/assignments/" + aid + "/report.csv").text
    with factory() as db:
        db.get(Assignment, aid).due_at = utcnow() - timedelta(seconds=1)
        db.commit()
    assert submit(c, assignment_id=aid).status_code == 403


def test_sql_full_workflow_without_external_judge(env, monkeypatch):
    factory, clients = env
    monkeypatch.setattr(settings, "judge0_url", "")
    c = clients()
    assert c.get("/api/dashboard").json()["recommendations"][0]["kind"] == "sql"
    p = c.get("/api/problems/delivered-shipments").json()
    r = submit(
        c,
        pid=p["id"],
        source="SELECT id,city,amount FROM shipments WHERE status='delivered' ORDER BY id",
        language="sql",
    )
    assert r.status_code == 202
    process_submission(r.json()["id"], factory)
    detail = c.get("/api/submissions/" + r.json()["id"]).json()
    assert detail["verdict"] == "ACCEPTED" and len(detail["results"]) == 2
    assert detail["results"][0]["rows"][0] == [1, "Ahmedabad", 120]
    assert detail["results"][0]["expected_columns"] == ["id", "city", "amount"]
    assert not {"rows", "expected", "expected_columns", "ordered"}.intersection(detail["results"][1])
    assert submit(c).status_code == 503


def test_personal_catalog_filters_precede_pagination_and_stay_private(env, monkeypatch):
    factory, clients = env
    alice, bob = clients(), clients("bob")
    assert TestClient(app).get("/api/problems?progress=saved").status_code == 401
    alice.put("/api/bookmarks/21", json={})
    for pid, mode in [(1, "run"), (2, "submit"), (3, "submit")]:
        process_submission(submit(alice, pid=pid, mode=mode).json()["id"], factory, AcceptAdapter())
    monkeypatch.setattr(settings, "testing", False)
    page = alice.get("/api/problems?progress=solved&limit=1&offset=1")
    assert page.headers["X-Catalog-Cache"] == "bypass"
    assert page.json()["total"] == 2 and page.json()["items"][0]["id"] == 3
    assert alice.get("/api/problems?progress=unsolved").json()["total"] == len(CATALOG) - 2
    saved = alice.get("/api/problems?progress=saved&kind=sql&q=filtering").json()
    assert [p["id"] for p in saved["items"]] == [21]
    for progress in ("solved", "saved"):
        assert bob.get("/api/problems?progress=" + progress).json()["items"] == []
    assert alice.get("/api/problems?q=%25").json()["total"] == 0


@pytest.mark.parametrize("query", ["SELECT CAST(id AS BLOB) FROM shipments", "SELECT 1e999", "-- no query"])
def test_invalid_sql_result_still_finishes_and_can_be_opened(env, query):
    factory, clients = env
    c = clients()
    sid = submit(c, pid=21, language="sql", source=query).json()["id"]
    process_submission(sid, factory)
    result = c.get("/api/submissions/" + sid).json()
    assert result["verdict"] == "RUNTIME_ERROR"
    assert result["results"][0]["error"]
    assert "error" not in result["results"][1]


def test_non_executable_source_is_rejected_before_queueing(env):
    _, clients = env
    c = clients()
    for source in (" \n  ", "print(1)\x00"):
        assert submit(c, source=source).status_code == 422
    assert c.get("/api/submissions").json()["total"] == 0


@pytest.mark.parametrize(
    "query",
    [
        "DROP TABLE shipments",
        "ATTACH DATABASE '/tmp/leak.db' AS leak",
        "SELECT load_extension('x')",
        "PRAGMA database_list",
        "DELETE FROM shipments",
        "SELECT * FROM shipments; DROP TABLE shipments",
        "SELECT randomblob(1000000000)",
        "WITH RECURSIVE x(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM x) SELECT SUM(n) FROM x",
    ],
)
def test_sql_rejects_writes_file_access_and_unbounded_queries(query):
    case = CATALOG[-4]["tests"][0]
    assert sql_case(query, case)["verdict"] in ("RUNTIME_ERROR", "TIME_LIMIT_EXCEEDED")


def test_judge_adapter_base64_limits_and_verdicts():
    captured = []

    def handler(request):
        captured.append(request)
        if request.method == "POST":
            return httpx.Response(201, json={"token": "test-token"})
        return httpx.Response(200, json={"status": {"id": 3}, "stdout": "MTEK", "time": "0.01", "memory": 1024})

    client = httpx.Client(base_url="https://judge.test", transport=httpx.MockTransport(handler))
    adapter = Judge0(client)
    version = SimpleNamespace(time_limit=2, memory_limit=131072)
    r = adapter.run("print(11)", 71, {"stdin": "", "expected": "11"}, version)
    assert r["verdict"] == "ACCEPTED" and r["runtime_ms"] == 10
    import json

    body = json.loads(captured[0].content)
    assert body["enable_network"] is False and body["memory_limit"] == 131072 and body["source_code"] != "print(11)"
    assert "expected_output" not in body
    r = adapter.run("print(11)", 71, {"stdin": "", "expected": "12"}, version)
    assert r["verdict"] == "WRONG_ANSWER"


def test_judge_compares_beyond_the_display_limit():
    def handler(request):
        if request.method == "POST":
            return httpx.Response(201, json={"token": "test-token"})
        return httpx.Response(200, json={"status": {"id": 3}, "stdout": encode("1" + " " * 16000 + "2")})

    version = SimpleNamespace(time_limit=2, memory_limit=131072)
    with httpx.Client(base_url="https://judge.test", transport=httpx.MockTransport(handler)) as client:
        result = Judge0(client).run("example", 71, {"stdin": "", "expected": "1"}, version)
    assert result["verdict"] == "WRONG_ANSWER"
    assert result["stdout"].endswith("(truncated)")


def test_judge_failure_retries_then_terminal_error(env):
    class Unavailable:
        def run(self, *args):
            raise JudgeUnavailable()

    factory, clients = env
    c = clients()
    r = submit(c).json()
    for _ in range(3):
        process_submission(r["id"], factory, Unavailable())
    detail = c.get("/api/submissions/" + r["id"]).json()
    assert detail["verdict"] == "JUDGE_ERROR" and detail["earned_points"] == 0


def test_stale_worker_lease_is_recovered(env):
    factory, clients = env
    c = clients()
    r = submit(c).json()
    with factory() as db:
        s = db.get(Submission, r["id"])
        s.verdict = "RUNNING"
        s.lease_until = utcnow() - timedelta(seconds=1)
        s.lease_token = "dead-worker"
        db.commit()
    process_submission(r["id"], factory, AcceptAdapter())
    assert c.get("/api/submissions/" + r["id"]).json()["verdict"] == "ACCEPTED"


def test_role_and_context_validation(env):
    _, clients = env
    c = clients()
    assert c.post("/api/classrooms", json={"title": "Forbidden class"}).status_code == 403
    assert create_contest(c).status_code == 403
    assert submit(c, contest_id="x", assignment_id="y").status_code == 422
    assert submit(c, pid=1, language="sql").status_code == 422


def test_problem_revision_preserves_submission_snapshot(env):
    factory, clients = env
    t = clients("teacher")
    c = clients()
    body = {
        "slug": "new-sum",
        "title": "New Sum",
        "difficulty": "Easy",
        "topics": ["Arrays"],
        "statement": "Read one integer and print that integer unchanged.",
        "constraints": "One integer.",
        "starter": {"python": "print(input())"},
        "tests": [{"stdin": "1", "expected": "1", "sample": True}, {"stdin": "2", "expected": "2", "sample": False}],
    }
    p = t.post("/api/admin/problems", json=body)
    assert p.status_code == 201, p.text
    assert t.post("/api/admin/problems", json=body).status_code == 409
    sid = submit(c, pid=p.json()["id"]).json()["id"]
    body["tests"][1]["expected"] = "3"
    revised = t.put("/api/admin/problems/" + str(p.json()["id"]), json=body)
    assert revised.status_code == 200 and revised.json()["current_version"] == 2
    with factory() as db:
        s = db.get(Submission, sid)
        v = db.get(ProblemVersion, s.version_id)
        assert v.version == 1 and v.tests[1]["expected"] == "2"
    assert clients("otherteacher").put("/api/admin/problems/" + str(p.json()["id"]), json=body).status_code == 403


def test_pending_submission_limit(env):
    _, clients = env
    c = clients()
    for _ in range(5):
        assert submit(c).status_code == 202
    assert submit(c).status_code == 429
