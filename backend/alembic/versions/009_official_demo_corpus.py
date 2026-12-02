"""Reconstructed: schema changes applied to Supabase by migrations 008/009 whose source is not in this repository.

Revision ID: 009_official_demo_corpus
Revises: 007_lock_down_public_schema

The production database reported ``alembic_version = 009_official_demo_corpus`` but no branch contained
migrations 008 or 009 (audit of 2026-12-01). This file was reconstructed from the live catalog
(information_schema / pg_constraint / pg_indexes) so that:

* ``alembic upgrade head`` works again against production (it was failing with "Can't locate revision"), and
* a fresh database ends up with the same structure.

Every statement is idempotent (IF NOT EXISTS), so running it on the production database changes nothing.
Not reconstructed: the body of the RPC function ``match_question_embeddings_ollama`` (its source is unknown;
it already exists in production and is not used by this code base).
"""

from typing import Sequence, Union

from alembic import op

revision: str = "009_official_demo_corpus"
down_revision: Union[str, None] = "007_lock_down_public_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

POSTGRES = """
ALTER TABLE coding_problems ADD COLUMN IF NOT EXISTS time_limit_ms integer NOT NULL DEFAULT 8000;
ALTER TABLE coding_problems ADD COLUMN IF NOT EXISTS memory_limit_mb integer NOT NULL DEFAULT 256;
ALTER TABLE coding_problems ADD COLUMN IF NOT EXISTS source_category varchar(40) NOT NULL DEFAULT 'HUMAN_CURATED';
ALTER TABLE coding_problems ADD COLUMN IF NOT EXISTS source_url text;
ALTER TABLE coding_problems ADD COLUMN IF NOT EXISTS attribution text;

CREATE TABLE IF NOT EXISTS question_embeddings (
    question_id varchar(80) NOT NULL REFERENCES technical_questions(id) ON DELETE CASCADE,
    embedding_model varchar(120) NOT NULL,
    dimensions integer NOT NULL CHECK (dimensions = 1024),
    embedding vector(1024) NOT NULL,
    embedded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (question_id, embedding_model)
);
CREATE INDEX IF NOT EXISTS ix_question_embeddings_hnsw ON question_embeddings USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS occupational_references (
    id serial PRIMARY KEY,
    role_id varchar(60) NOT NULL REFERENCES job_roles(id) ON DELETE CASCADE,
    framework varchar(30) NOT NULL CONSTRAINT ck_occ_ref_framework CHECK (framework IN ('ONET_31_0','ESCO_1_2_1','INDIA_NQR')),
    external_code varchar(200) NOT NULL,
    external_title varchar(200) NOT NULL,
    description text,
    hot_technologies json NOT NULL DEFAULT '[]',
    essential_skills json NOT NULL DEFAULT '[]',
    source_url text NOT NULL,
    license varchar(80) NOT NULL,
    attribution text NOT NULL,
    dataset_version varchar(40) NOT NULL,
    record_hash varchar(64) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_occ_ref_framework_code_role UNIQUE (framework, external_code, role_id)
);
CREATE INDEX IF NOT EXISTS ix_occ_ref_role_framework ON occupational_references (role_id, framework);

CREATE TABLE IF NOT EXISTS official_source_chunks (
    id serial PRIMARY KEY,
    chunk_id varchar(160) NOT NULL UNIQUE,
    source_id varchar(80) NOT NULL,
    publisher varchar(200) NOT NULL,
    source_name varchar(200) NOT NULL,
    source_url text NOT NULL,
    source_version varchar(80) NOT NULL,
    license varchar(160) NOT NULL,
    license_url text NOT NULL,
    attribution text NOT NULL,
    source_class varchar(40) NOT NULL DEFAULT 'OFFICIAL_DOCUMENTATION'
        CONSTRAINT ck_official_chunk_source_class CHECK (source_class = 'OFFICIAL_DOCUMENTATION'),
    document_title varchar(300) NOT NULL,
    section_title varchar(300) NOT NULL,
    topic_tags json NOT NULL DEFAULT '[]',
    role_ids json NOT NULL DEFAULT '[]',
    original_text text NOT NULL,
    content_sha256 varchar(64) NOT NULL UNIQUE,
    ingestion_timestamp timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_official_chunks_source_id ON official_source_chunks (source_id);
CREATE INDEX IF NOT EXISTS ix_official_chunks_fts ON official_source_chunks USING gin (
    to_tsvector('english', COALESCE(document_title, '') || ' ' || COALESCE(section_title, '') || ' ' || original_text));

CREATE TABLE IF NOT EXISTS official_retrieval_logs (
    id serial PRIMARY KEY,
    request_id varchar(64) NOT NULL UNIQUE,
    role_id varchar(60),
    matched_skills json NOT NULL DEFAULT '[]',
    query_text text NOT NULL,
    retrieval_method varchar(80) NOT NULL,
    corpus_scope varchar(60) NOT NULL DEFAULT 'official_documentation_only',
    retrieved_count integer NOT NULL DEFAULT 0,
    retrieved_records json NOT NULL DEFAULT '[]',
    generation_mode varchar(80),
    generated_question text,
    model_name varchar(120),
    latency_ms integer,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_official_retrieval_logs_created ON official_retrieval_logs (created_at);
CREATE INDEX IF NOT EXISTS ix_official_retrieval_logs_role ON official_retrieval_logs (role_id);

ALTER TABLE question_embeddings ENABLE ROW LEVEL SECURITY;
ALTER TABLE occupational_references ENABLE ROW LEVEL SECURITY;
ALTER TABLE official_source_chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE official_retrieval_logs ENABLE ROW LEVEL SECURITY;
"""


def upgrade() -> None:
    if op.get_context().dialect.name != "postgresql":
        # Local SQLite: only the coding_problems columns are relevant to this code base.
        import sqlalchemy as sa

        insp = sa.inspect(op.get_bind())
        if "coding_problems" in insp.get_table_names():
            cols = {c["name"] for c in insp.get_columns("coding_problems")}
            with op.batch_alter_table("coding_problems") as batch:
                if "time_limit_ms" not in cols:
                    batch.add_column(sa.Column("time_limit_ms", sa.Integer, nullable=False, server_default="8000"))
                if "memory_limit_mb" not in cols:
                    batch.add_column(sa.Column("memory_limit_mb", sa.Integer, nullable=False, server_default="256"))
                if "source_category" not in cols:
                    batch.add_column(sa.Column("source_category", sa.String(40), nullable=False, server_default="HUMAN_CURATED"))
                if "source_url" not in cols:
                    batch.add_column(sa.Column("source_url", sa.Text))
                if "attribution" not in cols:
                    batch.add_column(sa.Column("attribution", sa.Text))
        return
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    # asyncpg executes one statement per call; none of these statements contains a semicolon internally.
    for statement in (s.strip() for s in POSTGRES.split(";\n")):
        if statement:
            op.execute(statement)


def downgrade() -> None:
    # Production data lives in these tables; dropping them automatically is intentionally not supported.
    pass
