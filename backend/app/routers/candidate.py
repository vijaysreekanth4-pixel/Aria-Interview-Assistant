import re
import threading

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import rag, service
from ..auth import require_candidate
from ..db import get_db
from ..models import Interview, Job, User
from ..resume import extract_text
from ..llm import TalkBack, looks_like_question, structured
from ..prompts import TALK_PROMPT, conversation_memory

router = APIRouter(prefix="/api/my", tags=["candidate"])
_busy: set[int] = set()
_lock = threading.Lock()


def _mine(db: Session, iv_id: int, user: User) -> Interview:
    iv = db.get(Interview, iv_id)
    if not iv or iv.candidate_email != user.email:
        raise HTTPException(404, "Interview not found.")
    return iv


# ---------- Self-service flow: Step 1 resume → Step 2 role → Step 3 interview → Step 4 feedback ----------
ROLES = [
    ("Software Engineer", "Software Engineering", "Python, Data Structures, REST APIs, SQL, Git"),
    ("Backend Developer", "Software Engineering", "Python, Java, FastAPI, Spring Boot, REST APIs, MySQL, Docker"),
    ("Full Stack Developer", "Software Engineering", "React, JavaScript, REST APIs, Node, Python, SQL"),
    ("Frontend Developer", "Frontend", "HTML, CSS, JavaScript, React, performance, accessibility"),
    ("Generative AI Engineer", "Machine Learning / AI", "LLM, RAG, FAISS, LangChain, LangGraph, prompt engineering, GPT"),
    ("Machine Learning Engineer", "Machine Learning / AI", "machine learning, deep learning, CNN, model evaluation, Python, TensorFlow, PyTorch"),
    ("Data Scientist", "Data Science", "statistics, machine learning, Python, pandas, SQL, visualization"),
    ("Data Analyst", "Data Analytics", "SQL, Excel, Power BI, Tableau, statistics, dashboards"),
    ("DevOps / Cloud Engineer", "DevOps / Cloud", "Linux, Docker, Kubernetes, CI/CD, AWS, Azure, monitoring"),
    ("QA / Test Engineer", "QA / Testing", "testing, test cases, automation, Selenium, API testing, bug"),
    ("Cybersecurity Analyst", "Cybersecurity", "security, OWASP, network, threat, incident response, cyber"),
    ("Java Developer", "Software Engineering", "Java, OOP, Spring Boot, JPA, Hibernate, MySQL"),
    ("Mobile App Developer", "Mobile", "Android, iOS, Flutter, Kotlin, Swift, mobile"),
    ("UI / UX Designer", "UI / UX", "user research, wireframes, Figma, prototyping, usability, design"),
    ("Product Manager", "Product Management", "product, roadmap, prioritization, metrics, stakeholders"),
    ("SAP ABAP Developer", "SAP / ERP", "SAP, ABAP, CDS, RAP, BAPI, Fiori, S/4HANA"),
    ("HR Executive", "Human Resources", "recruitment, HR, employee relations, onboarding, payroll"),
    ("Sales / Marketing Executive", "Sales and Marketing", "sales, marketing, customer, negotiation, digital marketing, SEO"),
]
QUESTIONS = 8


def _suggest(text: str) -> list[dict]:
    low = text.lower()
    out = []
    for title, domain, skills in ROLES:
        words = [w.strip() for w in skills.split(",")]
        hits = [w for w in words if re.search(r"(?<![a-z])" + re.escape(w.lower()) + r"(?![a-z])", low)]
        if title.split()[0].lower() in low:
            hits.append(title)
        match = min(96, round(30 + 66 * len(hits) / max(1, len(words)))) if hits else 0
        out.append({"title": title, "domain": domain, "skills": skills, "match": match, "hits": hits[:3]})
    out.sort(key=lambda r: -r["match"])
    for i, r in enumerate(out):
        r["recommended"] = i < 3 and r["match"] >= 20
        r["why"] = ("Your resume shows " + ", ".join(r["hits"])) if r["recommended"] and r["hits"] else ""
    return out


@router.post("/resume")
async def read_resume(resume_file: UploadFile | None = File(None), resume_text: str = Form(""), user: User = Depends(require_candidate)):
    """Step 1: read the resume and suggest roles from it."""
    try:
        if resume_file and resume_file.filename:
            name, text = resume_file.filename, extract_text(resume_file.filename, await resume_file.read())
        else:
            name, text = "Pasted resume", extract_text("resume.txt", resume_text.encode())
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"name": name[:120], "text": text, "words": len(text.split()), "roles": _suggest(text)}


class StartIn(BaseModel):
    resume_text: str
    title: str
    domain: str = "Software Engineering"
    skills: str = ""


