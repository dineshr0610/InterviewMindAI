# InterviewMind — Source Reference

Maps every explanation in the presentation and the technical documentation to the source files and functions that support it. Paths are relative to `E:\interview`. Line numbers are from the inspected snapshot (branch `fix/efficiency-tracker-and-report`) and may drift after edits; the symbol names are the stable reference.

Conventions: **Verified** = read in source and, where numeric, executed with the real function. **Not confirmed from source code** = could not be established from the repository.

No application source file was modified to produce these deliverables. No secrets, credentials or real candidate data are reproduced here (the demo candidate is fictional).

---

## 1. Entry points, configuration and middleware

| Topic | File | Symbol / line | Notes |
|---|---|---|---|
| App start-up, catalogue load, semantic index start | `backend/main.py` | `start_semantic_index` call (~l.194–197) guarded by `LOCAL_SEMANTIC_INDEX` | Catalogue loaded at start; `CatalogUnavailable` if the DB is unseeded |
| Settings | `backend/app/core/config.py` | `MAX_REQUEST_BODY_BYTES` (l.69, 6 MB), `LOCAL_SEMANTIC_INDEX` (l.53), `AUTH_REQUIRED` | Defaults for limits and guest mode |
| Security headers, request size guard, request log | `backend/app/core/middleware.py` | `SecurityHeadersMiddleware` (l.77); size check l.82 | nosniff, X-Frame-Options DENY, Referrer-Policy, Permissions-Policy, no-store, CSP; 413 `PAYLOAD_TOO_LARGE` |
| Rate limiting | `backend/app/core/ratelimit.py` | `check` (l.23), `rate_limit` (l.43), `_enforce` (l.61) | In-memory sliding window per user/IP |
| Authentication (dormant) | `backend/app/core/auth.py`, `backend/app/api/routes/auth.py` | `register`, `login`, `me`, `logout-all` | Login removed from UI; `AUTH_REQUIRED` False |
| Health | `backend/app/api/routes/health.py` | `GET /api/health` | database, ai_provider, dataset, resume_ai |
| Launchers | `run.bat`, `check.bat`, `stop.bat`, `start-backend.bat`, `start-frontend.bat`, `scripts/launcher.ps1` | — | Backend :8000, frontend :3000 |

## 2. API surface

### Interview router — `backend/app/api/routes/interview.py` (prefix `/api/interview`)
`GET /roles`, `POST /roles/normalize`, `POST /start`, `POST /resume/upload` (l.~110), `POST /resume/analyze`, `GET /resume/ai-insights/{job_id}` and `/retry`, `POST /answer` (`submit_answer`, l.316), `GET /candidate/{name}/progress`, `GET /{id}/assessment`, `POST /{id}/assessment/ai-explanation`, `GET /assessment/ai-explanation/{job_id}`, `GET|POST /{id}/coding/problem|submit` (legacy), `GET /{id}`, `GET /{id}/history`, `POST /{id}/end`.
Upload checks: extension/MIME, `MAX_RESUME_SIZE_BYTES` read at most size+1 (l.135).

### Coding router — `backend/app/api/routes/coding.py` (prefix `/api/coding`)
`GET /languages` (l.59), `GET /config` (l.69, returns `scoring_weights` from `coding_scoring.WEIGHTS`), `POST /sessions` (l.78), `GET /interviews/{id}/sessions`, `GET /sessions/{id}` (l.95), `GET /sessions/{id}/problems/{position}` (l.103), `PUT …/draft` (l.112), `POST …/run` (l.121), `POST …/submit` (l.130), `POST …/skip` (l.139), `GET …/submissions`, `GET …/submissions/{sid}`, `POST /sessions/{id}/complete` (l.166), `GET /sessions/{id}/results` (l.175).
Admin routes (execution status, language refresh, dataset validate/report/import, import logs, problem status, role blueprint) are guarded by `require_admin` (l.186): a signed-in admin user, or `X-Admin-Key` matching `ADMIN_API_KEY` (≥ 16 characters; otherwise the admin API is disabled with 503).
Session token header `X-Coding-Session-Token` (stored hashed).

