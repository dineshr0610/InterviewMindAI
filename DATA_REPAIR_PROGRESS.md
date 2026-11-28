# Data-repair progress log

Branch `feature/data-repair` (from `feature/ollama-migration`). Safety tag: `backup/pre-data-repair` (9ebe988). Nothing pushed.

| Phase | Commit | What was done | Result |
|---|---|---|---|
| 0. Safety | tag `backup/pre-data-repair` | Tag before any change; local DB copied to `backups/<timestamp>/` (gitignored) | done |
| 1. Supabase check | (script in dca4f89) | `scripts/supabase_check.py`: DNS fails, pooler `TENANT_NOT_FOUND`. The `.env` URL points to a missing/paused project | **BLOCKED** |
| 2. Stage 1 repair | dca4f89 | Evidence model (explicit/equivalent/implied, phrase, section, confidence, reason); parser, matcher and consistency fixes (19 bugs, see `RESUME_ANALYSIS_AUDIT.md`) | done |
| 3. Resume test set | 8c44588 | 14 synthetic labelled resumes, metrics script, document edge-case tests; real CVs removed from tests | recall 0.971→1.0, precision 0.978→1.0 |
| 4. Canonical dataset | a449e4f | Schema (15 tables, migration 005), source bundle, idempotent importer, DB-loaded runtime catalogue, 503 on missing data, silent V2 fallback removed | done (SQLite) |
| 5. Pipeline tests | 2c784f3 | Idempotency, verification guard, DB-loaded catalogue for all stages, honest 503, PostgreSQL DDL render; launcher dataset status | done |
| 6. Cleanup | 3e7440b | Unused code/data/docs `git mv`'d to `archive/`; dependency fixes; Stage 1 evidence UI | done, nothing deleted |
| 7. Local import | — | `import_datasets.py --apply --target local`: all 10 roles; existing 5 interviews preserved; second run all `unchanged` | done |
| 8. Live run | — | `run.bat`: dataset `local_sqlite` 2026.11.1; `check.bat` 0 failures; e2e journey through all four stages | done |
| 9. Docs | (final commit) | Cleanup audit, dataset architecture, dataset audit, Supabase plan, resume audit, final report, README dataset step | done |

## Open items (need you)
1. Fix `backend/.env` Supabase URLs (restore the project or use the new project's URLs), then follow `SUPABASE_MIGRATION_PLAN.md`.
2. Decide what to do with `RESUME/*.pdf` and `meadia/Dinesh_Resume.pdf` (unused, possibly real CVs).
3. Optionally `npm uninstall puppeteer` in `frontend` (unused).
4. Review the 754 near-duplicate flags and the AI-drafted reference answers.
5. Push / open PRs when you approve (`feature/ollama-migration` PR body is ready; `feature/data-repair` is local only).
