from collections import defaultdict
from datetime import timedelta
from fastapi import HTTPException
from sqlalchemy import select, func
from .db import utcnow, iso
from .config import settings
from .models import (
    User,
    Problem,
    ProblemVersion,
    Submission,
    Classroom,
    Membership,
    Enrollment,
    Contest,
    Assessment,
    AssessmentAttempt,
    AssessmentInvite,
)


def user_dict(u):
    return {"id": u.id, "name": u.name, "handle": u.handle, "email": u.email, "role": u.role}


def problem_dict(p):
    return {
        key: getattr(p, key)
        for key in ("id", "slug", "title", "difficulty", "topics", "kind", "points", "current_version", "visibility")
    }


def version_for(db, p):
    return db.scalar(
        select(ProblemVersion).where(ProblemVersion.problem_id == p.id, ProblemVersion.version == p.current_version)
    )


def problem_detail(db, p, v=None):
    v = v or version_for(db, p)
    result = problem_dict(p)
    result.update(
        statement=v.statement,
        constraints=v.constraints,
        starter=v.starter,
        time_limit=v.time_limit,
        memory_limit=v.memory_limit,
        sql_schema=v.sql_schema,
    )
    if p.kind == "sql":
        result["samples"] = [
            {"columns": t["columns"], "rows": t["expected"], "dataset": t["display"]}
            for t in v.tests
            if t.get("sample")
        ]
    else:
        result["samples"] = [{"stdin": t["stdin"], "expected": t["expected"]} for t in v.tests if t.get("sample")]
    return result


def submission_dict(s, db, detail=False):
    p = db.get(Problem, s.problem_id)
    result = {
        key: getattr(s, key)
        for key in (
            "id",
            "problem_id",
            "language",
            "mode",
            "verdict",
            "earned_points",
            "max_points",
            "contest_id",
            "assignment_id",
            "assessment_attempt_id",
            "version_id",
        )
    }
    result.update(
        problem_title=p.title, problem_slug=p.slug, created_at=iso(s.created_at), finished_at=iso(s.finished_at)
    )
    if s.assessment_attempt_id:
        attempt = db.get(AssessmentAttempt, s.assessment_attempt_id)
        a = db.get(Assessment, attempt.assessment_id)
        snapshot = next(q for q in a.problems if q["id"] == s.problem_id)
        result.update(assessment_id=a.id, problem_title=snapshot["title"], problem_slug=snapshot["slug"])
    if detail:
        result.update(source=s.source, results=s.results)
    return result


def ensure_hints_allowed(db, p, user):
    if p.visibility != "public":
        raise HTTPException(403, "Hints are unavailable for private assessment questions")
    live = db.scalars(
        select(Contest)
        .join(Enrollment)
        .where(Enrollment.user_id == user.id, Contest.starts_at <= utcnow(), Contest.ends_at > utcnow())
    )
    if any(p.id in c.problem_ids for c in live):
        raise HTTPException(403, "Hints are unavailable while you are enrolled in a live contest using this problem")
    active = db.scalars(
        select(Assessment)
        .join(AssessmentAttempt)
        .join(AssessmentInvite, AssessmentAttempt.invite_id == AssessmentInvite.id)
        .where(
            AssessmentInvite.revoked.is_(False),
            AssessmentAttempt.user_id == user.id,
            AssessmentAttempt.started_at.is_not(None),
            AssessmentAttempt.expires_at > utcnow(),
            AssessmentAttempt.finished_at.is_(None),
        )
    )
    if any(any(q["id"] == p.id for q in a.problems) for a in active):
        raise HTTPException(403, "Hints are unavailable for a question in your active assessment")


def get_or_404(db, model, key):
    item = db.get(model, key)
    if not item:
        raise HTTPException(404, "This item could not be found")
    return item


def validate_problems(db, ids):
    # Shares row locks with revisions so an event cannot race a problem edit.
    rows = db.scalars(select(Problem).where(Problem.id.in_(ids)).order_by(Problem.id).with_for_update()).all()
    if len(rows) != len(ids) or any(p.visibility != "public" for p in rows):
        raise HTTPException(422, "One or more problems do not exist")


def classroom_access(db, cid, user, owner=False):
    c = get_or_404(db, Classroom, cid)
    if c.owner_id == user.id or user.role == "admin":
        return c
    if owner or not db.get(Membership, (cid, user.id)):
        raise HTTPException(403, "You do not have access to this classroom")
    return c


def contest_status(c):
    now = utcnow()
    return "Upcoming" if now < c.starts_at else ("Live" if now < c.ends_at else "Ended")


def contest_dict(db, c, user):
    return {
        "id": c.id,
        "title": c.title,
        "description": c.description,
        "starts_at": iso(c.starts_at),
        "ends_at": iso(c.ends_at),
        "status": contest_status(c),
        "problem_count": len(c.problem_ids),
        "joined": bool(db.get(Enrollment, (c.id, user.id))),
        "participants": db.scalar(select(func.count()).select_from(Enrollment).where(Enrollment.contest_id == c.id)),
    }


