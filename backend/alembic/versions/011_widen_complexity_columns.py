"""Widen coding_problems.reference_time_complexity / reference_space_complexity to 200 characters.

Revision ID: 011_widen_complexity_columns
Revises: 010_stage3_coding_round

Curated problems describe complexity with its variables (e.g. "O((V + E) log V) for the order; ..."), which
exceeds the original VARCHAR(60). Widening a VARCHAR is a metadata-only change in PostgreSQL (no rewrite).
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "011_widen_complexity_columns"
down_revision: Union[str, None] = "010_stage3_coding_round"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("coding_problems") as batch:
        for column in ("reference_time_complexity", "reference_space_complexity"):
            batch.alter_column(column, type_=sa.String(200), existing_type=sa.String(60), existing_nullable=False)


def downgrade() -> None:
    with op.batch_alter_table("coding_problems") as batch:
        for column in ("reference_time_complexity", "reference_space_complexity"):
            batch.alter_column(column, type_=sa.String(60), existing_type=sa.String(200), existing_nullable=False)
