# Stage 3 – Coding Round

Role-based, adaptive coding interview with server-side judging. This document covers architecture, setup,
execution providers, security, the dataset workflow, the database, the API and known limitations.

## 1. Flow

```
Stage 1 (resume, role)  ─┐
Stage 2 (interview)     ─┴─> candidate context ─> level ─> problem selection (role blueprint + weak topics)
                                                             │
          React coding UI  ──run (visible tests)──> backend ─┼─> execution provider (local sandbox | Judge0)
                           ──submit (all tests) ──>          └─> judge (backend) ─> score 70/15/15 ─> next problem (adaptive)
                                                                                          │
                                            session complete / time up ─> summary ─> Stage 4 report + training plan
```

* **Context** (`app/domain/coding_round.py::build_candidate_context`): role, resume skills, claimed languages,
  years of experience, Stage 2 technical score, per-topic scores, weak/strong topics (free-text Stage 2 topics are
  mapped to coding topics), missing skills.
* **Level** (`initial_level`): measured Stage 2 performance wins; self-reported experience only caps it one
  level up, or is used when Stage 2 was not measured.
* **Selection** (`select_problem`): deterministic. Candidates must be relevant to the role (`role_coding_topics`
  weight ≥ 0.5 through their topics), runnable in an available language, and not yet asked. Score =
  relevance + new-topic coverage + weak-topic bonus, × difficulty fit × language fit, with a penalty for
  repeating the previous primary topic. Every selection stores its reasons (`coding_session_problems.selection`).
* **Adaptive difficulty** (`next_target`): fully correct and efficient → harder; ≥ 50 % → same; otherwise one
  step easier, never more than one step below the start and never two easier steps in a row.
* **Scoring** (`app/domain/coding_scoring.py`): 70 correctness (share of all tests passed, judged by the
  backend), 15 efficiency (time/memory-limit evidence, then a static loop-nesting estimate vs the reference
  complexity; "not assessed" when nothing passed), 15 quality (deterministic checks). No points for style when
  nothing passes. Feedback lists only facts from the run and the code.
* **Stage 4**: on completion `interviews.coding_result` receives a legacy-compatible result plus the full
  `coding_round` summary (skill-wise performance, weak/strong areas, language proficiency, complexity
  understanding, code quality, time management, recommended practice). The final assessment and training plan
  are rebuilt from it.

## 2. Execution providers

| | local (default) | judge0 | mock |
|---|---|---|---|
| Where code runs | this server, OS sandbox | Judge0 CE API (RapidAPI, self-hosted, or public CE) | nowhere (tests) |
| Needs compilers locally | yes (per language) | no | no |
| Isolation | Windows: AppContainer + Job Object; Linux: rlimits + network namespace | Judge0 isolate sandbox, network forced off | n/a |
| Production | allowed when the OS sandbox is available | allowed | refused |

Routing: `CODE_EXECUTION_PROVIDER` (default provider) and `CODE_EXECUTION_ROUTES` (per language), e.g. keep
Python/SQL/MongoDB local and route compiled languages and Bash to Judge0. A language is offered to candidates only
after a probe program really ran through its provider (cached for `CODE_EXECUTION_PROBE_TTL_HOURS`).

### Provider evaluation (2026-12-01; see the sources in the final report)

* **Judge0 CE – selected.** Structured verdicts (status 1-14 incl. compile error, TLE, runtime errors),
  per-submission CPU/wall/memory/process limits, batches of 20, network forced off, all needed languages
  (Python 100 = 3.12.5, Java 91 = JDK 17.0.6, JavaScript 102 = Node 22.08, TypeScript 101 = 5.6.2,
  C 103 / C++ 105 = GCC 14.1.0, Bash 46 = 5.0.0, plus SQLite via our Python harness). GPL-3.0, can be
  self-hosted with the same API. Public instance `https://ce.judge0.com`: metadata and submissions worked without a
  key on 2026-12-01 (best effort, no SLA, `wait=true` disabled → polling). Hosted plans are sold through RapidAPI
  (`judge0-ce`): reported Pro €27/month for 2,000 submissions/day, Ultra €54/5,000, Mega €107/10,000,
  €0.001 per extra submission; a free Basic tier of about 50 submissions/day is reported but could not be
  verified because the RapidAPI pricing page renders client-side. No data-retention statement is published.
