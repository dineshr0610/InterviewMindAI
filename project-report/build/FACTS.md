# Authoritative facts for the report (verified in this working session, 2026-12-01/02)

Use these numbers exactly. Anything not listed here must be verified in the repository source code before it is
written. If something cannot be verified, say so in the text ("could not be verified").

## Project
- Name in code/UI: "InterviewMind AI" (AI-powered interview preparation platform). Repository root: E:\interview
  (backend/, frontend/, docs/, scripts/). Four stages: 1 Resume analysis & job-role matching, 2 Adaptive technical
  interview, 3 Coding round (assessment), 4 Final report & personalised training plan.
- 10 job roles in the catalogue: AI Engineer, Backend Developer, Data Analyst, Database Developer,
  DevOps / Cloud Engineer, Frontend Developer, Full Stack Developer, Java Developer, Machine Learning Engineer,
  Python Developer.

## Technology (verify versions in backend/requirements.txt, frontend/package.json)
- Backend: Python 3.12, FastAPI (>=0.116), Uvicorn, SQLAlchemy 2 (async) + asyncpg / aiosqlite, Alembic,
  Pydantic v2 + pydantic-settings, httpx, pypdf + python-docx (resume text extraction), numpy.
- Frontend: React 18.3, TypeScript 5, Vite 5, Tailwind CSS 4, React Router 6, axios, Monaco editor
  (@monaco-editor/react), framer-motion, lucide-react; tests with Vitest 2 + Testing Library + jsdom.
- Database: Supabase-hosted PostgreSQL (accessed via SQLAlchemy/asyncpg through the Supabase pooler); local
  SQLite for tests/offline. Row-Level Security enabled on coding tables; anon/authenticated roles have no grants
  (public REST API returns 401 for coding_problems, coding_test_cases, coding_reference_solutions).
- Local LLM: Ollama. Chat model qwen3:4b, fallback chat model qwen3:1.7b, embedding model qwen3-embedding:0.6b
  (backend/.env.example). Verify how embeddings are used in the code before describing semantic search.
- Code execution: local OS sandbox (Windows AppContainer + Job Object; process-level guards as fallback) and
  Judge0 CE (remote provider, routable per language). Mock provider only for tests (refused in production).

## Stage 3 dataset and database (verified)
- 568 coding problems in the repository dataset (backend/data/sources/coding/problems): 488 original, 80 external
  (Exercism MIT 60 incl. problem-specifications 47, exercism_python 4, exercism_javascript 4, exercism_java 5;
  OpenAI HumanEval MIT 12; Google MBPP CC-BY-4.0 8). Blocked sources (LeetCode, HackerRank, Codeforces,
  AtCoder, Project Euler, GeeksforGeeks, etc.) are excluded by licence.
- Verification: 551 verified (every reference solution passed every example and hidden test AND the starter /
  wrong submission was rejected = negative control), 0 failed, 17 `pending_provider_outage` (Bash problems: the
  public Judge0 instance returned HTTP 530 for submissions on 2026-12-01). Pending problems are never imported
  as verified.
- Independent review of new problems: problems rejected as duplicates/trivial/unenforceable, inflated skill tags
  removed (e.g. 11 trivial Exercism drills, 4 AI problems, several JS/TS-only-type problems).
- Supabase after import: 563 coding problems (558 active = 551 verified + 7 existing Bash problems kept at their
  earlier verified version; 5 inactive superseded rows preserved). Import is idempotent: a re-plan showed
  0 row changes. Import of the final run: coding_problems inserted 388 / updated 163; coding_test_cases inserted
  4,172; coding_reference_solutions inserted 629 / updated 391.
- Migrations 009-013 (013_coding_format_v21 adds exercise_type, content_type, collected_on, license_url,
  starter_overrides, drivers, runtime_requirements; additive, nullable). Applied after a verified backup
  (3,284 rows across 15 tables) and a transactional dry run.
- Stage 2 question bank tables were NOT modified (technical_questions 2,196 rows, question_skills 3,459,
  question_reference_answers 2,055 before and after).
- Languages that execute (local probe): Python 3.12, JavaScript (Node 22), TypeScript (Node type stripping),
  Java 17, C, C++ (GCC; partial C++17 locally), SQL (SQLite 3.43 in-memory, read-only authorizer),
  MongoDB query subset (simulated engine, no MongoDB server). Bash only via Judge0. numpy/pandas only on the
  local sandbox after setup. Go, C#, Rust, PHP, Ruby, Kotlin, Swift: not offered.

## Stage 3 scoring and adaptation (verify in app/domain/coding_scoring.py, coding_round.py)
- Score 0-100 = 70 correctness (fraction of all tests passed) + 15 efficiency + 15 code quality.
- Efficiency: not assessed if no test passes; time/memory-limit failures reduce it; otherwise a static
  loop-nesting complexity estimate is compared with the problem's expected complexity (all input sizes treated
  as one size n, the largest O(...) term wins); a partly wrong solution's efficiency is scaled by the pass ratio.
