# Architecture

InterviewMind AI is a four-stage interview-preparation platform: a FastAPI backend (`backend/`), a React + Vite + TypeScript
frontend (`frontend/`), Supabase PostgreSQL (see `docs/DATABASE.md`) and **local Ollama** models for all AI work.
There are no cloud AI providers or keys.

```
React (Vite) ──HTTP──► FastAPI (backend/main.py)
                         ├─ api/routes ─► services/interview_service.py ─► repositories (SQLAlchemy async) ─► Supabase
                         ├─ resume_processing/ (Stage 1)        domain/ (coding, assessment, training plan, AI report)
                         ├─ data/catalog.py (catalogue loaded from the DB at startup)
                         └─ ai_engine/ ─► providers/ollama_client.py ─HTTP─► Ollama 127.0.0.1:11434
```

## The four stages

| Stage | Deterministic (source of truth) | AI (local Ollama), explains only |
|---|---|---|
| **1. Resume analysis and role match** | PDF/DOCX extraction, section detection, skill evidence (explicit / equivalent / implied, with phrase, section, confidence, reason), scoring rules v2, gaps | Background **AI insights**: assessment, role fit, project insights, improvements, interview prep (`resume_processing/ai_insights.py`) |
| **2. Technical interview** | Question selection from the bank (role, difficulty, intent, semantic index), adaptive difficulty, bounded follow-ups, duplicate prevention | Question wording; answer **evaluation** (JSON-schema scores, feedback, misconceptions plus a second false-claim pass); labelled heuristic fallback when the model fails |
| **3. Coding assessment** | Role-specific problem, sandboxed execution against example and hidden tests, deterministic score, static complexity estimate | **None.** AI cannot affect test results |
| **4. Final report** | Stage scores (unmeasured stages are "not measured", never 0), skill gaps, misconceptions, prioritised training plan with resources mapped through `training_topic_skills` | Background **report explanation** (summary, priorities with first steps, study tips) that never changes the report (`domain/ai_report.py`) |

### Stage 1 scoring rules v2.1 (`resume_processing/scorer.py`, `evidence.py`)

- **Role match = 60 % required skills + 15 % preferred skills + 25 % practical evidence.**
- Each required unit earns the confidence of its best evidence:
  - project or work use: 0.95;
  - summary: 0.82;
  - skills list: 0.75;
  - equivalent technology: up to 0.85;
  - implied: up to 0.65.
- "Any N of" groups (for example one frontend framework) count as N units. Preferred-only evidence can never exceed 15.
- **Practical evidence** counts only required units shown in Projects or Work Experience. Resume completeness is shown separately.
- Repeated mentions add nothing, and nothing is curved: about 50–60 already means most must-haves are evidenced.
- Ambiguous terms (Go, R, C, TS, "react" the verb, "Go-to person") are matched case-sensitively with context checks.
- `.js` suffixes do not count as JavaScript evidence on their own (Vue.js).
- Named technologies never match plurals ("10 nodes" is not Node.js); bare "node", "express" and "rest" need the
  technology spelling or context; "Go-based" is Go, "go-to" is not; a capital "C" needs a programming context.
- Job titles (employment lines, the headline under the name) are never evidence; they describe a title, not work.
- Each match has an `evidence_class`: **direct** (named), **equivalent** (a reviewed specific instance, e.g.
  PostgreSQL for SQL; every mapping has a recorded reason in `MAPPING_REASONS`), **partial** (related work only),
  **listed_only** (Skills section only). `counts_as_practical` is true only for Projects/Work Experience.
  `match_confidence` (is the phrase this skill?) is kept separate from `confidence` (evidence credit by section).
- Project experience + work experience in the breakdown split the practical-evidence credit, so they add up to it.

### Coding sandbox (`domain/code_sandbox.py`)

- A separate interpreter with a scrubbed environment.
- Limits: a Windows Job Object or POSIX rlimits for memory, time and processes.
- An audit hook blocks sockets, subprocesses and file writes.
- Judging happens outside the sandbox. Hidden tests and reference solutions are never sent to the client.

This is layered process isolation, not a VM; it supports Python only. For untrusted multi-user hosting, use a container
or judge service and set `CODE_EXECUTION_ENABLED=false`.

## AI engine

**One client.** Every chat and embedding call goes through `get_ollama_client()` (`ai_engine/providers/ollama_client.py`):
question generation (via the thin `ai_engine/models/llm.py` wrapper), evaluation, resume insights, the report
explanation, embeddings, duplicate detection and vector search.

The client provides:
- one shared HTTP connection pool;
- connect and request timeouts;
- bounded retries for transport and 5xx errors (timeouts are not retried);
- JSON-schema structured output with Pydantic validation;
- `<think>` stripping;
- an embedding dimension guard;
- warnings when the context window fills or output stops at its token limit (sizes only, never content);
- `health()`.

All `OLLAMA_*` settings are read in one place, `OllamaConfig.from_env()`.

**Background queue.** Long generations (resume insights, report explanations) run one at a time on a single worker
(`ai_engine/providers/ai_queue.py`). Jobs are deduplicated by content, cached in memory, and retried only on request.
The client polls `GET …/ai-insights/{job_id}` and `GET …/ai-explanation/{job_id}`. Jobs are lost on restart and regenerated on demand.

**Fallbacks.**
- The primary model is used first.
- The fallback model is tried once on timeout, invalid JSON, or a load or memory error.
- If Ollama is unreachable, the job fails with a clear message.
- The evidence-based results and computed scores are always shown; AI output is never fabricated.

