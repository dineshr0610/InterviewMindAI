"""Accounts: users table and interviews.user_id (owner). Additive; existing rows keep user_id NULL (admin-only).

Revision ID: 014_users_and_interview_owner
Revises: 013_coding_format_v21
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "014_users_and_interview_owner"
down_revision: Union[str, None] = "013_coding_format_v21"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("display_name", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False, server_default="candidate"),
        sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    with op.batch_alter_table("interviews") as batch:
        batch.add_column(sa.Column("user_id", sa.UUID(), nullable=True))
        batch.create_foreign_key("fk_interviews_user_id", "users", ["user_id"], ["id"], ondelete="SET NULL")
        batch.create_index("ix_interviews_user_id", ["user_id"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE public.users ENABLE ROW LEVEL SECURITY")
        op.execute("""DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
                      REVOKE ALL ON public.users FROM anon, authenticated; END IF; END $$""")


def downgrade() -> None:
    with op.batch_alter_table("interviews") as batch:
        batch.drop_index("ix_interviews_user_id")
        batch.drop_constraint("fk_interviews_user_id", type_="foreignkey")
        batch.drop_column("user_id")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
