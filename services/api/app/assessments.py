"""Invite-only timed assessments with frozen problem versions and owner-scoped reports."""

import csv
import io
import secrets
from datetime import timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from .db import get_db, utcnow, iso
from .models import Assessment, AssessmentInvite, AssessmentAttempt, Problem, Submission, User, AuditEvent
from .schemas import AssessmentInput, InviteInput, AcceptInviteInput
from .security import current_user, recruiter, token_hash, limiter
from .services import get_or_404, problem_dict, version_for, submission_dict

router = APIRouter(prefix="/api")


def owned(a, user):
    return user.role == "admin" or (user.role == "recruiter" and a.owner_id == user.id)


def owner_access(db, aid, user):
    a = get_or_404(db, Assessment, aid)
    if not owned(a, user):
        raise HTTPException(403, "This assessment belongs to another recruiter")
    return a


def attempt_context(db, tid, user, *, active=True, lock=False):
    stmt = select(AssessmentAttempt).where(AssessmentAttempt.id == tid)
    if lock:
        stmt = stmt.with_for_update()
    attempt = db.scalar(stmt)
    if not attempt or attempt.user_id != user.id:
        raise HTTPException(404, "Assessment attempt not found")
    a = db.get(Assessment, attempt.assessment_id)
    invite = db.get(AssessmentInvite, attempt.invite_id)
    if invite.revoked:
        raise HTTPException(403, "This invitation has been revoked")
    if active and (not attempt.started_at or attempt.finished_at or utcnow() >= attempt.expires_at):
        raise HTTPException(403, "Start the assessment first, or its time has ended")
    return a, attempt


def attempt_state(t, assessment=None):
    if t.finished_at:
        return "Finished"
    if not t.started_at:
        return "Closed" if assessment and utcnow() >= assessment.closes_at else "Ready"
    return "Expired" if utcnow() >= t.expires_at else "In progress"


def summary(a):
    return {
        "id": a.id,
        "title": a.title,
        "organization": a.organization,
        "description": a.description,
        "duration_minutes": a.duration_minutes,
        "opens_at": iso(a.opens_at),
        "closes_at": iso(a.closes_at),
        "problem_count": len(a.problems),
        "max_score": sum(p["points"] for p in a.problems),
    }


def report_rows(db, a):
    attempts = db.scalars(
        select(AssessmentAttempt).where(AssessmentAttempt.assessment_id == a.id).order_by(AssessmentAttempt.created_at)
    ).all()
    scores = db.execute(
        select(Submission.assessment_attempt_id, Submission.problem_id, func.max(Submission.earned_points))
        .where(
            Submission.assessment_attempt_id.in_([t.id for t in attempts]),
            Submission.mode == "submit",
            Submission.verdict == "ACCEPTED",
        )
        .group_by(Submission.assessment_attempt_id, Submission.problem_id)
    ).all()
    pending = dict(
        db.execute(
            select(Submission.assessment_attempt_id, func.count())
            .where(
                Submission.assessment_attempt_id.in_([t.id for t in attempts]),
                Submission.verdict.in_(["QUEUED", "RUNNING"]),
            )
            .group_by(Submission.assessment_attempt_id)
        ).all()
    )
    users = {u.id: u for u in db.scalars(select(User).where(User.id.in_([t.user_id for t in attempts])))}
    invites = {i.id: i for i in db.scalars(select(AssessmentInvite).where(AssessmentInvite.assessment_id == a.id))}
    return [
        {
            "id": t.id,
            "name": users[t.user_id].name,
            "handle": users[t.user_id].handle,
            "label": invites[t.invite_id].label,
            "state": "Revoked" if invites[t.invite_id].revoked else attempt_state(t, a),
            "started_at": iso(t.started_at),
            "expires_at": iso(t.expires_at),
            "finished_at": iso(t.finished_at),
            "solved": sum(1 for tid, _, _ in scores if tid == t.id),
            "score": sum(points for tid, _, points in scores if tid == t.id),
            "pending": pending.get(t.id, 0),
        }
        for t in attempts
    ]


@router.get("/assessment-bank")
def bank(
    q: str = Query("", max_length=100),
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    user=Depends(recruiter),
    db=Depends(get_db),
):
    stmt = select(Problem).where((Problem.visibility == "public") | (Problem.author_id == user.id))
    if q:
        stmt = stmt.where(Problem.title.ilike("%" + q.replace("%", "").replace("_", "") + "%"))
    return {
        "items": [
            problem_dict(p) for p in db.scalars(stmt.order_by(Problem.created_at.desc()).offset(offset).limit(limit))
        ],
        "total": db.scalar(select(func.count()).select_from(stmt.subquery())),
    }


