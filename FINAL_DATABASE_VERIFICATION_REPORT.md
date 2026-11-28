# Final database verification report

| Item | Status | Evidence |
|---|---|---|
| Supabase connection | **PASS** | Pooler (normal `.env`) and direct host both work; PostgreSQL 17.6; project `skvcglwldtwfbvqfrmji`, database `postgres` |
| Migrations | **PASS** | Alembic at `007_lock_down_public_schema`; 005 (catalogue), 006 (skill links, provenance, CHECKs, RLS), 007 (lock-down) applied live |
| Runtime source | **PASS** | `/api/health` → `dataset: database`, version 2026.11.1; `DB_FALLBACK_TO_SQLITE` now defaults to false |
| Import idempotency | **PASS** | `--plan` after apply: 0 row changes (pooler and local) |
| Integrity | **PASS** | 0 duplicate question groups, 0 orphans, all FKs valid; every coding problem has examples, hidden tests and a skill link |
| 10-role coverage | **PASS** (structure) / **PARTIAL** (quality) | All roles have required skills, questions at 3 difficulties, answers and coding problems; gaps listed in `ROLE_DATASET_COVERAGE_REPORT.md` |
| Security | **PASS** | RLS on every `public` table; no table, sequence or legacy-RPC privileges for `anon`/`authenticated`; REST returns 401 |
| Recovery | **PASS** | Auto-recovery after a startup outage and a mid-run outage; clear 503s while down |

## Live record counts (Supabase, final)

`job_roles` 10 · `skills` 173 · `role_skills` 258 · `technical_questions` 3,146 · `question_skills` 3,998 ·
`question_reference_answers` 1,209 · `coding_problems` 16 · `coding_problem_roles` 44 · `coding_problem_skills` 40 ·
`coding_test_cases` 82 (28 example, 54 hidden) · `training_topics` 29 · `training_resources` 36 · `training_topic_skills` 93 ·
`evaluation_cases` 10 · `dataset_sources` 10 · `dataset_review_queue` 3,304 · `document_embeddings` (legacy, untouched) 11,886 ·
`dataset_import_logs` 48 · candidate data `interviews` 159 / `interview_messages` 318 / `code_submissions` 5 (147 / 290 / 0 before
this work; the additions are test sessions created by the verification runs, plus any you created).

Review queue: 1,854 V3 quarantine + 754 near-duplicates + 696 legacy-only records (all `pending`, none published).
Reference answers: 995 `ai_generated_draft` + 214 `unverified` (pending review); **0 human-verified**.

## Changes in this phase

- The importer now updates changed link-table rows (`role_skills`, `coding_test_cases`, …). Previously they were wrongly
  reported as "unchanged". `--plan` was added (a transaction that is rolled back).
- The `Fine-tuning` verb-form aliases were imported (1 skill update, 1 new question-skill link).
- Engine keepalives and `pool_recycle`; the commit now happens before the response (durability fix).
- Single bounded-backoff catalogue retry; connection-level errors map to 503 `DATABASE_UNAVAILABLE`.
- Unit tests can no longer connect to any PostgreSQL server.

## Disclosures

- During the first migration (005–006) a pre-migration *snapshot* existed but no row backup, because a first inspection
  had wrongly shown an empty schema. A full row backup (`backups/supabase/20261128T034706Z/`) was taken immediately after.
  The migrations were additive, and existing row counts were unchanged.
- The pooler failure (`TENANT_NOT_FOUND`) was external and resolved itself; nothing in `.env` was changed.

## Manual actions for you

1. **`backend/.env.example` contains real credentials in an uncommitted edit** (DB password, secret key, publishable key).
   It is tracked by git and was **not** committed. Revert it (`git checkout -- backend/.env.example`) and consider rotating
   the secret key and the database password.
2. Restart your backend on port 8000 to pick up the new code (AI insights, recovery and health changes).
3. Decide on a retention policy for raw `interviews.resume_text` (see `DATABASE_SECURITY_REPORT.md`).
