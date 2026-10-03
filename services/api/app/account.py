"""Authenticated account security and a private, persistent result inbox."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, Query
from pydantic import Field
from sqlalchemy import select, delete, update, func
from .db import get_db, utcnow, iso
from .models import User, Session, AuditEvent, Notification
from .schemas import StrictModel
from .security import current_user, verify_password, hash_password, token_hash, issue_session, limiter

router = APIRouter(prefix="/api")


class PasswordChange(StrictModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)


def lock_account(db, user, request):
    user = db.scalar(select(User).where(User.id == user.id).with_for_update().execution_options(populate_existing=True))
    session = db.get(Session, token_hash(request.cookies.get("arena_session", "")), populate_existing=True)
    if not session or session.user_id != user.id or session.expires_at <= utcnow():
        raise HTTPException(401, "Sign in to continue")
    return user


@router.get("/account/security")
def security_summary(request: Request, user=Depends(current_user), db=Depends(get_db)):
    session = db.get(Session, token_hash(request.cookies["arena_session"]))
    return {
        "active_sessions": db.scalar(
            select(func.count()).select_from(Session).where(Session.user_id == user.id, Session.expires_at > utcnow())
        ),
        "current_expires_at": iso(session.expires_at),
    }


@router.post("/account/password", status_code=204)
def change_password(
    data: PasswordChange, request: Request, response: Response, user=Depends(current_user), db=Depends(get_db)
):
    limiter.check(f"password:{user.id}", 5, 900)
    user = lock_account(db, user, request)
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect")
    if data.current_password == data.new_password:
        raise HTTPException(422, "Choose a different new password")
    user.password_hash = hash_password(data.new_password)
    db.execute(delete(Session).where(Session.user_id == user.id))
    db.add(AuditEvent(actor_id=user.id, action="account.password_changed", target=user.id))
    # Revocation, password update, and a fresh current cookie commit together.
    issue_session(db, user, response)


@router.post("/account/logout-others", status_code=204)
def logout_others(request: Request, user=Depends(current_user), db=Depends(get_db)):
    limiter.check(f"sessions:{user.id}", 10)
    lock_account(db, user, request)
    db.execute(
        delete(Session).where(
            Session.user_id == user.id, Session.token_hash != token_hash(request.cookies["arena_session"])
        )
    )
    db.add(AuditEvent(actor_id=user.id, action="account.sessions_revoked", target=user.id))
    db.commit()


@router.get("/notifications")
def notifications(
    offset: int = Query(0, ge=0, le=10000),
    limit: int = Query(20, ge=1, le=100),
    user=Depends(current_user),
    db=Depends(get_db),
):
    rows = db.scalars(
        select(Notification)
        .where(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .offset(offset)
        .limit(limit + 1)
    ).all()
    return {
        "unread": db.scalar(
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == user.id, Notification.read_at.is_(None))
        ),
        "has_more": len(rows) > limit,
        "items": [
            {
                "id": n.id,
                "message": n.message,
                "href": "/submissions/" + n.submission_id,
                "created_at": iso(n.created_at),
                "read": n.read_at is not None,
            }
            for n in rows[:limit]
        ],
    }


@router.post("/notifications/read-all", status_code=204)
def read_all(user=Depends(current_user), db=Depends(get_db)):
    db.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.read_at.is_(None))
        .values(read_at=utcnow())
    )
    db.commit()


@router.post("/notifications/{nid}/read", status_code=204)
def read_notification(nid: str, user=Depends(current_user), db=Depends(get_db)):
    result = db.execute(
        update(Notification).where(Notification.id == nid, Notification.user_id == user.id).values(read_at=utcnow())
    )
    if not result.rowcount:
        raise HTTPException(404, "Notification not found")
    db.commit()
