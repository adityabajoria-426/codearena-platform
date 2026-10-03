import hashlib
import hmac
import secrets
import threading
import time
from datetime import timedelta
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import delete, select
from .db import get_db, utcnow
from .models import User, Session
from .config import settings


def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()
    return f"scrypt${salt}${digest}"


def verify_password(password, encoded):
    try:
        _, salt, digest = encoded.split("$")
        actual = hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()
        return hmac.compare_digest(actual, digest)
    except (ValueError, TypeError):
        return False


DUMMY_HASH = hash_password(secrets.token_urlsafe(32))


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def issue_session(db, user, response: Response):
    db.execute(delete(Session).where(Session.user_id == user.id, Session.expires_at <= utcnow()))
    old = db.scalars(select(Session).where(Session.user_id == user.id).order_by(Session.expires_at.desc()).offset(9))
    for item in old:
        db.delete(item)
    token = secrets.token_urlsafe(32)
    db.add(
        Session(
            token_hash=token_hash(token), user_id=user.id, expires_at=utcnow() + timedelta(hours=settings.session_hours)
        )
    )
    db.commit()
    response.set_cookie(
        "arena_session",
        token,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        max_age=settings.session_hours * 3600,
        path="/",
    )


def current_user(request: Request, db=Depends(get_db)):
    user = optional_user(request, db)
    if not user:
        raise HTTPException(401, "Sign in to continue")
    return user


def optional_user(request: Request, db=Depends(get_db)):
    token = request.cookies.get("arena_session", "")
    session = db.get(Session, token_hash(token)) if token else None
    if not session or session.expires_at <= utcnow():
        return None
    user = db.get(User, session.user_id)
    return user


def faculty(user=Depends(current_user)):
    if user.role not in ("faculty", "admin"):
        raise HTTPException(403, "A faculty or admin account is required")
    return user


def author(user=Depends(current_user)):
    if user.role not in ("faculty", "recruiter", "admin"):
        raise HTTPException(403, "An author account is required")
    return user


def recruiter(user=Depends(current_user)):
    if user.role not in ("recruiter", "admin"):
        raise HTTPException(403, "A recruiter or admin account is required")
    return user


def administrator(user=Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(403, "An admin account is required")
    return user


class RateLimiter:
    """Redis fixed windows in production; bounded process-local windows in development."""

    def __init__(self):
        self.windows = {}
        self.lock = threading.Lock()
        self.redis = None

    def check(self, key, limit=30, seconds=60):
        if settings.testing:
            return
        now = time.time()
        window = int(now) // seconds
        if settings.environment == "production":
            from redis import Redis, RedisError

            if self.redis is None:
                self.redis = Redis.from_url(settings.redis_url, socket_connect_timeout=1, socket_timeout=1)
            try:
                count = self.redis.eval(
                    'local n=redis.call("INCR",KEYS[1]); if n==1 then redis.call("EXPIRE",KEYS[1],ARGV[1]) end; return n',
                    1,
                    f"rate:{key}:{seconds}:{window}",
                    seconds * 2,
                )
            except RedisError:
                raise HTTPException(503, "Rate limiting is temporarily unavailable")
        else:
            with self.lock:
                self.windows = {k: v for k, v in self.windows.items() if v[1] > now}
                item = (key, seconds, window)
                if item not in self.windows and len(self.windows) >= 10000:
                    raise HTTPException(503, "Rate limiting is temporarily unavailable")
                count = self.windows.get(item, (0, 0))[0] + 1
                self.windows[item] = (count, (window + 1) * seconds)
        if count > limit:
            remaining = max(1, int((window + 1) * seconds - now) + 1)
            raise HTTPException(429, "Too many requests. Try again shortly.", headers={"Retry-After": str(remaining)})


limiter = RateLimiter()
