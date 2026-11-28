# Role dataset coverage report

Measured directly in Supabase (project `skvcglwldtwfbvqfrmji`) on 2026-11-28 with SQL over the imported tables.
"Required" counts single must-have skills; "options" are interchangeable members of an alternative group (for
example "any 2 of React/Angular/Vue/Next.js"). "Technologies" are role skills whose category is language, framework,
library, database, tool or platform. Pending = `unverified` (not AI-generated, not yet human-reviewed).

| Role | Required (+option groups) | Preferred | Technologies | Questions (E/M/H) | Topics (General) | Skill-linked Qs | Ref. answers AI-draft / pending / verified | With rubric | Coding problems | Test cases (hidden) | Eval cases | Required skills with training |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ai_engineer | 12 (+8 options) | 2 | 11 | 303 (51/143/109) | 61 (88) | 269 | 82 / 30 / 0 | 112 | 4 | 18 (11) | 0 | 9/13 |
| backend_developer | 14 (+16 options) | 2 | 19 | 280 (42/134/104) | 44 (92) | 169 | 106 / 32 / 0 | 138 | 7 | 38 (26) | 5 | 14/20 |
| data_analyst | 12 (+9 options) | 4 | 14 | 225 (61/93/71) | 55 (31) | 214 | 41 / 19 / 0 | 60 | 3 | 14 (9) | 0 | 8/14 |
| database_developer | 13 (+8 options) | 4 | 13 | 283 (55/126/102) | 43 (110) | 181 | 94 / 0 / 0 | 94 | 3 | 13 (9) | 0 | 6/16 |
| devops_cloud_engineer | 13 (+3 options) | 9 | 12 | 294 (42/146/106) | 24 (166) | 216 | 123 / 0 / 0 | 123 | 3 | 14 (9) | 0 | 12/16 |
| frontend_developer | 14 (+4 options) | 12 | 19 | 252 (35/123/94) | 47 (120) | 210 | 99 / 12 / 0 | 111 | 5 | 31 (21) | 2 | 13/14 |
| full_stack_developer | 14 (+9 options) | 6 | 19 | 408 (79/195/134) | 57 (116) | 214 | 97 / 45 / 0 | 142 | 5 | 32 (22) | 0 | 11/14 |
| java_developer | 12 (+7 options) | 4 | 12 | 377 (85/167/125) | 46 (108) | 332 | 136 / 33 / 0 | 169 | 5 | 30 (21) | 0 | 10/13 |
| machine_learning_engineer | 13 (+7 options) | 3 | 11 | 354 (69/165/120) | 47 (101) | 191 | 93 / 43 / 0 | 136 | 4 | 19 (12) | 1 | 9/15 |
| python_developer | 15 (+6 options) | 3 | 10 | 370 (69/175/126) | 38 (142) | 348 | 124 / 0 / 0 | 124 | 5 | 26 (17) | 2 | 9/16 |

## Status per category (all 10 roles)

| Category | Status | Evidence |
|---|---|---|
| Role requirements | **Complete** | every role has 12–15 required skills, option groups and preferred skills, specific to the role (not copied) |
| Technologies | **Complete** | 10–19 per role |
| Technical questions | **Complete, quality gaps** | 225–408 per role, all three difficulties; easy questions are 13–24 %; 6–56 % of a role's questions have the vague topic `General` (DevOps 166 of 294) |
| Reference answers | **Gap: none verified** | 60–169 per role; **0 human-verified** for every role; AI drafts dominate |
| Evaluation rubrics | **Partial** | rubric present for every reference answer (same counts); rubrics are as unverified as the answers |
| Coding problems | **Complete (small)** | 3–7 per role, every problem has examples, hidden tests and a reference that passes them; Python only |
| Test cases | **Complete** | 13–38 per role; hidden tests stored separately (`visibility='hidden'`) and never returned by the candidate API |
| Learning resources | **Partial** | required skills with a linked training topic: 6/16 (database developer) to 13/14 (frontend) |
| Answer-evaluation cases | **Gap** | only 4 roles have labelled cases (10 in total) |

## Required skills with no learning resource (per role)

- **ai_engineer**: Artificial Intelligence, C++, Fine-tuning, Natural Language Processing
- **backend_developer**: Backend Development, C#, CRUD Operations, Go, Message Queues, Server-side Programming
- **data_analyst**: Dashboards, Data Preprocessing, ETL, Metrics, R, Reporting
- **database_developer**: ACID, Data Modeling, Data Warehousing, Database Management, Normalization, PL/SQL, Replication, Stored Procedures, T-SQL, Triggers
- **devops_cloud_engineer**: Go, Network Security, Observability, Threat Detection
- **frontend_developer**: Frontend Architecture
- **full_stack_developer**: Backend Development, Database Management, Frontend Development
- **java_developer**: Design Patterns, JVM Internals, Object Oriented Programming
- **machine_learning_engineer**: C++, Classification, Cross-Validation, Data Preprocessing, Hyperparameter Tuning, MLOps
- **python_developer**: Debugging, Dependency Management, Design Patterns, Object Oriented Programming, Packaging, Performance, Typing


These gaps are reported, not filled: adding resources needs real, checked sources (for example, PostgreSQL docs for
normalization, transactions and replication; Microsoft Learn for T-SQL; Oracle docs for PL/SQL). Nothing was invented.

## Gaps that need human work

1. Verify a sample of reference answers per role (start with the roles with the most AI drafts: Java 136, DevOps 123, Python 124).
2. Replace `General` topics (1,074 questions) with real topics.
3. Add learning resources for the uncovered required skills above (database developer first).
4. Add labelled evaluation cases for the 6 roles without any.
5. Review the 754 near-duplicate flags and the 696 legacy-only records in `dataset_review_queue`.
