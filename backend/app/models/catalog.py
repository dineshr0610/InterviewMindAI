"""Canonical dataset catalogue (single source of truth for all four stages).

Production: Supabase PostgreSQL. The same schema works on SQLite for local
development and tests. Populated only by ``scripts/import_datasets.py``; the
application never reads the repository's source files at runtime.

Interview sessions/answers reuse the existing ``interviews`` /
``interview_messages`` tables (Stage 1 results are stored in
``interviews.resume_match``), so no duplicate session tables are created.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON, Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base

DIFFICULTIES = ("easy", "medium", "hard")
VERIFICATION = ("unverified", "ai_generated_draft", "reviewed", "verified")
# Display meaning: verified = human verified; reviewed = human reviewed, not fully verified;
# ai_generated_draft = written by an LLM, never verified; unverified = pending review (public/curated source).
VERIFICATION_CHECK = "verification_status in ('unverified','ai_generated_draft','reviewed','verified')"
STATUSES = ("active", "inactive", "review")


class _Timestamps:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class DatasetVersion(Base):
    __tablename__ = "dataset_versions"
    __table_args__ = (UniqueConstraint("dataset", "version", "source_sha256", name="uq_dataset_version"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset: Mapped[str] = mapped_column(String(80), nullable=False)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    source_files: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    source_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class DatasetImportLog(Base):
    __tablename__ = "dataset_import_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_version_id: Mapped[int] = mapped_column(ForeignKey("dataset_versions.id", ondelete="CASCADE"), nullable=False)
    entity: Mapped[str] = mapped_column(String(60), nullable=False)
    inserted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unchanged: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    skipped: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rejected: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    details: Mapped[dict | None] = mapped_column(JSON)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DatasetReviewItem(Base):
    """Quarantine: rejected or suspicious records kept recoverable, never active."""

    __tablename__ = "dataset_review_queue"
    __table_args__ = (UniqueConstraint("entity", "record_key", "reason", name="uq_review_item"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity: Mapped[str] = mapped_column(String(60), nullable=False)
    record_key: Mapped[str] = mapped_column(String(200), nullable=False)
    reason: Mapped[str] = mapped_column(String(120), nullable=False)
    source_file: Mapped[str | None] = mapped_column(String(300))
    record: Mapped[dict] = mapped_column(JSON, nullable=False)
    review_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    dataset_version_id: Mapped[int | None] = mapped_column(ForeignKey("dataset_versions.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class JobRole(_Timestamps, Base):
    __tablename__ = "job_roles"

    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    aliases: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    profile: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)  # topics, question areas, languages...
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    source: Mapped[str] = mapped_column(String(200), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)


class Skill(_Timestamps, Base):
    __tablename__ = "skills"

    id: Mapped[str] = mapped_column(String(80), primary_key=True)  # slug
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    aliases: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    esco_uri: Mapped[str | None] = mapped_column(String(300))
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)


class RoleSkill(Base):
    __tablename__ = "role_skills"
    __table_args__ = (
        CheckConstraint("requirement in ('required','preferred')", name="ck_role_skill_requirement"),
        Index("ix_role_skills_skill", "skill_id"),
    )

    role_id: Mapped[str] = mapped_column(ForeignKey("job_roles.id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[str] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)
    requirement: Mapped[str] = mapped_column(String(20), nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False)  # source category, e.g. frameworks
    alternative_group: Mapped[str | None] = mapped_column(String(60))     # options: any N of the group
    group_min: Mapped[int | None] = mapped_column(Integer)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source: Mapped[str] = mapped_column(String(200), nullable=False)


class TechnicalQuestion(_Timestamps, Base):
    __tablename__ = "technical_questions"
    __table_args__ = (
        UniqueConstraint("role_id", "content_hash", name="uq_question_role_content"),
        CheckConstraint("difficulty in ('easy','medium','hard')", name="ck_question_difficulty"),
        CheckConstraint(VERIFICATION_CHECK, name="ck_question_verification"),
        Index("ix_questions_role_difficulty", "role_id", "difficulty"),
        Index("ix_questions_topic", "topic"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    role_id: Mapped[str] = mapped_column(ForeignKey("job_roles.id", ondelete="RESTRICT"), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    topic: Mapped[str] = mapped_column(String(160), nullable=False)
    intent: Mapped[str] = mapped_column(String(40), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(10), nullable=False)
    provenance: Mapped[str] = mapped_column(String(200), nullable=False)
    license: Mapped[str | None] = mapped_column(String(120))
    verification_status: Mapped[str] = mapped_column(String(30), nullable=False, default="unverified")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    dataset_version_id: Mapped[int | None] = mapped_column(ForeignKey("dataset_versions.id", ondelete="SET NULL"))
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False)


class QuestionSkill(Base):
    __tablename__ = "question_skills"
    __table_args__ = (Index("ix_question_skills_skill", "skill_id"),)

    question_id: Mapped[str] = mapped_column(ForeignKey("technical_questions.id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[str] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)


class QuestionReferenceAnswer(_Timestamps, Base):
    __tablename__ = "question_reference_answers"
    __table_args__ = (CheckConstraint(VERIFICATION_CHECK, name="ck_answer_verification"),)

    question_id: Mapped[str] = mapped_column(ForeignKey("technical_questions.id", ondelete="CASCADE"), primary_key=True)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    rubric: Mapped[dict | None] = mapped_column(JSON)
    source: Mapped[str] = mapped_column(String(200), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(30), nullable=False, default="unverified")
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False)


class CodingProblem(_Timestamps, Base):
    __tablename__ = "coding_problems"
    __table_args__ = (
        CheckConstraint("difficulty in ('easy','medium','hard')", name="ck_coding_difficulty"),
        CheckConstraint(VERIFICATION_CHECK, name="ck_coding_verification"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    input_spec: Mapped[str] = mapped_column(Text, nullable=False)
    output_spec: Mapped[str] = mapped_column(Text, nullable=False)
    constraints: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(10), nullable=False)
    language: Mapped[str] = mapped_column(String(30), nullable=False)
    function_name: Mapped[str] = mapped_column(String(80), nullable=False)
    starter_code: Mapped[str] = mapped_column(Text, nullable=False)
    reference_solution: Mapped[str] = mapped_column(Text, nullable=False)
    reference_time_complexity: Mapped[str] = mapped_column(String(200), nullable=False)
    reference_space_complexity: Mapped[str] = mapped_column(String(200), nullable=False)
    coding_topic: Mapped[str] = mapped_column(String(120), nullable=False)
    provenance: Mapped[str] = mapped_column(String(200), nullable=False)
    license: Mapped[str | None] = mapped_column(String(120))
    verification_status: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    dataset_version_id: Mapped[int | None] = mapped_column(ForeignKey("dataset_versions.id", ondelete="SET NULL"))
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    # Added in production by migration 009 (reconstructed in this repository).
    time_limit_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=2000, server_default="8000")
    memory_limit_mb: Mapped[int] = mapped_column(Integer, nullable=False, default=256, server_default="256")
    source_category: Mapped[str] = mapped_column(String(40), nullable=False, default="HUMAN_CURATED",
                                                 server_default="HUMAN_CURATED")
    source_url: Mapped[str | None] = mapped_column(Text)
    attribution: Mapped[str | None] = mapped_column(Text)
    # Stage 3 v2 (migration 010): multi-language format. Legacy rows keep format_version 1.
    kind: Mapped[str] = mapped_column(String(20), nullable=False, default="function", server_default="function")
    description: Mapped[str | None] = mapped_column(Text)
    interview_level: Mapped[str | None] = mapped_column(String(20))
    estimated_minutes: Mapped[int | None] = mapped_column(Integer)
    primary_topic: Mapped[str | None] = mapped_column(String(60))
    signature: Mapped[dict | None] = mapped_column(JSON)
    comparison: Mapped[dict | None] = mapped_column(JSON)
    sql_schema: Mapped[str | None] = mapped_column(Text)
    languages: Mapped[list | None] = mapped_column(JSON)
    optimal_approach: Mapped[str | None] = mapped_column(Text)
    common_mistakes: Mapped[list | None] = mapped_column(JSON)
    hints: Mapped[list | None] = mapped_column(JSON)
    rubric: Mapped[dict | None] = mapped_column(JSON)
    source_id: Mapped[str | None] = mapped_column(String(120))
    problem_version: Mapped[str | None] = mapped_column(String(20))
    content_hash: Mapped[str | None] = mapped_column(String(64))
    format_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    # Format 2.1 (migration 013)
    exercise_type: Mapped[str | None] = mapped_column(String(30))
    content_type: Mapped[str | None] = mapped_column(String(20))
    collected_on: Mapped[str | None] = mapped_column(String(10))
    license_url: Mapped[str | None] = mapped_column(Text)
    starter_overrides: Mapped[dict | None] = mapped_column(JSON)
    drivers: Mapped[dict | None] = mapped_column(JSON)  # hidden test drivers: never exposed to clients
    runtime_requirements: Mapped[list | None] = mapped_column(JSON)


class CodingProblemRole(Base):
    __tablename__ = "coding_problem_roles"

    problem_id: Mapped[str] = mapped_column(ForeignKey("coding_problems.id", ondelete="CASCADE"), primary_key=True)
    role_id: Mapped[str] = mapped_column(ForeignKey("job_roles.id", ondelete="CASCADE"), primary_key=True)


class CodingTestCase(Base):
    __tablename__ = "coding_test_cases"
    __table_args__ = (
        UniqueConstraint("problem_id", "ordinal", name="uq_test_case_ordinal"),
        CheckConstraint("visibility in ('example','hidden')", name="ck_test_visibility"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    problem_id: Mapped[str] = mapped_column(ForeignKey("coding_problems.id", ondelete="CASCADE"), nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    visibility: Mapped[str] = mapped_column(String(10), nullable=False)
    args: Mapped[list | None] = mapped_column(JSON, nullable=True)
    expected: Mapped[dict | list | str | int | float | bool | None] = mapped_column(JSON, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text)
    data_sql: Mapped[str | None] = mapped_column(Text)  # SQL problems: per-test INSERT fixtures


class TrainingTopic(_Timestamps, Base):
    __tablename__ = "training_topics"

    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    aliases: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    practice: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False)


class TrainingResource(Base):
    __tablename__ = "training_resources"
    __table_args__ = (UniqueConstraint("topic_id", "url", name="uq_training_resource"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    topic_id: Mapped[str] = mapped_column(ForeignKey("training_topics.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(40), nullable=False)
    link_status: Mapped[str | None] = mapped_column(String(20))
    checked_on: Mapped[str | None] = mapped_column(String(20))


class EvaluationCase(_Timestamps, Base):
    __tablename__ = "evaluation_cases"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    role_id: Mapped[str] = mapped_column(ForeignKey("job_roles.id", ondelete="CASCADE"), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    label: Mapped[str] = mapped_column(String(30), nullable=False)
    expected_min: Mapped[int] = mapped_column(Integer, nullable=False)
    expected_max: Mapped[int] = mapped_column(Integer, nullable=False)
    misconception_keywords: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    provenance: Mapped[str] = mapped_column(String(200), nullable=False)
    split: Mapped[str] = mapped_column(String(20), nullable=False)
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False)


class CodingProblemSkill(Base):
    """Skills a coding problem exercises (curated topic -> skill mapping, see sources/coding/topic_skills.json)."""
    __tablename__ = "coding_problem_skills"
    __table_args__ = (Index("ix_coding_problem_skills_skill", "skill_id"),)

    problem_id: Mapped[str] = mapped_column(ForeignKey("coding_problems.id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[str] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)
    source: Mapped[str] = mapped_column(String(200), nullable=False)


class TrainingTopicSkill(Base):
    """Which canonical skills a training topic (and its resources) addresses."""
    __tablename__ = "training_topic_skills"
    __table_args__ = (Index("ix_training_topic_skills_skill", "skill_id"),)

    topic_id: Mapped[str] = mapped_column(ForeignKey("training_topics.id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[str] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)
    source: Mapped[str] = mapped_column(String(200), nullable=False)


class DatasetSource(_Timestamps, Base):
    """Registry of every provenance value found in the imported records, with a trust classification."""
    __tablename__ = "dataset_sources"
    __table_args__ = (
        CheckConstraint("trust_level in ('ai_generated','public_derived','project_curated','unknown')",
                        name="ck_dataset_source_trust"),
    )

    id: Mapped[str] = mapped_column(String(120), primary_key=True)  # slug of the provenance value
    provenance: Mapped[str] = mapped_column(String(300), nullable=False, unique=True)
    trust_level: Mapped[str] = mapped_column(String(30), nullable=False)
    record_counts: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)  # entity -> count
    license: Mapped[str | None] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text)
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    url: Mapped[str | None] = mapped_column(Text)
    attribution: Mapped[str | None] = mapped_column(Text)
    redistribution: Mapped[str | None] = mapped_column(String(20))
    requires_attribution: Mapped[bool | None] = mapped_column(Boolean)


class CodingTopic(_Timestamps, Base):
    """Coding-round taxonomy (concepts and technologies), each linked to a Stage 1 canonical skill."""
    __tablename__ = "coding_topics"
    __table_args__ = (CheckConstraint("kind in ('concept','technology')", name="ck_coding_topic_kind"),)

    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    skill_id: Mapped[str | None] = mapped_column(ForeignKey("skills.id", ondelete="SET NULL"))
    description: Mapped[str | None] = mapped_column(Text)
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False)


class CodingProblemTopic(Base):
    __tablename__ = "coding_problem_topics"
    __table_args__ = (Index("ix_coding_problem_topics_topic", "topic_id"),)

    problem_id: Mapped[str] = mapped_column(ForeignKey("coding_problems.id", ondelete="CASCADE"), primary_key=True)
    topic_id: Mapped[str] = mapped_column(ForeignKey("coding_topics.id", ondelete="CASCADE"), primary_key=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=false())


class RoleCodingTopic(Base):
    """Role coding blueprint: how much of a role's coding round each topic should carry."""
    __tablename__ = "role_coding_topics"
    __table_args__ = (
        CheckConstraint("weight > 0 and weight <= 1", name="ck_role_topic_weight"),
        CheckConstraint("requirement in ('required','preferred')", name="ck_role_topic_requirement"),
        CheckConstraint("proficiency in ('beginner','intermediate','advanced','expert')", name="ck_role_topic_level"),
    )

    role_id: Mapped[str] = mapped_column(ForeignKey("job_roles.id", ondelete="CASCADE"), primary_key=True)
    topic_id: Mapped[str] = mapped_column(ForeignKey("coding_topics.id", ondelete="CASCADE"), primary_key=True)
    weight: Mapped[float] = mapped_column(Float, nullable=False)
    requirement: Mapped[str] = mapped_column(String(20), nullable=False)
    proficiency: Mapped[str] = mapped_column(String(20), nullable=False)
    source: Mapped[str] = mapped_column(String(200), nullable=False)


class CodingReferenceSolution(Base):
    """Private reference solutions (never returned by any public API), with their sandbox verification."""
    __tablename__ = "coding_reference_solutions"
    __table_args__ = (CheckConstraint("verification_status in ('passed','failed','skipped')", name="ck_reference_verification"),)

    problem_id: Mapped[str] = mapped_column(ForeignKey("coding_problems.id", ondelete="CASCADE"), primary_key=True)
    language: Mapped[str] = mapped_column(String(20), primary_key=True)
    source_code: Mapped[str] = mapped_column(Text, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(20), nullable=False)
    verified_at: Mapped[str | None] = mapped_column(String(40))
    verification: Mapped[dict | None] = mapped_column(JSON)
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False)


CATALOG_TABLES = [
    DatasetVersion, DatasetImportLog, DatasetReviewItem, JobRole, Skill, RoleSkill, TechnicalQuestion,
    QuestionSkill, QuestionReferenceAnswer, CodingProblem, CodingProblemRole, CodingTestCase, TrainingTopic,
    TrainingResource, EvaluationCase, CodingProblemSkill, TrainingTopicSkill, DatasetSource,
    CodingTopic, CodingProblemTopic, RoleCodingTopic, CodingReferenceSolution,
]
