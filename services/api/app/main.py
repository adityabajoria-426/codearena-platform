import csv
import hashlib
import io
import json
import secrets
from datetime import timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Request, Response, Query, Header
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy import select, func, text, cast, String
from sqlalchemy.exc import IntegrityError
from .config import settings
from .db import get_db, utcnow, iso
from .models import (
    User,
    Session,
    Problem,
    ProblemVersion,
    Submission,
    Contest,
    Enrollment,
    Classroom,
    Membership,
    Assignment,
    AuditEvent,
    Assessment,
    AssessmentAttempt,
)
from .security import (
    current_user,
    faculty,
    hash_password,
    verify_password,
    issue_session,
    token_hash,
    limiter,
    DUMMY_HASH,
    optional_user,
    author,
)
from .schemas import (
    Credentials,
    Registration,
    SubmitInput,
    ContestInput,
    ClassroomInput,
    JoinInput,
    AssignmentInput,
    ProblemInput,
)
from .services import (
    user_dict,
    problem_dict,
    problem_detail,
    submission_dict,
    get_or_404,
    version_for,
    validate_problems,
    classroom_access,
    contest_dict,
    contest_status,
    standings,
    dashboard,
    assignment_report,
    ensure_hints_allowed,
)
from .worker import enqueue
from .boundaries import Boundaries
from .cache import catalog_cache
from .account import router as account_router
from .learning import router as learning_router
from .coaching import router as coaching_router
from .operations import router as operations_router
from .assessments import router as assessment_router, attempt_context, owned as assessment_owned


@asynccontextmanager
async def lifespan(app):
    settings.validate()
    yield


app = FastAPI(
    title="Code Arena API",
    version="4.1.0",
    lifespan=lifespan,
    docs_url="/api/docs" if settings.environment != "production" else None,
    openapi_url="/api/openapi.json" if settings.environment != "production" else None,
)


app.add_middleware(Boundaries)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Pydantic's default input field can echo passwords or source code back to clients.
    return JSONResponse(
        {"detail": [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]}, status_code=422
    )


@app.get("/api/health")
def health(db=Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "version": "4.1.0",
        "ai_configured": bool(settings.openai_api_key and settings.ai_model),
        "judge_configured": bool(settings.judge0_url),
        "sql_available": True,
        "languages": ["sql"] + (list(settings.language_ids) if settings.judge0_url else []),
    }


