# Resume AI analysis verification

Date 2026-11-28 · branch `feature/data-repair` · local Ollama only (no cloud AI).
Labels: PASS, FAIL, BLOCKED, NOT TESTED, PARTIAL.

## 1. Root cause of the missing AI analysis

1. `RESUME_AI_MODE=off` was the code default and was also set explicitly in `backend/.env`. (When checked mid-task, your
   `.env` already said `on`, but the backend running on port 8000 had been started while it was still `off`, so it kept
   showing the banner. **Restart that backend to pick up the new code.**)
2. The legacy analyser (`ai_analyzer.py`) was a poor fit even when switched on. It sent a ~6k-token prompt that re-scored
   requirements the deterministic analyser already scores, it took ~5 min on the 4 GB GPU, and its output had no overall
   assessment, project insights, improvement advice or interview preparation.
3. The frontend showed a permanent "AI notes are turned off" banner and had no loading, failed or retry state.

## 2. What was changed

| Area | Change |
|---|---|
| New AI path | `backend/app/resume_processing/ai_insights.py`: compact prompt (~1k tokens). It contains the role requirements (from the active catalogue database), the deterministic evidence, and a contact-free resume extract. The output has a JSON schema (sections A–E) with all fields required. Grounding then removes items naming technologies absent from both the resume and the role, unknown projects, bullets that are not verbatim resume text, and score restatements. |
| Jobs | One worker thread (one model, one generation at a time). Identical requests are deduplicated. Results are cached for 6 h in memory. Retry is explicit and applies only to failed jobs. |
| Models | Primary `OLLAMA_CHAT_MODEL` (qwen3:4b). The fallback `OLLAMA_FALLBACK_CHAT_MODEL` (qwen3:1.7b) is used once on timeout, invalid JSON or load error. No fallback when Ollama is unreachable. Ollama configuration is unchanged. |
| Limits | `RESUME_AI_MAX_TOKENS` 1400 (raised from 1100 after a real run used 1080). `RESUME_AI_TIMEOUT_SECONDS` from `.env` (600). Shared `OLLAMA_NUM_CTX`, so the model is never reloaded. |
| API | `/resume/analyze` returns immediately with `ai_analysis_status` (pending/ready/failed/disabled), `ai_job_id`, `ai_model`, `ai_error` and `ai_mode`. New `GET /api/interview/resume/ai-insights/{job_id}` and `POST …/retry`. A 500 no longer leaks the exception text. |
| One analyser | The legacy `ai_analyzer.py` and its 3 test files were moved to `archive/obsolete_code` (git mv). Interview start, question context and the final assessment read AI hints through `interview_hints()`. The deterministic score is never changed by AI. |
| Frontend | New `AiInsightsPanel.tsx` with loading/queued, ready (model, duration, "AI-generated · not evidence", count of removed ungrounded items), failed with Retry, and disabled states. It polls every 4 s while pending. The legacy "AI MATCH" score column was removed. |
| Default | `RESUME_AI_MODE` defaults to `on`. `off` is supported. |

## 3. Real Ollama runs (actual measurements)

Installed models: qwen3:4b (Q4_K_M, ~2.3 GB VRAM), qwen3:1.7b, and qwen3-embedding:0.6b (CPU). GPU: RTX 2050, 4 GB.

| Run | Data | Model | Time | Tokens (prompt/output) | Result |
|---|---|---|---|---|---|
| Fictional `strong_backend`, Backend Developer | synthetic | qwen3:4b | 87–130 s | 937 / ~790 | All sections populated; project "Ledger Service" analysed; 1 item dropped |
| Fictional `unrelated_chef`, Backend Developer | synthetic | qwen3:4b | 65 s | 508 / 650 | Says plainly the resume does not match; no invented skills. The one false "claimed" item led to a grounding fix |
| **Your resume** (`meadia/Dinesh_Resume.pdf`), Frontend Developer, through the real API | **real** | qwen3:4b | 156.8 s | 1141 / 1080 | Every section populated; 2 project insights (both real projects); 1 dropped; the repeat request reused the job |
| Browser run (in-app browser, synthetic PDF) | synthetic | qwen3:4b | 119.2 s | 937 / 823 | Panel went from queued to ready by itself |
| `tests/integration/test_ollama_smoke.py::test_extended_resume_analysis` | synthetic | qwen3:4b | 94.5 s | — | PASS |

