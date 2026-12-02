"""Stage 3 coding round: multi-language problem catalogue, topic taxonomy, sessions, submissions, results.

Revision ID: 010_stage3_coding_round
Revises: 009_official_demo_corpus

Reuses existing tables wherever an equivalent exists:
* coding_problems / coding_test_cases / coding_problem_roles / coding_problem_skills  -> extended in place
* dataset_sources / dataset_versions / dataset_import_logs                             -> provenance, versions, import logs
* interviews                                                                          -> Stage 1/2 context for a coding session

New tables: coding_topics, coding_problem_topics, role_coding_topics, coding_reference_solutions,
coding_sessions, coding_session_problems, coding_submissions, coding_execution_results,
coding_evaluation_results, code_execution_usage.

Security: RLS is enabled on every new table and the Supabase API roles (anon, authenticated) get no
privileges; the backend connects as the table owner. Hidden tests and reference solutions therefore cannot be
read through the Supabase REST API with the publishable key.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "010_stage3_coding_round"
down_revision: Union[str, None] = "009_official_demo_corpus"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NEW_TABLES = (
    "coding_topics", "coding_problem_topics", "role_coding_topics", "coding_reference_solutions", "coding_sessions",
    "coding_session_problems", "coding_submissions", "coding_execution_results", "coding_evaluation_results",
    "code_execution_usage",
)

PROBLEM_COLUMNS = [
    sa.Column("kind", sa.String(20), nullable=False, server_default="function"),
    sa.Column("description", sa.Text),
    sa.Column("interview_level", sa.String(20)),
    sa.Column("estimated_minutes", sa.Integer),
    sa.Column("primary_topic", sa.String(60)),
    sa.Column("signature", sa.JSON),
    sa.Column("comparison", sa.JSON),
    sa.Column("sql_schema", sa.Text),
    sa.Column("languages", sa.JSON),
    sa.Column("optimal_approach", sa.Text),
    sa.Column("common_mistakes", sa.JSON),
    sa.Column("hints", sa.JSON),
    sa.Column("rubric", sa.JSON),
    sa.Column("source_id", sa.String(120)),
    sa.Column("problem_version", sa.String(20)),
    sa.Column("content_hash", sa.String(64)),
    sa.Column("format_version", sa.Integer, nullable=False, server_default="1"),
]
TEST_COLUMNS = [
    sa.Column("explanation", sa.Text),
    sa.Column("data_sql", sa.Text),
]
SOURCE_COLUMNS = [
    sa.Column("url", sa.Text),
    sa.Column("attribution", sa.Text),
    sa.Column("redistribution", sa.String(20)),
    sa.Column("requires_attribution", sa.Boolean),
]

LOCKDOWN = """
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[__TABLES__] LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', t);
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
      EXECUTE format('REVOKE ALL ON public.%I FROM anon, authenticated', t);
    END IF;
  END LOOP;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM anon, authenticated;
  END IF;
