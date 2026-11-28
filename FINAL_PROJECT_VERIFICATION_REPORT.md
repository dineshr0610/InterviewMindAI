# Final project verification report

Date 2026-11-28 · branch `feature/data-repair` (local only; nothing pushed or merged).
Labels: PASS, FAIL, BLOCKED, NOT TESTED, PARTIAL. Details: `RESUME_AI_ANALYSIS_VERIFICATION.md`,
`SUPABASE_INTEGRATION_TEST_REPORT.md`, `FINAL_DATABASE_VERIFICATION_REPORT.md`.

## 1. What changed in this final phase

- **AI resume insights:** a new grounded local-Ollama path (`ai_insights.py`) with background jobs, polling and retry
  endpoints, and a frontend `AiInsightsPanel`. The legacy analyser was archived. `RESUME_AI_MODE` defaults to `on`.
- **Supabase recovery:**
  - single catalogue retry task with bounded backoff;
  - real database ping in `/api/health`, with separate checks;
  - connection errors return 503 `DATABASE_UNAVAILABLE`;
  - commit before response (durability fix);
  - keepalives and `pool_recycle`;
  - no silent SQLite fallback by default.
- **Database:** migrations 006/007 (skill links, provenance registry, verification CHECKs, RLS and lock-down); the importer
  link-table update fix and `--plan`; `Fine-tuning` verb aliases.
- **Tests:**
  - unit tests are isolated from any remote database: an autouse SQLite engine, and `asyncpg.connect` is blocked;
  - real-database tests are marked `supabase_integration`;
  - new: AI-insights tests (fake Ollama), recovery/backoff/health tests, and 2 synthetic resumes (AI Engineer, Database Developer).
- **Fixes found during verification:**
  - the health endpoint crashed when Ollama was down;
  - outage errors surfaced as 500 instead of 503;
  - the commit ran after the response;
  - a `Fine-tuned` false negative;
  - an asyncpg socket leak in the legacy vector store;
  - two AI grounding gaps;
  - **misconception detection regression**: the relevance ≥ 4 gate (commit 2c784f3) stopped the false-claim pass for wrong on-topic answers that the model rated irrelevant. Now an answer sharing ≥ 2 of the question's terms is checked regardless; a unit regression test was added.

## 2. Four-stage regression (real application, normal `.env`: Supabase pooler + local Ollama)

| Stage | Result | Evidence |
|---|---|---|
| 1 Resume analysis | **PASS** | Upload 709 chars; evidence score 77.0 in 0.3 s; AI insights job; real resume (Frontend) 38.9, insights in 157 s |
| 2 Interview | **PASS** | 3 LLM-evaluated answers. The canned off-topic answers score 0 as intended; a relevant answer scored 10/10 relevance in a separate run; a planted misconception was detected in an earlier run |
| 3 Coding | **PASS** | two_sum, 6/6 tests in the `windows_job_object` sandbox, hidden tests not returned to the client |
| 4 Report | **PASS** | overall 50.3, stage scores, 5-week plan, 7 focus areas |
| Persistence | **PASS** | interview `COMPLETED` in Supabase with resume match, final assessment, coding result, 4 messages, 1 code submission |

## 3. Test results (actual)

| Suite | Command | Result | Type |
|---|---|---|---|
| Backend unit | `cd backend && python -m pytest -q` | **405 passed, 13 skipped**, 0 failed | mocked AI, local SQLite, no network DB |
| Skips | — | 8 Supabase (opt-in) + 5 Ollama (opt-in) | run separately below |
| Supabase integration | `SUPABASE_INTEGRATION=1 python -m pytest tests/test_supabase_integration.py` | **8 passed** | real Supabase |
| Ollama integration | `RUN_OLLAMA_INTEGRATION=1 RUN_OLLAMA_EXTENDED=1 python -m pytest tests/integration/test_ollama_smoke.py` | first run **4 passed, 1 FAILED** (`test_short_evaluation_detects_misconception`: a regression from commit 2c784f3's relevance gate); after the fix **5 passed** | real qwen3:4b |
| Resume benchmark | `python scripts/evaluate_resume_analysis.py` | 20 cases: recall 1.000, precision 1.000, 0 false positives, role checks 20/21 | synthetic |
| Question bank | `python scripts/validate_question_bank.py` | exit 0 | data |
| Import | `import_datasets.py` dry run, `--plan`, `--apply`, `--plan`, `--verify` (Supabase and local) | 2 planned changes applied; re-plan 0; verify OK | real DB |
| Frontend | `npx tsc -b`; `npx vite build` | exit 0; built | — |
| Browser | in-app browser, test frontend :3001 → backend :8001 | ready / failed / retry / off states verified | real UI |
| Fault injection | `scripts/tcp_fault_proxy.py` | startup and mid-run outages recovered without restart | real DB via proxy |

Synthetic data: 20 fictional resumes, a fictional PDF, and the edge-case documents in tests.
Real data: your resume (one run, counts only reported), the real Supabase dataset and real Ollama.

## 4. Status summary

| Item | Status |
|---|---|
| Resume insights implemented and verified | **PASS** (quality judged on 4 resumes; see limitations) |
| Supabase connectivity | **PASS**: pooler and direct host |
| Supabase import, idempotency, integrity | **PASS** |
| Remote DB no longer reachable from unit tests | **PASS** |
| Four stages regression | **PASS** |
| Ten-role dataset quality | **PARTIAL**: 0 human-verified answers, 754 near-duplicates and 696 legacy records pending review, training gaps per role |

## 5. Remaining limitations

- On the 4 GB GPU, AI insights (1.5–3 min) and interview generation share one GPU, so an interview started during insights waits (~110 s).
- AI insight jobs are in memory and are lost on backend restart.
- Role separation: 1 synthetic case (`alternative_names`) misses the 15-point margin, although the correct role ranks first.
- Dataset quality gaps listed in `ROLE_DATASET_COVERAGE_REPORT.md`.
- Raw resume text is retained per interview.

## 6. Manual actions for you

1. **Revert `backend/.env.example`** (`git checkout -- backend/.env.example`). Your uncommitted edit put real credentials
   into this tracked file. It was not committed. Consider rotating the Supabase secret key and DB password.
2. **Restart your backend on port 8000** (and the frontend on 3000) so they run the new code.
3. Optional: decide on a resume-text retention policy, and review the `dataset_review_queue` items.
4. `algorithm.txt` and the `RESUME/` / `meadia/` PDFs were left untouched and uncommitted.