**Interview questions** share one time budget (`AI_QUESTION_BUDGET_SECONDS`, default 25 s) with no slower fallback
model; when it is spent, or when a background generation (resume insights) holds the GPU, the question comes from the
role's bank immediately. Measured: interview start took 122 s before and 2.5 s after, while insights were generating.
The semantic index build pauses between batches while any chat generation runs.

**Grounding (insights and report).** These are removed:
- items naming technologies absent from the resume or report and the role requirements (catalogue vocabulary plus common extra technologies);
- unknown projects;
- "quoted" bullets that are not resume text;
- sentences restating scores;
- numbers not in the resume ("5+ years" when it says 6), missing skills described as present or "listed",
  listed/summary-only technologies presented as demonstrated strengths, broad over-claims at partial coverage,
  a preferred skill called "required", project technologies not named in that project.

The prompt marks each evidenced skill with its class and whether it was shown in use; `grounding.reasons` counts
removals by rule.

The panels show how many items were dropped and label all content "AI-generated".

### Models and configuration (RTX 2050 4 GB, Ryzen 5 5600H, 16 GB RAM)

| Role | Model | Notes |
|---|---|---|
| Chat | `qwen3:4b` (Q4_K_M) | Thinking disabled (`OLLAMA_THINK=false`, verified: no thinking output) |
| Fallback | `qwen3:1.7b` | Same family and prompts |
| Embeddings | `qwen3-embedding:0.6b` (1024-d) | Runs on the CPU (`OLLAMA_EMBEDDING_NUM_GPU=0`) so the chat model keeps the GPU |

Recommended `backend/.env` values:
- `OLLAMA_NUM_CTX=4096`
- `OLLAMA_REQUEST_TIMEOUT_SECONDS=120`
- `OLLAMA_MAX_RETRIES=2`
- `OLLAMA_KEEP_ALIVE=30m`
- `AI_WARMUP_ON_STARTUP=false`
- `RESUME_AI_MODE=on` (`off` disables the AI jobs)

Keep `num_ctx` fixed: Ollama reloads the model when it changes. Larger models (`qwen3:8b`, gemma 4B+) spill heavily onto
the CPU on 4 GB; on a GPU with 8 GB or more, set `OLLAMA_CHAT_MODEL=qwen3:8b`.

### Measured performance (2026-11-28, Ollama's own timings)

| Configuration | Model memory | On GPU | Generation |
|---|---|---|---|
| ctx 8192, idle CPU | 4.15 GB | 55 % | ~14 tokens/s |
| ctx 8192, busy CPU | 4.15 GB | 55 % | ~9.5 tokens/s |
| **ctx 4096, idle CPU** | 3.53 GB | 66 % | **~20 tokens/s** (cold load 8.5 s) |

Typical times at 4096:

| Task | Time |
|---|---|
| Question | ~3 s |
| Answer evaluation | ~20 s |
| Resume insights | 1–2.5 min (2026-11-29, cold, synthetic backend resume: 96.9 s → 88.7 s after the v2 prompt; 924 → 829 output tokens at ~11 tokens/s) |
| Report explanation | 10–30 s |

The largest real prompt plus output is about 2.6k tokens, which is why 4096 is enough. `qwen3:4b` does not fit fully
on 4 GB. Forcing more layers was benchmarked on 2026-11-29 (num_gpu 30, 33, 37: 8.6–10.0 tokens/s vs 9.1 automatic), so the
automatic split is kept.

### Semantic question index (`ai_engine/services/local_vector_index.py`)

- Embeds the 3,146 bank questions on the CPU: 13 min idle, up to about 30 min under load.
- Checkpointed every 256 questions, so a restart resumes rather than starting over.
- Embedding batches of 32 keep each request well under the timeout.
- The finished cache (`backend/data/cache/embeddings/*.npz`, gitignored, keyed by model, dimensions and catalogue
  fingerprint) loads in about 1 s.
- Until the index is ready, retrieval ranks by keywords only.
- Supabase pgvector retrieval is opt-in (`PGVECTOR_ENABLED=false` by default). A missing RPC (404) or column
  disables it until restart instead of retrying every 5 minutes. Proposed fix (not applied): run
  `alembic/pgvector_ollama_migration.sql` on the project, backfill with `scripts/backfill_ollama_embeddings.py`, then
  set `PGVECTOR_ENABLED=true`.
- Supabase pgvector retrieval exists (`ai_engine/vectorstores/supabase_store.py`, migration SQL
  `alembic/pgvector_ollama_migration.sql`, backfill `scripts/backfill_ollama_embeddings.py`) but is not enabled on the
  live project; a circuit breaker keeps it from slowing requests.

### Deployment note

Hosted backends (Render) have no GPU. Run Ollama on a GPU machine and point `OLLAMA_BASE_URL` at it over a **private**
network. Never expose port 11434: it has no authentication. Without Ollama the app still runs with labelled fallbacks.

## Known limitations

- Local inference shares one 4 GB GPU. An interview started while resume insights run waits for the GPU (about 100 s observed),
  and a busy CPU slows generation by about a third.
- AI output quality has been checked on a handful of real and synthetic resumes; grounding removes invented technologies
  and projects, but not every subtle overstatement.
- Image-only (scanned) PDFs yield no text (no OCR). Knowledge concepts that resumes rarely state (Event Loop, Promises)
  appear as gaps unless written.
- No authentication: the app is designed for local single-user use.