END $$;
"""


def _add_missing(table: str, columns) -> None:
    if op.get_context().as_sql:  # offline SQL rendering: no connection to inspect
        for column in columns:
            op.add_column(table, column.copy())
        return
    existing = {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}
    missing = [c for c in columns if c.name not in existing]
    if missing:
        with op.batch_alter_table(table) as batch:
            for column in missing:
                batch.add_column(column.copy())


def upgrade() -> None:
    bind = op.get_bind()
    postgres = bind.dialect.name == "postgresql"
    _add_missing("coding_problems", PROBLEM_COLUMNS)
    _add_missing("coding_test_cases", TEST_COLUMNS)
    _add_missing("dataset_sources", SOURCE_COLUMNS)
    if postgres:
        op.execute("ALTER TABLE coding_problems DROP CONSTRAINT IF EXISTS ck_coding_kind")
        op.execute("ALTER TABLE coding_problems ADD CONSTRAINT ck_coding_kind CHECK (kind IN ('function','sql','mongo'))")
        op.execute("ALTER TABLE coding_problems DROP CONSTRAINT IF EXISTS ck_coding_level")
        op.execute("ALTER TABLE coding_problems ADD CONSTRAINT ck_coding_level CHECK (interview_level IS NULL OR "
                   "interview_level IN ('beginner','intermediate','advanced','expert'))")
        op.execute("ALTER TABLE coding_test_cases ALTER COLUMN args DROP NOT NULL")
    op.create_index("ix_coding_problems_status_difficulty", "coding_problems", ["status", "difficulty"], if_not_exists=True)
    op.create_index("ix_coding_problems_primary_topic", "coding_problems", ["primary_topic"], if_not_exists=True)

    op.create_table(
        "coding_topics",
        sa.Column("id", sa.String(60), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False, unique=True),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("category", sa.String(40), nullable=False),
        sa.Column("skill_id", sa.String(80), sa.ForeignKey("skills.id", ondelete="SET NULL")),
        sa.Column("description", sa.Text),
        sa.Column("record_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("kind in ('concept','technology')", name="ck_coding_topic_kind"),
        if_not_exists=True,
    )
    op.create_table(
        "coding_problem_topics",
        sa.Column("problem_id", sa.String(80), sa.ForeignKey("coding_problems.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("topic_id", sa.String(60), sa.ForeignKey("coding_topics.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("is_primary", sa.Boolean, nullable=False, server_default=sa.false()),
        if_not_exists=True,
    )
    op.create_index("ix_coding_problem_topics_topic", "coding_problem_topics", ["topic_id"], if_not_exists=True)
    op.create_table(
        "role_coding_topics",
        sa.Column("role_id", sa.String(60), sa.ForeignKey("job_roles.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("topic_id", sa.String(60), sa.ForeignKey("coding_topics.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("weight", sa.Float, nullable=False),
        sa.Column("requirement", sa.String(20), nullable=False),
        sa.Column("proficiency", sa.String(20), nullable=False),
        sa.Column("source", sa.String(200), nullable=False),
        sa.CheckConstraint("weight > 0 and weight <= 1", name="ck_role_topic_weight"),
        sa.CheckConstraint("requirement in ('required','preferred')", name="ck_role_topic_requirement"),
        sa.CheckConstraint("proficiency in ('beginner','intermediate','advanced','expert')", name="ck_role_topic_level"),
        if_not_exists=True,
    )
    op.create_table(
        "coding_reference_solutions",
        sa.Column("problem_id", sa.String(80), sa.ForeignKey("coding_problems.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("language", sa.String(20), primary_key=True),
        sa.Column("source_code", sa.Text, nullable=False),
        sa.Column("verification_status", sa.String(20), nullable=False),
        sa.Column("verified_at", sa.String(40)),
        sa.Column("verification", sa.JSON),
        sa.Column("record_hash", sa.String(64), nullable=False),
        sa.CheckConstraint("verification_status in ('passed','failed','skipped')", name="ck_reference_verification"),
        if_not_exists=True,
    )

    op.create_table(
        "coding_sessions",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("interview_id", sa.Uuid, sa.ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role_id", sa.String(60), sa.ForeignKey("job_roles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("access_token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("level", sa.String(20), nullable=False),
        sa.Column("config", sa.JSON, nullable=False),
        sa.Column("context", sa.JSON, nullable=False),
        sa.Column("current_position", sa.Integer, nullable=False, server_default="0"),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deadline_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("summary", sa.JSON),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status in ('active','completed','expired','abandoned')", name="ck_coding_session_status"),
        if_not_exists=True,
    )
    op.create_index("ix_coding_sessions_interview", "coding_sessions", ["interview_id"], if_not_exists=True)
    # At most one active coding session per interview.
    op.create_index("uq_coding_sessions_one_active", "coding_sessions", ["interview_id"], unique=True,
                    postgresql_where=sa.text("status = 'active'"), sqlite_where=sa.text("status = 'active'"),
                    if_not_exists=True)
    op.create_table(
        "coding_session_problems",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("session_id", sa.Uuid, sa.ForeignKey("coding_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("problem_id", sa.String(80), sa.ForeignKey("coding_problems.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("difficulty", sa.String(10), nullable=False),
        sa.Column("selection", sa.JSON, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("language", sa.String(20)),
        sa.Column("draft_code", sa.Text),
        sa.Column("draft_saved_at", sa.DateTime(timezone=True)),
        sa.Column("opened_at", sa.DateTime(timezone=True)),
        sa.Column("submitted_at", sa.DateTime(timezone=True)),
        sa.Column("run_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("submit_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("best_score", sa.Float),
        sa.Column("final_submission_id", sa.Uuid),
        sa.UniqueConstraint("session_id", "position", name="uq_session_problem_position"),
        sa.UniqueConstraint("session_id", "problem_id", name="uq_session_problem"),
        sa.CheckConstraint("status in ('active','submitted','skipped')", name="ck_session_problem_status"),
        if_not_exists=True,
    )
    op.create_table(
        "coding_submissions",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("session_id", sa.Uuid, sa.ForeignKey("coding_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_problem_id", sa.Integer, sa.ForeignKey("coding_session_problems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("problem_id", sa.String(80), nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("source_code", sa.Text, nullable=False),
        sa.Column("source_sha256", sa.String(64), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("kind in ('run','submit')", name="ck_coding_submission_kind"),
        if_not_exists=True,
    )
    op.create_index("ix_coding_submissions_session", "coding_submissions", ["session_id", "created_at"], if_not_exists=True)
    op.create_table(
        "coding_execution_results",
        sa.Column("submission_id", sa.Uuid, sa.ForeignKey("coding_submissions.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("provider", sa.String(30), nullable=False),
        sa.Column("isolation", sa.String(30)),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("compile_ok", sa.Boolean),
        sa.Column("compile_output", sa.Text),
        sa.Column("passed", sa.Integer, nullable=False),
        sa.Column("total", sa.Integer, nullable=False),
        sa.Column("visible_passed", sa.Integer, nullable=False),
        sa.Column("visible_total", sa.Integer, nullable=False),
        sa.Column("hidden_passed", sa.Integer, nullable=False),
        sa.Column("hidden_total", sa.Integer, nullable=False),
        sa.Column("wall_ms", sa.Float),
        sa.Column("cpu_ms", sa.Float),
        sa.Column("peak_memory_kb", sa.Integer),
        sa.Column("tests", sa.JSON, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        if_not_exists=True,
    )
    op.create_table(
        "coding_evaluation_results",
        sa.Column("submission_id", sa.Uuid, sa.ForeignKey("coding_submissions.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("score", sa.Float, nullable=False),
        sa.Column("correctness_score", sa.Float, nullable=False),
        sa.Column("efficiency_score", sa.Float),
        sa.Column("quality_score", sa.Float),
        sa.Column("breakdown", sa.JSON, nullable=False),
        sa.Column("feedback", sa.JSON, nullable=False),
        sa.Column("evaluator_version", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        if_not_exists=True,
    )
    op.create_table(
        "code_execution_usage",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("provider", sa.String(30), nullable=False),
        sa.Column("day", sa.String(10), nullable=False),
        sa.Column("executions", sa.Integer, nullable=False, server_default="0"),
        sa.Column("provider_requests", sa.Integer, nullable=False, server_default="0"),
        sa.Column("failures", sa.Integer, nullable=False, server_default="0"),
        sa.Column("last_error", sa.String(300)),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("provider", "day", name="uq_code_execution_usage_day"),
        if_not_exists=True,
    )
    if postgres:
        op.execute(LOCKDOWN.replace("__TABLES__", ", ".join(f"'{t}'" for t in NEW_TABLES)))


def downgrade() -> None:
    for table in reversed(NEW_TABLES):
        op.drop_table(table, if_exists=True)
