# Database structure report

Database: Supabase PostgreSQL 17.6, project ref `skvcglwldtwfbvqfrmji`, database `postgres`, schema `public`.
Schema is managed by Alembic (`backend/alembic/versions/001…007`); the live database is at revision
`007_lock_down_public_schema`. One ORM layer (`backend/app/models/`) and one catalogue loader
(`backend/app/data/catalog.py`) serve all four stages.

## Tables (live record counts, 2026-11-28)

| Table | Rows | Created / reused | Purpose |
|---|---:|---|---|
| `job_roles` | 10 | 005 | The 10 roles; `profile` JSON holds Stage 2-4 metadata (topics, question areas, coding topics, languages, ESCO refs) |
| `skills` | 173 | 005 | Canonical skill/technology vocabulary with `aliases`, `category` (language, framework, database, tool, concept…) |
| `role_skills` | 258 | 005 | Role ↔ skill, `requirement` required/preferred, `alternative_group` + `group_min` ("any N of these") |
| `technical_questions` | 3,146 | 005 | Questions: role, topic, intent, difficulty, provenance, licence, verification and status, dataset version |
| `question_skills` | 3,997 | 005 | Question ↔ skill |
| `question_reference_answers` | 1,209 | 005 | Reference answer + rubric (JSON) per question, with verification status |
| `coding_problems` | 16 | 005 | Statement, I/O format, constraints, starter code, reference solution, time/space complexity, language |
| `coding_problem_roles` | 44 | 005 | Problem ↔ role |
| `coding_problem_skills` | 40 | **006 (new)** | Problem ↔ skill (curated topic mapping + implementation language) |
| `coding_test_cases` | 82 (28 example, 54 hidden) | 005 | Ordered test cases with `visibility` example/hidden |
| `training_topics` | 29 | 005 | Learning topics with practice tasks |
| `training_resources` | 36 | 005 | Link-checked resources per topic |
| `training_topic_skills` | 93 | **006 (new)** | Topic ↔ skill: maps missing skills to resources (Stage 4) |
| `evaluation_cases` | 10 | 005 | Labelled answer-evaluation calibration cases |
| `dataset_sources` | 10 | **006 (new)** | Provenance registry: every provenance value, trust level, per-entity record counts, notes |
| `dataset_versions` | 1 | 005 | Imported source snapshot (version + SHA-256) |
| `dataset_import_logs` | 16 | 005 | Per-entity inserted/updated/unchanged/skipped/rejected per import run |
| `dataset_review_queue` | 3,304 | 005 | Quarantine, duplicate review and validation rejections (never active) |
| `interviews` | 148 | 001-004 (reused) | Session: candidate name, role, phase, resume match (Stage 1 result + evidence), assessment state, final report, training plan, coding result |
| `interview_messages` | 294 | 001-004 (reused) | Questions asked and answers given, with per-answer technical/communication evaluation JSON |
| `code_submissions` | 1 | 004 (reused) | Submitted code, execution result, score |
| `document_embeddings` | 11,886 | pre-existing (legacy) | Old RAG store (Gemini 1536-d vectors). Kept untouched; not a source of truth (see consolidation report) |
| `alembic_version` | 1 | — | Migration state |

## Relationships (text ERD)

```
job_roles 1─* role_skills *─1 skills
job_roles 1─* technical_questions 1─* question_skills *─1 skills
technical_questions 1─0..1 question_reference_answers
coding_problems *─* job_roles   (coding_problem_roles)
coding_problems *─* skills      (coding_problem_skills)
coding_problems 1─* coding_test_cases
training_topics 1─* training_resources
training_topics *─* skills      (training_topic_skills)     → role_skills gives topic ↔ role
job_roles 1─* evaluation_cases
dataset_versions 1─* dataset_import_logs, technical_questions, coding_problems, dataset_review_queue
interviews 1─* interview_messages ; interviews 1─* code_submissions
```

All junctions have composite primary keys (no duplicate links) and indexed reverse FKs. FKs use
`ON DELETE CASCADE` for links, `RESTRICT` for questions → roles, `SET NULL` for dataset versions.
Unique constraints: `job_roles.name`, `skills.name`, `(technical_questions.role_id, content_hash)`,
`(coding_test_cases.problem_id, ordinal)`, `(training_resources.topic_id, url)`, `dataset_sources.provenance`,
`(dataset_review_queue.entity, record_key, reason)`, `(dataset_versions.dataset, version, source_sha256)`.
CHECK constraints: difficulty ∈ easy/medium/hard; role-skill requirement; test visibility;
verification_status ∈ unverified/ai_generated_draft/reviewed/verified (questions, answers, coding problems; added in 006);
dataset source trust level.

## Requested entities → how they are represented (no parallel tables created)

| Requested | Representation | Why |
|---|---|---|
| role_required_skills / role_preferred_skills / role_skill_relationships | `role_skills.requirement` + `alternative_group`/`group_min` | One junction expresses required, preferred and "any N of" options; two tables could not express option groups |
| technologies / role_technologies | `skills` (category language/framework/database/tool) + `role_skills` | Technologies are skills with a category; separate tables would duplicate the vocabulary |
| experience_levels | not created | No stage uses experience levels; the data does not contain them. Not invented |
| interview_questions / question_role_mappings | `technical_questions` (one role per row) | Every source record has one role; identical text for two roles is stored once per role (unique on role+content) |
| question_categories / difficulty_levels / coding_difficulty_levels | `topic`, `intent` columns; CHECK constraints | Fixed three-value vocabularies; lookup tables add joins without information |
| reference_answers / evaluation_rubrics | `question_reference_answers` (`answer`, `rubric` JSON) | Rubrics are per question and only exist alongside an answer |
| follow_up_question_templates | not created | Follow-ups are generated live by the LLM; there is no template dataset to import. Not invented |
| coding_problem_solutions / coding_evaluation_rubrics | `coding_problems.reference_solution`, complexity columns; scoring weights in code (`app/domain/coding.py`) | One verified reference per problem |
| learning_resources / resource_skills / resource_roles | `training_resources`, `training_topic_skills` (new); roles via `role_skills` | Resources hang off topics; topic ↔ skill is the real relationship |
| learning_paths / learning_path_items | generated per interview (`interviews.final_assessment.training_plan`) | Plans are personalised from measured gaps; no static path dataset exists |
| dataset_sources / dataset_record_provenance | `dataset_sources` (new) + `provenance`/`source` columns on every record | |
| dataset_validation_errors / dataset_duplicate_reviews / dataset_quarantine_records | `dataset_review_queue` (reason = validation error, `near_duplicate`, `v3_quarantine`, `legacy_supabase_only`) | One queue with a reason column and a review status |
| candidates, resume metadata/results/evidence, sessions, answers, evaluations, coding results, stage scores, reports, plans | `interviews`, `interview_messages`, `code_submissions` (JSON columns for analysis/evaluation/report) | Existing working tables reused; see the security report for the raw-resume retention issue |