Grounding problems found with real output and fixed:
- "Uses Rust daily" survived, because Rust is not in the role catalogue. A list of common technologies was added.
- "Claimed but not demonstrated" listed skills that were demonstrated. It now uses the deterministic project and work evidence.
- The model restated the match score. Score sentences are now removed.
- Quoted bullets came back with a `vague_bullets:` prefix. This is stripped.

AI output quality is judged on 4 resumes only (3 synthetic, 1 real). **No accuracy claim is made beyond these runs.**

## 4. Frontend verification (in-app browser, test frontend on :3001 against the backend on :8001)

| State | Result |
|---|---|
| Upload, then evidence results immediately, AI section "Queued / writing", polling | PASS |
| Ready: sections A–E, model `qwen3:4b (local Ollama) · 119.2s`, "AI-generated · not evidence" label | PASS |
| Ollama unreachable: clear message, evidence analysis unaffected, header "AI insights failed" | PASS |
| Retry: pending, then failed again (Ollama still down); no duplicate job | PASS |
| `RESUME_AI_MODE=off`: clear "turned off" message with how to enable it; no AI call | PASS |

## 5. Synthetic resume benchmark (`python scripts/evaluate_resume_analysis.py`)

20 fictional labelled resumes, each scored against all 10 roles. AI Engineer and Database Developer cases were added in
this task, so every role now has a resume that should rank it first.

| Metric | Result |
|---|---|
| Recall of labelled skills | **1.000** (one real false negative, "Fine-tuned", fixed with verb-form aliases) |
| Precision of confirmed skills | **1.000**; 0 confirmed false positives; 0 implied-as-confirmed |
| Role checks | **20/21**. Still failing: `alternative_names` (correct role first, but only 12.3 points ahead; the threshold is 15) |
| New cases | AI Engineer 63.5 vs ML Engineer 32.4; Database Developer 53.3 vs Full Stack 12.9 |

Edge cases are covered by unit tests: corrupt PDF, empty PDF, image-only PDF, DOCX with tables, upload of `.doc` and
oversize files, ambiguous terms (Go/R/C), equivalent names, missing sections, projects-only fresher, unrelated resume,
weak resume.

## 6. Supabase connection and recovery

| Test | Result |
|---|---|
| Startup with the database down (fault proxy): health `degraded`, `database: unreachable`, analyse returns 503 `DATASET_UNAVAILABLE` | PASS |
| Connectivity restored: catalogue recovered after 1 retry (~6 s), **no restart** | PASS |
| Outage mid-run: interview start returns 503 `DATABASE_UNAVAILABLE` (was 500; fixed) | PASS |
| Restored: interview start 201, no restart | PASS |
| Commit before response (was after the response with FastAPI 0.141) | Fixed; no "response already started" errors |
| Two 5-minute idle gaps on the direct host (keepalives) | PASS |
| Retry policy | One task; 5, 10, 20 … 300 s with ±10 % jitter; tested |
| Health | Separate `database` (real `SELECT 1`), `dataset`, `ai_provider` and `resume_ai` checks; no crash when Ollama is down (bug fixed) |
| `DB_FALLBACK_TO_SQLITE` | Now defaults to **false**: no silent switch to SQLite |

## 7. Performance

- The evidence analysis takes 0.2–0.6 s. AI insights take 1.5–3 min per resume on the RTX 2050.
- **GPU contention:** starting an interview while AI insights run makes the first question wait (116 s and 110 s observed),
  because the 4 GB GPU runs one generation at a time. This is the main remaining UX cost.

## 8. Tests executed

| Suite | Command | Result |
|---|---|---|
| Backend unit (mocked AI, local SQLite, no network DB) | `python -m pytest -q` | **405 passed, 13 skipped** (skips = opt-in real-service tests) |
| AI insights unit (fake Ollama) | `pytest tests/test_ai_insights.py` | 9 passed (part of the above) |
| Real Ollama | `RUN_OLLAMA_INTEGRATION=1 RUN_OLLAMA_EXTENDED=1 pytest tests/integration/test_ollama_smoke.py` | **5 passed** (after fixing a misconception-detection regression; the first run had 1 failure) |
| Real Supabase | `SUPABASE_INTEGRATION=1 pytest tests/test_supabase_integration.py` | **8 passed** |
| Frontend | `npx tsc -b`, `npx vite build` | exit 0, built |

## 9. Limitations

- Jobs live in memory: a backend restart loses unfinished and cached insights (they are regenerated on request).
- GPU contention with interview generation (see §7).
- AI quality is checked on 4 resumes; grounding catches invented technologies and projects, not every subtle overstatement.
- Raw `resume_text` is still stored per interview (see `DATABASE_SECURITY_REPORT.md`).
