import threading

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import service
from ..auth import require_candidate
from ..db import get_db
from ..models import Interview, User

router = APIRouter(prefix="/api/my", tags=["candidate"])
_busy: set[int] = set()
_lock = threading.Lock()


def _mine(db: Session, iv_id: int, user: User) -> Interview:
    iv = db.get(Interview, iv_id)
    if not iv or iv.candidate_email != user.email:
        raise HTTPException(404, "Interview not found.")
    return iv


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
    with _lock:
        if iv.id in _busy:
            raise HTTPException(409, "Still processing your last answer.")
        _busy.add(iv.id)
    try:
        out = service.answer(db, iv, text, "voice" if body.mode == "voice" else "text")
    finally:
        _busy.discard(iv.id)
    if out["done"]:
        return {"done": True, "report": service.full_report(iv, for_hr=False)}
    return {"done": False, "question": out["question"], "index": len(iv.turns) + 1, "total": iv.job.num_questions}


@router.get("/interviews/{iv_id}/report")
def report(iv_id: int, db: Session = Depends(get_db), user: User = Depends(require_candidate)):
    iv = _mine(db, iv_id, user)
    if not iv.report:
        raise HTTPException(404, "Report not ready.")
    return service.full_report(iv, for_hr=False)
