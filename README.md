# InterviewMind AI — Production-Grade AI Interview Platform

**InterviewMind AI** is an end-to-end, full-stack mock technical interview platform powered by **FastAPI**, **React + Vite**, **LangGraph**, and **local Ollama models** (no cloud AI API keys), backed by **Supabase PostgreSQL + pgvector**.

---

## 1. Project Overview

InterviewMind AI is a four-stage interview-preparation platform. Every stage feeds the next:

| Stage | What happens | Output |
|---|---|---|
| **1. Resume check & job-role match** | Upload a PDF/DOCX resume, pick one of 10 roles. Text is extracted, cleaned and matched deterministically against the role; a local LLM adds a grounded qualitative analysis | Role match score (0-100), resume strength, matched/missing skills, project & experience evidence, recommendations |
| **2. Technical interview** | Questions from the resume, the role and a 3,146-question bank (semantic + rule-based retrieval). Answers by text or voice (browser speech-to-text). Adaptive difficulty, bounded follow-ups, misconception diagnosis | Per-answer score, correctness/understanding/reasoning/communication, misconceptions, a better example answer |
| **3. Coding test** | A role-specific problem (16 problems, every role covered) runs in an isolated sandbox against public and hidden tests | Tests passed, execution time, estimated complexity vs. reference, code quality, coding score |
| **4. Final result & training plan** | Combines the stored results of stages 1-3 | Per-stage scores (unmeasured stages are shown as "Not measured"), skill gaps, misconceptions, prioritised training plan with official resources and a weekly roadmap |

All AI runs locally through **Ollama**; no cloud AI keys are needed. When the model is unavailable, the app keeps working with clearly labelled fallbacks and never invents AI scores.

---

## 2. Core Features

- **Local AI provider** (`backend/ai_engine/providers/ollama_client.py`): timeouts, bounded retries, fallback model, JSON-schema output validated with Pydantic, health checks.
- **Deterministic interview control**: the LLM writes and grades questions; state transitions, difficulty and follow-up depth are rule-based (no infinite loops).
- **Sandboxed code execution**: separate interpreter, scrubbed environment, Windows Job Object or POSIX rlimits, audit hook, judging outside the sandbox.
- **Offline-capable retrieval**: Supabase pgvector when configured, otherwise a local embedding index over the curated bank.
- **SQLite fallback**: if the configured PostgreSQL database is unreachable, the backend uses `backend/interviewmind_local.db`.

---

## 3. System Architecture Diagram

```mermaid
flowchart TD
    subgraph Client ["Frontend (Vercel)"]
        UI["React + Vite + TypeScript"]
        API_CLIENT["HTTP Client (Fetch / Axios)"]
        UI --> API_CLIENT
    end

    subgraph Server ["Backend Web Service (Render)"]
        FASTAPI["FastAPI App (uvicorn)"]
        MIDDLEWARE["Cors & Request Logging Middleware"]
        ROUTER["REST API Routes (/api/interview)"]
        SERVICE["Interview Service Layer"]
        AI_FACADE["AI Provider Facade"]
        REPO["Interview Repository (SQLAlchemy)"]

        FASTAPI --> MIDDLEWARE
        MIDDLEWARE --> ROUTER
        ROUTER --> SERVICE
        SERVICE --> REPO
        SERVICE --> AI_FACADE
    end

    subgraph AI_Engine ["AI Engine (backend/ai_engine)"]
        LANGGRAPH["LangGraph State Graph"]
        CHAINS["Evaluation & RAG Chains"]
        OLLAMA_CLIENT["OllamaClient (chat + embeddings)"]

        AI_FACADE --> LANGGRAPH
        LANGGRAPH --> CHAINS
        CHAINS --> OLLAMA_CLIENT
    end

    subgraph Data ["Cloud Infrastructure"]
        SUPABASE[("Supabase PostgreSQL DB")]
        OLLAMA["Ollama server (qwen3:4b, qwen3-embedding:0.6b)"]

        REPO -->|AsyncPG| SUPABASE
        OLLAMA_CLIENT -->|HTTP localhost:11434| OLLAMA
    end

    API_CLIENT -->|REST API| FASTAPI
```

