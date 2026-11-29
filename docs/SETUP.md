# Setup, running and testing

## Prerequisites (install once)

1. **Python 3.10+** (Windows: tick *Add python.exe to PATH*).
2. **Node.js 18+ LTS**.
3. **Ollama**: `winget install --id Ollama.Ollama`, then pull the models (about 4.5 GB):
   ```powershell
   ollama pull qwen3:4b
   ollama pull qwen3:1.7b
   ollama pull qwen3-embedding:0.6b
   ```
4. Configuration: copy `backend/.env.example` to `backend/.env` and fill in the Supabase values
   (see `docs/DATABASE.md`). `frontend/.env` needs only `VITE_API_URL=http://localhost:8000`, which is also the default.
   Never commit `.env` files.

## Windows launchers (recommended)

| Script | What it does |
|---|---|
| `check.bat` | Checks Python, Node/npm, backend and frontend dependencies, `.env` files, Ollama and its 3 models, ports 8000/3000, and the dataset source of a running backend. Changes nothing |
| `run.bat` | Runs the same checks and installs missing dependencies only if they are missing; starts Ollama if needed, then the backend (8000) and frontend (3000) in separate windows; waits for `/api/health`. Refuses to start a second copy |
| `stop.bat` | Stops only the processes `run.bat` started (`.launcher\pids.json`). Each process is verified by name and start time, so a reused PID is never killed |

Open **http://localhost:3000**; the API docs are at http://127.0.0.1:8000/docs. `--no-pause` skips the final prompt.
`start-all.bat` calls `run.bat`; `start-backend.bat` and `start-frontend.bat` start one side without checks.
The launchers never create or overwrite `.env` files and never delete databases, datasets or `node_modules`.

## Manual start (any OS)

```bash
cd backend
python -m venv .venv && .venv\Scripts\activate        # optional (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000

cd frontend                                            # second terminal
npm install
npm run dev                                            # http://localhost:3000
```

## Loading the dataset (once per database)

The backend serves all datasets from the database. Without an imported dataset, the API answers `503 DATASET_UNAVAILABLE`
(and `run.bat` prints the fix).

```powershell
cd backend
python scripts\supabase_check.py              # connectivity (never prints secrets)
python -m alembic upgrade head                # schema
python scripts\import_datasets.py --apply     # import + verify; re-running is idempotent
```

For a local development database instead: `python scripts\import_datasets.py --apply --target local`, then start the
backend with `DATABASE_URL=sqlite+aiosqlite:///./interviewmind_local.db` (or set `DB_FALLBACK_TO_SQLITE=true`).
More detail is in `docs/DATASETS.md` and `docs/DATABASE.md`.

The first start builds the semantic question index in the background (13–30 min of CPU, resumable). Later starts load
it from `backend/data/cache/embeddings/` in about 1 s.

## Key environment variables (`backend/.env`)

| Variable | Default / recommended | Meaning |
|---|---|---|
| `DATABASE_URL`, `DIRECT_URL`, `SUPABASE_*` | — | See `docs/DATABASE.md` |
| `DB_FALLBACK_TO_SQLITE` | `false` | Opt in to the local SQLite file when the database is unreachable at startup |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Ollama server |
| `OLLAMA_CHAT_MODEL` / `OLLAMA_FALLBACK_CHAT_MODEL` / `OLLAMA_EMBEDDING_MODEL` | `qwen3:4b` / `qwen3:1.7b` / `qwen3-embedding:0.6b` | Models |
| `OLLAMA_NUM_CTX` | `4096` | Context window (keep fixed; 4096 measured fastest on a 4 GB GPU) |
| `OLLAMA_REQUEST_TIMEOUT_SECONDS` / `OLLAMA_MAX_RETRIES` / `OLLAMA_KEEP_ALIVE` / `OLLAMA_THINK` | `120` / `2` / `30m` / `false` | Client behaviour |
| `AI_WARMUP_ON_STARTUP` | `false` | Preload the chat model at startup |
| `LOCAL_SEMANTIC_INDEX` | `true` | Build or load the semantic question index |
| `RESUME_AI_MODE` | `on` | AI resume insights and report explanations (`off` disables them) |
| `CODE_EXECUTION_ENABLED` / `_TIMEOUT_SECONDS` / `_MEMORY_MB` | `true` / `8` / `256` | Coding sandbox |
| `CORS_ORIGINS` | `["http://localhost:3000", …]` | Allowed frontend origins |

## Testing

```powershell
cd backend
python -m pytest -q                         # unit, API, sandbox and mocked end-to-end tests (no Ollama, no remote DB)
$env:RUN_OLLAMA_INTEGRATION=1; $env:RUN_OLLAMA_EXTENDED=1; python -m pytest tests/integration -q   # real Ollama (6 tests)
$env:SUPABASE_INTEGRATION=1; python -m pytest tests/test_supabase_integration.py -q              # real Supabase (8 tests)
python scripts\validate_question_bank.py    # dataset validation
python scripts\evaluate_resume_analysis.py  # Stage 1 accuracy on 20 synthetic resumes
python scripts\e2e_interview_smoke.py --base http://127.0.0.1:8000 --resume <synthetic.pdf>   # live four-stage journey
cd ..\frontend; npx tsc -b; npm run build
```

Unit tests use a fake Ollama client and a temporary SQLite database. Real-service tests are opt-in and marked.
Frontend static checking is TypeScript strict mode (`tsc -b`, part of `npm run build`). ESLint is not set up; to add it, install `eslint`, `typescript-eslint` and `eslint-plugin-react-hooks` as dev dependencies, add an `eslint.config.js`, and then add a `lint` script.
Do not use real people's resumes as test input.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `503 DATASET_UNAVAILABLE` | Import the dataset (above), or check `DATABASE_URL`; `/api/health` shows the retry state |
| `TENANT_NOT_FOUND` from Supabase | Copy the current connection string from the dashboard, or temporarily use `python scripts\with_supabase_direct.py <command>` |
| AI panels say "turned off" | Set `RESUME_AI_MODE=on` in `backend/.env` and restart the backend |
| AI is slow or the first question waits | One GPU queue: a running resume-insights job delays the next generation; avoid heavy CPU work while interviewing |
| Port 8000/3000 in use | `stop.bat`, or close the existing server window |
| A backend that was already running shows old behaviour | Restart it (`stop.bat`, then `run.bat`); code and the catalogue load at startup |