@app.post("/api/auth/register", status_code=201)
def register(data: Registration, request: Request, response: Response, db=Depends(get_db)):
    limiter.check(f"register:{request.client.host}", 10, 3600)
    user = User(
        email=data.email, handle=data.handle, name=data.name.strip(), password_hash=hash_password(data.password)
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email or handle is already registered")
    issue_session(db, user, response)
    return user_dict(user)


@app.post("/api/auth/login")
def login(data: Credentials, request: Request, response: Response, db=Depends(get_db)):
    limiter.check(f"login-peer:{request.client.host}", 300)
    limiter.check(f"login-account:{hashlib.sha256(data.email.encode()).hexdigest()}", 15)
    user = db.scalar(select(User).where(User.email == data.email).with_for_update())
    valid = verify_password(data.password, user.password_hash if user else DUMMY_HASH)
    if not user or not valid:
        raise HTTPException(401, "Email or password is incorrect")
    issue_session(db, user, response)
    return user_dict(user)


@app.post("/api/auth/logout", status_code=204)
def logout(request: Request, response: Response, db=Depends(get_db)):
    session = db.get(Session, token_hash(request.cookies.get("arena_session", "")))
    if session:
        db.delete(session)
        db.commit()
    response.delete_cookie("arena_session", path="/")


@app.get("/api/me")
def me(user=Depends(current_user)):
    return user_dict(user)


@app.get("/api/dashboard")
def home(user=Depends(current_user), db=Depends(get_db)):
    return dashboard(db, user)


@app.get("/api/problems")
def problems(
    response: Response,
    request: Request,
    q: str = Query("", max_length=100),
    difficulty: str = "",
    kind: str = "",
    topic: str = Query("", max_length=40),
    offset: int = Query(0, ge=0),
    limit: int = Query(30, ge=1, le=100),
    db=Depends(get_db),
):
    limiter.check(f"catalog:{request.client.host}", 120)

    def load():
        stmt = select(Problem).where(Problem.visibility == "public")
        if q:
            stmt = stmt.where(Problem.title.ilike("%" + q.replace("%", "").replace("_", "") + "%"))
        if difficulty:
            stmt = stmt.where(Problem.difficulty == difficulty)
        if kind:
            stmt = stmt.where(Problem.kind == kind)
        if topic:
            stmt = stmt.where(cast(Problem.topics, String).contains(json.dumps(topic), autoescape=True))
        total = db.scalar(select(func.count()).select_from(stmt.subquery()))
        items = db.scalars(stmt.order_by(Problem.id).offset(offset).limit(limit)).all()
        return {"items": [problem_dict(p) for p in items], "total": total}

    result, cache_status = catalog_cache.get_or_load([q, difficulty, kind, topic, offset, limit], load)
    response.headers["X-Catalog-Cache"] = cache_status
    return result


@app.get("/api/problems/{slug}")
def problem(slug: str, attempt: str | None = None, user=Depends(optional_user), db=Depends(get_db)):
    p = db.scalar(select(Problem).where(Problem.slug == slug))
    if not p:
        raise HTTPException(404, "Problem not found")
    if attempt:
        if not user:
            raise HTTPException(401, "Sign in to continue")
        a, _ = attempt_context(db, attempt, user)
        snapshot = next((s for s in a.problems if s["id"] == p.id), None)
        if not snapshot:
            raise HTTPException(404, "This assessment does not contain this problem")
        result = problem_detail(db, p, db.get(ProblemVersion, snapshot["version_id"]))
        result.update(snapshot)
        return result
    if p.visibility != "public" and (not user or (user.role != "admin" and p.author_id != user.id)):
        raise HTTPException(404, "Problem not found")
    return problem_detail(db, p)


@app.get("/api/problems/{slug}/hints")
def hints(slug: str, user=Depends(current_user), db=Depends(get_db)):
    p = db.scalar(select(Problem).where(Problem.slug == slug))
    if not p:
        raise HTTPException(404, "Problem not found")
    ensure_hints_allowed(db, p, user)
    return {"hints": version_for(db, p).hints}


@app.post("/api/submissions", status_code=202)
def submit(
    data: SubmitInput,
    idempotency_key: str = Header(min_length=8, max_length=64),
    user=Depends(current_user),
    db=Depends(get_db),
):
    fingerprint = hashlib.sha256(json.dumps(data.model_dump(), sort_keys=True).encode()).hexdigest()
    existing = db.scalar(
        select(Submission).where(Submission.user_id == user.id, Submission.idempotency_key == idempotency_key)
    )
    if existing:
        if existing.fingerprint != fingerprint:
            raise HTTPException(409, "This request key was already used with different code")
        return submission_dict(existing, db, True)
    limiter.check(f"submit:{user.id}", 20)
    # Serialize admission for one account on PostgreSQL, including concurrent clients.
    db.scalar(select(User).where(User.id == user.id).with_for_update())
    active = db.scalar(
        select(func.count())
        .select_from(Submission)
        .where(Submission.user_id == user.id, Submission.verdict.in_(["QUEUED", "RUNNING"]))
    )
    if active >= 5:
        raise HTTPException(429, "Wait for your pending submissions to finish")
    p = get_or_404(db, Problem, data.problem_id)
    v = version_for(db, p)
    max_points = p.points
    if data.assessment_attempt_id:
        a, _ = attempt_context(db, data.assessment_attempt_id, user, lock=True)
        snapshot = next((q for q in a.problems if q["id"] == p.id), None)
        if not snapshot:
            raise HTTPException(403, "This assessment does not contain this problem")
        v = db.get(ProblemVersion, snapshot["version_id"])
        max_points = snapshot["points"]
    elif p.visibility != "public" and user.role != "admin" and p.author_id != user.id:
        raise HTTPException(404, "Problem not found")
    if (p.kind == "sql") != (data.language == "sql"):
        raise HTTPException(422, "Choose a language supported by this problem")
    if data.language != "sql" and (not settings.judge0_url or data.language not in settings.language_ids):
        raise HTTPException(
            503, "Code execution is not configured. Set JUDGE0_URL on the API and worker. SQL Lab is available."
        )
    if data.contest_id:
        c = get_or_404(db, Contest, data.contest_id)
        if contest_status(c) != "Live" or p.id not in c.problem_ids:
            raise HTTPException(403, "This problem is not open for this contest")
        if not db.get(Enrollment, (c.id, user.id)):
            raise HTTPException(403, "Join the contest before submitting")
    if data.assignment_id:
        a = get_or_404(db, Assignment, data.assignment_id)
        classroom_access(db, a.classroom_id, user)
        if a.due_at <= utcnow() or p.id not in a.problem_ids:
            raise HTTPException(403, "This assignment is closed or does not contain this problem")
    submission = Submission(
        user_id=user.id,
        version_id=v.id,
        judge_language_id=settings.language_ids.get(data.language),
        max_points=max_points,
        idempotency_key=idempotency_key,
        fingerprint=fingerprint,
        **data.model_dump(),
    )
    db.add(submission)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(
            select(Submission).where(Submission.user_id == user.id, Submission.idempotency_key == idempotency_key)
        )
        if not existing or existing.fingerprint != fingerprint:
            raise HTTPException(409, "Conflicting submission request")
        return submission_dict(existing, db, True)
    enqueue(submission.id)
    return submission_dict(submission, db, True)


@app.get("/api/submissions")
def history(
    offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), user=Depends(current_user), db=Depends(get_db)
):
    query = select(Submission).where(Submission.user_id == user.id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.order_by(Submission.created_at.desc()).offset(offset).limit(limit)).all()
    return {"items": [submission_dict(s, db) for s in items], "total": total}