---

## 4. Technology Stack

- **Frontend**: React 18, Vite, TypeScript, TailwindCSS, Lucide Icons
- **Backend**: Python 3.12, FastAPI, Uvicorn, Pydantic v2
- **Database**: PostgreSQL (Supabase), SQLAlchemy 2.0 (AsyncIO), AsyncPG, Alembic
- **AI Engine**: LangGraph, LangChain Core, Ollama (`qwen3:4b` primary, `qwen3:1.7b` fallback, `qwen3-embedding:0.6b` embeddings). See `backend/docs/OLLAMA_MIGRATION.md`.
- **Deployment**: Vercel (Frontend SPA), Render (Backend Web Service), Supabase (Database)

---

## 5. Directory Structure

```
project/
├── backend/
│   ├── ai_engine/               # AI Engine (graphs, models, providers, services)
│   │   ├── embeddings/          # Ollama embedding client
│   │   ├── graphs/              # LangGraph state machine & nodes
│   │   ├── models/              # LangChain Runnable over the Ollama client
│   │   ├── providers/           # Centralized Ollama client (timeouts, retries, structured output, health)
│   │   ├── services/            # Interview & Evaluation AI Services
│   │   ├── utils/               # AI Helper utilities
│   │   └── vectorstores/        # Supabase pgvector retriever
│   ├── data/sources/            # Versioned dataset import sources (roles, questions, coding, training, evaluation)
│   ├── scripts/                 # import_datasets.py, supabase_check.py, validators, builders
│   ├── alembic/                 # Alembic database migrations
│   │   └── versions/            # Schema version migrations
│   ├── app/                     # FastAPI Application Layer
│   │   ├── api/routes/          # Health & Interview API routers
│   │   ├── core/                # Config, database, logging, middleware
│   │   ├── models/              # SQLAlchemy ORM models
│   │   ├── providers/           # AI Provider Facade
│   │   ├── repositories/        # Database CRUD Repositories
│   │   ├── schemas/             # Pydantic validation schemas
│   │   ├── services/            # Business logic orchestration
│   │   └── utils/               # Response formatters
│   ├── tests/                   # Pytest test suite
│   ├── main.py                  # FastAPI Application Entry Point
│   ├── requirements.txt         # Backend Python Dependencies
│   └── .env.example             # Backend Environment Template
│
├── frontend/
│   ├── src/                     # React application source code
│   ├── package.json             # Frontend NPM Dependencies
│   ├── vite.config.ts           # Vite Build Configuration
│   ├── vercel.json              # Vercel SPA Routing Rewrites
│   └── .env.example             # Frontend Environment Template
│
├── README.md                    # Project Overview & Architecture
├── DATASET_ARCHITECTURE.md      # Canonical dataset schema, import pipeline, how to add data
├── archive/                     # Moved-out legacy code, data and docs (not used at runtime)
├── DEPLOYMENT.md                # Vercel, Render & Supabase Deployment Guide
└── .gitignore                   # Git Ignore Configuration
```

---

## 6. Quick start on Windows (recommended)

Prerequisites, each installed once:
1. **Python 3.10+** from https://www.python.org/downloads/ (tick *Add python.exe to PATH*).
2. **Node.js 18+ LTS** from https://nodejs.org/.
3. **Ollama**: `winget install --id Ollama.Ollama`, then pull the models (about 4.5 GB):
   ```powershell
   ollama pull qwen3:4b
   ollama pull qwen3:1.7b
   ollama pull qwen3-embedding:0.6b
   ```

Then, from the project folder (double-click or run in a terminal):

| Script | What it does |
|---|---|
| `check.bat` | Checks Python, Node/npm, backend and frontend dependencies, `.env` files, Ollama and its models, and ports 8000/3000. Changes nothing. |
| `run.bat` | Runs the same checks and installs missing dependencies **only if they are missing**. Starts Ollama if needed, then the backend (port 8000) and frontend (port 3000) in **separate windows**. Waits for `/api/health` and prints the URLs. Refuses to start a second copy of a server that is already running. |
| `stop.bat` | Stops only the processes `run.bat` started (recorded in `.launcher\pids.json`). |

