"""GPT-4o via LangChain, with typed (structured) outputs. MOCK_AI=1 returns fake data for local testing."""
import re
from typing import Literal, TypeVar

from pydantic import BaseModel, Field

from .config import settings

# ---------------------------------------------------------------------------
# Output schemas
# ---------------------------------------------------------------------------


class Question(BaseModel):
    question: str = Field(description="What Aria says: natural, 1-3 sentences, no lists or emojis")
    focus: str = Field(description="Skill or area this question tests")
    expected_answer: str = Field(description="Model answer: 2-4 sentences with the key points a strong answer covers")


class GrammarFix(BaseModel):
    wrong: str = Field(description="Exact phrase from the answer")
    right: str = Field(description="Corrected phrase")
    why: str = Field(description="Very short reason")


class RubricScore(BaseModel):
    criterion: str
    score: int = Field(ge=1, le=5)


class TalkBack(BaseModel):
    """What the candidate just said: an answer to the interview question, or something they asked Aria."""
    kind: Literal["answer", "question"] = Field(description="'answer' if they tried to answer the interview question; 'question' if they asked Aria something")
    reply: str = Field(default="", description="If kind is 'question': Aria's spoken reply, then an invitation to answer. Empty otherwise.")


class AnswerEval(BaseModel):
    verdict: Literal["Correct", "Partly correct", "Incorrect", "Not applicable"]
    correctness: int = Field(ge=0, le=100, description="How much of the answer is correct and complete vs the model answer")
    feedback: str = Field(description="One sentence: what was right or missing")
    ideal_answer: str = Field(description="The model answer, improved if needed")
    grammar: list[GrammarFix] = Field(default_factory=list, description="Real grammar / word-choice mistakes only, max 4")
    fluency: int = Field(ge=1, le=10, description="Clarity and flow of expression")
    needs_follow_up: bool = Field(description="True if the answer was vague or wrong and one short follow-up would help")
    rubric: list[RubricScore] = Field(default_factory=list, description="One 1-5 score per rubric criterion, in the order given")


class SkillScore(BaseModel):
    skill: str
    score: int = Field(ge=1, le=10)
    note: str


class FinalReport(BaseModel):
    overall: int = Field(ge=0, le=100)
    recommendation: Literal["Shortlist", "Hold", "Reject"]
    summary: str = Field(description="3-4 sentences for HR")
    skill_scores: list[SkillScore]
    strengths: list[str]
    concerns: list[str]
    next_round_focus: list[str]
    improvements: list[str] = Field(description="Improvement suggestions for the candidate, highest-impact first (3-5)")
    grammar_score: int = Field(ge=0, le=100)
    fluency_score: int = Field(ge=0, le=100)
    language_summary: str = Field(description="Two sentences on the candidate's English and communication")


T = TypeVar("T", bound=BaseModel)

# ---------------------------------------------------------------------------
# Calls
# ---------------------------------------------------------------------------
_llm = None


def chat_model():
    global _llm
    if _llm is None:
        from langchain_openai import ChatOpenAI
        _llm = ChatOpenAI(model=settings.LLM_MODEL, temperature=0.4, api_key=settings.OPENAI_API_KEY, timeout=60, max_retries=2)
    return _llm


def structured(schema: type[T], prompt, variables: dict) -> T:
    """Fill a LangChain ChatPromptTemplate and get a typed answer from GPT-4o."""
    if settings.MOCK_AI:
        return _mock(schema, prompt.format(**variables))
    chain = prompt | chat_model().with_structured_output(schema)
    return chain.invoke(variables)


def embeddings():
    if settings.MOCK_AI:
        from langchain_core.embeddings import DeterministicFakeEmbedding
        return DeterministicFakeEmbedding(size=256)
    from langchain_openai import OpenAIEmbeddings
    return OpenAIEmbeddings(model=settings.EMBEDDING_MODEL, api_key=settings.OPENAI_API_KEY)


