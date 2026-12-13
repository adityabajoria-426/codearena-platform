import hashlib
import json
from fastapi import APIRouter, Depends, HTTPException, Header, Query
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from .config import settings
from .db import get_db, utcnow
from .models import (
    Problem,
    ProblemVersion,
    Submission,
    Contest,
    Enrollment,
    Assignment,
    Assessment,
    AssessmentAttempt,
    User,
)
from .security import current_user, limiter
from .schemas import SubmitInput
from .services import (
    submission_dict,
    get_or_404,
    version_for,
    classroom_access,
    contest_status,
)
from .worker import enqueue
from .assessments import attempt_context, owned as assessment_owned

router = APIRouter(prefix="/api", tags=["submissions"])


@router.post("/submissions", status_code=202)
def submit(
    data: SubmitInput,
    idempotency_key: str = Header(min_length=8, max_length=64),
    user=Depends(current_user),
    db=Depends(get_db),
):
    fingerprint = hashlib.sha256(json.dumps(data.model_dump(), sort_keys=True).encode()).hexdigest()
    # Lock one stable row even on the first submission. Check replays and
    # pending capacity under the same lock without blocking judging workers.
    db.scalar(select(User.id).where(User.id == user.id).with_for_update())
    existing = db.scalar(
        select(Submission).where(Submission.user_id == user.id, Submission.idempotency_key == idempotency_key)
    )
    if existing:
        if existing.fingerprint != fingerprint:
            raise HTTPException(409, "This request key was already used with different code")
        return submission_dict(existing, db, True)
    limiter.check(f"submit:{user.id}", 20)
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
    if data.language != "sql" and (not settings.judge_configured or data.language not in settings.language_ids):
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


@router.get("/submissions")
def history(
    offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), user=Depends(current_user), db=Depends(get_db)
):
    query = select(Submission).where(Submission.user_id == user.id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.order_by(Submission.created_at.desc()).offset(offset).limit(limit)).all()
    return {"items": [submission_dict(s, db) for s in items], "total": total}


@router.get("/submissions/{sid}")
def submission(sid: str, user=Depends(current_user), db=Depends(get_db)):
    s = get_or_404(db, Submission, sid)
    if s.user_id != user.id and user.role != "admin":
        attempt = db.get(AssessmentAttempt, s.assessment_attempt_id) if s.assessment_attempt_id else None
        if not attempt or not assessment_owned(db.get(Assessment, attempt.assessment_id), user):
            raise HTTPException(403, "This submission belongs to another user")
    return submission_dict(s, db, True)