## 3. Stage 1 — Resume and role match

| Topic | File | Symbol | Verified facts |
|---|---|---|---|
| Unicode clean-up | `backend/app/utils/resume.py` | `normalize_unicode` (l.74) | ligatures, invisible characters, NFC |
| Parsing | `backend/app/resume_processing/parser.py` | section/item parsing, `clean_text`, `ALLOWED_EXTENSIONS` | PDF via `pypdf`, DOCX via `python-docx`; route rejects `.txt`/`.doc` |
| Pipeline | `backend/app/resume_processing/service.py` | `ResumeProcessingService.process` (l.63) | parser → extractor → normalizer → matcher → scorer → feedback → optional AI insights |
| Extraction | `backend/app/resume_processing/extractor.py` | `TechnicalExtractor` (l.45) | deterministic, not LLM |
| Evidence | `backend/app/resume_processing/evidence.py` | `SECTION_CONFIDENCE` (l.26), `EQUIVALENT_MAX = 0.85` (l.45), `IMPLIED_MAX` 0.65, cap use l.806 | projects/experience 0.95; achievements 0.85; summary 0.82; activities/certifications 0.80; skills 0.75; education/general 0.70 |
| Normalisation | `backend/app/resume_processing/normalizer.py` | alias → canonical | catalogue `skills.aliases` |
| Matching | `backend/app/resume_processing/matcher.py` | `RoleMatcher` (l.113), `match` | matched ≥ 0.72, partial ≥ 0.55, else missing; “any N of” groups count N units |
| Scoring | `backend/app/resume_processing/scorer.py` | `DeterministicScorer` (l.137), `compute_score` (l.143), `compute` (l.147), hard-coded `WEIGHTS` | `100 × (0.60·required + 0.15·preferred + 0.25·practical)`; no-preferred roles: `0.70 required + 0.30 practical` |
| Thresholds / unused weights | `backend/data/scoring_config.json` | `matching` thresholds; `weights` block | The `weights` block (0.35/0.25/0.20/0.10/0.10) is **not used** by the scorer |
| AI insights | `backend/app/resume_processing/ai_insights.py` | `interview_hints` (l.659) | optional, grounded, async job; never alters the score |
| Integration with the interview | `backend/app/services/interview_service.py` | `start_interview` block l.84–140 | Stage 1 is the single source of truth: sets `role_match_score`, `match_score`, `resume_strength = round((project_experience + relevant_experience)/2, 1)`, matched/partial/missing skills, `question_mode`; no resume → `resume_strength`/`match_score` = None (not measured) |
| Legacy keyword matcher | `backend/app/domain/resume_match.py` | `match_resume_to_role` (l.8) | overlapped by Stage 1 results when Module 1 succeeds |

Worked example (executed): required 56.0, preferred 95.0, practical 56.0 → 33.60 + 14.25 + 14.00 = 61.85 → 61.9.
Not confirmed from source code: OCR for scanned PDFs (none implemented).

## 4. Stage 2 — Adaptive technical interview