@router.get("/assessments")
def assessments(user=Depends(current_user), db=Depends(get_db)):
    mine = (
        db.scalars(
            select(Assessment).where(Assessment.owner_id == user.id).order_by(Assessment.created_at.desc()).limit(100)
        ).all()
        if user.role in ("admin", "recruiter")
        else []
    )
    pairs = db.execute(
        select(Assessment, AssessmentAttempt, AssessmentInvite.revoked)
        .join(AssessmentAttempt, AssessmentAttempt.assessment_id == Assessment.id)
        .join(AssessmentInvite, AssessmentAttempt.invite_id == AssessmentInvite.id)
        .where(AssessmentAttempt.user_id == user.id)
        .order_by(AssessmentAttempt.created_at.desc())
        .limit(100)
    ).all()
    return {
        "owned": [summary(a) for a in mine],
        "invitations": [
            dict(summary(a), attempt_id=t.id, state="Revoked" if revoked else attempt_state(t, a))
            for a, t, revoked in pairs
        ],
    }


@router.post("/assessments", status_code=201)
def create_assessment(data: AssessmentInput, user=Depends(recruiter), db=Depends(get_db)):
    limiter.check(f"assessment-create:{user.id}", 10)
    problems = db.scalars(
        select(Problem).where(Problem.id.in_(data.problem_ids)).order_by(Problem.id).with_for_update()
    ).all()
    if len(problems) != len(data.problem_ids) or any(
        p.visibility != "public" and p.author_id != user.id for p in problems
    ):
        raise HTTPException(422, "Choose public challenges or your own private questions")
    closes = data.closes_at.astimezone(timezone.utc).replace(tzinfo=None)
    if closes <= utcnow():
        raise HTTPException(422, "Closing time must be in the future")
    snapshots = {p.id: dict(problem_dict(p), version_id=version_for(db, p).id) for p in problems}
    a = Assessment(
        owner_id=user.id,
        title=data.title,
        description=data.description,
        organization=data.organization,
        opens_at=data.opens_at.astimezone(timezone.utc).replace(tzinfo=None),
        closes_at=closes,
        duration_minutes=data.duration_minutes,
        problems=[snapshots[pid] for pid in data.problem_ids],
    )
    db.add(a)
    db.flush()
    db.add(AuditEvent(actor_id=user.id, action="assessment.create", target=a.id))
    db.commit()
    return summary(a)


@router.post("/assessments/join")
def accept_invite(data: AcceptInviteInput, user=Depends(current_user), db=Depends(get_db)):
    limiter.check(f"assessment-join:{user.id}", 10)
    # Account lock also serializes two different invitations accepted by one candidate.
    db.scalar(select(User).where(User.id == user.id).with_for_update())
    invite = db.scalar(
        select(AssessmentInvite).where(AssessmentInvite.token_hash == token_hash(data.token.strip())).with_for_update()
    )
    if not invite or invite.revoked:
        raise HTTPException(404, "Invitation is invalid or revoked")
    a = db.get(Assessment, invite.assessment_id)
    if utcnow() >= a.closes_at:
        raise HTTPException(403, "This assessment is closed")
    existing = db.scalar(select(AssessmentAttempt).where(AssessmentAttempt.invite_id == invite.id))
    if existing:
        if existing.user_id != user.id:
            raise HTTPException(409, "This invitation has already been claimed")
        return {"id": a.id}
    if db.scalar(
        select(AssessmentAttempt).where(AssessmentAttempt.assessment_id == a.id, AssessmentAttempt.user_id == user.id)
    ):
        raise HTTPException(409, "You already have an attempt for this assessment")
    db.add(AssessmentAttempt(assessment_id=a.id, user_id=user.id, invite_id=invite.id))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This invitation or assessment has already been claimed")
    return {"id": a.id}


@router.get("/assessments/{aid}")
def assessment(aid: str, user=Depends(current_user), db=Depends(get_db)):
    a = get_or_404(db, Assessment, aid)
    t = db.scalar(
        select(AssessmentAttempt).where(AssessmentAttempt.assessment_id == aid, AssessmentAttempt.user_id == user.id)
    )
    is_owner = owned(a, user)
    if not is_owner and not t:
        raise HTTPException(404, "Assessment not found")
    revoked = bool(t and db.get(AssessmentInvite, t.invite_id).revoked)
    result = dict(summary(a), owned=is_owner, server_now=iso(utcnow()), problems=a.problems if is_owner else [])
    if t:
        result["attempt"] = {
            "id": t.id,
            "state": "Revoked" if revoked else attempt_state(t, a),
            "started_at": iso(t.started_at),
            "expires_at": iso(t.expires_at),
        }
        if not revoked and attempt_state(t, a) == "In progress":
            result["problems"] = a.problems
    if is_owner:
        claimed = {
            r.invite_id for r in db.scalars(select(AssessmentAttempt).where(AssessmentAttempt.assessment_id == aid))
        }
        result["invites"] = [
            {"id": i.id, "label": i.label, "revoked": i.revoked, "claimed": i.id in claimed}
            for i in db.scalars(
                select(AssessmentInvite)
                .where(AssessmentInvite.assessment_id == aid)
                .order_by(AssessmentInvite.created_at.desc())
                .limit(500)
            )
        ]
        result["report"] = report_rows(db, a)
    return result


