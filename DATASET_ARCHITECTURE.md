# Dataset architecture

**Supabase PostgreSQL is the single source of truth.** The backend loads the canonical catalogue from
the configured database at startup, and every stage reads it from there. The repository holds only
versioned *import sources*, the pipeline, migrations, validation scripts and small synthetic test fixtures.

```
backend/data/sources/  ──►  app/data/bundle.py  ──►  app/data/importer.py  ──►  Supabase (DATABASE_URL)
 (versioned inputs)          validate, normalise,       idempotent upsert,          canonical tables
                             dedupe, review queue       logs, verification               │
                                                                                         ▼
                                       app/data/catalog.py (loaded at startup) ──► Stage 1, 2, 3, 4
```

There is **no runtime fallback to repository files**. If the catalogue cannot be loaded, every data-backed
endpoint returns `503 DATASET_UNAVAILABLE` with the fix. `/api/health` reports the data source as `database`,
`local_sqlite` or `unavailable`, plus the dataset version and counts.

The local SQLite database (`backend/interviewmind_local.db`) is a **development database**. It is used when
`DATABASE_URL` is unreachable and `DB_FALLBACK_TO_SQLITE=true`, it is labelled `local_sqlite` everywhere
(health, launcher output), and it is populated by the *same* importer (`--target local`).

## Canonical schema (migration `005_canonical_dataset_catalog`)

| Table | Key / constraints | Purpose |
|---|---|---|
| `job_roles` | PK `id`; UNIQUE `name` | The 10 roles. `profile` JSON holds Stage 2/3/4 metadata (topics, question areas, coding topics, languages, ESCO references) |
| `skills` | PK `id` (slug); UNIQUE `name` | One canonical skill vocabulary with `aliases`, shared by all stages |
| `role_skills` | PK (`role_id`,`skill_id`); FKs; CHECK requirement ∈ {required, preferred} | Required/preferred skills per role. `alternative_group` + `group_min` express "any N of these frameworks" |
| `technical_questions` | PK `id`; UNIQUE (`role_id`,`content_hash`); CHECK difficulty; FK role | Interview questions with topic, intent, difficulty, provenance, licence, `verification_status`, `status`, dataset version |
| `question_skills` | PK (`question_id`,`skill_id`) | Role-skill-question relationship used for retrieval |
| `question_reference_answers` | PK/FK `question_id` | Reference answer plus rubric; `verification_status` (none are verified yet) |
| `coding_problems` | PK `id`; CHECK difficulty | Statement, I/O spec, constraints, starter code, reference solution, expected complexity |
| `coding_problem_roles` | PK (`problem_id`,`role_id`) | Role mapping |
| `coding_test_cases` | UNIQUE (`problem_id`,`ordinal`); CHECK visibility ∈ {example, hidden} | Public examples and hidden tests |
| `training_topics`, `training_resources` | PK `id`; UNIQUE (`topic_id`,`url`) | Stage 4 learning resources (link-checked) |
| `evaluation_cases` | PK `id`; FK role | Labelled answer-evaluation cases |
| `dataset_versions` | UNIQUE (`dataset`,`version`,`source_sha256`) | Which source snapshot was imported |
| `dataset_import_logs` | FK version | Per-entity inserted, updated, unchanged, skipped and rejected counts per run |
| `dataset_review_queue` | UNIQUE (`entity`,`record_key`,`reason`) | Quarantine: rejected or suspicious records, recoverable and never active |
| *(existing)* `interviews`, `interview_messages`, `code_submissions` | | Sessions, answers and coding submissions. Stage 1 results are stored in `interviews.resume_match`, so no duplicate session tables were created |

Not created, deliberately: separate `role_required_skills` / `role_preferred_skills` tables (one table with a
`requirement` column plus alternative groups is more expressive); `evaluation_rubrics` (rubrics are per question
and live with the reference answer); `resume_analysis_results` (already persisted in `interviews.resume_match`).

## Commands

```powershell
cd backend
python scripts\import_datasets.py                           # dry run: validate + report, no DB
python -m alembic upgrade head                              # Supabase/PostgreSQL schema
python scripts\import_datasets.py --apply                   # import into DATABASE_URL, then verify
python scripts\import_datasets.py --verify                  # re-verify what is in the DB
python scripts\import_datasets.py --apply --target local    # local development DB (SQLite)
python scripts\validate_question_bank.py                    # question-source checks
python scripts\audit_datasets.py                            # dataset inventory (offline)
python scripts\supabase_check.py                            # connectivity + table inventory, never prints secrets
```

Re-running an import with unchanged sources changes nothing (every entity is reported `unchanged`).
A changed record never replaces an existing record with a higher verification status, and links are never deleted by the importer.

## How to add data

| To add… | Edit (source) | Then |
|---|---|---|
| a role | `data/sources/roles/role_catalog.json` (id, name, aliases, topics) **and** `technical_roles.json` (skills by category); optionally `role_requirement_overrides.json` | import |
| a skill / alias | `data/sources/roles/skill_aliases.json` (aliases) or a role's list in `technical_roles.json` | import |
| a question | append to `data/sources/questions/canonical_questions.jsonl` with a new stable `id`, a `role` name, `difficulty` (easy/medium/hard), `intent`, `topic`, `provenance` | import; duplicates and invalid records go to the review queue |
| a coding problem | `scripts/build_coding_dataset.py` (add to `PROBLEMS`, hand-computed expected outputs) + `data/sources/coding/solutions/<id>.py` | `python scripts\build_coding_dataset.py`, then import. The import rejects a problem whose reference solution fails its own tests |
| a training resource | `scripts/build_training_dataset.py`, run with `--check-links` | import |

## Backup and restore

- **Supabase:** use the dashboard's backups or `pg_dump "<DIRECT_URL>" -Fc -f interviewmind.dump` before an import, and restore with `pg_restore`. Imports are additive and idempotent, so a bad import can also be reverted by restoring the dump.
- **Local development DB:** copy `backend/interviewmind_local.db` (the data-repair phase put a copy in `backups/<timestamp>/`).
- **Sources:** versioned in git; `dataset_versions.source_sha256` identifies the exact snapshot that was imported.

## Configuring Supabase safely

`backend/.env` (never committed): `DATABASE_URL` and `DIRECT_URL` (pooler connection strings), `SUPABASE_URL`, and
`SUPABASE_SECRET_KEY` (server-side `sb_secret_…` key; never put it in the frontend). `scripts/supabase_check.py` verifies DNS,
REST and Postgres login, and lists the tables, while redacting every secret from errors.

## What is production data vs test fixtures

- Production data: the database tables above (imported from `backend/data/sources/`).
- Test fixtures (synthetic, small): `backend/tests/fixtures/resume_cases.py` (14 fictional labelled resumes), documents generated inside tests, and in-memory catalogues built from the sources (`source_bundle`).
- Archived legacy data: `archive/legacy_datasets/` (not imported, not served).
