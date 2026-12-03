"""Aria AI Interviewer — FastAPI backend.

Run:  uvicorn app.main:app --reload --port 8000
Docs: http://localhost:8000/docs
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from .auth import hash_password
from .config import settings
from .db import Base, SessionLocal, engine
from .models import User
from .routers import auth, candidate, hr, media

app = FastAPI(title="Aria AI Interviewer", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(auth.router)
app.include_router(hr.router)
app.include_router(candidate.router)
app.include_router(media.router)


@app.on_event("startup")
def startup():
    Base.metadata.create_all(engine)
    from sqlalchemy import inspect, text
    if "phone" not in {c["name"] for c in inspect(engine).get_columns("users")}:   # older databases
        with engine.begin() as con:
            con.execute(text("ALTER TABLE users ADD COLUMN phone VARCHAR(20)"))
    settings.FAISS_DIR.mkdir(parents=True, exist_ok=True)
    settings.MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    from .speech import cleanup
    cleanup()
    if settings.HR_EMAIL and settings.HR_PASSWORD:
        with SessionLocal() as db:
            email = settings.HR_EMAIL.strip().lower()
            if not db.scalar(select(User).where(User.email == email)):
                db.add(User(full_name=settings.HR_NAME, username="hr", email=email, password_hash=hash_password(settings.HR_PASSWORD), role="hr"))
                db.commit()
                print(f"HR admin created: {email}")


@app.get("/api/health")
def health():
    return {"ok": True, "mock_ai": settings.MOCK_AI, "model": settings.LLM_MODEL, "avatar_video": bool(settings.AVATAR_SERVICE_URL)}


# Serve the built React app (frontend/dist) in production
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")
    if (DIST / "avatars").exists():
        app.mount("/avatars", StaticFiles(directory=DIST / "avatars"), name="avatars")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        f = (DIST / path).resolve()
        ok = path and f.is_file() and DIST.resolve() in f.parents   # block ../ path traversal
        return FileResponse(f if ok else DIST / "index.html")
