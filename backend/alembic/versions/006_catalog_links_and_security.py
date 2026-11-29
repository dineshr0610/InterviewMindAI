"""Skill links for coding problems and training topics, provenance registry, verification-status
constraints and Row Level Security.

Revision ID: 006_catalog_links_and_security
Revises: 005_canonical_dataset_catalog

Additive only: three new tables. On PostgreSQL (Supabase) it also:
* adds CHECK constraints on verification_status (existing rows already use the allowed values);
* enables Row Level Security on every application table in ``public`` and revokes table privileges from
  the Supabase ``anon`` and ``authenticated`` roles. The backend connects as the database owner, which
  bypasses RLS; nothing is exposed through the Supabase REST/GraphQL APIs with the publishable key.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "006_catalog_links_and_security"
down_revision: Union[str, None] = "005_canonical_dataset_catalog"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

VERIFICATION_CHECK = "verification_status in ('unverified','ai_generated_draft','reviewed','verified')"
CHECKS = [
    ("technical_questions", "ck_question_verification"),
    ("question_reference_answers", "ck_answer_verification"),
    ("coding_problems", "ck_coding_verification"),
]
# Every table the application owns. RLS is enabled on all of them (deny-by-default for API roles).
APP_TABLES = [
    "alembic_version", "interviews", "interview_messages", "code_submissions",
    "dataset_versions", "dataset_import_logs", "dataset_review_queue", "job_roles", "skills", "role_skills",
    "technical_questions", "question_skills", "question_reference_answers", "coding_problems",
    "coding_problem_roles", "coding_test_cases", "training_topics", "training_resources", "evaluation_cases",
    "coding_problem_skills", "training_topic_skills", "dataset_sources",
]
API_ROLES = ("anon", "authenticated")


def _is_pg() -> bool:
    return op.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    op.create_table(
        "coding_problem_skills",
        sa.Column("problem_id", sa.String(length=80), sa.ForeignKey("coding_problems.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("skill_id", sa.String(length=80), sa.ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("source", sa.String(length=200), nullable=False),
    )
    op.create_index("ix_coding_problem_skills_skill", "coding_problem_skills", ["skill_id"])
    op.create_table(
        "training_topic_skills",
        sa.Column("topic_id", sa.String(length=60), sa.ForeignKey("training_topics.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("skill_id", sa.String(length=80), sa.ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("source", sa.String(length=200), nullable=False),
    )
    op.create_index("ix_training_topic_skills_skill", "training_topic_skills", ["skill_id"])
    op.create_table(
        "dataset_sources",
        sa.Column("id", sa.String(length=120), primary_key=True),
        sa.Column("provenance", sa.String(length=300), nullable=False, unique=True),
        sa.Column("trust_level", sa.String(length=30), nullable=False),
        sa.Column("record_counts", sa.JSON(), nullable=False),
        sa.Column("license", sa.String(length=120), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("record_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("trust_level in ('ai_generated','public_derived','project_curated','unknown')",
                           name="ck_dataset_source_trust"),
    )

    if not _is_pg():
        return
    for table, name in CHECKS:
        op.create_check_constraint(name, table, VERIFICATION_CHECK)
    for table in APP_TABLES:
        op.execute(f'ALTER TABLE public."{table}" ENABLE ROW LEVEL SECURITY')
        for role in API_ROLES:
            # The roles exist on Supabase; guard so plain PostgreSQL also works.
            op.execute(
                f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') THEN "
                f'REVOKE ALL ON TABLE public."{table}" FROM {role}; END IF; END $$;'
            )
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN "
        "REVOKE USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public FROM anon, authenticated; END IF; END $$;"
    )


def downgrade() -> None:
    if _is_pg():
        for table in APP_TABLES:
            op.execute(f'ALTER TABLE IF EXISTS public."{table}" DISABLE ROW LEVEL SECURITY')
        for table, name in CHECKS:
            op.drop_constraint(name, table, type_="check")
    op.drop_table("dataset_sources")
    op.drop_index("ix_training_topic_skills_skill", table_name="training_topic_skills")
    op.drop_table("training_topic_skills")
    op.drop_index("ix_coding_problem_skills_skill", table_name="coding_problem_skills")
    op.drop_table("coding_problem_skills")
