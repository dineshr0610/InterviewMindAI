# Dataset consolidation report

All figures were re-measured on 2026-11-28 from the current repository and the live Supabase database.

## Sources inspected and decisions

| Source | Records | Validation / duplicates | Decision |
|---|---:|---|---|
| `backend/data/sources/questions/canonical_questions.jsonl` (V3) | 3,146 | 0 schema errors, 0 exact duplicates, **754 near-duplicate flags** (word Jaccard ≥ 0.8, same role) | Imported → `technical_questions`; flags → review queue (records stay active) |
| `.../quarantine_questions.jsonl` (V3) | 1,854 | excluded by the V3 pipeline (role alignment, prompt leakage, generic) | **Not published**; → review queue `v3_quarantine` |
| `.../reference_answers.jsonl` | 1,209 | all linked to active questions | Imported: 995 `ai_generated_draft`, 214 `unverified` (pending review), **0 verified** |
| `backend/data/sources/coding/` | 16 problems, 82 tests | every reference solution passes all its tests (checked during import) | Imported, `verified` (reference executed) |
| `backend/data/sources/roles/` | 10 roles, 173 skills, 258 role-skill links | per-role overrides | Imported |
| `backend/data/sources/training/` | 29 topics, 36 resources | 35 links HTTP 200, 1 rate-limited | Imported + 93 topic↔skill links |
| `backend/data/sources/evaluation/` | 10 | author-labelled | Imported |
| `archive/legacy_datasets/` V1 (1,840), V2 (413), V2-generated (2,142), knowledge base (11,680) | — | superseded by V3, which was derived from them | Not imported (kept in git) |
| Supabase `document_embeddings` (legacy RAG store) | 11,886 | 977 duplicate texts; 4,630 with Gemini 1536-d vectors, 7,256 without | Reconciled (below); table kept untouched |
| Supabase `interviews` / `interview_messages` / `code_submissions` | 147 / 290 / 0 before | candidate data | Preserved, backed up |
| Local SQLite `interviewmind_local.db` | 5 interviews, 13 messages, 2 submissions; catalogue = same sources | development data | Not merged into Supabase (development/test sessions; tell me if you want them copied) |

## Legacy `document_embeddings` reconciliation (`scripts/reconcile_legacy_embeddings.py`)

| Classification | Rows |
|---|---:|
| Same question as a canonical record (by `source_question_id` or normalised text) | 1,399 |
| Already in the review queue (V3 quarantine) | 939 |
| Present in a repository dataset (archived or current) | 8,852 |
| **Only in Supabase** → queued as `legacy_supabase_only` (676 "InterviewMind-AI-Curated-Dataset-v1", 14 "InterviewMind Phase 4D", 6 unlabelled) | **696** |

The 1,197 Phase 4D rows that map to canonical questions carry answers identical to the imported reference answers (checked), so no answer was lost.
4,500 rows are CodeAlpaca general coding instructions, not interview questions; they exist in the archived knowledge base and are not imported.

## Provenance registry (`dataset_sources`)

| Provenance | Trust level | Questions | Answers |
|---|---|---:|---:|
| fallback | unknown | 1,103 | — |
| Antigravity_Internal_Knowledge | ai_generated | 995 | 995 |
| knowledge_base | unknown | 823 | — |
| unknown | unknown | 202 | 202 |
| JavaScript (sudheerj repo) | public_derived | 12 | 12 |
| InterviewMind-AI-Curated-Dataset-v1 | unknown | 6 | — |
| system-design-primer (2 labels) | public_derived | 5 | — |
| InterviewMind curated coding / author-labelled evaluation | project_curated | 16 coding problems, 10 evaluation cases | |

## Review queue (`dataset_review_queue`, all `pending`)

| Reason | Records |
|---|---:|
| v3_quarantine | 1,854 |
| near_duplicate | 754 |
| legacy_supabase_only | 696 |
| **Total** | **3,304** |

Nothing in the queue is active or served. Nothing was deleted.