@router.post("/interviews")
def new_interview(body: StartIn, db: Session = Depends(get_db), user: User = Depends(require_candidate)):
    """Step 2 → 3: create a personal interview for the chosen role, grounded in the resume (FAISS)."""
    text = body.resume_text.strip()
    if len(text) < 40:
        raise HTTPException(400, "Please upload your resume first.")
    if not body.title.strip():
        raise HTTPException(400, "Choose a role.")
    skills = [s.strip() for s in body.skills.split(",") if s.strip()][:12]
    job = Job(domain=body.domain[:60], title=body.title.strip()[:160], description=f"Practice interview for {body.title.strip()}.",
              skills=skills, level="Junior", num_questions=QUESTIONS, created_by=user.id)
    db.add(job)
    db.flush()
    iv = Interview(job_id=job.id, candidate_email=user.email, candidate_name=user.full_name, resume_text=text[:60000], user_id=user.id)
    db.add(iv)
    db.commit()
    try:
        rag.build_index(iv.id, iv.resume_text, job.title, job.description, job.skills, job.domain)
    except Exception as e:
        db.delete(iv)
        db.commit()
        raise HTTPException(502, f"Couldn't read the resume: {e}")
    return {"id": iv.id}


@router.get("/interviews")
def my_interviews(db: Session = Depends(get_db), user: User = Depends(require_candidate)):
    return [{"id": iv.id, "role": iv.job.title, "level": iv.job.level, "questions": iv.job.num_questions,
             "status": iv.status, "answered": len(iv.turns)}
            for iv in db.scalars(select(Interview).where(Interview.candidate_email == user.email))]


@router.post("/interviews/{iv_id}/start")
def start(iv_id: int, db: Session = Depends(get_db), user: User = Depends(require_candidate)):
    iv = _mine(db, iv_id, user)
    if iv.status == "completed":
        raise HTTPException(409, "You have already completed this interview.")
    iv.user_id = user.id
    if not iv.pending_question:
        service.first_question(db, iv)
    return {"question": iv.pending_question["q"], "index": len(iv.turns) + 1, "total": iv.job.num_questions,
            "history": [{"q": t.question, "a": t.answer} for t in iv.turns]}


class AnswerIn(BaseModel):
    answer: str
    mode: str = "text"


@router.post("/interviews/{iv_id}/answer")
def answer(iv_id: int, body: AnswerIn, db: Session = Depends(get_db), user: User = Depends(require_candidate)):
    iv = _mine(db, iv_id, user)
    if iv.status != "in_progress" or not iv.pending_question:
        raise HTTPException(409, "This interview is not in progress.")
    text = body.answer.strip()[:5000]
    if not text:
        raise HTTPException(400, "Please give an answer.")
    # Two-way conversation: if the candidate asked Aria something, she answers it (like an assistant)
    # and the same interview question stays open. Otherwise the answer is graded as usual.
    if looks_like_question(text):
        try:
            tb = structured(TalkBack, TALK_PROMPT, {
                "title": iv.job.title, "first_name": iv.candidate_name.split(" ")[0], "question": iv.pending_question["q"],
                "left": max(1, iv.job.num_questions - len(iv.turns)), "said": text,
                "history": conversation_memory([{"q": t.question, "a": t.answer, "mode": t.mode} for t in iv.turns]).messages})
            if tb.kind == "question" and tb.reply.strip():
                return {"done": False, "chat": True, "reply": tb.reply.strip(), "question": iv.pending_question["q"],
                        "index": len(iv.turns) + 1, "total": iv.job.num_questions}
        except Exception:
            pass   # if the check fails, treat it as an answer
    with _lock:
        if iv.id in _busy:
            raise HTTPException(409, "Still processing your last answer.")
        _busy.add(iv.id)
    try:
        out = service.answer(db, iv, text, "voice" if body.mode == "voice" else "text")
    finally:
        _busy.discard(iv.id)
    last = iv.turns[-1] if iv.turns else None
    verdict = {"verdict": last.verdict, "correctness": last.correctness} if last else {}
    if out["done"]:
        return {"done": True, **verdict, "report": service.full_report(iv, for_hr=False)}
    return {"done": False, **verdict, "question": out["question"], "index": len(iv.turns) + 1, "total": iv.job.num_questions}


@router.get("/interviews/{iv_id}/report")
def report(iv_id: int, db: Session = Depends(get_db), user: User = Depends(require_candidate)):
    iv = _mine(db, iv_id, user)
    if not iv.report:
        raise HTTPException(404, "Report not ready.")
    return service.full_report(iv, for_hr=False)
