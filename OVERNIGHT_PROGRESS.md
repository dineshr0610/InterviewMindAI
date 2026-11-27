# Overnight progress: InterviewMind AI

Branch: `feature/ollama-migration` (local only; nothing pushed).
Workflow preserved: Stage 1 Resume & Role Match → Stage 2 Technical Interview → Stage 3 Coding Test → Stage 4 Final Result & Training Plan.

## Status

| # | Task | Status |
|---|---|---|
| A | Re-audit repo and git state | Done |
| B | Fix prioritized backend/AI issues | Done (see Fixes) |
| C | Stage 3 coding: dataset, role mapping, references, hidden tests, sandbox | Backend done; frontend in progress |
| D | Stage 4: stage scores, skill gaps, training plan, final report | Backend done; frontend in progress |
| E | Frontend integration across 4 stages | In progress |
| F | Dataset audit report | Pending |
| G | run.bat / stop.bat / check.bat | Pending |
| H | Full test suite + smoke + e2e | Pending (unit suite green so far) |

## Local inference: final measurements (benchmarking closed)

Hardware: RTX 2050 4 GB, Ryzen 5 5600H, 16 GB RAM. Ollama 0.40.18.

| Measurement | Result |
|---|---|
| `qwen3:4b` placement at num_ctx 8192 | 4.2 GB, **55% GPU / 45% CPU** (display uses part of the 4 GB) |
| `qwen3:4b` placement at num_ctx 4096 | 3.5 GB, 66% GPU; speed unchanged (4.7 tok/s), so 8192 kept |
| Generation speed, warm | **4.1–5.1 tok/s** |
| Prompt evaluation | 66–78 tok/s (0.25–0.3 s for short prompts) |
| `qwen3:1.7b` (100% GPU) | 4.8 tok/s, not faster, so `qwen3:4b` kept for quality |
| Embeddings on GPU vs CPU | warm query 0.075 s vs 0.054 s; cold batch of 8: 0.7 s vs 2.7 s |
| Schema-constrained vs prompt-only JSON (warm, 100-token cap, same prompt, run twice each) | schema: 4.1 tok/s, 79 tokens, 19.5 s, **valid**. Prompt-only: 4.1–4.7 tok/s, hit the 100-token cap, 21.7–24.9 s, **invalid JSON** |
| Local semantic index build (3,146 questions, GPU embeddings) | 154 s once, then cached; 42 ms per query |

**Decisions**
- Keep JSON-schema structured output and Pydantic validation (plus one corrective retry). The schema is not the bottleneck and it produces shorter, valid output.
- Embeddings run on the **CPU** (`OLLAMA_EMBEDDING_NUM_GPU=0`) so the chat model keeps the GPU. Query latency is unchanged.
- `think: false` (supported by Ollama 0.40.18 and qwen3). Thinking at ~5 tok/s would add minutes per answer.
- Fixed `num_ctx=8192` for every call, including warm-up, so models are never reloaded.
- Output caps: question 160, evaluation 450, resume analysis 1200 tokens.
- At most **1 LLM question candidate per turn** (`AI_MAX_LLM_QUESTION_CANDIDATES`); bank candidates still compete.
- Timeouts: evaluation 150 s, Ollama request 180 s.
- Expected latency: question ~10–40 s; evaluation ~30–90 s; resume analysis ~1–4 min, run once per resume and cached.

## Fixes so far (this session)

1. Stage 3 broken for 5/10 roles: problems were tagged with non-existent role ids, so submissions were rejected. Fixed with a curated dataset of 16 problems covering every role.
2. The coding "sandbox" inherited secrets, allowed file/network/process access, and let candidates forge results via stdout. Replaced with a layered sandbox; the parent judges results and hidden tests stay server-side.
3. No hidden tests or reference solutions existed. Added both; all references verified against every test.
4. Stage 4 had no stage scores or training plan. Added `stage_scores` (unmeasured stages are null, never placeholders) and an evidence-linked 4-week plan using link-checked official resources.
5. Upload read the whole file before the size check, and accepted `.doc`, which can't be parsed. Fixed.
6. A real-model evaluation took more than 120 s and timed out. Fixed with token caps, CPU embeddings and the candidate budget.

## Test results (latest)

- Backend: **354 passed, 5 skipped** (the 5 are opt-in real-model tests), 2026-11-28.
- Coding sandbox containment: file read, env secrets, subprocess, os.system, sockets, ctypes, forged stdout, infinite loop and memory bomb are all blocked (included above).

## Next

Stage 3/4 frontend → dataset report → launchers → smoke + e2e → docs.