# ---------------------------------------------------------------------------
# Mock data (MOCK_AI=1)
# ---------------------------------------------------------------------------
# Demo script used when MOCK_AI=1: realistic questions and grades so the flow can be shown without an API key.
_DEMO_Q = [
    ("Introduction", "Hi {first}, I'm Aria. Thanks for joining today. Could you introduce yourself and tell me what interests you about this role?",
     "A short, structured intro: education, the most relevant project or internship, key skills for the role, and a clear reason for applying."),
    ("Resume project", "Your resume mentions a project you built. Pick the one you're proudest of: what problem did it solve, and what was your part in it?",
     "Names the project and the problem, the tech stack, their own contribution (not just the team's), one hard decision and the result, ideally with a number."),
    ("Python", "In a FastAPI app, how do you validate the data a user sends, and what does the API return when it's invalid?",
     "Pydantic models on the request body validate types and rules automatically; invalid input returns 422 with details; custom validators for business rules."),
    ("REST APIs", "Say a user tries to register for an event that's already full. Which HTTP status code would your API return, and why?",
     "409 Conflict (or 422 with a clear error body), because the request is valid but conflicts with the current state; return a consistent JSON error with a message the frontend can show."),
    ("SQL", "How would you find every event that has more registrations than seats, using SQL?",
     "JOIN events with registrations, GROUP BY event id, and use HAVING COUNT(*) > seats; add an index on registrations.event_id for speed."),
    ("Teamwork", "Tell me about a time you disagreed with a teammate. How did you handle it?",
     "STAR: the situation, listening to their view, using data or a quick test to decide, agreeing on a way forward, and the outcome; stays respectful."),
    ("Problem solving", "Tell me about a bug that took you a long time to find. How did you track it down?",
     "STAR format: the situation, how they reproduced it, narrowed it down with logs or a debugger, the root cause, the fix, and what they changed to prevent it."),
    ("Closing", "That's all from my side. Do you have any questions for us, or anything you'd like to add?",
     "A thoughtful question about the team, the work or growth, or a brief summary of why they fit the role."),
]
_DEMO_EVAL = [
    ("Not applicable", 80, "Clear introduction with a relevant project; could mention the role more directly.", [], 7),
    ("Correct", 84, "Clear problem and personal contribution; add a measurable result.", [], 8),
    ("Correct", 86, "Good use of Pydantic validation and 422; testing was not mentioned.", [], 8),
    ("Partly correct", 55, "Chose 400 instead of 409 Conflict; the explanation of error bodies was good.", [("i has return", "I returned", "verb tense")], 6),
    ("Correct", 90, "Correct JOIN, GROUP BY and HAVING; also mentioned indexing.", [], 8),
    ("Partly correct", 65, "Honest example, but the outcome and what you learned were missing.", [("me and him decided", "he and I decided", "pronoun order")], 7),
    ("Incorrect", 35, "No concrete bug or steps were described.", [("we was checking", "we were checking", "subject-verb agreement"), ("more faster", "faster", "double comparative")], 5),
    ("Not applicable", 75, "Asked a relevant question about the team's code review process.", [], 7),
]


def _qnum(prompt):
    import re
    m = re.search(r"Write question (\d+) of (\d+)", prompt)
    return (int(m.group(1)), int(m.group(2))) if m else (1, 6)


_ASKY = re.compile(r"^\s*(what|why|how|when|where|who|which|can you|could you|would you|will you|do you|does|is it|are you|"
                   r"please|repeat|say (that|it) again|sorry|pardon|explain|tell me|i (did ?n.t|don.t) (understand|get)|how many)\b", re.I)


_GLOSSARY = {   # demo-mode explanations (with an OpenAI key, GPT-4o answers any question)
    "rest": "REST is a way of designing web APIs: each thing is a resource with a URL, and you use HTTP methods like GET, POST, PUT and DELETE on it.",
    "api": "An API is a set of rules that lets one program talk to another, for example a frontend asking a backend for data.",
    "sql": "SQL is the language for working with relational databases: you use it to store, query, join and update data in tables.",
    "faiss": "FAISS is a library from Meta for fast similarity search over vectors, often used to find the most relevant text in RAG systems.",
    "rag": "RAG means retrieval-augmented generation: the system first finds relevant documents, then gives them to the language model so its answer is grounded in them.",
    "docker": "Docker packages an app with everything it needs into a container, so it runs the same way on any machine.",
    "http": "HTTP is the protocol browsers and servers use to talk: a request with a method and URL, and a response with a status code and body.",
}


def looks_like_question(text: str) -> bool:
    """Cheap check before asking GPT-4o: speech-to-text has no '?', so look at how the sentence starts."""
    return text.strip().endswith("?") or bool(_ASKY.search(text))


