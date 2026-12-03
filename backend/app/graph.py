"""The interviewer agent, built with LangGraph.

    START ─┬─(answer received)─► retrieve_for_answer ─► evaluate_answer ─► route ─┬─► retrieve_for_question ─► ask_question ─► END
           │                                                                    └─► final_report ─► END
           └─(no answer yet: first question)──────────────────────────────────────► retrieve_for_question ─► ask_question ─► END

Each candidate turn runs the graph once:
  - retrieve_*    : RAG — pulls the most relevant resume / job / knowledge-base chunks from FAISS
  - evaluate      : grades the answer just given against the domain rubric (correct?, how much %, rubric 1-5 scores,
                    grammar, fluency, follow-up needed?)
  - route         : more questions left → ask; otherwise → final report
  - ask_question  : writes the next question + its model answer (follow-up if the last answer was weak)
  - final_report  : overall score, decision, skill scores, language scores, prioritized improvements

Prompts are LangChain ChatPromptTemplates (prompts.py) with a conversation-buffer memory rebuilt from MySQL,
so GPT-4o sees the whole interview so far on every call.
"""
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from . import rag
from .domains import rubric_for
from .llm import AnswerEval, FinalReport, Question, structured
from .prompts import EVAL_PROMPT, QUESTION_PROMPT, REPORT_PROMPT, conversation_memory


class InterviewState(TypedDict, total=False):
    interview_id: int
    job: dict            # domain, title, description, skills, level, num_questions
    candidate_name: str
    turns: list[dict]    # finished turns: q, focus, expected, a, mode, + evaluation
    last_answer: dict | None   # {q, focus, expected, a, mode} waiting to be graded
    context: str
    evaluation: dict | None
    question: dict | None
    report: dict | None
    finish_now: bool


def _job_vars(s: InterviewState) -> dict:
    j = s["job"]
    return {"domain": j.get("domain", "Software Engineering"), "title": j["title"], "level": j["level"],
            "skills": ", ".join(j["skills"]), "description": j.get("description", ""), "candidate": s["candidate_name"],
            "rubric": ", ".join(rubric_for(j.get("domain", ""))), "context": s.get("context", "") or "(none)"}


# ---------------- nodes ----------------
def retrieve_for_answer(s: InterviewState) -> dict[str, Any]:
    la = s["last_answer"]
    return {"context": rag.retrieve(s["interview_id"], f"{la['focus']} {la['q']} {la['a'][:400]}")}


def retrieve_for_question(s: InterviewState) -> dict[str, Any]:
    j, turns = s["job"], s.get("turns", [])
    covered = " ".join(t.get("focus", "").lower() for t in turns)
    todo = [x for x in j["skills"] if x.lower() not in covered] or j["skills"]
    ev = s.get("evaluation") or {}
    query = f"{ev.get('focus','')} {ev.get('a','')[:300]}" if ev.get("needs_follow_up") else f"{todo[0]} experience projects {j['title']}"
    return {"context": rag.retrieve(s["interview_id"], query)}


def evaluate_answer(s: InterviewState) -> dict[str, Any]:
    la, turns = s["last_answer"], s.get("turns", [])
    ev: AnswerEval = structured(AnswerEval, EVAL_PROMPT, {
        **_job_vars(s), "history": conversation_memory(turns).messages,
        "question": la["q"], "focus": la["focus"], "expected": la.get("expected") or "(write your own)",
        "mode": "spoken, speech-to-text" if la.get("mode") == "voice" else "typed", "answer": la["a"]})
    graded = {**la, **ev.model_dump()}
    graded["grammar"] = graded["grammar"][:4]
    return {"evaluation": graded, "turns": turns + [graded], "last_answer": None}


def route(s: InterviewState) -> str:
    if s.get("finish_now") or len(s.get("turns", [])) >= s["job"]["num_questions"]:
        return "final_report"
    return "retrieve_for_question"


def ask_question(s: InterviewState) -> dict[str, Any]:
    j, turns = s["job"], s.get("turns", [])
    i, n = len(turns), j["num_questions"]
    ev = s.get("evaluation") or {}
    follow = bool(ev.get("needs_follow_up")) and i < n - 1 and not (len(turns) >= 2 and turns[-2].get("needs_follow_up"))
    direction = "The last answer was weak: ask ONE short follow-up on it." if follow else "Move to the next skill or topic not yet covered."
    asked = [t.get("q", "") for t in turns]
    for _ in range(3):   # never repeat a question: retry if it matches one already asked
        q: Question = structured(Question, QUESTION_PROMPT, {
            **_job_vars(s), "history": conversation_memory(turns).messages,
            "number": i + 1, "total": n, "first_name": s["candidate_name"].split(" ")[0], "direction": direction})
        if not any(_similar(q.question, a) for a in asked):
            break
        direction = "That question was ALREADY ASKED. Ask a completely different question on a different topic."
    return {"question": q.model_dump()}


def _similar(a: str, b: str) -> bool:
    import re
    wa, wb = set(re.findall(r"[a-z0-9]+", a.lower())), set(re.findall(r"[a-z0-9]+", b.lower()))
    return bool(wa and wb) and len(wa & wb) / len(wa | wb) > 0.6


def final_report(s: InterviewState) -> dict[str, Any]:
    turns = s.get("turns", [])
    grades = "\n".join(f"Q{k+1} [{t.get('focus','')}]: {t.get('verdict')} {t.get('correctness')}% | rubric: "
                        + ", ".join(f"{r['criterion']} {r['score']}/5" for r in t.get("rubric", []))
                        + f" | grammar mistakes: {len(t.get('grammar', []))} | fluency {t.get('fluency')}/10" for k, t in enumerate(turns))
    r: FinalReport = structured(FinalReport, REPORT_PROMPT, {**_job_vars(s), "history": conversation_memory(turns).messages, "grades": grades})
    return {"report": r.model_dump()}


# ---------------- graph ----------------
def build_graph():
    g = StateGraph(InterviewState)
    g.add_node("retrieve_for_answer", retrieve_for_answer)
    g.add_node("evaluate_answer", evaluate_answer)
    g.add_node("retrieve_for_question", retrieve_for_question)
    g.add_node("ask_question", ask_question)
    g.add_node("final_report", final_report)
    g.add_conditional_edges(START, lambda s: "retrieve_for_answer" if s.get("last_answer") else "retrieve_for_question",
                            {"retrieve_for_answer": "retrieve_for_answer", "retrieve_for_question": "retrieve_for_question"})
    g.add_edge("retrieve_for_answer", "evaluate_answer")
    g.add_conditional_edges("evaluate_answer", route, {"retrieve_for_question": "retrieve_for_question", "final_report": "final_report"})
    g.add_edge("retrieve_for_question", "ask_question")
    g.add_edge("ask_question", END)
    g.add_edge("final_report", END)
    return g.compile()


interview_graph = build_graph()