@router.post("/assessments/{aid}/invites", status_code=201)
def create_invite(aid: str, data: InviteInput, user=Depends(recruiter), db=Depends(get_db)):
    a = owner_access(db, aid, user)
    limiter.check(f"assessment-invite:{user.id}", 30)
    if utcnow() >= a.closes_at:
        raise HTTPException(403, "This assessment is closed")
    token = secrets.token_urlsafe(32)
    invite = AssessmentInvite(assessment_id=aid, token_hash=token_hash(token), label=data.label)
    db.add(invite)
    db.flush()
    db.add(AuditEvent(actor_id=user.id, action="assessment.invite", target=invite.id))
    db.commit()
    return {"id": invite.id, "token": token, "label": invite.label}


@router.post("/assessments/{aid}/invites/{iid}/revoke")
def revoke_invite(aid: str, iid: str, user=Depends(recruiter), db=Depends(get_db)):
    owner_access(db, aid, user)
    invite = db.scalar(
        select(AssessmentInvite)
        .where(AssessmentInvite.id == iid, AssessmentInvite.assessment_id == aid)
        .with_for_update()
    )
    if not invite:
        raise HTTPException(404, "Invitation not found")
    invite.revoked = True
    db.add(AuditEvent(actor_id=user.id, action="assessment.revoke", target=iid))
    db.commit()
    return {"revoked": True}


@router.post("/assessment-attempts/{tid}/start")
def start_attempt(tid: str, user=Depends(current_user), db=Depends(get_db)):
    a, t = attempt_context(db, tid, user, active=False, lock=True)
    now = utcnow()
    if not a.opens_at <= now < a.closes_at:
        raise HTTPException(403, "This assessment is not open")
    if not t.started_at:
        t.started_at = now
        t.expires_at = min(now + timedelta(minutes=a.duration_minutes), a.closes_at)
        db.add(AuditEvent(actor_id=user.id, action="assessment.start", target=t.id))
        db.commit()
    return {"id": t.id, "expires_at": iso(t.expires_at), "state": attempt_state(t, a)}


@router.post("/assessment-attempts/{tid}/finish")
def finish_attempt(tid: str, user=Depends(current_user), db=Depends(get_db)):
    a, t = attempt_context(db, tid, user, active=False, lock=True)
    if not t.started_at:
        raise HTTPException(409, "Start the assessment first")
    if not t.finished_at and utcnow() < t.expires_at:
        t.finished_at = utcnow()
        db.add(AuditEvent(actor_id=user.id, action="assessment.finish", target=t.id))
        db.commit()
    return {"state": attempt_state(t, a)}


@router.get("/assessments/{aid}/report.csv")
def export_report(aid: str, user=Depends(recruiter), db=Depends(get_db)):
    a = owner_access(db, aid, user)
    out = io.StringIO()
    writer = csv.writer(out)
    keys = ("name", "handle", "label", "state", "solved", "score", "pending", "started_at", "finished_at")
    writer.writerow(keys)
    for row in report_rows(db, a):
        values = [str(row[k] if row[k] is not None else "") for k in keys]
        writer.writerow(["'" + s if s.lstrip().startswith(("=", "+", "-", "@")) else s for s in values])
    return Response(
        out.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="assessment-report.csv"'},
    )


@router.get("/assessment-attempts/{tid}/submissions")
def attempt_submissions(tid: str, offset: int = Query(0, ge=0), user=Depends(current_user), db=Depends(get_db)):
    t = get_or_404(db, AssessmentAttempt, tid)
    a = db.get(Assessment, t.assessment_id)
    if t.user_id != user.id and not owned(a, user):
        raise HTTPException(403, "You cannot review this attempt")
    items = db.scalars(
        select(Submission)
        .where(Submission.assessment_attempt_id == tid)
        .order_by(Submission.created_at.desc())
        .offset(offset)
        .limit(100)
    )
    return {"items": [submission_dict(s, db) for s in items]}