def _mock(schema, prompt):
    import re
    if schema is TalkBack:
        said = (re.search(r"CANDIDATE SAID: <<<(.*?)>>>", prompt, re.S) or [None, ""])[1]
        cur = (re.search(r"CURRENT QUESTION: (.*)", prompt) or [None, ""])[1].strip()
        left = (re.search(r"QUESTIONS LEFT: (\d+)", prompt) or [None, "?"])[1]
        low = said.lower()
        if not looks_like_question(said) or low.startswith(("what i ", "how i ", "why i ", "when i ")):
            return TalkBack(kind="answer")
        if re.search(r"repeat|again|pardon|sorry|didn.t (hear|catch)", low):
            r = f"Of course. Here it is again: {cur}"
        elif "how many" in low or "left" in low:
            r = f"There are {left} questions left, including this one. Take your time."
        elif any(k in low for k in _GLOSSARY) and re.search(r"(what|mean|explain)", low):
            k = next(k for k in _GLOSSARY if k in low)
            r = _GLOSSARY[k]
        elif re.search(r"(understand|explain|mean|clarify)", low):
            r = "Sure. Just tell me in your own words what you did or how you'd approach it, step by step. A real example from your work is perfect."
        else:
            r = "That's a good question. In demo mode I can only give short answers; with the full AI switched on I'd explain it properly."
        return TalkBack(kind="question", reply=r + " Whenever you're ready, go ahead and answer.")
    if schema is Question:
        i, n = _qnum(prompt)
        k = len(_DEMO_Q) - 1 if i == n else min(i - 1, len(_DEMO_Q) - 2)
        focus, q, exp = _DEMO_Q[k]
        m = re.search(r"greet (\S+) by first name", prompt)
        return Question(question=q.format(first=m.group(1) if m else "there"), focus=focus, expected_answer=exp)
    if schema is AnswerEval:
        focus = (re.search(r"FOCUS: (.*)", prompt) or [None, ""])[1].strip()
        k = next((i for i, d in enumerate(_DEMO_Q) if d[0] == focus), 0)
        verdict, pct, fb, gram, flu = _DEMO_EVAL[k]
        crit = re.search(r"RUBRIC CRITERIA \(score each 1-5\): (.*)", prompt)
        names = [c.strip() for c in crit.group(1).split(",")] if crit else ["Technical accuracy", "Communication"]
        base = max(1, min(5, round(pct / 20)))
        rub = [RubricScore(criterion=c, score=max(1, min(5, base + (1 if j % 3 == 0 else -1 if j % 3 == 2 else 0)))) for j, c in enumerate(names)]
        return AnswerEval(verdict=verdict, correctness=pct, feedback=fb, ideal_answer=_DEMO_Q[k][2], rubric=rub,
                          grammar=[GrammarFix(wrong=w, right=r, why=y) for w, r, y in gram], fluency=flu, needs_follow_up=False)
    return FinalReport(overall=74, recommendation="Shortlist",
                       summary="Solid fundamentals in Python, FastAPI and SQL, with answers grounded in a real project. Weaker on HTTP error semantics and on explaining debugging steps clearly. Communication is understandable with a few grammar slips. Worth a technical second round.",
                       skill_scores=[SkillScore(skill="Python", score=8, note="Well-structured FastAPI project with validation."),
                                     SkillScore(skill="REST APIs", score=6, note="Picked the wrong status code for a conflict."),
                                     SkillScore(skill="SQL", score=9, note="Correct JOIN / GROUP BY / HAVING with indexing."),
                                     SkillScore(skill="Problem solving", score=6, note="Real example, vague steps."),
                                     SkillScore(skill="Communication", score=7, note="Clear but with tense errors.")],
                       strengths=["Strong SQL fundamentals", "Explains real project work with concrete detail", "Knows FastAPI validation patterns"],
                       concerns=["HTTP status code choices", "Debugging explanations lack structure", "Occasional grammar errors"],
                       next_round_focus=["Live API design exercise", "Debugging walkthrough on a failing test", "Database indexing trade-offs"],
                       improvements=["Learn the main HTTP status codes and when to use each (400, 401, 403, 404, 409, 422)",
                                     "Answer debugging and project questions with the STAR structure: situation, task, action, result",
                                     "Practise past-tense verbs and subject-verb agreement when describing past work",
                                     "Mention testing (pytest, TestClient) when describing backend projects"],
                       grammar_score=74, fluency_score=70,
                       language_summary="Understandable, confident English with a few verb-tense and agreement errors. Answers would benefit from a clearer first-then-finally structure.")