- Quality: deterministic checks (0-10 scaled to 15); 0 if no test passes.
- Adaptive difficulty (next_target): fully correct and efficiency >= 12/15 (or not assessed) -> one step harder;
  >= 50% tests -> same; otherwise one step easier but never more than one step below the starting target and
  never two easier steps in a row.
- Problem selection: role-mapped problems only (when the role has mappings); relevance from role_coding_topics
  weights; score = (relevance + 0.6*min(2,new topics) + 2.5*[weak topic hit]) * difficulty fit * language fit;
  primary-topic repeat penalty 0.6; widely published benchmarks 0.8; deterministic tiebreak by SHA-256 of seed.
- Round: 3 problems, 75 minutes (config), up to 30 example runs per problem, submissions are final, run/submit
  rate limits per session, session token (SHA-256 stored) required on every session endpoint.
- Skipped problems score 0 in the round score but their topics are "not assessed" (not weaknesses).

## Stage 4 (verify in app/domain/training_plan.py, app/domain/assessment.py)
- Stage weights for the overall score: resume_strength 0.10, role_match 0.10, technical_knowledge 0.30,
  problem_solving 0.15, communication 0.10, coding 0.25; re-normalised over measured stages only; unmeasured
  stages are excluded, never treated as zero.
- Training plan: focus areas from interview weak topics (target >= 7/10), misconceptions (correction task),
  coding weak areas (round's own role-mapped practice problems; target >= 70/100 on two problems), complexity
  understanding (< 60% met), missing resume skills, evaluator-reported weak concepts, communication < 60;
  max 8 focus areas spread over 4 weeks + a retake week.

## Stage 1 (verify in the resume analysis code)
- Role match = 60% required skills + 15% preferred skills + 25% practical evidence (as displayed in the UI
  "How this score was calculated"). Resume completeness is reported but is not part of the role match.
- Evidence classes shown in the UI: Direct, Equivalent, Partial, Listed only, Shown in use.
- AI resume insights (local LLM) are labelled "AI-generated, not evidence"; ungrounded items are removed.
- Upload limits verified: PDF/DOCX only (legacy .doc rejected), max 5 MB, empty/corrupt files rejected with
  clear messages.

## Stage 2 (verify in ai_engine/services, app/services/interview_service.py)
- Interview score shown = 70% average AI answer quality + 15% consistency + 15% improvement trend.
- Verified live: difficulty Easy -> Medium after a strong answer, -> Easy after a wrong answer; misconception
  "Claims B-tree lookups are constant time" detected; communication indicator explicitly "not a psychological
  confidence diagnosis"; camera/microphone unavailable -> graceful text-only fallback.
- Heuristic keyword fallback evaluation when the LLM is unavailable (reported as such).

## Tests (actual results, 2026-12-02)
- Backend full suite: 1,075 passed, 23 skipped, 0 failed, exit code 0 (pytest, ~6-7 min) after the per-call efficiency and stage-tracker fixes (earlier: 1,069).
  After a later prompt-only change, the Stage 2 question tests were re-run: 169 passed, 1 skipped.
- Frontend: 13 tests passed (Vitest, coding page), `tsc --noEmit` clean, production build OK (Vite).
- Live end-to-end walkthrough (isolated SQLite database, synthetic candidate "Alex Rivera (synthetic)",
  LLM answer evaluator faked deterministically, Ollama qwen3:4b used for resume insights/questions):
  Stage 1 match 75.9/100 (17 skills aligned); Stage 2 three answers scored 8, 3, 8 (6.2/10 overall);
  Stage 3 correct solution 100/100 then next problem Hard; finish early -> coding score 50/100;
  Stage 4 overall 62.5/100 (resume strength 37.1, role match 75.9, technical 63.3, problem solving 85,
  communication 70, coding 50); report identical after refresh; no duplicate sessions or evaluations.
- Security tests: hidden tests/reference solutions never in public views; harness nonce/payload unreachable from
  candidate code; frames/code construction blocked; file reads blocked (PermissionError); network blocked;
  process spawning blocked; secrets not in the sandbox environment.

## Known limitations (state honestly)
- AI evaluation variability; local LLM needs adequate hardware (Ollama).
- Voice features depend on browser microphone/speech APIs (not verified in the test browser).
- Complexity and code quality are static estimates; tests cannot enforce every stated complexity (60 KB file cap).
- Public Judge0 instance has no SLA (outage observed); Bash needs Judge0.
- SQL problems use SQLite (no PostgreSQL-specific features); MongoDB is a query subset.
- Rate limits are per process (in-memory).
- Java SecurityManager policy does not grant modifyThread (ExecutorService.shutdown() denied).
- Evaluation with synthetic data only; no real-world user study.