* **OnlineCompiler.io – fallback candidate.** Largest free tier (100k runs/month, commercial use allowed) and
  a Judge0-compatible endpoint, but retains code, input and IP addresses for 365 days; language ids and memory
  limits unverified. The adapter interface allows adding it later.
* **JDoodle – not recommended.** 20 credits/day free, no structured verdicts or batches, credentials in the
  request body, terms restrict commercial "exploitation" and grant broad rights to submitted material.

### Cost estimate (Judge0)

One submission per test case. A round of 3 problems with ~8 tests each and ~5 runs of ~2 visible examples per
problem ≈ 3 × (8 + 10) ≈ **55 submissions per candidate**. 2,000/day (Pro) ≈ 35 candidates/day. Keeping
Python, SQL and MongoDB on the local sandbox (`CODE_EXECUTION_ROUTES`) removes most of that traffic.

### Judge0 configuration (backend `.env` only — never in the frontend)

```
CODE_EXECUTION_PROVIDER=judge0                 # or keep local and use CODE_EXECUTION_ROUTES
JUDGE0_BASE_URL=https://judge0-ce.p.rapidapi.com
JUDGE0_AUTH_MODE=rapidapi                      # token for self-hosted (X-Auth-Token), none for keyless instances
JUDGE0_API_KEY=<your RapidAPI key>
JUDGE0_DAILY_REQUEST_QUOTA=1900                # stop before the plan limit
JUDGE0_LANGUAGE_IDS=python=100,java=91,javascript=102,typescript=101,c=103,cpp=105,bash=46
```

Live check: `JUDGE0_BASE_URL=... python -m pytest tests/integration/test_judge0_live.py -q`.

## 3. Security model

* Candidate code never runs in the FastAPI process. Each run is a separate process in a fresh workspace with an
  explicit minimal environment: no `DATABASE_URL`, Supabase keys, Judge0 key or other secrets.
* Windows: AppContainer (no network capability, no access to any file whose ACL does not grant the container —
  the repository and `backend/.env` are unreadable; verified by tests) + Job Object (memory, CPU time, process
  count, kill-on-close). Processes start suspended and are resumed only inside the job.
  Python/SQL/MongoDB use the AppContainer once `python scripts/setup_code_sandbox.py` has created a
  sandbox-readable Python copy; otherwise they run with process-level guards (isolated interpreter +
  irremovable audit hook), which production refuses unless `CODE_EXECUTION_ALLOW_PROCESS_GUARDED=true`.
  Bash cannot run in an AppContainer (MSYS DLL initialisation fails), so it is only offered via Judge0.
* Python child: module allow-list, irremovable audit hook (no files, processes, frames, gc walking, code-object
  construction); the harness module is removed from `sys.modules` so candidate code cannot read the result nonce
  or the hidden driver. Read-only `function.__code__/__defaults__/__kwdefaults__` and `sys._getframemodulename`
  are allowed (needed by dataclasses, inspect.signature, namedtuple, TypedDict). asyncio/sockets are importable
  only under an OS sandbox (AppContainer locally, Judge0 remotely); network is still blocked by the OS.
  numpy/pandas are pre-imported before the hook when a problem declares `runtime_requirements`.
* Java: SecurityManager policy grants only `setIO`/`writeFileDescriptor`. Threads, `CompletableFuture`, daemon
  pools and `ForkJoinPool.commonPool()` work; `ExecutorService.shutdown()` and `new ForkJoinPool(n)` are denied
  (they need `modifyThread`, deliberately not granted).
* JavaScript: an unhandled promise rejection fails only the affected test, not the whole run.
* C/C++ sources are refused if they contain non-standard `#include`s (including digraph/trigraph/line-continuation
  tricks), `#import`, `#include_next`, `#embed` or non-whitelisted pragmas, so the compiler cannot read host files.
