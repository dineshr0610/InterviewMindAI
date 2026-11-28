# Archive (quarantine): not used by the application

Everything here was **moved, not deleted**, during the 2026-11-28 data-repair phase (branch
`feature/data-repair`; pre-change state tagged `backup/pre-data-repair`). Nothing in this folder is
imported, loaded or served at runtime. Evidence for each move is in `REPOSITORY_CLEANUP_AUDIT.md`.

| Path | What it is | Why archived |
|---|---|---|
| `legacy_datasets/curated_question_bank_v1.{csv,jsonl}` | 1,840 public-repo-derived questions with answers | Superseded by the canonical V3 bank; still the source of some reference answers (`scripts/build_reference_answers.py` reads it here) |
| `legacy_datasets/interview_question_bank_v2*.{csv,jsonl}` | V2 banks (413 public + 2,142 generated + a pre-normalisation copy) | Superseded by V3; reference-answer source; the question bank's silent fallback to V2 was removed |
| `legacy_datasets/knowledge_base/*` | `real_technical_dataset` (6,127; 634 duplicate ids) and `technical_knowledge_5000` (5,553; 2,292 duplicate texts), each as .json/.jsonl/.sql | Only used by the old ingestion scripts below; duplicated, no provenance |
| `obsolete_code/backend/ai_engine/chains/`, `prompts/` | LangChain LCEL chains and their prompts | Not imported anywhere; replaced by `EvaluationService` and the question-generation prompts in `interview_service.py` |
| `obsolete_code/backend/ai_engine/main.py` | Demo script | Not imported |
| `obsolete_code/backend/ai_engine/rag/*` | One-off dataset generators and ingestion into the legacy `document_embeddings` table | Replaced by the canonical import pipeline (`scripts/import_datasets.py`) |
| `obsolete_code/backend/app/utils/parser.py` | Old parser helpers | Not imported |
| `obsolete_code/backend/scripts/execute_db_migration.py` | One-off "Phase 4.3" migration | Already executed historically; references files that no longer exist |
| `obsolete_code/backend/alembic/pgvector_setup.sql` | Original Gemini 1536-d pgvector schema | Superseded by `alembic/pgvector_ollama_migration.sql`; kept to document the legacy column |
| `obsolete_code/frontend/src/components/interview/*` | `AnswerForm`, `EvaluationPanel`, `InterviewResults`, `PreInterviewAnalysisModal_backup`, `QuestionCard` | Imported by nothing |
| `docs/SETUP.md`, `docs/RUN_PROJECT.md` | Older setup guides | Duplicated and contradicted `README.md` (the canonical guide) |

## Restoring something

```powershell
git mv archive\obsolete_code\backend\ai_engine\main.py backend\ai_engine\main.py
```

Or recover the exact pre-cleanup tree:

```powershell
git checkout backup/pre-data-repair -- <path>
```