def standings(db, c):
    """One accepted result per participant/problem; retries cannot multiply points."""
    users = db.scalars(
        select(User).join(Enrollment, User.id == Enrollment.user_id).where(Enrollment.contest_id == c.id)
    ).all()
    grouped = defaultdict(list)
    for s in db.scalars(
        select(Submission)
        .where(
            Submission.contest_id == c.id,
            Submission.mode == "submit",
            Submission.created_at >= c.starts_at,
            Submission.created_at < c.ends_at,
        )
        .order_by(Submission.created_at, Submission.id)
    ):
        grouped[(s.user_id, s.problem_id)].append(s)
    rows = []
    for u in users:
        score = penalty = solved = 0
        for pid in c.problem_ids:
            attempts = grouped[(u.id, pid)]
            ac = next((s for s in attempts if s.verdict == "ACCEPTED"), None)
            if ac:
                score += ac.earned_points
                solved += 1
                wrong = sum(
                    s.verdict in ("WRONG_ANSWER", "RUNTIME_ERROR", "TIME_LIMIT_EXCEEDED", "COMPILATION_ERROR")
                    and s.created_at < ac.created_at
                    for s in attempts
                )
                penalty += int((ac.created_at - c.starts_at).total_seconds() // 60) + wrong * 20
        rows.append({"handle": u.handle, "name": u.name, "score": score, "solved": solved, "penalty": penalty})
    rows.sort(key=lambda x: (-x["score"], x["penalty"], x["handle"]))
    return [dict(rank=i + 1, **row) for i, row in enumerate(rows[:100])]


def assignment_report(db, assignment):
    users = db.scalars(
        select(User)
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.classroom_id == assignment.classroom_id)
    ).all()
    rows = []
    for u in users:
        pairs = db.execute(
            select(Submission.problem_id, func.max(Submission.earned_points))
            .where(
                Submission.assignment_id == assignment.id,
                Submission.user_id == u.id,
                Submission.mode == "submit",
                Submission.verdict == "ACCEPTED",
                Submission.created_at < assignment.due_at,
            )
            .group_by(Submission.problem_id)
        ).all()
        rows.append(
            {
                "name": u.name,
                "handle": u.handle,
                "solved": len(pairs),
                "total": len(assignment.problem_ids),
                "score": sum(p[1] for p in pairs),
                "solved_ids": [p[0] for p in pairs],
            }
        )
    return sorted(rows, key=lambda x: (-x["score"], x["handle"]))


def solved_problem_ids(user):
    return (
        select(Submission.problem_id)
        .join(Problem)
        .where(
            Submission.user_id == user.id,
            Submission.verdict == "ACCEPTED",
            Submission.mode == "submit",
            Submission.assessment_attempt_id.is_(None),
            Problem.visibility == "public",
        )
        .distinct()
    )


def dashboard(db, user):
    public_ids = select(Problem.id).where(Problem.visibility == "public")
    practice = (
        (Submission.user_id == user.id)
        & Submission.assessment_attempt_id.is_(None)
        & Submission.problem_id.in_(public_ids)
    )
    solved = db.execute(
        select(Submission.problem_id, func.max(Submission.earned_points))
        .where(practice, Submission.verdict == "ACCEPTED", Submission.mode == "submit")
        .group_by(Submission.problem_id)
    ).all()
    ids = {p[0] for p in solved}
    recent = db.scalars(select(Submission).where(practice).order_by(Submission.created_at.desc()).limit(6)).all()
    total = db.scalar(select(func.count()).select_from(Submission).where(practice, Submission.mode == "submit"))
    accepted = db.scalar(
        select(func.count())
        .select_from(Submission)
        .where(practice, Submission.mode == "submit", Submission.verdict == "ACCEPTED")
    )
    days = defaultdict(int)
    for date in db.scalars(
        select(Submission.created_at).where(
            practice,
            Submission.mode == "submit",
            Submission.created_at >= utcnow() - timedelta(days=90),
        )
    ):
        days[date.date().isoformat()] += 1
    streak = 0
    day = utcnow().date()
    if day.isoformat() not in days:
        day -= timedelta(days=1)
    while day.isoformat() in days:
        streak += 1
        day -= timedelta(days=1)
    topics = defaultdict(int)
    for p in db.scalars(select(Problem).where(Problem.id.in_(ids))):
        for topic in p.topics:
            topics[topic] += 1
    recommended = select(Problem).where(Problem.visibility == "public", ~Problem.id.in_(ids))
    if not settings.judge_configured:
        recommended = recommended.order_by((Problem.kind == "sql").desc())
    recommendations = db.scalars(recommended.order_by(Problem.points, Problem.id).limit(3)).all()
    return {
        "solved": len(ids),
        "points": sum(p[1] for p in solved),
        "submissions": total,
        "accepted": accepted,
        "streak": streak,
        "activity": dict(days),
        "topics": dict(topics),
        "solved_ids": list(ids),
        "recent": [submission_dict(s, db) for s in recent],
        "recommendations": [problem_dict(p) for p in recommendations],
    }