* Judging is independent of the candidate process: only test inputs are sent; expected outputs stay in the
  backend; results are framed with a random per-run nonce, duplicate frames fail the test, and return values are
  type-checked. Hidden tests reveal only pass/fail and a generic error category — never inputs, outputs,
  messages or program output. Timings and memory come from the OS / provider, not from the program.
* Remote providers receive only the program text and test inputs (never expected outputs, reference solutions,
  candidate identity or credentials). Provider responses are validated (token format, counts, status ids, base64);
  internal errors, malformed responses, outages, 401/403/429 raise errors — a failed execution is never scored.
  A circuit breaker opens after repeated failures; daily quotas are enforced; usage is tracked per day in
  `code_execution_usage`.
* SQL runs against a fresh in-memory SQLite database per test with an authorizer that only allows reads
  (no ATTACH/PRAGMA/writes/extension loading) and a progress-handler timeout. Candidate SQL can never reach Supabase.
* MongoDB problems are evaluated by a self-contained query engine inside the sandbox; no MongoDB server exists.
* Sessions: a random token (shown once, stored as SHA-256) is required for every session endpoint; constant-time
  comparison; one active session per interview. Rate limits per session (runs/submits per minute), per-problem run
  caps and a global concurrency limit. Admin API requires `X-Admin-Key` and is disabled when `ADMIN_API_KEY` is unset.
* Database: RLS enabled and Supabase API roles revoked on every new table; hidden tests and reference solutions
  live in tables the anon/authenticated keys cannot read (verified: the public REST API returns 401). Reference
  solutions are loaded server-side only (legacy catalogue) and are never returned by any API.

## 4. Languages

`GET /api/coding/languages` reports what really runs, with provider and isolation. Verified on the development
machine (Windows 11): local Python 3.12, Java 17, JavaScript and TypeScript (Node 22 type stripping), C and C++
(MinGW GCC 6.3, so only partial C++17), SQL (SQLite 3.43), MongoDB query subset; Bash via Judge0 only. Verified on
the public Judge0 CE instance: Python, Java, JavaScript, TypeScript, C, C++, Bash, SQL (via Python/sqlite3).
numpy/pandas problems run only on the local sandbox after `python scripts/setup_code_sandbox.py --with-data-libs`
(the engine probes them and hides such problems where the probe fails). On 2026-12-01 the public Judge0 instance
answered metadata requests but rejected every submission with HTTP 530, so Bash could not be verified that day.
Not offered: Go, C#, Kotlin, Swift, Rust, PHP, Ruby (no harness yet; Judge0 supports them, so they can be added
by writing a harness in `app/execution/harness.py` / `programs.py`).

## 5. Dataset

See `backend/data/sources/coding/README.md` for the format. Workflow:

```
python scripts/coding_dataset.py check --only <id>     # authors: validate + run references (no writes)
python scripts/coding_dataset.py all                    # validate + verify every reference in the sandbox + report
python scripts/import_datasets.py --plan --only-coding  # transaction rolled back: shows what would change
python scripts/import_datasets.py --apply --only-coding # coding tables only (does not touch Stage 2 questions)
```

Bash references are verified through Judge0: prefix the verify command with
`CODE_EXECUTION_ROUTES=bash=judge0 JUDGE0_BASE_URL=... JUDGE0_AUTH_MODE=...`.

Verification runs every reference solution against every example and hidden test and, as a negative control,
checks that the starter code (the buggy starter for debugging exercises) is rejected. Statuses: `verified`,
`failed`, `invalid`, and `pending_provider_outage` (a provider such as Judge0 was unreachable after bounded
retries: never counted as verified or failed, never imported; re-run `verify` when the provider is back).
Progress is checkpointed after every problem, so an interrupted run resumes.

State on 2026-12-01: 568 problems in the repository (488 original, 80 external from Exercism MIT, HumanEval MIT
and MBPP CC-BY-4.0), 551 verified, 0 failed, 17 Bash problems `pending_provider_outage`. Supabase holds 563
problems: 558 active (551 at the verified version, 7 existing Bash problems at their earlier verified version)
and 5 inactive superseded rows.

