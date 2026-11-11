import hashlib
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from .db import get_db
from .models import User, Session
from .security import (
    current_user,
    hash_password,
    verify_password,
    issue_session,
    token_hash,
    limiter,
    DUMMY_HASH,
)
from .schemas import Credentials, Registration
from .services import user_dict

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/auth/register", status_code=201)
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


@router.post("/auth/login")
def login(data: Credentials, request: Request, response: Response, db=Depends(get_db)):
    limiter.check(f"login-peer:{request.client.host}", 300)
    limiter.check(f"login-account:{hashlib.sha256(data.email.encode()).hexdigest()}", 15)
    user = db.scalar(select(User).where(User.email == data.email).with_for_update())
    valid = verify_password(data.password, user.password_hash if user else DUMMY_HASH)
    if not user or not valid:
        raise HTTPException(401, "Email or password is incorrect")
    issue_session(db, user, response)
    return user_dict(user)


@router.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response, db=Depends(get_db)):
    session = db.get(Session, token_hash(request.cookies.get("arena_session", "")))
    if session:
        db.delete(session)
        db.commit()
    response.delete_cookie("arena_session", path="/")


@router.get("/me")
def me(user=Depends(current_user)):
    return user_dict(user)

