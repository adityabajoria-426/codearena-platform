"""Durable DB-backed jobs, Celery transport, leases, and periodic recovery."""

import time
import uuid
from datetime import timedelta
from celery import Celery
from sqlalchemy import select, update, or_, and_, delete
from .config import settings
from .db import SessionLocal, utcnow
from .models import Submission, ProblemVersion, Problem, Session, Notification, ErrorEvent
from .judge import evaluate, JudgeUnavailable
from .observability import event, record_error

celery = Celery("codearena", broker=settings.redis_url)
celery.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    broker_connection_timeout=1,
    task_publish_retry=False,
    task_serializer="json",
    accept_content=["json"],
    task_soft_time_limit=1080,
    task_time_limit=1110,
    beat_schedule={"recover-submissions": {"task": "arena.recover", "schedule": 30.0}},
)


def eligible():
    return or_(Submission.verdict == "QUEUED", and_(Submission.verdict == "RUNNING", Submission.lease_until < utcnow()))


def process_submission(sid, factory=SessionLocal, adapter=None):
    token = str(uuid.uuid4())
    with factory() as db:
        claimed = db.execute(
            update(Submission)
            .where(Submission.id == sid, eligible())
            .values(
                verdict="RUNNING",
                lease_token=token,
                lease_until=utcnow() + timedelta(minutes=20),
                attempts=Submission.attempts + 1,
            )
        )
        db.commit()
        if claimed.rowcount != 1:
            return
        s = db.get(Submission, sid)
        v = db.get(ProblemVersion, s.version_id)
        try:
            verdict, results = evaluate(s, v, adapter)
        except JudgeUnavailable:
            verdict = "QUEUED" if s.attempts < 3 else "JUDGE_ERROR"
            results = [
                {"verdict": verdict, "message": "Execution service unavailable. Contact the platform administrator."}
            ]
        except Exception as exc:
            record_error("worker", "submission:" + sid, exc)
            verdict, results = (
                "JUDGE_ERROR",
                [{"verdict": "JUDGE_ERROR", "message": "Evaluation failed; no score was awarded."}],
            )
        terminal = verdict != "QUEUED"
        updated = db.execute(
            update(Submission)
            .where(Submission.id == sid, Submission.lease_token == token)
            .values(
                verdict=verdict,
                results=results,
                earned_points=s.max_points if verdict == "ACCEPTED" and s.mode == "submit" else 0,
                lease_token=None,
                lease_until=None,
                finished_at=utcnow() if terminal else None,
            )
        )
        if updated.rowcount == 1 and terminal and s.mode == "submit":
            notification = db.scalar(select(Notification).where(Notification.submission_id == sid))
            message = f"{db.get(Problem, s.problem_id).title}: {verdict.lower().replace('_', ' ')}."
            if notification:
                notification.message, notification.read_at, notification.created_at = message, None, utcnow()
            else:
                db.add(Notification(user_id=s.user_id, submission_id=sid, message=message))
        db.commit()
        if updated.rowcount == 1:
            event("judged", submission_id=sid, verdict=verdict, attempt=s.attempts)


@celery.task(name="arena.judge")
def judge_task(sid):
    process_submission(sid)


@celery.task(name="arena.recover")
def recover():
    maintenance()
    with SessionLocal() as db:
        ids = db.scalars(select(Submission.id).where(eligible()).order_by(Submission.created_at).limit(200)).all()
    for sid in ids:
        judge_task.delay(sid)


def enqueue(sid):
    if settings.queue_mode != "celery":
        return  # local durable polling worker avoids needing Redis
    try:
        judge_task.delay(sid)
    except Exception:
        event("broker_publish_deferred", submission_id=sid)


def maintenance(factory=SessionLocal):
    """Bound deletion batches so retention cleanup does not monopolize a busy database."""
    with factory() as db:
        for model, key, condition in (
            (Session, Session.token_hash, Session.expires_at < utcnow()),
            (ErrorEvent, ErrorEvent.id, ErrorEvent.created_at < utcnow() - timedelta(days=30)),
            (Notification, Notification.id, Notification.created_at < utcnow() - timedelta(days=90)),
        ):
            expired = select(key).where(condition).limit(1000)
            db.execute(delete(model).where(key.in_(expired)))
        db.commit()


def main(adapter=None):
    """Development worker: same real evaluators, one process, no Redis required."""
    if settings.environment == "production":
        raise SystemExit("Use Celery worker and beat in production")
    if settings.local_judge and adapter is None:
        raise SystemExit("Start the local judge with scripts/dev.py --local-judge")
    event("local_worker_ready")
    next_cleanup = 0
    try:
        while True:
            if time.monotonic() >= next_cleanup:
                maintenance()
                next_cleanup = time.monotonic() + 60
            with SessionLocal() as db:
                ids = db.scalars(
                    select(Submission.id).where(eligible()).order_by(Submission.created_at).limit(10)
                ).all()
            for sid in ids:
                process_submission(sid, adapter=adapter)
            time.sleep(1)
    except KeyboardInterrupt:
        return


if __name__ == "__main__":
    main()