Open **http://localhost:3000**. API docs: http://127.0.0.1:8000/docs.

The launchers never create or overwrite `.env` files and never delete databases, datasets or `node_modules`.
`run.bat --no-pause` skips the final "press any key" prompt.

---

## 6a. Loading the dataset (required once)

The backend serves questions, roles, coding problems and training resources **from the database only**.
Without an imported dataset the API answers `503 DATASET_UNAVAILABLE` (and `run.bat` prints the command to fix it).

```powershell
cd backend
python scripts\import_datasets.py                          # dry run: validates sources, writes a report
python scripts\import_datasets.py --apply --target local   # local development database (SQLite)
```

For Supabase (the production source of truth), set `DATABASE_URL`/`DIRECT_URL` in `backend/.env`, then:

```powershell
cd backend
python scripts\supabase_check.py            # connectivity check, never prints secrets
python -m alembic upgrade head
python scripts\import_datasets.py --apply   # import + verification; re-running is idempotent
```

`python scripts\import_datasets.py --plan` runs the import inside a transaction that is rolled back and reports how many
rows *would* change (0 means the database already matches the sources).

If the pooler in `DATABASE_URL` reports `TENANT_NOT_FOUND` but the direct host works (Supabase's direct host is IPv6-only),
prefix any command with `python scripts\with_supabase_direct.py`. It targets `db.<project-ref>.supabase.co` using the
same `.env` values, never edits `.env`, and disables the SQLite fallback:

```powershell
python scripts\with_supabase_direct.py python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

`/api/health` shows which source is active (`database`, `local_sqlite` or `unavailable`) and the dataset version.

Supabase is the primary database. The backend no longer switches to the local SQLite file on its own: set `DB_FALLBACK_TO_SQLITE=true` in `backend/.env` only if you want that (it is labelled `local_sqlite`). If the database is unreachable at startup the API answers 503 and retries the catalogue load (5 s, 10 s, ... up to 5 min) until it recovers, without a restart. `/api/health` reports `database`, `dataset`, `ai_provider` and `resume_ai` separately.
Details: `DATABASE_STRUCTURE_REPORT.md`, `SUPABASE_MIGRATION_REPORT.md`, `DATABASE_SECURITY_REPORT.md`.

---

## 7. Manual setup (any OS)

```bash
# Backend
cd backend
python -m venv .venv                     # optional; run.bat also uses .venv if present
.venv\Scripts\activate                   # Windows  (source .venv/bin/activate on Linux/macOS)
pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000

# Frontend (second terminal)
cd frontend
npm install
npm run dev                              # http://localhost:3000
```

---

## 8. Environment Variables

`backend/.env` is optional; every value has a working local default. See `backend/.env.example` for the full list.

```env
# Database: leave unset (or unreachable) to use the local SQLite fallback
DATABASE_URL=postgresql://postgres.your_ref:password%40@aws-1-ap-south-1.pooler.supabase.com:5432/postgres
SUPABASE_URL=https://your_ref.supabase.co
SUPABASE_SECRET_KEY=your_secret

# Local AI (defaults shown)
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_CHAT_MODEL=qwen3:4b
OLLAMA_FALLBACK_CHAT_MODEL=qwen3:1.7b
OLLAMA_EMBEDDING_MODEL=qwen3-embedding:0.6b
OLLAMA_EMBEDDING_DIMENSIONS=1024
OLLAMA_EMBEDDING_NUM_GPU=0          # embeddings on CPU so the chat model keeps the GPU
OLLAMA_NUM_CTX=8192                 # keep fixed: changing it makes Ollama reload the model
OLLAMA_THINK=false
RESUME_AI_MODE=on                   # Stage 1 AI resume insights (local Ollama): on (background job) | off | sync

# Coding sandbox
CODE_EXECUTION_ENABLED=true
CODE_EXECUTION_TIMEOUT_SECONDS=8
CODE_EXECUTION_MEMORY_MB=256
```

`frontend/.env`: `VITE_API_URL=http://localhost:8000` (this is also the default).

---

## 9. Database

- **Local (default)**: SQLite at `backend/interviewmind_local.db`, created automatically. Nothing to run.
- **Supabase/PostgreSQL**: set `DATABASE_URL`, run `cd backend && alembic upgrade head`, then for semantic search run
  `alembic/pgvector_ollama_migration.sql` and `python scripts/backfill_ollama_embeddings.py --apply` (the backfill is a dry run without `--apply`).

---

## 10. Testing

```powershell
cd backend
python -m pytest -q                                   # unit, API, sandbox and mocked end-to-end tests (no model needed)
$env:RUN_OLLAMA_INTEGRATION=1; python -m pytest tests/integration -q -s   # 3 short real-model smoke tests
python scripts/validate_question_bank.py              # dataset validation
python scripts/audit_datasets.py                      # dataset audit (see DATASET_AUDIT.md)
python scripts/e2e_interview_smoke.py --base http://127.0.0.1:8000 --answers 1 --resume "..\RESUME\3.Backend Developer Resume - Anitha Rajendran.pdf"
cd ..\frontend; npx tsc -b; npm run build
```

The `e2e_interview_smoke.py` command runs the live journey against a running app.

**Performance on an RTX 2050 (4 GB):** `qwen3:4b` generates about 4-5 tokens/s (55% of the model fits on the GPU). Expect about 10-40 s per generated question and 30-90 s per answer evaluation. AI resume insights take about 1.5-3 min per resume on this GPU and run as a background job (the evidence-based result is shown immediately; the insights panel fills in when ready). While they run, a new interview's first question waits for the GPU. Set `RESUME_AI_MODE=off` to skip them. See `OVERNIGHT_PROGRESS.md` for measurements.

---

## 11. API Documentation

Interactive docs: **Swagger UI** `http://127.0.0.1:8000/docs`, **ReDoc** `http://127.0.0.1:8000/redoc`.

| Stage | Endpoint |
|---|---|
| - | `GET /api/health`: database mode, Ollama status, installed models, semantic index state |
| 1 | `POST /api/interview/resume/upload`: PDF/DOCX, at most 5 MB; returns extracted text |
| 1 | `POST /api/interview/resume/analyze`: evidence-based match (immediate) plus an AI insights job (`ai_job_id`) |
| 1 | `GET /api/interview/resume/ai-insights/{job_id}`, `POST .../retry`: AI insights status/result from the local model |
| 2 | `POST /api/interview/start`, `POST /api/interview/answer`, `GET /api/interview/{id}/history`, `POST /api/interview/{id}/end` |
| 3 | `POST /api/interview/{id}/coding/problem`, `POST /api/interview/{id}/coding/submit` (interview must be completed) |
| 4 | `GET /api/interview/{id}/assessment`: final report with `stage_scores` and `training_plan` |

---

## 12. Known limitations

- **Speed:** local inference is slow on a 4 GB GPU (see Testing). A GPU with 8 GB or more can use `OLLAMA_CHAT_MODEL=qwen3:8b`.
- **Coding sandbox:** layered process isolation, not a VM. Windows has no network namespace (sockets are blocked by an audit hook). Python only. For untrusted multi-user hosting, use a container or judge service and set `CODE_EXECUTION_ENABLED=false`.
- **Estimates:** complexity and code quality come from static analysis and are labelled as estimates.
- **Datasets:** see `DATASET_AUDIT.md`. Reference answers are unverified (995 are AI-generated drafts), ESCO references cover 2 of 10 roles, and 754 near-duplicate flags await review.
- **No authentication:** the app is designed for local single-user use.
- **Supabase:** the configured project in this repository's `.env` was unreachable (DNS failure, pooler `TENANT_NOT_FOUND`), so the Supabase import has not been run and the real-PostgreSQL path is untested. See `SUPABASE_MIGRATION_PLAN.md`.

---

## 13. Deployment Overview

- **Frontend**: Deployed as a static Single Page Application to **Vercel**.
- **Backend**: Deployed as an async Python Web Service to **Render**.
- **Database**: Managed PostgreSQL instance hosted on **Supabase**.

For step-by-step deployment instructions, refer to **[DEPLOYMENT.md](DEPLOYMENT.md)**.