| Topic | File | Symbol | Verified facts |
|---|---|---|---|
| Request validation | `backend/app/schemas/interview.py` | answer 10–5,000 chars; idempotency key 8–128; names 2–255 | |
| Answer submission, idempotency | `backend/app/services/interview_service.py` | `submit_answer` (l.215) | fingerprint `sha256(f"{interview_id}:{material}")`; replay returns stored result; different answer + same key → `DuplicateAnswerException`; claim committed before provider call; release on failure |
| Atomic claim | `backend/app/repositories/interview_repository.py` | `claim_pending_message` (l.357), `release_pending_message` (l.382) | |
| Question retrieval | `backend/ai_engine/services/question_bank_service.py` | `retrieve_candidates` (l.290), `bank_fallback_question` (l.463), `start_semantic_index` (l.112) | scoring: base 10; tech +40/+25/+20; skill +30/+15; topic +20/+10; difficulty +15/+5; intent +10/+5; keywords +1 (≤10); semantic ×50 if index ready |
| Question validation | `backend/app/domain/questions.py` | `validate_question` (l.76) | |
| Provider orchestration | `backend/app/providers/ai_provider.py` | `process_answer` (l.213), graph use l.36–99 | |
| Graph | `backend/ai_engine/graphs/interview_graph.py`, `interview_nodes.py`, `interview_state.py` | LangGraph `StateGraph` | generate_question / evaluate_answer / update_interview_state |
| Evaluation (LLM) | `backend/ai_engine/services/evaluation_service.py` | `EvaluationService.evaluate` (l.214) | structured output, temperature 0, 600 tokens, reference answer as unverified hint, false-claim second pass |
| Evaluation (fallback) | `backend/app/domain/evaluation.py` | `heuristic_technical_evaluation` (l.118) | `round(min(10, max(1, 7·coverage + 3·length_factor)))`, length_factor = `min(1, len/280)`; example 3/7 terms, 197 chars → 5 |
| Communication | `backend/app/domain/communication.py` | `analyze_communication` (l.39), `find_fillers` (l.26) | weights .25/.20/.20/.15/.20; linguistic indicator only |
| Adaptive difficulty | `backend/app/domain/adaptive.py` | `adapt_after_answer` (l.101), `_adjust_difficulty` (l.312), `choose_next_topic` (l.230) | ≥ 8 up, ≤ 4 down, 5–7 same; topic priorities projects 8.0 … role topics 4.0 |
| Strategy | `backend/ai_engine/services/question_controller.py` | `choose_next_strategy` (l.116), `MAX_FOLLOW_UP_DEPTH = 2` (l.18) | depth rule first, misconception second, then score bands |
| Ollama client | `backend/ai_engine/providers/ollama_client.py` | `OllamaUnavailableError`, `OllamaTimeoutError`, chat-in-flight helpers; models `qwen3:4b`, `qwen3:1.7b`, `qwen3-embedding:0.6b`; down-cooldown 15 s | Not installed on the test machine |
| Local vector index | `backend/ai_engine/services/local_vector_index.py` | — | needs Ollama embeddings |
| Frontend recovery | `frontend/src/services/activeInterview.ts`, `frontend/src/hooks/useInterview.ts` | `restoreInterview`, key `interviewmind.activeInterview`, idempotency key `${session.id}:answer:${n}` | |
| Stage 2 summary | `frontend/src/components/interview/PerformanceAnalysis.tsx` | `finalScore = mean·0.7 + consistency·0.15 + trend·0.15`; `consistency = clamp(10 − 1.5σ, 0, 10)`; `trend = clamp(5 + 2.5·(last − first), 0, 10)` | bands ≥ 8.5 / ≥ 7 / ≥ 5.5 |
| Voice / camera | `frontend/src/hooks/useSpeechToText.ts`, `useTextToSpeech.ts`, `useMediaDevices.ts`; `components/interview/CandidateCamera.tsx`, `MediaReadinessGate.tsx` | | optional; text always works |

Executed sequences: Easy+9 → Medium; Medium+8 → Hard; Hard+5 → Hard; Hard+3 → Medium. Strategies: score 9 → deeper_probe, edge_case, topic_transition; 6 → follow_up, clarification, topic_transition; 3 → fundamentals, clarification, topic_transition.

## 5. Stage 3 — Coding round

