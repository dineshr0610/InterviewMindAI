"""Lock down every table, sequence and legacy RPC function in ``public`` for the Supabase API roles.

Revision ID: 007_lock_down_public_schema
Revises: 006_catalog_links_and_security

Migration 006 enabled RLS on the tables the application owns. The integration tests then found two gaps on
the live project:
* the legacy ``document_embeddings`` table still granted ``anon``/``authenticated`` every privilege
  (RLS blocks row access, but not TRUNCATE);
* the legacy SECURITY DEFINER functions ``match_document_embeddings`` and ``test_document_similarity``
  (plus ``match_document_embeddings_filtered``) were executable by ``anon`` through ``/rest/v1/rpc``, which
  bypasses RLS.

This migration enables RLS on *every* table in ``public`` and revokes table, sequence and function
privileges from the API roles. The backend connects as the database owner and is unaffected. No data changes.
PostgreSQL only; a no-op on SQLite.
"""

from typing import Sequence, Union

from alembic import op

revision: str = "007_lock_down_public_schema"
down_revision: Union[str, None] = "006_catalog_links_and_security"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

LEGACY_FUNCTIONS = ("match_document_embeddings", "match_document_embeddings_filtered", "test_document_similarity")

LOCKDOWN = """
DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
           WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p') LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', r.relname);
  END LOOP;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    REVOKE ALL ON ALL TABLES IN SCHEMA public FROM anon, authenticated;
    REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM anon, authenticated;
  END IF;
  FOR r IN SELECT p.oid::regprocedure AS sig FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
           WHERE n.nspname = 'public' AND p.proname = ANY (ARRAY[__NAMES__]) LOOP
    EXECUTE format('REVOKE EXECUTE ON FUNCTION %s FROM PUBLIC', r.sig);
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
      EXECUTE format('REVOKE EXECUTE ON FUNCTION %s FROM anon, authenticated', r.sig);
    END IF;
  END LOOP;
END $$;
"""


def upgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    names = ", ".join(f"'{n}'" for n in LEGACY_FUNCTIONS)
    op.execute(LOCKDOWN.replace("__NAMES__", names))


def downgrade() -> None:
    # Privileges are intentionally not re-granted automatically. To restore the previous (exposed) state,
    # an administrator must re-grant explicitly, e.g. GRANT EXECUTE ON FUNCTION ... TO anon.
    pass
