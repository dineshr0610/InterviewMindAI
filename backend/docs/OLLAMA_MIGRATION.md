# Gemini → Ollama migration

This records the move from the Google Gemini API (with an API-key pool) to locally hosted Ollama models.

## What changed

| Area | Before | After |
|---|---|---|
| Chat LLM | `langchain_google_genai.ChatGoogleGenerativeAI` behind `GeminiKeyPool` (`ai_engine/key_pool.py`) | `ai_engine/models/llm.py` → `OllamaChatModel` (LangChain `Runnable`) → `ai_engine/providers/ollama_client.py` |
| Embeddings | `gemini-embedding-2`, 1536-d, via `google.genai` and a raw REST batch call with the key in the URL | `qwen3-embedding:0.6b`, 1024-d, via Ollama `/api/embed` |
| Failure when AI unavailable | `FallbackLLM` returned the text "Please configure GEMINI_API_KEYS…" as if it were model output; chains had hard-coded 8/10 and 5/10 evaluations | Typed `AIProviderError`s. Callers degrade explicitly and label the result (`evaluation_source = "heuristic_fallback"`) |
| Structured output | Prompt-only "return JSON" | Ollama JSON-schema `format` + Pydantic validation (one corrective retry) |
| Offline retrieval | Keyword ranking only | Keyword ranking + local semantic index over the canonical bank |

There are no Gemini imports, model names, environment variables or key rotation left in the runtime code.
`LEGACY_LLM_SOURCES` in `ai_engine/services/interview_service.py` only keeps the old string values
(`gemini_resume`, `gemini_bank`) so that question metadata stored by older sessions is still scored correctly.

## Provider architecture

```
InterviewService / AIProvider / ResumeProcessingService
        │
        ├── ai_engine.models.llm.llm  (LangChain Runnable; used by prompts and LCEL chains)
        ├── ai_engine.services.evaluation_service.EvaluationService  (schema-validated evaluation)
        └── ai_engine.embeddings.embedding_provider  (LRU-cached embeddings)
                │
                ▼
        ai_engine.providers.ollama_client.OllamaClient
          • one shared httpx client (connection reuse), connect + request timeouts
          • bounded retries for transient errors only (connect/timeout/5xx)
          • 404 model-missing / out-of-memory → OllamaModelError → fallback chat model
          • JSON-schema structured output, <think> stripping, Pydantic validation
          • embedding count + dimension guard (never mixes vector sizes)
          • health(): server reachable + each configured model installed
          • warm_up(): loads models at startup (keep_alive) to avoid first-request latency
```

## Model selection

Measured hardware: Windows 11, Ryzen 5 5600H (6C/12T), 16 GB RAM, **NVIDIA RTX 2050 with 4 GB VRAM**.

| Role | Model | Size | Why |
|---|---|---|---|
| Primary LLM | `qwen3:4b` | 2.5 GB | Largest current model that leaves room for an 8k KV cache inside 4 GB VRAM. It has a thinking/non-thinking switch (we disable thinking for latency) and reliable JSON-schema output. |
| Fallback LLM | `qwen3:1.7b` | 1.4 GB | Same family and prompt behaviour. Used only when the primary model is missing or out of memory. |
| Embeddings | `qwen3-embedding:0.6b` | 639 MB | Dedicated embedding model (not a chat model), instruction-aware for queries. Verified 1024-d output. |

Rejected for this GPU: `qwen3.5:4b` (3.3–4.0 GB, vision weights), every `gemma4` tag (4.6 GB or more), `gemma3:4b` (3.4 GB, no thinking switch), `qwen3:8b` (5.2 GB). These all spill heavily onto the CPU.
On a GPU with 8 GB or more, set `OLLAMA_CHAT_MODEL=qwen3:8b`. No code changes are needed.

**Keep `OLLAMA_NUM_CTX` fixed.** Ollama reloads a model whenever `num_ctx` changes. In testing, a 16k context grew `qwen3:4b` to 5.4 GB with 56% on the CPU.

Install:

```powershell
winget install --id Ollama.Ollama
ollama pull qwen3:4b
ollama pull qwen3:1.7b
ollama pull qwen3-embedding:0.6b
```

## Embeddings and pgvector

* Existing Supabase vectors are 1536-d Gemini embeddings. They are **not** compatible with any Ollama model,
  so they cannot be reused, even after padding or truncation.
* The migration is non-destructive (`alembic/pgvector_ollama_migration.sql`). It adds an `embedding_ollama VECTOR(1024)`
  column, an HNSW cosine index, a metadata GIN index and the `match_document_embeddings_ollama` RPC. The legacy
  `embedding` column and its functions are left in place for rollback.
* Retrieval filters on `metadata.embedding_model` as well, so rows embedded with a different model are never matched.
* Backfill: `python scripts/backfill_ollama_embeddings.py` (dry run), then add `--apply`. For a new or empty
  project, use `--seed-canonical --apply` to load the canonical V3 bank.
* A circuit breaker disables remote vector search for `VECTOR_STORE_COOLDOWN_SECONDS` after a failure, so an
  unreachable Supabase does not add network timeouts to every question.

### Offline semantic index

`ai_engine/services/local_vector_index.py` embeds the 3,146 canonical questions once and caches them in
`data/question_bank_v3/embedding_cache/` (gitignored). The cache key includes the model, the dimension and the dataset SHA-256.
`QuestionBankService.retrieve_candidates` adds cosine similarity (weight 50) to its existing deterministic role,
technology, difficulty and intent ranking. It is built in the background at startup; until it is ready, retrieval
uses keywords only. Measured: 154 s to build on the RTX 2050, about 42 ms per query afterwards.

## Behavioural fixes made during the migration

* **Endless follow-up loop.** `choose_next_strategy` checked for misconceptions before the depth cap.
  `adapt_after_answer` treated *any* missing point as a misconception, and the heuristic almost always
  produces missing points. So the interview could stay on one topic indefinitely. Now the depth cap wins,
  only factual misconceptions reported by the evaluator trigger `misconception_diagnostic`, and each
  misconception is diagnosed once (`misconceptions_diagnosed`).
* **Evaluation fidelity.** LLM evaluations are passed through unchanged; `normalize_technical_evaluation` no
  longer pads them with heuristic "Did not address …" text, and zero sub-scores are no longer replaced
  (`0 or score` bug). Heuristic results are labelled throughout, including in the UI.
* **Final report.** It now includes `question_breakdown`, `misconceptions_detected`, `difficulty_progression` and
  `evaluation_sources`.
* **Health endpoint.** It no longer hard-codes `connected` / `ready`. It reports the real database mode, Ollama
  status, installed models and the state of the semantic index.
* `extract_llm_text` dropped multi-part message content.

## Deployment impact

Hosted deployments (Render, Vercel) have no local GPU. To deploy, run Ollama on a machine with a GPU and point
`OLLAMA_BASE_URL` at it over a private network. **Do not expose port 11434 to the public internet**, because it
has no authentication. Without a reachable Ollama server the app still runs: question generation falls back to the
question bank and evaluation uses the labelled heuristic.
