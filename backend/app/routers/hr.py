from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import rag
from ..auth import require_hr
from ..db import get_db
from ..domains import DEFAULT_DOMAIN, DOMAINS
from ..models import Interview, Job, User
from ..resume import extract_text
from ..service import full_report
import secrets

from ..auth import hash_password
from .auth import EMAIL_RE

router = APIRouter(prefix="/api/hr", tags=["hr"])


class JobIn(BaseModel):
    domain: str = DEFAULT_DOMAIN
    title: str
    description: str = ""
    skills: str           # comma separated
    level: str = "Junior"
    questions: int = 6


def job_out(j: Job) -> dict:
    return {"id": j.id, "domain": j.domain, "title": j.title, "description": j.description, "skills": j.skills, "level": j.level, "questions": j.num_questions}


@router.get("/domains")
def list_domains(_: User = Depends(require_hr)):
    """The 14 supported job domains with default skills and rubric criteria."""
    return [{"name": k, **v} for k, v in DOMAINS.items()]


@router.get("/jobs")
def list_jobs(db: Session = Depends(get_db), _: User = Depends(require_hr)):
    return [job_out(j) for j in db.scalars(select(Job).order_by(Job.created_at.desc()))]


@router.post("/jobs")
def create_job(body: JobIn, db: Session = Depends(get_db), hr: User = Depends(require_hr)):
    skills = [s.strip() for s in body.skills.split(",") if s.strip()][:12]
    if not body.title.strip() or not skills:
        raise HTTPException(400, "Add a role title and at least one skill.")
    job = Job(domain=body.domain if body.domain in DOMAINS else DEFAULT_DOMAIN, title=body.title.strip()[:160], description=body.description.strip()[:6000], skills=skills,
              level=body.level if body.level in {"Fresher", "Junior", "Mid-level", "Senior"} else "Junior",
              num_questions=max(3, min(12, body.questions)), created_by=hr.id)
    db.add(job)
    db.commit()
    return job_out(job)


@router.post("/interviews")
async def shortlist(job_id: int = Form(...), candidate_name: str = Form(""), email: str = Form(...),
                    resume_text: str = Form(""), resume_file: UploadFile | None = File(None),
                    db: Session = Depends(get_db), _: User = Depends(require_hr)):
    job = db.get(Job, job_id)
    email = email.strip().lower()
    if not job:
        raise HTTPException(400, "Choose a role.")
    if not EMAIL_RE.match(email):
        raise HTTPException(400, "Enter the candidate's email.")
    try:
        text = extract_text(resume_file.filename, await resume_file.read()) if resume_file and resume_file.filename else extract_text("resume.txt", resume_text.encode())
    except ValueError as e:
        raise HTTPException(400, str(e))
    if db.scalar(select(Interview).where(Interview.job_id == job.id, Interview.candidate_email == email)):
        raise HTTPException(409, "This candidate is already shortlisted for this role.")
    iv = Interview(job_id=job.id, candidate_email=email, candidate_name=(candidate_name.strip() or email.split("@")[0])[:120], resume_text=text)
    db.add(iv)
    db.commit()
    try:
        rag.build_index(iv.id, text, job.title, job.description, job.skills, job.domain)   # FAISS index for this candidate
    except Exception as e:
        db.delete(iv)
        db.commit()
        raise HTTPException(502, f"Couldn't index the resume: {e}")
    return {"id": iv.id}


@router.get("/interviews")
def list_interviews(db: Session = Depends(get_db), _: User = Depends(require_hr)):
    rows = []
    for iv in db.scalars(select(Interview)):
        r = iv.report or {}
        rows.append({"id": iv.id, "candidateName": iv.candidate_name, "email": iv.candidate_email, "role": iv.job.title,
                     "status": iv.status, "answered": len(iv.turns), "questions": iv.job.num_questions,
                     "overall": r.get("overall"), "recommendation": r.get("recommendation")})
    return sorted(rows, key=lambda x: -1 if x["overall"] is None else x["overall"], reverse=True)


@router.get("/interviews/{iv_id}/report")
def hr_report(iv_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr)):
    iv = db.get(Interview, iv_id)
    if not iv or not iv.report:
        raise HTTPException(404, "Report not ready.")
    return full_report(iv, for_hr=True)


@router.delete("/interviews/{iv_id}")
def delete_interview(iv_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr)):
    iv = db.get(Interview, iv_id)
    if iv:
        db.delete(iv)
        db.commit()
        rag.delete_index(iv_id)
    return {"ok": True}


class ResetIn(BaseModel):
    email: str


@router.post("/reset-password")
def reset_password(body: ResetIn, db: Session = Depends(get_db), _: User = Depends(require_hr)):
    """Forgot password: HR gives the candidate a temporary password (the app has no email service)."""
    u = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not u or u.role != "candidate":
        raise HTTPException(404, "No candidate account with that email.")
    temp = "Aria-" + secrets.token_urlsafe(6)
    u.password_hash = hash_password(temp)
    db.commit()
    return {"email": u.email, "tempPassword": temp}
