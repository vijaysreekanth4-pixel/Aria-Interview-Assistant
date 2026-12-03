"""Runs the LangGraph agent for one candidate step and saves the result in MySQL."""
import re
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from .domains import rubric_for
from .graph import interview_graph
from .models import Interview, Turn

FILLERS = ["um", "uh", "umm", "uhh", "hmm", "mm", "like", "you know", "actually", "basically", "i mean", "sort of", "kind of"]


def count_fillers(text: str) -> int:
    s = " " + re.sub(r"\s+", " ", re.sub(r"[^a-z\s']", " ", text.lower())) + " "
    return sum(s.count(f" {f} ") for f in FILLERS)


def _job_dict(iv: Interview) -> dict:
    j = iv.job
    return {"domain": j.domain, "title": j.title, "description": j.description, "skills": j.skills, "level": j.level, "num_questions": j.num_questions}


def _turn_dict(t: Turn) -> dict:
    return {"q": t.question, "focus": t.focus, "expected": t.expected_answer, "a": t.answer, "mode": t.mode,
            "verdict": t.verdict, "correctness": t.correctness, "rubric": t.rubric or [], "grammar": t.grammar or [],
            "fluency": t.fluency, "needs_follow_up": False}


def first_question(db: Session, iv: Interview) -> dict:
    state = interview_graph.invoke({"interview_id": iv.id, "job": _job_dict(iv), "candidate_name": iv.candidate_name,
                                    "turns": [_turn_dict(t) for t in iv.turns], "last_answer": None})
    q = state["question"]
    iv.pending_question = {"q": q["question"], "focus": q["focus"], "expected": q["expected_answer"]}
    iv.status, iv.started_at = "in_progress", iv.started_at or datetime.now(timezone.utc)
    db.commit()
    return iv.pending_question


def answer(db: Session, iv: Interview, text: str, mode: str, finish_now: bool = False) -> dict:
    """Grade the answer, then either return the next question or the final report."""
    p = iv.pending_question
    state = interview_graph.invoke({
        "interview_id": iv.id, "job": _job_dict(iv), "candidate_name": iv.candidate_name,
        "turns": [_turn_dict(t) for t in iv.turns],
        "last_answer": {"q": p["q"], "focus": p["focus"], "expected": p["expected"], "a": text, "mode": mode},
        "finish_now": finish_now,
    })
    ev = state["evaluation"]
    iv.turns.append(Turn(idx=len(iv.turns), question=p["q"], focus=p["focus"], expected_answer=p["expected"], answer=text, mode=mode,
                         fillers=count_fillers(text), words=len(text.split()), verdict=ev["verdict"], correctness=ev["correctness"],
                         feedback=ev["feedback"], ideal_answer=ev["ideal_answer"], grammar=ev["grammar"], fluency=ev["fluency"],
                         rubric=ev.get("rubric", [])))
    if state.get("report"):
        iv.pending_question = None
        iv.report = state["report"]
        iv.status, iv.completed_at = "completed", datetime.now(timezone.utc)
        db.commit()
        return {"done": True}
    q = state["question"]
    iv.pending_question = {"q": q["question"], "focus": q["focus"], "expected": q["expected_answer"]}
    db.commit()
    return {"done": False, "question": iv.pending_question["q"]}


def full_report(iv: Interview, for_hr: bool) -> dict:
    r = iv.report or {}
    out = {
        "candidate": iv.candidate_name, "role": iv.job.title, "level": iv.job.level, "domain": iv.job.domain,
        "rubric_criteria": rubric_for(iv.job.domain), "improvements": r.get("improvements", []),
        "date": (iv.completed_at or iv.created_at).isoformat(),
        "overall": r.get("overall", -1), "skill_scores": r.get("skill_scores", []), "strengths": r.get("strengths", []),
        "concerns": r.get("concerns", []), "grammar": r.get("grammar_score", -1), "fluency": r.get("fluency_score", -1),
        "language": r.get("language_summary", ""),
        "turns": [{"q": t.question, "focus": t.focus, "a": t.answer, "mode": t.mode, "fillers": t.fillers, "words": t.words,
                   "verdict": t.verdict, "correctness": t.correctness, "feedback": t.feedback,
                   "model_answer": t.ideal_answer or t.expected_answer, "grammar": t.grammar, "fluency": t.fluency,
                   "rubric": t.rubric or []} for t in iv.turns],
    }
    if for_hr:  # hiring decision and internal notes are for HR only
        out.update(recommendation=r.get("recommendation"), summary=r.get("summary", ""), next_round_focus=r.get("next_round_focus", []),
                   email=iv.candidate_email)
    return out
