# Repository cleanup audit

Branch `feature/data-repair`. The pre-change state is tagged `backup/pre-data-repair` (`git checkout backup/pre-data-repair` restores it).
Nothing was deleted: every removal from the active tree is a `git mv` into `archive/` (see `archive/README.md`).
The local database was copied to `backups/<timestamp>/` before any import.

**How references were established.** An import scan of every backend module found the modules with no importers. A name search across code, tests, config, `.bat`, `.ps1` and Markdown confirmed each candidate. Frontend components were checked for imports by file name. The checks were rerun after the moves: 384 backend tests, `tsc -b` and `vite build` all pass.

Classifications: **R** = required at runtime, **D** = required for development/tests/migrations, **Dup** = duplicate, **O** = obsolete, **G** = generated, **U** = uncertain.

## Moved to `archive/`

| File(s) | Class | Evidence | Action |
|---|---|---|---|
| `backend/ai_engine/chains/{evaluation,question,rag}_chain.py` | O | No importer anywhere; replaced by `EvaluationService` and the prompts in `interview_service.py` | archived |
| `backend/ai_engine/prompts/*` | O | Only imported by the chains above | archived |
| `backend/ai_engine/main.py` | O | Demo script, no importer | archived |
| `backend/ai_engine/rag/{rag_pipeline,dataset_generator,download_and_clean_real_dataset,ingest,ingest_bulk}.py` (+ empty `__init__`) | O | No importer; ingest into the legacy `document_embeddings` table, superseded by `scripts/import_datasets.py` | archived |
| `backend/app/utils/parser.py` | O | No importer | archived |
| `backend/scripts/execute_db_migration.py` | O | One-off historical migration; references files that no longer exist | archived |
| `backend/alembic/pgvector_setup.sql` | O | Gemini 1536-d schema, superseded by `pgvector_ollama_migration.sql` | archived (documents the legacy column) |
| `frontend/src/components/interview/{AnswerForm,EvaluationPanel,InterviewResults,PreInterviewAnalysisModal_backup,QuestionCard}.tsx` | O / Dup | Imported by no file | archived |
| `SETUP.md`, `RUN_PROJECT.md` | Dup / O | Duplicated and contradicted `README.md` | archived to `archive/docs/` |
| `backend/data/curated_question_bank_v1.{csv,jsonl}`, `interview_question_bank_v2*.{csv,jsonl}` | Dup / O | Superseded by V3; only reference-answer extraction reads them (script repointed to the archive) | `archive/legacy_datasets/` |
| `backend/data/knowledge_base/*` (6 files, 52 MB) | Dup / O | Used only by the archived ingest scripts; 634 duplicate ids and 2,292 duplicate texts; .json/.jsonl/.sql triplicates | `archive/legacy_datasets/knowledge_base/` |

## Moved within the project (canonical import sources)

| From | To | Class |
|---|---|---|
| `backend/data/question_bank_v3/{canonical,quarantine}_questions.jsonl`, `reference_answers.jsonl`, `manifest.json`, `statistics.json`, `validation_report.json` | `backend/data/sources/questions/` | D (import source) |
| `backend/data/coding/` (problems + solutions) | `backend/data/sources/coding/` | D |
| `backend/data/training/`, `backend/data/evaluation/` | `backend/data/sources/{training,evaluation}/` | D |
| `backend/app/resume_processing/data/{technical_roles,skill_aliases}.json` | `backend/data/sources/roles/` | D |
| `role_requirements.json` (root) | `backend/data/sources/roles/role_requirements_esco.json` | D |
| Role catalogue hard-coded in `app/domain/roles.py` | `backend/data/sources/roles/role_catalog.json` | D (data no longer lives in code) |

## Retained, with reasons

| File(s) | Class | Reason |
|---|---|---|
| `algorithm.txt` | U (user file) | Your uncommitted file; untouched |
| `RESUME/*.pdf` (9 named resumes) | U | Possibly real people's CVs. **No longer used by any test or script** (replaced by synthetic fixtures). Keep or delete at your discretion |
| `meadia/Dinesh_Resume.pdf` | U (personal) | Personal document; untouched, unused |
| `meadia/avatar.jpeg` | U | A copy also exists at `frontend/public/assets/images/avatar.jpeg`, which is the one served |
| `backend/interviewmind_local.db` | R (user data, gitignored) | Local development database with your 5 interviews; backed up before import |
| `backend/app/resume_processing/data/scoring_config.json` | R | Genuine static configuration (score weights) |
| `backend/data/question_bank_v3/embedding_cache/` | G (gitignored) | Rebuilt automatically |
| `backend/data/dataset_audit.json`, `backend/data/smoke_results.json` | G | Outputs of `audit_datasets.py` and the smoke tests; kept as evidence |
| `start-all.bat`, `start-backend.bat`, `start-frontend.bat` | D | Compatibility wrappers (`start-all` calls `run.bat`) |
| `OVERNIGHT_PROGRESS.md` | D | History of the previous phase |
| `backend/ai_engine/utils/question_extractor.py` | D | Used by `tests/test_question_extraction.py` |
| `frontend/dist/` | G (gitignored) | Build output |

## Dependencies

| Package | Finding | Action |
|---|---|---|
| `python-docx` | Used for DOCX resumes but **missing** from `requirements.txt` | Added |
| `supabase` (Python SDK) | Never imported (REST calls use `httpx`) | Removed |
| `requests` | Only used by archived scripts | Removed |
| `puppeteer` (frontend) | Not referenced by any source file | **Not removed.** Changing `package-lock.json` and `node_modules` should be done deliberately: run `npm uninstall puppeteer` in `frontend` |

## Found and left as-is (documented)

- Alembic migrations 001–004 use PostgreSQL-only DDL (`ALTER COLUMN`), so they cannot run on SQLite. The SQLite fallback database is created with `create_all`. Migration 005 (new) is portable.
- `backend/.env.example` has an uncommitted modification that I didn't make; it was left untouched and uncommitted.
