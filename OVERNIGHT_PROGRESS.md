# Overnight progress: InterviewMind AI

Branch `feature/ollama-migration` (local commits only; **nothing pushed**). Four-stage workflow preserved:
Stage 1 Resume & Role Match → Stage 2 Technical Interview → Stage 3 Coding Test → Stage 4 Final Result & Training Plan.

## Status

| # | Task | Status | Evidence |
|---|---|---|---|
| A | Re-audit repo and git state | Done | Section "Bugs found" |
| B | Backend/AI fixes | Done | Commits listed below; 366 backend tests |
| C | Stage 3 coding: dataset, role ids, references, hidden tests, sandbox, UI | Done | `tests/test_coding_dataset.py` (36), mocked e2e, live run |
| D | Stage 4: stage scores, gaps, plan, report (backend + UI) | Done | `tests/test_evaluation_pipeline.py`, mocked e2e |
| E | Frontend integration across 4 stages | Done | `npx tsc -b` and `vite build` pass; StageProgress, CodingTest and FinalReport components |
| F | Dataset audit | Done | `DATASET_AUDIT.md`, `backend/data/dataset_audit.json` |
| G | run.bat / stop.bat / check.bat | Done, tested on this machine | Section "Launchers" |
| H | Tests: unit, API, sandbox, mocked e2e, real-model smoke, live e2e | See "Test results" | |

## Bugs found and fixed this session

| Area | Bug | Fix |
|---|---|---|
| Stage 3 | Coding problems used 6 non-existent role ids; 5 of 10 roles got another role's problem, which submission then rejected, so Stage 3 was **unusable** for Java/Python/AI/Database/DevOps | Curated dataset with every role covered; selection never crosses roles |
| Stage 3 | "Sandbox" inherited secrets (`.env` vars), allowed file/network/process access, and the child judged its own results (forgeable via stdout) | `app/domain/code_sandbox.py`: isolated interpreter, scrubbed env, Windows Job Object (memory, 1 process, kill-on-close) / POSIX rlimits, audit hook, parent-side judging with a nonce |
| Stage 3 | No hidden tests or reference solutions; complexity guessed from keywords | 16 problems, 28 examples + 54 hidden tests, all verified against references; AST-based estimates labelled as estimates |
| Stage 3 | No frontend at all | `CodingTest.tsx` (editor, run, per-test results, hidden tests not revealed) |
| Stage 4 | No per-stage scores or training plan; frontend never showed the final assessment | `training_plan.py` (unmeasured = null), `FinalReport.tsx`, link-checked resource dataset |
| Stage 1 | Catalogue ids with underscores (`machine_learning_engineer`, `full_stack_developer`, `ai_engineer`, `data_analyst`) did not resolve; `"ui"` matched inside other words | Separator normalisation, whole-word checks |
| Stage 1 | A strong backend resume scored 23/100: substring matching (`ml`⊂`html`, `rag`⊂`storage`), a duplicate dict key discarding evidence, no implied evidence (Kafka→Message Queues), every alternative language/framework counted as required | Word-boundary matching, merged key, implied-evidence associations, alternative groups. Same-role samples now 30–46, mismatched pairs 1–6 |
| Stage 1 | Upload buffered the whole file before the size check; `.doc` accepted but unparseable | Bounded read; `.doc` rejected |
| Stage 1 | Synchronous AI resume analysis (~6k-token prompt at ~2.6 tok/s) always exceeded its timeout; client and analyzer retries could block a request for ~18 min | Background mode: deterministic result immediate, AI analysis cached when ready; timeouts never retried |
| AI | `localhost` resolves to `::1` first on Windows; a refused IPv6 connect costs about 2 s per new connection to Ollama | Ollama URL normalised to `127.0.0.1` |
| AI | Embedding model held 1.2 GB of VRAM, pushing the LLM further onto the CPU | `OLLAMA_EMBEDDING_NUM_GPU=0` |
| Frontend | API timeout 120 s shorter than a local-LLM turn | 360 s |
| Datasets | V3 bank has no expected answers | 1,209 linked by exact text (sidecar, unverified), used as clearly-marked evaluator hints |

## Local inference measurements (benchmarking closed)

Hardware: RTX 2050 4 GB, Ryzen 5 5600H, 16 GB RAM; Ollama 0.40.18; `qwen3:4b`, `think: false`, `num_ctx` 8192.