@app.get("/api/submissions/{sid}")
def submission(sid: str, user=Depends(current_user), db=Depends(get_db)):
    s = get_or_404(db, Submission, sid)
    if s.user_id != user.id and user.role != "admin":
        attempt = db.get(AssessmentAttempt, s.assessment_attempt_id) if s.assessment_attempt_id else None
        if not attempt or not assessment_owned(db.get(Assessment, attempt.assessment_id), user):
            raise HTTPException(403, "This submission belongs to another user")
    return submission_dict(s, db, True)


@app.get("/api/contests")
def contests(user=Depends(current_user), db=Depends(get_db)):
    return [
        contest_dict(db, c, user) for c in db.scalars(select(Contest).order_by(Contest.starts_at.desc()).limit(100))
    ]


@app.get("/api/contests/{cid}")
def contest(cid: str, user=Depends(current_user), db=Depends(get_db)):
    c = get_or_404(db, Contest, cid)
    result = contest_dict(db, c, user)
    result["problems"] = (
        [problem_dict(db.get(Problem, pid)) for pid in c.problem_ids] if contest_status(c) != "Upcoming" else []
    )
    result["standings"] = standings(db, c)
    return result


@app.post("/api/contests/{cid}/join")
def join_contest(cid: str, user=Depends(current_user), db=Depends(get_db)):
    c = get_or_404(db, Contest, cid)
    if contest_status(c) == "Ended":
        raise HTTPException(403, "This contest has ended")
    if not db.get(Enrollment, (cid, user.id)):
        db.add(Enrollment(contest_id=cid, user_id=user.id))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return contest_dict(db, c, user)


