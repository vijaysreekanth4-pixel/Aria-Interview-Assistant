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


PHONE_RE = re.compile(r"^\+?[0-9]{10,15}$")


def clean_phone(p: str) -> str:
    return re.sub(r"[\s\-()]", "", p or "")


def public(u: User) -> dict:
    return {"id": u.id, "fullName": u.full_name, "username": u.username, "email": u.email, "phone": u.phone, "role": u.role}


class SignupIn(BaseModel):
    firstName: str = ""
    lastName: str = ""
    fullName: str = ""          # older clients
    username: str = ""          # optional: made from the email when empty
    email: str
    phone: str = ""
    password: str
    confirmPassword: str | None = None


class LoginIn(BaseModel):
    login: str      # email, username or phone number
    password: str
    remember: bool = False


def _free_username(db: Session, email: str) -> str:
    base = re.sub(r"[^a-z0-9_.]", "", email.split("@")[0].lower())[:24] or "user"
    if len(base) < 3:
        base = (base + "user")[:6]
    name, n = base, 1
    while db.scalar(select(User).where(User.username == name)):
        n += 1
        name = f"{base}{n}"
    return name


@router.post("/signup")
def signup(body: SignupIn, resp: Response, db: Session = Depends(get_db)):
    first, last = body.firstName.strip(), body.lastName.strip()
    name = (f"{first} {last}".strip() if (first or last) else body.fullName.strip())
    email, phone = body.email.strip().lower(), clean_phone(body.phone)
    if not first and not body.fullName.strip():
        raise HTTPException(400, "Enter your first name.")
    if len(name) < 2:
        raise HTTPException(400, "Enter your full name.")
    if not EMAIL_RE.match(email):
        raise HTTPException(400, "Enter a valid email address.")
    if phone and not PHONE_RE.match(phone):
        raise HTTPException(400, "Enter a valid phone number (10-15 digits).")
    if len(body.password) < 8:
        raise HTTPException(400, "Password must be at least 8 characters.")
    if body.confirmPassword is not None and body.confirmPassword != body.password:
        raise HTTPException(400, "Passwords don't match.")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists. Sign in instead.")
    if phone and db.scalar(select(User).where(User.phone == phone)):
        raise HTTPException(409, "This phone number is already registered.")
    username = body.username.strip().lower()
    if username:
        if not re.fullmatch(r"[a-z0-9_.]{3,30}", username):
            raise HTTPException(400, "Username: 3-30 letters, numbers, dots or underscores.")
        if db.scalar(select(User).where(User.username == username)):
            raise HTTPException(409, "That username is taken.")
    else:
        username = _free_username(db, email)
    user = User(full_name=name[:120], username=username, email=email, phone=phone or None,
                password_hash=hash_password(body.password), role="candidate")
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
    phone = clean_phone(login_id)
    conds = [User.email == login_id, User.username == login_id]
    if PHONE_RE.match(phone):
        conds.append(User.phone == phone)
    user = db.scalar(select(User).where(or_(*conds)))
    if not user or not check_password(body.password, user.password_hash):
        _attempts[key] = recent + [time.time()]
        raise HTTPException(401, "Wrong email, phone or password.")
    _attempts.pop(key, None)
    set_session(resp, user, remember=body.remember)
    return {"user": public(user)}


@router.post("/logout")
def logout(resp: Response):
    clear_session(resp)
    return {"ok": True}


@router.get("/me")
def me(user: User | None = Depends(current_user_optional)):
    return {"user": public(user) if user else None}