Only valid problems with a passing verification record at their current content hash are imported; the rest go
to `dataset_review_queue`. Imports are idempotent (record hashes), versioned (`dataset_versions`), logged
(`dataset_import_logs`), replace per-problem children (stale hidden tests are deleted), and retire legacy rows
listed in `supersedes`. Quality report: `backend/data/sources/coding/quality_report.json` (also served by `GET /api/admin/coding/dataset/report`).

## 6. Database (migrations 009-013)

* `009_official_demo_corpus` – reconstructed from the live catalogue (production was at this revision but the
  file was missing from the repository); idempotent, a no-op on production (dry-run verified).
* `010_stage3_coding_round` – extends `coding_problems` (kind, signature, comparison, sql_schema, languages,
  topics, level, minutes, optimal approach, common mistakes, hints, rubric, source, version, content hash),
  `coding_test_cases` (explanation, data_sql), `dataset_sources` (url, attribution, redistribution); adds
  `coding_topics`, `coding_problem_topics`, `role_coding_topics`, `coding_reference_solutions`,
  `coding_sessions`, `coding_session_problems`, `coding_submissions`, `coding_execution_results`,
  `coding_evaluation_results`, `code_execution_usage`; RLS + revocations.
* `011_widen_complexity_columns` – complexity columns VARCHAR(60) -> VARCHAR(200) (metadata-only).
* `012_coding_kind_stdio` – allows `kind = 'stdio'` (whole-program script problems).
* `013_coding_format_v21` – format 2.1 columns `exercise_type`, `content_type`, `collected_on`, `license_url`,
  `starter_overrides`, `drivers`, `runtime_requirements` (nullable, additive) + CHECK constraints and an index.

Dry-run any migration against the configured database without changing it:
`python scripts/migration_dry_run.py 010_stage3_coding_round`.

## 7. API

Candidate (`X-Coding-Session-Token`): `GET /api/coding/languages`, `GET /api/coding/config`,
`POST /api/coding/sessions`, `GET /api/coding/sessions/{id}`, `GET …/problems/{position}`,
`PUT …/problems/{position}/draft`, `POST …/problems/{position}/run`, `POST …/problems/{position}/submit`,
`POST …/problems/{position}/skip`, `GET …/submissions`, `GET …/submissions/{submission_id}`,
`POST …/complete`, `GET …/results`, `GET /api/coding/interviews/{interview_id}/sessions`.

Admin (`X-Admin-Key`): `GET /api/admin/coding/execution`, `POST …/execution/refresh-languages`,
`POST …/dataset/validate`, `GET …/dataset/report`, `POST …/dataset/import {apply}`, `GET …/dataset/import-logs`,
`GET …/problems?page&size&role_id&difficulty&status`, `PATCH …/problems/{id} {status}`,
`GET|PUT …/roles/{role_id}/blueprint`.

Interactive documentation: `http://localhost:8000/docs`.

## 8. Running and verifying

```
cd backend
python scripts/setup_code_sandbox.py --with-data-libs   # Windows: OS-sandboxed Python/SQL (+ numpy/pandas), once
alembic upgrade head                           # Supabase schema (013_coding_format_v21)
python scripts/import_datasets.py --apply --only-coding  # coding catalogue only
python -m uvicorn main:app --port 8000
python -m pytest -q                            # backend tests
cd ../frontend && npm install && npm test && npm run dev
```

## 9. Limitations

* Complexity and quality are automated estimates (static analysis), labelled as such; they are not a human review.
* Frontend framework problems are logic-level (reducers, state machines, DOM-tree algorithms run in Node).
  Rendering React components in a real browser is not implemented (would need a Playwright/jsdom runner).
* Docker/Kubernetes exercises are text/logic problems (e.g. Dockerfile linting, deploy ordering); containers are
  never started.
* Local MinGW GCC 6.3 supports only part of C++17; Judge0 compiles with GCC 14 (`-std=c++17`).
* The public Judge0 CE instance has no SLA; production should use a paid RapidAPI plan or a self-hosted Judge0.
* Per-session rate limits are kept in process memory (one backend process); several workers need a shared store.
* Hidden tests cannot enforce every stated complexity (problem files are capped at 60 KB); statements say so.
* SQL is SQLite (no PostgreSQL-specific features, procedures or triggers); MongoDB is a documented query subset.