@app.post("/api/contests", status_code=201)
def create_contest(data: ContestInput, user=Depends(faculty), db=Depends(get_db)):
    validate_problems(db, data.problem_ids)
    values = data.model_dump()
    for key in ("starts_at", "ends_at"):
        values[key] = values[key].astimezone(timezone.utc).replace(tzinfo=None)
    if values["ends_at"] <= utcnow():
        raise HTTPException(422, "The contest must end in the future")
    c = Contest(owner_id=user.id, **values)
    db.add(c)
    db.flush()
    db.add(AuditEvent(actor_id=user.id, action="contest.create", target=c.id))
    db.commit()
    return contest_dict(db, c, user)


@app.get("/api/classrooms")
def classrooms(user=Depends(current_user), db=Depends(get_db)):
    ids = select(Membership.classroom_id).where(Membership.user_id == user.id)
    classes = db.scalars(
        select(Classroom)
        .where((Classroom.owner_id == user.id) | Classroom.id.in_(ids))
        .order_by(Classroom.created_at.desc())
    ).all()
    return [
        {
            "id": c.id,
            "title": c.title,
            "owned": c.owner_id == user.id,
            "members": db.scalar(select(func.count()).select_from(Membership).where(Membership.classroom_id == c.id)),
        }
        for c in classes
    ]


@app.post("/api/classrooms", status_code=201)
def create_classroom(data: ClassroomInput, user=Depends(faculty), db=Depends(get_db)):
    c = Classroom(title=data.title, owner_id=user.id, join_code=secrets.token_hex(8))
    db.add(c)
    db.flush()
    db.add(AuditEvent(actor_id=user.id, action="classroom.create", target=c.id))
    db.commit()
    return {"id": c.id, "title": c.title, "join_code": c.join_code}


@app.post("/api/classrooms/join")
def join_classroom(data: JoinInput, user=Depends(current_user), db=Depends(get_db)):
    limiter.check(f"join:{user.id}", 10)
    c = db.scalar(select(Classroom).where(Classroom.join_code == data.code.strip()))
    if not c:
        raise HTTPException(404, "The classroom code is not valid")
    if not db.get(Membership, (c.id, user.id)):
        db.add(Membership(classroom_id=c.id, user_id=user.id))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return {"id": c.id, "title": c.title}


@app.get("/api/classrooms/{cid}")
def classroom(cid: str, user=Depends(current_user), db=Depends(get_db)):
    c = classroom_access(db, cid, user)
    owned = c.owner_id == user.id or user.role == "admin"
    assignments = db.scalars(select(Assignment).where(Assignment.classroom_id == cid).order_by(Assignment.due_at)).all()
    return {
        "id": c.id,
        "title": c.title,
        "owned": owned,
        "join_code": c.join_code if owned else None,
        "assignments": [
            {
                "id": a.id,
                "title": a.title,
                "due_at": iso(a.due_at),
                "problems": [problem_dict(db.get(Problem, pid)) for pid in a.problem_ids],
            }
            for a in assignments
        ],
    }


@app.post("/api/classrooms/{cid}/assignments", status_code=201)
def create_assignment(cid: str, data: AssignmentInput, user=Depends(faculty), db=Depends(get_db)):
    classroom_access(db, cid, user, owner=True)
    validate_problems(db, data.problem_ids)
    due = data.due_at.astimezone(timezone.utc).replace(tzinfo=None)
    if due <= utcnow():
        raise HTTPException(422, "The deadline must be in the future")
    a = Assignment(classroom_id=cid, title=data.title, problem_ids=data.problem_ids, due_at=due)
    db.add(a)
    db.commit()
    return {"id": a.id}


@app.get("/api/assignments/{aid}/report")
def report(aid: str, user=Depends(faculty), db=Depends(get_db)):
    a = get_or_404(db, Assignment, aid)
    classroom_access(db, a.classroom_id, user, owner=True)
    return {"title": a.title, "rows": assignment_report(db, a)}


