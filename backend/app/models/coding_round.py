"""Stage 3 coding round: sessions, per-session problems, submissions and their results (migration 010).

Ownership: a coding session belongs to one interview (Stage 1 + 2 context) and is accessed with a random
session token issued once at creation; only its SHA-256 is stored (``access_token_hash``).
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    JSON, Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint, Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base

SESSION_STATUSES = ("active", "completed", "expired", "abandoned")
PROBLEM_STATUSES = ("active", "submitted", "skipped")


class CodingSession(Base):
    __tablename__ = "coding_sessions"
    __table_args__ = (
        CheckConstraint("status in ('active','completed','expired','abandoned')", name="ck_coding_session_status"),
        Index("ix_coding_sessions_interview", "interview_id"),
        Index("uq_coding_sessions_one_active", "interview_id", unique=True,
              postgresql_where=text("status = 'active'"), sqlite_where=text("status = 'active'")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    interview_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False)
    role_id: Mapped[str] = mapped_column(ForeignKey("job_roles.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    access_token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    level: Mapped[str] = mapped_column(String(20), nullable=False)
    config: Mapped[dict] = mapped_column(JSON, nullable=False)
    context: Mapped[dict] = mapped_column(JSON, nullable=False)
    current_position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    deadline_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    summary: Mapped[dict | None] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
                                                 nullable=False)


class CodingSessionProblem(Base):
    __tablename__ = "coding_session_problems"
    __table_args__ = (
        UniqueConstraint("session_id", "position", name="uq_session_problem_position"),
        UniqueConstraint("session_id", "problem_id", name="uq_session_problem"),
        CheckConstraint("status in ('active','submitted','skipped')", name="ck_session_problem_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("coding_sessions.id", ondelete="CASCADE"), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    problem_id: Mapped[str] = mapped_column(ForeignKey("coding_problems.id", ondelete="RESTRICT"), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(10), nullable=False)
    selection: Mapped[dict] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    language: Mapped[str | None] = mapped_column(String(20))
    draft_code: Mapped[str | None] = mapped_column(Text)
    draft_saved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    run_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    submit_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    best_score: Mapped[float | None] = mapped_column(Float)
    final_submission_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)


class CodingSubmission(Base):
    __tablename__ = "coding_submissions"
    __table_args__ = (
        CheckConstraint("kind in ('run','submit')", name="ck_coding_submission_kind"),
        Index("ix_coding_submissions_session", "session_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("coding_sessions.id", ondelete="CASCADE"), nullable=False)
    session_problem_id: Mapped[int] = mapped_column(ForeignKey("coding_session_problems.id", ondelete="CASCADE"), nullable=False)
    problem_id: Mapped[str] = mapped_column(String(80), nullable=False)
    kind: Mapped[str] = mapped_column(String(10), nullable=False)
    language: Mapped[str] = mapped_column(String(20), nullable=False)
    source_code: Mapped[str] = mapped_column(Text, nullable=False)
    source_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class CodingExecutionResult(Base):
    """Server-side execution outcome. ``tests`` holds the client-safe per-test view only."""
    __tablename__ = "coding_execution_results"

    submission_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("coding_submissions.id", ondelete="CASCADE"),
                                                     primary_key=True)
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    isolation: Mapped[str | None] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    compile_ok: Mapped[bool | None] = mapped_column(Boolean)
    compile_output: Mapped[str | None] = mapped_column(Text)
    passed: Mapped[int] = mapped_column(Integer, nullable=False)
    total: Mapped[int] = mapped_column(Integer, nullable=False)
    visible_passed: Mapped[int] = mapped_column(Integer, nullable=False)
    visible_total: Mapped[int] = mapped_column(Integer, nullable=False)
    hidden_passed: Mapped[int] = mapped_column(Integer, nullable=False)
    hidden_total: Mapped[int] = mapped_column(Integer, nullable=False)
    wall_ms: Mapped[float | None] = mapped_column(Float)
    cpu_ms: Mapped[float | None] = mapped_column(Float)
    peak_memory_kb: Mapped[int | None] = mapped_column(Integer)
    tests: Mapped[list] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class CodingEvaluationResult(Base):
    __tablename__ = "coding_evaluation_results"

    submission_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("coding_submissions.id", ondelete="CASCADE"),
                                                     primary_key=True)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    correctness_score: Mapped[float] = mapped_column(Float, nullable=False)
    efficiency_score: Mapped[float | None] = mapped_column(Float)
    quality_score: Mapped[float | None] = mapped_column(Float)
    breakdown: Mapped[dict] = mapped_column(JSON, nullable=False)
    feedback: Mapped[dict] = mapped_column(JSON, nullable=False)
    evaluator_version: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class CodeExecutionUsage(Base):
    """Per-provider daily usage counters (quota enforcement and cost tracking)."""
    __tablename__ = "code_execution_usage"
    __table_args__ = (UniqueConstraint("provider", "day", name="uq_code_execution_usage_day"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    day: Mapped[str] = mapped_column(String(10), nullable=False)
    executions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    provider_requests: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failures: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_error: Mapped[str | None] = mapped_column(String(300))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
                                                 nullable=False)
