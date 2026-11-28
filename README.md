# InterviewMind AI

A four-stage interview-preparation platform: **FastAPI** backend, **React + Vite + TypeScript** frontend,
**Supabase PostgreSQL**, and **local Ollama** models for all AI (no cloud AI keys).

| Stage | What happens | Output |
|---|---|---|
| **1. Resume analysis & job-role match** | Upload a PDF/DOCX resume, choose one of 10 roles. Skills are matched with transparent evidence (phrase, section, confidence); a local model adds grounded insights | Role match score, required/preferred coverage, matched/partial/missing skills with evidence, AI assessment, improvements, interview prep |
| **2. Technical interview** | Questions from the resume, the role and a 3,146-question bank (semantic + rule-based). Adaptive difficulty, bounded follow-ups, misconception detection | Per-answer scores and feedback, misconceptions, better example answers |
| **3. Coding test** | A role-specific problem runs in a sandbox against example and hidden tests | Tests passed, complexity estimate, deterministic coding score |
| **4. Final report & training plan** | Combines stages 1–3 in backend code; a local model explains the results | Stage scores ("not measured" when skipped), skill gaps, training plan with resources, AI coach explanation |

AI never changes a computed score or invents evidence. If Ollama is unavailable, the app keeps working with clearly
labelled fallbacks.

## Quick start (Windows)

1. Install Python 3.10+, Node.js 18+ and Ollama, then run `ollama pull qwen3:4b`, `ollama pull qwen3:1.7b` and `ollama pull qwen3-embedding:0.6b`.
2. Copy `backend/.env.example` to `backend/.env` and set the Supabase values.
3. Load the dataset once: `cd backend`, `python -m alembic upgrade head`, `python scripts\import_datasets.py --apply`.
4. Double-click **`run.bat`** and open http://localhost:3000. `check.bat` diagnoses problems; `stop.bat` stops what `run.bat` started.

Full instructions: **[docs/SETUP.md](docs/SETUP.md)**.

## Documentation

| Document | Contents |
|---|---|
| [docs/SETUP.md](docs/SETUP.md) | Install, run, configure (`.env`), test, troubleshoot |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | The four stages, scoring rules, AI engine and Ollama configuration, performance, sandbox, limitations |
| [docs/DATASETS.md](docs/DATASETS.md) | Dataset sources, import pipeline, per-role coverage, quality gaps, how to add data |
| [docs/DATABASE.md](docs/DATABASE.md) | Schema and migrations, connection, failure behaviour, security (RLS), backup and recovery |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Supabase, Ollama host, Render backend, Vercel frontend |

API reference: http://127.0.0.1:8000/docs when the backend is running.

## Project structure

```
backend/
  main.py  requirements.txt  alembic.ini  pytest.ini  .env.example
  app/            API routes, services, Stage 1 resume processing, domain logic (coding, assessment, training plan, AI report)
  ai_engine/      Ollama client and queue, embeddings, question generation, evaluation, semantic index
  alembic/        database migrations 001–007
  data/sources/   versioned dataset import sources;  data/cache/ generated embedding cache
  scripts/        dataset import/validation, Supabase check/backup, evaluation and smoke tools
  tests/          unit, integration (opt-in Ollama / Supabase) and fixtures
frontend/         React app (src/, public/), Vite and TypeScript config
scripts/launcher.ps1   used by run.bat / check.bat / stop.bat
docs/             the five documents above
archive/legacy_datasets/   superseded question banks (read by maintenance scripts; not served)
```

## Tests

`cd backend && python -m pytest -q` runs the unit suite (no Ollama or remote database needed). Real-service tests and
the frontend build are listed in [docs/SETUP.md](docs/SETUP.md#testing).

## Known limitations

- Local inference on a 4 GB GPU: about 20 tokens/s; long AI jobs run one at a time (see `docs/ARCHITECTURE.md`).
- The coding sandbox is process isolation, not a VM (Python only).
- Reference answers are not yet human-verified; see `docs/DATASETS.md` for dataset gaps.
- No authentication: designed for local single-user use.