@app.get("/api/assignments/{aid}/report.csv")
def csv_report(aid: str, user=Depends(faculty), db=Depends(get_db)):
    a = get_or_404(db, Assignment, aid)
    classroom_access(db, a.classroom_id, user, owner=True)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Name", "Handle", "Solved", "Total", "Score"])

    def safe(value):
        v = str(value)
        return "'" + v if v.lstrip().startswith(("=", "+", "-", "@")) else v

    for row in assignment_report(db, a):
        writer.writerow([safe(row[key]) for key in ("name", "handle", "solved", "total", "score")])
    return Response(
        out.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="assignment-report.csv"'},
    )


@app.get("/api/admin/overview")
def admin_overview(user=Depends(faculty), db=Depends(get_db)):
    return {
        "problems": db.scalar(select(func.count()).select_from(Problem)),
        "my_contests": db.scalar(select(func.count()).select_from(Contest).where(Contest.owner_id == user.id)),
        "my_classrooms": db.scalar(select(func.count()).select_from(Classroom).where(Classroom.owner_id == user.id)),
    }


@app.post("/api/admin/problems", status_code=201)
def create_problem(data: ProblemInput, user=Depends(author), db=Depends(get_db)):
    limiter.check(f"author:{user.id}", 10)
    if user.role == "recruiter" and data.visibility != "private":
        raise HTTPException(403, "Recruiters can create private assessment questions")
    if user.role == "faculty" and data.visibility != "public":
        raise HTTPException(403, "Private question banks require a recruiter account")
    points = {"Easy": 100, "Medium": 150, "Hard": 250}[data.difficulty]
    p = Problem(
        slug=data.slug,
        title=data.title,
        difficulty=data.difficulty,
        topics=data.topics,
        points=points,
        author_id=user.id,
        kind="code",
        visibility=data.visibility,
    )
    db.add(p)
    try:
        db.flush()
        db.add(
            ProblemVersion(
                problem_id=p.id,
                version=1,
                statement=data.statement,
                constraints=data.constraints,
                starter=data.starter,
                tests=[t.model_dump() for t in data.tests],
                hints=data.hints,
            )
        )
        db.add(AuditEvent(actor_id=user.id, action="problem.create", target=str(p.id)))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This problem slug is already in use")
    catalog_cache.invalidate()
    return problem_dict(p)


@app.put("/api/admin/problems/{pid}")
def revise_problem(pid: int, data: ProblemInput, user=Depends(author), db=Depends(get_db)):
    p = db.scalar(select(Problem).where(Problem.id == pid).with_for_update())
    if not p:
        raise HTTPException(404, "Problem not found")
    if user.role != "admin" and p.author_id != user.id:
        raise HTTPException(403, "Only the author or admin can revise this problem")
    if p.kind != "code" or data.slug != p.slug:
        raise HTTPException(422, "The slug and problem type cannot change")
    if data.visibility != p.visibility:
        raise HTTPException(422, "Visibility cannot change; create a separate question to publish it")
    # Lock problem definitions throughout any not-yet-ended event referencing them.
    events = db.scalars(select(Contest).where(Contest.ends_at > utcnow())).all()
    assignments = db.scalars(select(Assignment).where(Assignment.due_at > utcnow())).all()
    if any(pid in item.problem_ids for item in [*events, *assignments]):
        raise HTTPException(409, "Problem is used in an open contest or assignment")
    p.current_version += 1
    p.title, p.difficulty, p.topics = data.title, data.difficulty, data.topics
    p.points = {"Easy": 100, "Medium": 150, "Hard": 250}[data.difficulty]
    db.add(
        ProblemVersion(
            problem_id=p.id,
            version=p.current_version,
            statement=data.statement,
            constraints=data.constraints,
            starter=data.starter,
            tests=[t.model_dump() for t in data.tests],
            hints=data.hints,
        )
    )
    db.add(AuditEvent(actor_id=user.id, action="problem.revise", target=str(pid)))
    db.commit()
    catalog_cache.invalidate()
    return problem_dict(p)


app.include_router(assessment_router)

app.include_router(learning_router)
app.include_router(coaching_router)
app.include_router(operations_router)

app.include_router(account_router)