| Measurement | Result |
|---|---|
| `qwen3:4b` placement | 4.2 GB, 55% GPU / 45% CPU |
| Generation, short prompt (warm) | 4.1–5.1 tok/s |
| Generation, ~6k-token resume prompt | ~2.6 tok/s |
| Prompt evaluation | 66–78 tok/s |
| Schema vs prompt-only JSON (100-token cap, same prompt, warm, 2 runs each) | schema: 79 tokens in 19.5 s, valid. Prompt-only: hit the 100-token cap, 21.7–24.9 s, **invalid** |
| `qwen3:1.7b` (100% GPU) | 4.8 tok/s, no faster |
| Embeddings, warm query | 0.054 s on CPU vs 0.075 s on GPU |
| Local semantic index build | 154 s once (3,146 vectors), then cached; 42 ms per query |
| Ollama connect via `localhost` vs `127.0.0.1` | 3.3 s vs 0.78 s (new connection) |

Configuration chosen: schema-constrained output with Pydantic validation; CPU embeddings; fixed `num_ctx`; per-task token caps (question 160, evaluation 450, resume 900); one LLM question candidate per turn; background resume analysis; no retry on timeouts.

## Launchers (tested on this machine, 2026-11-28)

- `check.bat`: 0 failures, 1 warning (stale `GEMINI_*` lines in `backend\.env`).
- `run.bat`: started backend and frontend in separate windows, health OK (`database=sqlite_fallback ai=ok`). A second `run.bat` refused to start duplicates.
- `stop.bat`: first version failed on Windows PowerShell 5.1 JSON arrays; fixed, re-tested, stopped exactly the two recorded process trees and released ports 8000/3000.

## Test results

- Backend (mocked AI): **367 passed, 5 skipped** (the 5 are opt-in real-model tests).
- Includes the coding sandbox containment tests (file read, env secrets, subprocess, `os.system`, sockets, `ctypes`, forged stdout, infinite loop, memory bomb: all blocked) and the **mocked four-stage e2e through the real API and a real SQLite database**.
- Frontend: `npx tsc -b` passes; `vite build` passes.
- Dataset validation: `validate_question_bank.py` 0 errors; `test_coding_dataset.py` verifies all 16 references; `test_evaluation_dataset.py` passes.
- Real-model smoke tests (`RUN_OLLAMA_INTEGRATION=1`, results in `backend/data/smoke_results.json`): **3 passed** (2 extended tests skipped by design)
  - Embeddings (CPU): 1024-d, batch of 3 in 0.38 s, query 0.20 s; related 0.948 vs unrelated 0.433.
  - Question generation: 7.9 s, 24 tokens, 4.16 tok/s, `think: false`.
  - Evaluation of a wrong answer ("B-trees hash keys"): score 0, misconception reported, 64 s. The first run failed: the model put the error in `missing_concepts`. Fixed with a gated second "false claims" pass (only when correctness ≤ 3 and the answer is on-topic; a standalone pass also flagged a correct answer, so it is never run ungated).
- **Live end-to-end on the launched app** (`scripts/e2e_interview_smoke.py`, real Ollama, SQLite fallback DB): exit 0.
  - Run 1 (`RESUME_AI_MODE=background`): the background resume analysis held the model for 5 min 30 s; question generation and the evaluation queued, hit 180 s and used the labelled fallbacks. This led to the default `RESUME_AI_MODE=off`.
  - Run 2 (`off`): Stage 1 0.1 s (score 47.6); first question 21.8 s; 3 answer turns at 82 s, 69 s and 84 s, **all evaluated by the LLM** (`sources={'llm': 3}`); questions grounded in the resume; difficulty adapted Medium to Easy. Stage 3: two_sum 6/6 tests, sandbox `windows_job_object`. Stage 4: overall 45.9 with all 6 stage scores and a 5-week plan.
  - The canned answers did not answer the generated questions, so they correctly scored 0 (the evaluator does not rubber-stamp).

## Remaining limitations

- Local inference speed: about 70-85 s per interview turn (evaluation plus next question) on the RTX 2050. Stage 1 AI enrichment is off by default on this GPU (`RESUME_AI_MODE`); enable `background` on 8 GB+ GPUs.
- The second misconception pass adds about 10 s, and only for clearly wrong on-topic answers.
- The Windows sandbox is defence in depth, not a VM; no network namespace (sockets blocked by audit hook only). Python only.
- Supabase project in `.env` is unreachable (DNS does not resolve); pgvector paths are tested with mocks only. The app runs on the SQLite fallback.
- `role_requirements.json` covers 2 of 10 roles; 122 near-duplicate question pairs; reference answers unverified (see `DATASET_AUDIT.md`).
- No authentication (local single-user app).
