"""Passwords (bcrypt) and sessions (JWT in an httpOnly cookie)."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import User

COOKIE = "aria_session"


def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode()[:72], bcrypt.gensalt(rounds=12)).decode()


def check_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode()[:72], hashed.encode())
    except ValueError:
        return False


def set_session(resp: Response, user: User, remember: bool = False) -> None:
    """remember=True keeps the user signed in for 30 days; otherwise the cookie ends with the browser session."""
    hours = 24 * 30 if remember else settings.JWT_HOURS
    exp = datetime.now(timezone.utc) + timedelta(hours=hours)
    token = jwt.encode({"sub": str(user.id), "role": user.role, "exp": exp}, settings.JWT_SECRET, algorithm="HS256")
    resp.set_cookie(COOKIE, token, httponly=True, samesite="lax", secure=settings.COOKIE_SECURE,
                    max_age=hours * 3600 if remember else None, path="/")


def clear_session(resp: Response) -> None:
    resp.delete_cookie(COOKIE, path="/")


def current_user_optional(request: Request, db: Session = Depends(get_db)) -> User | None:
    token = request.cookies.get(COOKIE)
    if not token:
        return None
    try:
        data = jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
    return db.get(User, int(data["sub"]))


def current_user(user: User | None = Depends(current_user_optional)) -> User:
    if not user:
        raise HTTPException(401, "Please log in.")
    return user


def require_hr(user: User = Depends(current_user)) -> User:
    if user.role != "hr":
        raise HTTPException(403, "HR only.")
    return user


def require_candidate(user: User = Depends(current_user)) -> User:
    if user.role != "candidate":
        raise HTTPException(403, "Candidates only.")
    return user
