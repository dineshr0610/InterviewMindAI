# Appendix B: Database Schema Summary

Tables defined in `backend/app/models` (PK primary key, FK foreign key; timestamps omitted).

## Candidate Session Tables

[[TABLE:tabB_session|Tables holding candidate interview and coding-round data.]]
| Table | Key columns | Main columns | Purpose |
|---|---|---|---|
| `interviews` | PK `id` (UUID) | candidate_name, role, status, phase, resume_text, resume_match, assessment_state, coding_result, final_assessment | One assessment attempt; carries all stage results |
| `interview_messages` | PK `id`; FK `interview_id` | question, answer, score, feedback, technical_evaluation, communication_evaluation, answer_fingerprint | One interview question with answer and evaluation |
| `coding_sessions` | PK `id` (UUID); FK `interview_id`, `role_id` | status, level, access_token_hash, config, context, deadline_at, summary | One Stage 3 coding round |
| `coding_session_problems` | PK `id`; FK `session_id`, `problem_id` | position, selection, status, draft_code, run_count, submit_count, best_score | A problem presented in a session |
| `coding_submissions` | PK `id` (UUID); FK `session_id`, `session_problem_id` | kind (run, submit), language, source_code, source_sha256, status | Every run and final submission |
| `coding_execution_results` | PK/FK `submission_id` | provider, isolation, passed, total, hidden_passed, wall_ms, peak_memory_kb, tests | Execution outcome (client-safe view) |
| `coding_evaluation_results` | PK/FK `submission_id` | score, correctness_score, efficiency_score, quality_score, breakdown, feedback | Deterministic 0–100 evaluation |
| `code_execution_usage` | PK `id`; unique (provider, day) | executions, provider_requests, failures, last_error | Daily provider quota counters |
| `code_submissions` | PK `id` (UUID); FK `interview_id` | problem_id, language, source_code, result | Legacy single-problem submissions |

## Catalogue Tables

[[TABLE:tabB_catalog|Canonical catalogue tables shared by the four stages.]]
| Table | Key columns | Main columns | Purpose |
|---|---|---|---|
| `job_roles` | PK `id` | name (unique), aliases, profile, status | The ten target roles |
| `skills` | PK `id` (slug) | name (unique), category, aliases | Canonical skill vocabulary |
| `role_skills` | PK (`role_id`, `skill_id`) | requirement, category, alternative_group, group_min | Role requirements for Stage 1 |
| `technical_questions` | PK `id`; FK `role_id` | question, topic, intent, difficulty, verification_status; unique (role, content_hash) | Stage 2 question bank |
| `question_skills` | PK (`question_id`, `skill_id`) | none | Skills assessed by a question |
| `question_reference_answers` | PK/FK `question_id` | answer, rubric, verification_status | Reference answer per question |
| `coding_problems` | PK `id`; FK `dataset_version_id` | title, statement, kind, difficulty, languages, limits, drivers, license, verification_status, status | Stage 3 problem catalogue |
| `coding_test_cases` | PK `id`; FK `problem_id`; unique (problem, ordinal) | visibility (example, hidden), args, expected, data_sql | Example and hidden tests |
| `coding_reference_solutions` | PK (`problem_id`, `language`) | source_code, verification_status, verification | Private verified solutions |
| `coding_topics` | PK `id`; FK `skill_id` | name (unique), kind, category | Coding taxonomy |
| `coding_problem_topics` | PK (`problem_id`, `topic_id`) | is_primary | Problem-to-topic mapping |
| `coding_problem_roles` | PK (`problem_id`, `role_id`) | none | Problem-to-role mapping |
| `coding_problem_skills` | PK (`problem_id`, `skill_id`) | none | Problem-to-skill mapping |
| `role_coding_topics` | PK (`role_id`, `topic_id`) | weight (0, 1], requirement, proficiency, source | Role coding blueprint |
| `training_topics` | PK `id` | category, aliases, practice | Stage 4 study topics |
| `training_resources` | PK `id`; FK `topic_id`; unique (topic, url) | title, url, resource_type, link_status | Study resources |
| `training_topic_skills` | PK (`topic_id`, `skill_id`) | none | Topic-to-skill mapping |
| `evaluation_cases` | PK `id`; FK `role_id` | question, answer, label, expected_min, expected_max, split | Labelled cases for evaluator testing |

## Dataset Management Tables

[[TABLE:tabB_dataset|Dataset provenance and import tables.]]
| Table | Key columns | Main columns | Purpose |
|---|---|---|---|
| `dataset_versions` | PK `id`; unique (dataset, version, source_sha256) | source_files, notes | One imported dataset version |
| `dataset_import_logs` | PK `id`; FK `dataset_version_id` | entity, inserted, updated, unchanged, skipped, rejected, status | Per-entity import statistics |
| `dataset_review_queue` | PK `id`; unique (entity, record_key, reason) | record, review_status, source_file | Records awaiting human review |
| `dataset_sources` | PK `id`; unique provenance | trust_level, license, url, attribution, record_counts | Provenance and licence registry |

Production also contains pgvector and reconstructed revision-009 tables (`question_embeddings`, `occupational_references`, `official_source_chunks`, `official_retrieval_logs`, legacy `document_embeddings`) that the application code does not read. All `public` tables have Row-Level Security enabled and no privileges for `anon` and `authenticated` (revisions 006, 007, 010).
