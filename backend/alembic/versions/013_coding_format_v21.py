"""Coding dataset format 2.1: exercise type, content type, collection date, licence URL, starter overrides.

Revision ID: 013_coding_format_v21
Revises: 012_coding_kind_stdio

Additive, nullable columns only. ``exercise_type`` distinguishes DSA / language-specific / SQL / MongoDB /
framework / scripting / debugging / practical problems; ``content_type`` marks original project content vs
external (licensed) content; ``starter_overrides`` carries per-language starter code (e.g. the buggy code of
a debugging exercise); ``drivers`` holds hidden author-written test drivers for language-specific problems.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "013_coding_format_v21"
down_revision: Union[str, None] = "012_coding_kind_stdio"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

COLUMNS = [
    sa.Column("exercise_type", sa.String(30)),
    sa.Column("content_type", sa.String(20)),
    sa.Column("collected_on", sa.String(10)),
    sa.Column("license_url", sa.Text),
    sa.Column("starter_overrides", sa.JSON),
    sa.Column("drivers", sa.JSON),  # hidden test drivers (never returned by public APIs)
    sa.Column("runtime_requirements", sa.JSON),  # e.g. ["numpy", "pandas"]: offered only where probed
]


def upgrade() -> None:
    if op.get_context().as_sql:
        for column in COLUMNS:
            op.add_column("coding_problems", column.copy())
    else:
        existing = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("coding_problems")}
        missing = [c for c in COLUMNS if c.name not in existing]
        if missing:
            with op.batch_alter_table("coding_problems") as batch:
                for column in missing:
                    batch.add_column(column.copy())
    if op.get_context().dialect.name == "postgresql":
        op.execute("ALTER TABLE coding_problems DROP CONSTRAINT IF EXISTS ck_coding_exercise_type")
        op.execute("ALTER TABLE coding_problems ADD CONSTRAINT ck_coding_exercise_type CHECK (exercise_type IS NULL OR "
                   "exercise_type IN ('dsa','language_specific','sql','mongodb','framework','scripting','debugging','practical'))")
        op.execute("ALTER TABLE coding_problems DROP CONSTRAINT IF EXISTS ck_coding_content_type")
        op.execute("ALTER TABLE coding_problems ADD CONSTRAINT ck_coding_content_type CHECK (content_type IS NULL OR "
                   "content_type IN ('original','external'))")
        op.create_index("ix_coding_problems_exercise_type", "coding_problems", ["exercise_type"], if_not_exists=True)


def downgrade() -> None:
    op.drop_index("ix_coding_problems_exercise_type", table_name="coding_problems", if_exists=True)
    with op.batch_alter_table("coding_problems") as batch:
        for column in reversed(COLUMNS):
            batch.drop_column(column.name)
