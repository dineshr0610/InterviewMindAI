# Supabase integration test report

Project `skvcglwldtwfbvqfrmji` · database `postgres` · PostgreSQL 17.6 · verified 2026-11-28. No credentials are shown.

## Connectivity timeline (actual)

| When | Pooler (`DATABASE_URL`, aws-1-ap-south-1) | Direct host (`db.<ref>.supabase.co`, IPv6) | REST |
|---|---|---|---|
| Start of the data-repair phase | DNS failure | — | DNS failure |
| Migration and import work | `TENANT_NOT_FOUND` in all 28 pooler hosts probed | **OK** (used via `scripts/with_supabase_direct.py`) | 521, later 200 |
| Final verification | **OK** (`scripts/supabase_check.py`) | OK | 200 |

The pooler error cleared on its own; the project had been restored and the pooler registration lagged. The final runs
below use the normal `.env` configuration with no wrapper. All URLs and keys belong to the same project: the `DATABASE_URL`
and `DIRECT_URL` user suffix matches the `SUPABASE_URL` ref, and the keys are `sb_publishable_…` / `sb_secret_…`.

## Tests run against the real Supabase database

| Test | Through | Result |
|---|---|---|
| `tests/test_supabase_integration.py` (8 tests: connection, migrations at head, RLS on every table and no API-role grants, all 10 roles covered, referential integrity and no duplicates, AI drafts never verified, import idempotent, runtime catalogue loads and hides hidden tests) | pooler (normal `.env`) | **8 passed** |
| Same file, earlier run | direct host | 8 passed |
| `import_datasets.py` dry run, `--plan`, `--apply`, `--plan`, `--verify` | pooler | plan showed the 2 expected changes (alias update); apply; re-plan **0 changes**; verify OK, 0 duplicate groups, 0 orphans |
| REST probe with the publishable key | HTTPS | every table **401** (`42501`); legacy RPC 404 |
| Backend started from `.env` (port 8001) | pooler | health: `database ok` (PostgreSQL, 273 ms), `dataset: database` 2026.11.1 |
| Four-stage e2e (`scripts/e2e_interview_smoke.py`) | pooler | all stages complete; interview `COMPLETED` with resume match, final assessment and coding result persisted, 4 messages, 1 code submission |
| Outage and recovery (`scripts/tcp_fault_proxy.py`) | direct host via proxy | startup outage → 503 → auto-recovered in ~6 s; mid-run outage → 503 `DATABASE_UNAVAILABLE` → recovered without restart |
| Idle connections (2 × 5 min) | direct host | PASS after keepalives |

## Tests run against SQLite (local, no network)

- `tests/test_dataset_pipeline.py` (17): import idempotency, the verification-rank guard, link-table updates (the bug the
  resume session reported), plan mode, a DB-loaded catalogue serving all stages, empty DB → 503, migration DDL render,
  retry/backoff/single-task, no partial catalogue, health with Ollama down, connection errors → 503.
- `import_datasets.py --apply/--plan --target local` against `backend/interviewmind_local.db` (backed up first): 0 changes on re-plan.

## Tests run with mocks

The rest of the backend unit suite: 405 passed in total, which includes the SQLite tests above. Ollama is faked and the DB
is a per-run SQLite file. **Unit tests can no longer reach a remote database:** an autouse fixture replaces the global
engine, and `asyncpg.connect` raises inside unit tests. Real-database tests are marked `supabase_integration`.

## Skipped or blocked

- Nothing is blocked at the time of writing.
- 8 Supabase tests are skipped in the default unit run by design (opt-in with `SUPABASE_INTEGRATION=1`); they were run separately and all passed.
