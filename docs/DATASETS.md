# Datasets

The application serves every dataset **from the database** (see `docs/DATABASE.md`). The repository holds the
versioned *import sources*, the import pipeline, validators and builders.

```
backend/data/sources/ ──► app/data/bundle.py ──► app/data/importer.py ──► Supabase (DATABASE_URL)
 versioned inputs          validate, normalise,     idempotent upsert,          │
                           dedupe, review queue     logs, verification          ▼
                                    app/data/catalog.py (loaded at startup) ──► Stages 1–4
```

## Sources (`backend/data/sources/`)

| Folder / file | Records | Imported into |
|---|---:|---|
| `roles/role_catalog.json` | 10 roles | `job_roles` |
| `roles/technical_roles.json`, `skill_aliases.json`, `role_requirement_overrides.json` | 173 skills, 258 role-skill links | `skills`, `role_skills` |
| `roles/role_requirements_esco.json` | ESCO 1.2.1 references for 2 roles (frontend, backend) | `job_roles.profile` |
| `questions/canonical_questions.jsonl` (V3) | 3,146 | `technical_questions`, `question_skills` |
| `questions/quarantine_questions.jsonl` | 1,854 | review queue only (never active) |
| `questions/reference_answers.jsonl` | 1,209 | `question_reference_answers` |
| `questions/manifest.json`, `statistics.json`, `validation_report.json` | — | provenance of the V3 build |
| `coding/coding_problems.json` + `solutions/*.py` (16) + `topic_skills.json` | 16 problems, 82 tests | `coding_*` (reference solutions must pass their own tests during import) |
| `training/learning_resources.json` + `topic_skills.json` | 29 topics, 36 links | `training_*` |
| `evaluation/answer_evaluation_cases.jsonl` | 10 | `evaluation_cases` |

`backend/app/resume_processing/data/scoring_config.json` holds the Stage 1 score weights (a static configuration file,
not imported).

Superseded banks (V1 1,840 · V2 413 · V2-generated 2,142 · knowledge base 11,680) are in `archive/legacy_datasets/`.
They are not imported or served, but `scripts/build_reference_answers.py` (which regenerates the reference answers)
and `scripts/audit_datasets.py` / `scripts/reconcile_legacy_embeddings.py` read them, so keep them.

## Coverage per role (measured in Supabase)

| Role | Required (+options) | Preferred | Questions (easy/medium/hard) | Ref. answers AI-draft / pending | Coding problems (tests) | Required skills with training |
|---|---|---|---|---|---|---|
| ai_engineer | 12 (+8) | 2 | 303 (51/143/109) | 82 / 30 | 4 (18) | 9/13 |
| backend_developer | 14 (+16) | 2 | 280 (42/134/104) | 106 / 32 | 7 (38) | 14/20 |
| data_analyst | 12 (+9) | 4 | 225 (61/93/71) | 41 / 19 | 3 (14) | 8/14 |
| database_developer | 13 (+8) | 4 | 283 (55/126/102) | 94 / 0 | 3 (13) | 6/16 |
| devops_cloud_engineer | 13 (+3) | 9 | 294 (42/146/106) | 123 / 0 | 3 (14) | 12/16 |
| frontend_developer | 14 (+4) | 12 | 252 (35/123/94) | 99 / 12 | 5 (31) | 13/14 |
| full_stack_developer | 14 (+9) | 6 | 408 (79/195/134) | 97 / 45 | 5 (32) | 11/14 |
| java_developer | 12 (+7) | 4 | 377 (85/167/125) | 136 / 33 | 5 (30) | 10/13 |
| machine_learning_engineer | 13 (+7) | 3 | 354 (69/165/120) | 93 / 43 | 4 (19) | 9/15 |
| python_developer | 15 (+6) | 3 | 370 (69/175/126) | 124 / 0 | 5 (26) | 9/16 |

Values were measured before the requirement-override update, which moved frontend TypeScript and the full-stack
extra languages to preferred. Re-run the coverage query or `python scripts\import_datasets.py --verify` for current numbers.

## Quality status and known gaps

- **No reference answer is human-verified:** 995 are AI-generated drafts (provenance `Antigravity_Internal_Knowledge`)
  and 214 are pending review. AI drafts can never be marked verified (a test enforces this).
- **Provenance:** questions come from `fallback` 1,103, AI-generated 995, `knowledge_base` 823, `unknown` 202 and small
  public sources (JavaScript repo 12, system-design-primer 5). The `dataset_sources` table classifies each source's trust level.
  There is no licence field per record; confirm third-party licences before redistributing derived text.
- **Review queue (`dataset_review_queue`, all pending):** 1,854 V3 quarantine, 754 near-duplicates (word Jaccard ≥ 0.8;
  kept active, flagged), and 696 records that existed only in the legacy Supabase table.
- 1,074 questions have the vague topic `General`; easy questions are 13–24 % per role.
- Learning resources are missing for some required skills (for example database developer: ACID, data modeling,
  normalization, PL/SQL, T-SQL, triggers, replication). Add real, checked sources; never invent them.
- Only 4 roles have labelled answer-evaluation cases (10 in total).

## Adding or changing data

| To add | Edit | Then |
|---|---|---|
| a role | `roles/role_catalog.json` and `roles/technical_roles.json` (plus `role_requirement_overrides.json` if needed) | import |
| a skill alias | `roles/skill_aliases.json` | import (changed link rows are updated) |
| a question | append to `questions/canonical_questions.jsonl` (new stable `id`, `role`, `difficulty`, `intent`, `topic`, `provenance`) | import; duplicates go to the review queue |
| a coding problem | `scripts/build_coding_dataset.py` + `coding/solutions/<id>.py` + `coding/topic_skills.json` | `python scripts\build_coding_dataset.py`, then import |
| a training resource | `scripts/build_training_dataset.py` (run with `--check-links`) and `training/topic_skills.json` | import |

Validation: `python scripts\validate_question_bank.py`, `python scripts\audit_datasets.py` (writes
`backend/data/dataset_audit.json`), and `python scripts\import_datasets.py` (dry run).

## Synthetic resumes for Stage 1 tests

`backend/tests/fixtures/resume_cases.py` holds 20 fictional labelled resumes, with at least one per role plus edge
cases (unrelated, weak, ambiguous terms, equivalent names, poorly formatted, projects-only). `python
scripts\evaluate_resume_analysis.py` measures skill recall/precision and role separation; the last run gave
recall 1.000, precision 1.000, 0 false positives and 20/21 role checks. Tests never use real resumes.
