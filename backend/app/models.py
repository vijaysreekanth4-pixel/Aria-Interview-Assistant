"""Database tables (MySQL). Created automatically on start; see schema.sql for the DDL."""
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

LongText = Text().with_variant(LONGTEXT(), "mysql")


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120))
    username: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(190), unique=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(Enum("candidate", "hr", name="user_role"), default="candidate")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    domain: Mapped[str] = mapped_column(String(60), default="Software Engineering")
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    skills: Mapped[list] = mapped_column(JSON, default=list)
    level: Mapped[str] = mapped_column(String(20), default="Junior")
    num_questions: Mapped[int] = mapped_column(Integer, default=6)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Interview(Base):
    """One shortlisted candidate for one job."""
    __tablename__ = "interviews"
    __table_args__ = (UniqueConstraint("job_id", "candidate_email", name="uq_job_candidate"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    candidate_email: Mapped[str] = mapped_column(String(190), index=True)
    candidate_name: Mapped[str] = mapped_column(String(120))
    resume_text: Mapped[str] = mapped_column(LongText)
    status: Mapped[str] = mapped_column(Enum("invited", "in_progress", "completed", name="interview_status"), default="invited")
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    pending_question: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # {q, focus, expected}
    report: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    job: Mapped[Job] = relationship()
    turns: Mapped[list["Turn"]] = relationship(order_by="Turn.idx", cascade="all, delete-orphan")


class Turn(Base):
    """One question + answer, with its per-answer evaluation."""
    __tablename__ = "turns"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    interview_id: Mapped[int] = mapped_column(ForeignKey("interviews.id", ondelete="CASCADE"), index=True)
    idx: Mapped[int] = mapped_column(Integer)
    question: Mapped[str] = mapped_column(Text)
    focus: Mapped[str] = mapped_column(String(120), default="")
    expected_answer: Mapped[str] = mapped_column(Text, default="")
    answer: Mapped[str] = mapped_column(Text, default="")
    mode: Mapped[str] = mapped_column(String(10), default="text")   # voice | text
    fillers: Mapped[int] = mapped_column(Integer, default=0)
    words: Mapped[int] = mapped_column(Integer, default=0)
    # evaluation (filled by the LangGraph evaluate node)
    verdict: Mapped[str] = mapped_column(String(20), default="")
    correctness: Mapped[int] = mapped_column(Integer, default=-1)
    feedback: Mapped[str] = mapped_column(Text, default="")
    ideal_answer: Mapped[str] = mapped_column(Text, default="")
    grammar: Mapped[list] = mapped_column(JSON, default=list)
    fluency: Mapped[int] = mapped_column(Integer, default=-1)
    rubric: Mapped[list] = mapped_column(JSON, default=list)      # [{criterion, score 1-5}]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