| Topic | File | Symbol | Verified facts |
|---|---|---|---|
| Round config | `backend/app/domain/coding_round.py` | `DEFAULT_CONFIG` (l.28) | 3 problems, 75 min, 30 runs per problem |
| Level and difficulty | same | `initial_level` (l.122), `next_target` (l.142) | Stage 2 score bands <4/<6.5/<8.5; years fallback; ≥0.999 and efficient → harder |
| Problem selection | same | `select_problem` (l.190) | relevance + 0.6·new topics + 2.5·weak hit; × fit × lang_fit; ×0.6 same topic; ×0.8 HumanEval/MBPP |
| Round summary | same | `build_summary` (l.253), `legacy_coding_result` (l.366) | coding_score = mean (unsubmitted 0); test success Σpassed/Σtotal; weak < 50, strong ≥ 80; complexity met ≥ 12 |
| Service | `backend/app/services/coding_round_service.py` | `run` (l.380), `submit` (l.399), `complete` (l.468) | one final submit per problem; 409 afterwards; limits 10 runs/min, 3 submits/min |
| Execution engine | `backend/app/execution/engine.py` | `execute` (l.375), `language_status` (l.245), `_probe_language` (l.146) | language offered only after real probe |
| Languages | `backend/app/execution/languages.py` | registry | python, javascript, typescript, java, cpp, sql, bash (+ mongo/stdio kinds) |
| Harness / nonce framing | `backend/app/execution/engine.py` (l.492, l.660), `harness.py` | `"@@" + secrets.token_hex(16)` per run/test | duplicate frame fails the test; max 200 tests, 2 MB output |
| Judge | `backend/app/execution/judge.py` | `deep_equal` (l.32) | modes exact / unordered / unordered_nested / float / sql_rows / text; abs_tol 1e-6, rel_tol 1e-9 |
| Sandbox | `backend/app/execution/sandbox.py`, `win_sandbox.py` | AppContainer + Job Object (Windows); rlimits + `unshare -n` (POSIX) | `sandbox.py` mentions a docker backend — **no such module exists (not implemented)** |
| Providers | `backend/app/execution/providers.py` | `local` (default), `judge0` (optional), `mock` (tests; refused in production) | |
| Scoring | `backend/app/domain/coding_scoring.py` | `EVALUATOR_VERSION = "stage3-v1"` (l.23), `reference_rank` (l.71), `analyze` (l.183), `_quality` (l.197), `evaluate` (l.230), `WEIGHTS` | 70/15/15; efficiency `max(0, 15 − 3·gap)`, floor 9.0 when all tests pass; quality 10-point scale ×1.5 |
| Frontend | `frontend/src/pages/Coding/index.tsx`, `CodingWorkspace.tsx`; `components/coding/{CodeEditor,EvaluationView,ExecutionResult,ProblemPanel,ResultsView}.tsx`; `services/codingService.ts` | Monaco loaded lazily (`monacoSetup.ts`) | |
| Dataset import | `backend/scripts/import_datasets.py` | `--apply --target local` | needed before local SQLite has 551 problems |

Executed scoring cases: 5/8 clean → 43.75 + 9.375 + 15 = 68.125 → 68.1; 8/8 → 100; 0/9 → 0 (efficiency not assessed); slow O(n²) vs O(n), all pass → 94.0; compile error → 0.
Known limitation (executed): `reference_rank("O((e + n) log(e + n))")` returns the rank of O(n).

## 6. Stage 4 — Final report and training plan

| Topic | File | Symbol | Verified facts |
|---|---|---|---|
| Stage weights and stage scores | `backend/app/domain/training_plan.py` | `STAGE_WEIGHTS` (l.19), `build_stage_scores` (l.67; normalisation l.111), `_stage`, `_avg` | resume .10, role .10, technical .30, problem solving .15, communication .10, coding .25; unmeasured excluded and weights re-normalised |
| Final assessment | `backend/app/domain/assessment.py` | `build_final_assessment` (l.8), `detect_skill_gaps` (l.166), `build_recommendations` (l.205), `compare_assessments` (l.266) | legacy simple-average `overall_assessment` still in payload |
| Training plan | `backend/app/domain/training_plan.py` | `build_training_plan` (l.130), `match_topic` (l.36), `load_topics` (l.29) | top 8 items over 4 weeks + retake week |
| AI explanation | `backend/app/domain/ai_report.py` | `build_report_input` (l.73), `sanitize` (l.103), `get_report_explainer` (l.269) | explains only; never changes scores |
| Frontend | `frontend/src/components/interview/FinalReport.tsx`, `AiReportPanel.tsx`, `PerformancePanel.tsx` | | UI shows stage-weighted overall |

