import json
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request, Response, Query
from sqlalchemy import select, func, cast, String
from sqlalchemy.exc import IntegrityError
from .db import get_db, utcnow
from .models import Problem, ProblemVersion, Contest, Assignment, AuditEvent, Bookmark
from .security import current_user, optional_user, author, limiter
from .schemas import ProblemInput
from .services import (
    problem_dict,
    problem_detail,
    version_for,
    ensure_hints_allowed,
    solved_problem_ids,
)
from .cache import catalog_cache
from .assessments import attempt_context

router = APIRouter(prefix="/api", tags=["problems"])


@router.get("/problems")
def problems(
    response: Response,
    request: Request,
    q: str = Query("", max_length=100),
    difficulty: str = "",
    kind: str = "",
    topic: str = Query("", max_length=40),
    progress: Literal["all", "solved", "unsolved", "saved"] = "all",
    offset: int = Query(0, ge=0),
    limit: int = Query(30, ge=1, le=100),
    db=Depends(get_db),
):
    limiter.check(f"catalog:{request.client.host}", 120)
    user = current_user(request, db) if progress != "all" else None
    q = q.strip()

    def load():
        stmt = select(Problem).where(Problem.visibility == "public")
        if q:
            stmt = stmt.where(
                Problem.title.icontains(q, autoescape=True) | cast(Problem.topics, String).icontains(q, autoescape=True)
            )
        if difficulty:
            stmt = stmt.where(Problem.difficulty == difficulty)
        if kind:
            stmt = stmt.where(Problem.kind == kind)
        if topic:
            stmt = stmt.where(cast(Problem.topics, String).contains(json.dumps(topic), autoescape=True))
        if progress == "saved":
            stmt = stmt.where(Problem.id.in_(select(Bookmark.problem_id).where(Bookmark.user_id == user.id)))
        elif progress in ("solved", "unsolved"):
            solved = Problem.id.in_(solved_problem_ids(user))
            stmt = stmt.where(solved if progress == "solved" else ~solved)
        total = db.scalar(select(func.count()).select_from(stmt.subquery()))
        items = db.scalars(stmt.order_by(Problem.id).offset(offset).limit(limit)).all()
        return {"items": [problem_dict(p) for p in items], "total": total}

    # Never read or populate the shared catalog cache with a student's progress.
    if user:
        response.headers["X-Catalog-Cache"] = "bypass"
        return load()
    result, cache_status = catalog_cache.get_or_load([q, difficulty, kind, topic, offset, limit], load)
    response.headers["X-Catalog-Cache"] = cache_status
    return result


@router.get("/problems/{slug}")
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
        result["assessment_id"] = a.id
        return result
    if p.visibility != "public" and (not user or (user.role != "admin" and p.author_id != user.id)):
        raise HTTPException(404, "Problem not found")
    return problem_detail(db, p)


@router.get("/problems/{slug}/hints")
def hints(slug: str, user=Depends(current_user), db=Depends(get_db)):
    p = db.scalar(select(Problem).where(Problem.slug == slug))
    if not p:
        raise HTTPException(404, "Problem not found")
    ensure_hints_allowed(db, p, user)
    return {"hints": version_for(db, p).hints}


@router.post("/admin/problems", status_code=201)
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
        if db.scalar(select(Problem.id).where(Problem.slug == data.slug)) is None:
            raise
        raise HTTPException(409, "This problem slug is already in use")
    catalog_cache.invalidate()
    return problem_dict(p)


@router.put("/admin/problems/{pid}")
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
