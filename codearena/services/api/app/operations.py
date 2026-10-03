"""Small operator console backed by actual job state, without exposing secrets or source code."""

from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func, text
from sqlalchemy.exc import SQLAlchemyError
from fastapi.responses import JSONResponse
from .config import settings
from .db import get_db, utcnow, iso
from .models import Submission, AuditEvent, User, ErrorEvent
from .security import administrator, limiter
from .worker import enqueue

router = APIRouter(prefix="/api")


@router.get("/ready")
def ready(db=Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        if settings.queue_mode == "celery":
            from redis import Redis

            with Redis.from_url(settings.redis_url, socket_connect_timeout=1, socket_timeout=1) as broker:
                broker.ping()
    except (SQLAlchemyError, OSError):
        return JSONResponse({"status": "unavailable"}, status_code=503)
    except Exception:
        return JSONResponse({"status": "unavailable"}, status_code=503)
    return {"status": "ready", "queue_mode": settings.queue_mode}


@router.get("/admin/operations")
def operations(user=Depends(administrator), db=Depends(get_db)):
    counts = dict(db.execute(select(Submission.verdict, func.count()).group_by(Submission.verdict)).all())
    oldest = db.scalar(select(func.min(Submission.created_at)).where(Submission.verdict == "QUEUED"))
    failures = db.scalars(
        select(Submission).where(Submission.verdict == "JUDGE_ERROR").order_by(Submission.created_at.desc()).limit(20)
    )
    events = db.execute(
        select(AuditEvent, User.handle)
        .join(User, User.id == AuditEvent.actor_id)
        .order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc())
        .limit(30)
    )
    recent_count = db.scalar(
        select(func.count()).select_from(Submission).where(Submission.created_at >= utcnow() - timedelta(hours=24))
    )
    expired_leases = db.scalar(
        select(func.count())
        .select_from(Submission)
        .where(Submission.verdict == "RUNNING", Submission.lease_until < utcnow())
    )
    oldest_seconds = max(0, int((utcnow() - oldest).total_seconds())) if oldest else 0
    errors_24h = db.scalar(
        select(func.count()).select_from(ErrorEvent).where(ErrorEvent.created_at >= utcnow() - timedelta(hours=24))
    )
    recent_errors = db.scalars(select(ErrorEvent).order_by(ErrorEvent.created_at.desc()).limit(20)).all()
    alerts = []
    if oldest_seconds >= 120:
        alerts.append("A submission has waited over two minutes. Check worker and broker availability.")
    if expired_leases:
        alerts.append("Worker leases expired. Check worker logs and recovery scheduling.")
    if errors_24h:
        alerts.append(f"{errors_24h} unexpected errors were recorded in the last 24 hours.")
    if counts.get("JUDGE_ERROR", 0):
        alerts.append("Some submissions could not be evaluated. Review execution service failures below.")
    return {
        "queue_mode": settings.queue_mode,
        "counts": counts,
        "submissions_24h": recent_count,
        "oldest_queued_seconds": oldest_seconds,
        "expired_leases": expired_leases,
        "alerts": alerts,
        "errors_24h": errors_24h,
        "errors": [
            {
                "id": e.id,
                "component": e.component,
                "operation": e.operation,
                "error_type": e.error_type,
                "created_at": iso(e.created_at),
            }
            for e in recent_errors
        ],
        "catalog_cache_seconds": settings.catalog_cache_seconds,
        "judge_configured": bool(settings.judge0_url),
        "ai_configured": bool(settings.openai_api_key and settings.ai_model),
        "failures": [
            {"id": s.id, "problem_id": s.problem_id, "attempts": s.attempts, "created_at": iso(s.created_at)}
            for s in failures
        ],
        "events": [
            {"id": e.id, "actor": handle, "action": e.action, "target": e.target, "created_at": iso(e.created_at)}
            for e, handle in events
        ],
    }


@router.post("/admin/jobs/{sid}/retry")
def retry_job(sid: str, user=Depends(administrator), db=Depends(get_db)):
    limiter.check(f"job-retry:{user.id}", 10)
    s = db.scalar(select(Submission).where(Submission.id == sid).with_for_update())
    if not s:
        raise HTTPException(404, "Submission not found")
    if s.verdict != "JUDGE_ERROR":
        raise HTTPException(409, "Only infrastructure failures can be retried")
    s.verdict, s.attempts, s.results, s.earned_points = "QUEUED", 0, [], 0
    s.lease_token = s.lease_until = s.finished_at = None
    db.add(AuditEvent(actor_id=user.id, action="job.retry", target=s.id))
    db.commit()
    enqueue(s.id)
    return {"id": s.id, "verdict": s.verdict}