Executed: real report 28.6·.10 + 63.7·.10 + 70·.30 + 60·.15 + 70·.10 + 44.8·.25 = 57.43 → 57.4; skipped-stage check (6 + 7 + 19.5 + 5) / 0.60 = 62.5.

## 7. Database

| Topic | File | Notes |
|---|---|---|
| ORM models (32 tables) | `backend/app/models/*.py` (`interview.py`, `user.py`, coding and catalogue models) | See ER diagrams in the PDF/PPTX |
| Migrations | `backend/alembic/versions/` | 001–014, no 008 file; 014 `users_and_interview_owner` not applied on Supabase (at 013) |
| Engine selection | `backend/app/core/database.py` | `DATABASE_BACKEND` supabase/sqlite; `SQLITE_FALLBACK_URL` |
| Repositories | `backend/app/repositories/interview_repository.py` | |
| Observed counts | scratch copy of the local SQLite after import; Supabase read-only REST audit (earlier) | local: 10 roles, 173 skills, 258 role_skills, 3,146 questions, 1,209 reference answers, 551 problems (201/309/41), 5,725 tests (1,073/4,652), 74 topics, 29 training topics, 36 resources, 1,020 reference solutions; Supabase: 563 problems (558 active), 2,196 active questions all unverified, embedding tables empty |

## 8. Tests

| Item | Location | Result |
|---|---|---|
| Backend | `backend/tests/` (59 files; `backend/pytest.ini`) | 1,118 passed, 35 skipped |
| Frontend | `frontend/src/pages/Coding/__tests__/CodingPage.test.tsx`, `frontend/src/services/__tests__/activeInterview.test.ts` and others | 14 passed |
| Types | `tsc -b` | clean |
| Build | Vite production build | entry chunk 346 KB; Monaco ≈ 4.3 MB lazy |

Largest files by test-function count: `test_resume_integration.py` (42), `test_resume_evidence_accuracy.py` (37), `test_adaptive_interview.py` (37), `test_execution_engine.py` (27), `test_coding_round.py` (23), `test_auth_authorization.py` (19), `test_ollama_provider.py` (17), `test_execution_providers.py` (17), `test_dataset_pipeline.py` (17).
The 35 skipped tests are conditional skips and are not claimed as passed.

## 9. Items not confirmed or not implemented

- Team, institution, supervisor: placeholders only in `project-report/build/chapters/front.md` — **Not confirmed from source code**.
- Direct Supabase PostgreSQL connection, Supabase vector search (returned 0 documents), AI scores versus human ratings and the Stage 4 training-plan data sources — not verified.

## Live AI verification (Ollama installed)

Ollama 0.40.23 installed via winget; models `qwen3:4b`, `qwen3:1.7b`, `qwen3-embedding:0.6b` pulled; `backend/.env` unchanged. Measured on a scratch database (Ryzen 5 5600H, 16 GB RAM, RTX 2050 4 GB):

| Feature | Real AI / rule-based | Result |
|---|---|---|
| Stage 1 insights | AI (qwen3:4b), grounded | 106 s; role match stays 63.7 |
| Stage 2 questions | AI + bank fallback | about 5 s |
| Stage 2 evaluation | AI, labelled fallback | strong 8, weak 3, irrelevant 0; 60-90 s |
| Stage 3 coding | rule-based, no LLM | deterministic |
| Stage 4 coach | AI explanation only | about 70 s; scores unchanged |
| Embeddings | qwen3-embedding:0.6b | 1024 dims; local index 3,146 vectors |

With low free RAM, qwen3:4b dropped to about 4.5 tok/s and one answer timed out into the keyword fallback. With Ollama unreachable, answers were scored in 0.1 s and labelled `heuristic_fallback`. Regression: backend 1,118 passed / 35 skipped, frontend 14 passed, tsc clean.
- Docker sandbox backend — referenced in a docstring, **not implemented**.
- OCR for scanned resumes — **not implemented**.
- Report download/export — **Not confirmed from source code**.
- Coding timer-expiry behaviour in the UI — **Not confirmed from source code** (a session deadline is stored).
