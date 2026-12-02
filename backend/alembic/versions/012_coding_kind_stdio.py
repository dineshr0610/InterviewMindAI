"""Allow coding_problems.kind = 'stdio' (whole-program script problems, e.g. Bash / Python stdin->stdout).

Revision ID: 012_coding_kind_stdio
Revises: 011_widen_complexity_columns
"""

from typing import Sequence, Union

from alembic import op

revision: str = "012_coding_kind_stdio"
down_revision: Union[str, None] = "011_widen_complexity_columns"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if op.get_context().dialect.name != "postgresql":
        return
    op.execute("ALTER TABLE coding_problems DROP CONSTRAINT IF EXISTS ck_coding_kind")
    op.execute("ALTER TABLE coding_problems ADD CONSTRAINT ck_coding_kind CHECK (kind IN ('function','sql','mongo','stdio'))")


def downgrade() -> None:
    if op.get_context().dialect.name != "postgresql":
        return
    op.execute("ALTER TABLE coding_problems DROP CONSTRAINT IF EXISTS ck_coding_kind")
    op.execute("ALTER TABLE coding_problems ADD CONSTRAINT ck_coding_kind CHECK (kind IN ('function','sql','mongo'))")
