# Final verification report: data-repair phase

Date 2026-11-28, branch `feature/data-repair` (local only, not pushed). Labels: PASS, FAIL, BLOCKED, NOT TESTED, PARTIAL.

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Repository audit and cleanup | **PASS** | `REPOSITORY_CLEANUP_AUDIT.md`; everything moved with `git mv` into `archive/`; nothing deleted; tag `backup/pre-data-repair` |
| 2 | Stage 1 transparent evidence model | **PASS** | Explicit / equivalent / implied with phrase, section, confidence, reason; no fabricated evidence text; shown in the UI |
| 3 | Synthetic labelled resume set and metrics | **PASS** | 14 fictional resumes; recall 1.000, precision 1.000, 0 confirmed false positives, 0 implied-as-confirmed (before: 0.971 / 0.978 / 3 / 1) |
| 3a | Role separation (15-point margin) | **PARTIAL** | 12/15 checks; full_stack, alternative_names and poorly_formatted miss the margin (10.0–11.2 points) |
| 4 | Normalized schema via migration | **PASS (SQLite)** / **BLOCKED (PostgreSQL)** | Migration 005: SQLite upgrade/downgrade/upgrade verified; PostgreSQL DDL rendered offline only (15 CREATE TABLE, 0 ALTER) |
| 5 | Canonical idempotent import pipeline | **PASS (SQLite)** | `tests/test_dataset_pipeline.py`; local import, re-run all `unchanged`; existing 5 interviews preserved |
| 6 | Runtime reads only the database, no silent fallback | **PASS** | Catalogue loaded from the DB at startup; empty DB → `503 DATASET_UNAVAILABLE` (tested); V2 file fallback removed; local SQLite clearly labelled `local_sqlite` |
| 7 | All 10 roles covered (skills, questions, answers, rubrics, coding, resources) | **PASS** | Per-role table in `DATASET_AUDIT.md`; every role has all difficulties, reference answers and ≥ 3 coding problems |
| 7a | Data quality | **PARTIAL** | No reference answer is human-verified (995 AI drafts); 754 near-duplicate flags in the review queue; ESCO references for 2/10 roles |
| 8 | Supabase connectivity | **BLOCKED** | DNS failure for the API host; pooler `TENANT_NOT_FOUND`. The `.env` URLs point to a missing or paused project |
| 9 | Supabase import and reconciliation with repo data | **BLOCKED** | Same cause. Repository-side inventory and decisions in `SUPABASE_MIGRATION_PLAN.md`; Supabase-side counts **NOT TESTED** |
| 10 | Real PostgreSQL integration | **BLOCKED** | No server available (Docker uninstalled by you; no local PostgreSQL) |
| 11 | Backend test suite | **PASS** | `384 passed, 5 skipped` (Supabase paths use mocks; they do **not** prove connectivity) |
| 12 | Frontend typecheck and build | **PASS** | `tsc -b` exit 0; `vite build` exit 0 |
| 13 | Dataset validators | **PASS** | `validate_question_bank.py` exit 0; builders regenerate byte-identical output |
| 14 | Live app, database-backed (local) | **PASS** | `run.bat`: dataset `local_sqlite` 2026.11.1, 3,146 questions, 10 roles; `check.bat` 0 failures; all four stages completed (Stage 1 55.3, coding 6/6, report 47.4) |
| 15 | Live app against Supabase | **BLOCKED** | Requires item 8 |
| 16 | Documentation | **PASS** | All six requested documents, `DATA_REPAIR_PROGRESS.md`, README dataset section |

## What you need to do to clear the BLOCKED items
1. Put the correct Supabase project URLs into `backend/.env` (`SUPABASE_URL`, `DATABASE_URL`, `DIRECT_URL`).
2. Run the steps in `SUPABASE_MIGRATION_PLAN.md` (check → backup → `alembic upgrade head` → `import_datasets.py --apply` → re-run for idempotency).
3. Restart the backend; `/api/health` must show `"dataset": "database"`.
