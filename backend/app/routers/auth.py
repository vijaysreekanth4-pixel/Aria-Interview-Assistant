import re
import time

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..auth import check_password, clear_session, current_user_optional, hash_password, set_session
from ..db import get_db
from ..models import User

router = APIRouter(prefix="/api/auth", tags=["auth"])
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def public(u: User) -> dict:
    return {"id": u.id, "fullName": u.full_name, "username": u.username, "email": u.email, "role": u.role}


class SignupIn(BaseModel):
    fullName: str
    username: str
    email: str
    password: str


class LoginIn(BaseModel):
    login: str      # email or username
    password: str


@router.post("/signup")
def signup(body: SignupIn, resp: Response, db: Session = Depends(get_db)):
    name, username, email = body.fullName.strip(), body.username.strip().lower(), body.email.strip().lower()
    if len(name) < 2:
        raise HTTPException(400, "Enter your full name.")
    if not re.fullmatch(r"[a-z0-9_.]{3,30}", username):
        raise HTTPException(400, "Username: 3-30 letters, numbers, dots or underscores.")
    if not EMAIL_RE.match(email):
        raise HTTPException(400, "Enter a valid email address.")
    if len(body.password) < 8:
        raise HTTPException(400, "Password must be at least 8 characters.")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists. Log in instead.")
    if db.scalar(select(User).where(User.username == username)):
        raise HTTPException(409, "That username is taken.")
    user = User(full_name=name[:120], username=username, email=email, password_hash=hash_password(body.password), role="candidate")
    db.add(user)
    db.commit()
    set_session(resp, user)
    return {"user": public(user)}


_attempts: dict[str, list[float]] = {}


@router.post("/login")
def login(body: LoginIn, request: Request, resp: Response, db: Session = Depends(get_db)):
    key = f"{request.client.host if request.client else ''}|{body.login.lower()}"
    recent = [t for t in _attempts.get(key, []) if time.time() - t < 600]
    if len(recent) >= 8:
        raise HTTPException(429, "Too many attempts. Try again in 10 minutes.")
    login_id = body.login.strip().lower()
    user = db.scalar(select(User).where(or_(User.email == login_id, User.username == login_id)))
    if not user or not check_password(body.password, user.password_hash):
        _attempts[key] = recent + [time.time()]
        raise HTTPException(401, "Wrong email/username or password.")
    _attempts.pop(key, None)
    set_session(resp, user)
    return {"user": public(user)}


@router.post("/logout")
def logout(resp: Response):
    clear_session(resp)
    return {"ok": True}


@router.get("/me")
def me(user: User | None = Depends(current_user_optional)):
    return {"user": public(user) if user else None}
