# Deployment

This document outlines the step-by-step procedure to deploy **InterviewMind AI** to production using:
- **Database**: Supabase (PostgreSQL + pgvector)
- **Backend Service**: Render (FastAPI + LangGraph AI Engine)
- **Frontend SPA**: Vercel (React + Vite + TypeScript)
- **AI Service**: Ollama (self-hosted, on a machine with a GPU)

---

## 1. Recommended Deployment Order

Follow this sequence to ensure zero-downtime integration:

```mermaid
flowchart LR
    Step1["1. Supabase Database"] --> Step2["2. Ollama host"]
    Step2 --> Step3["3. Render Backend"]
    Step3 --> Step4["4. Vercel Frontend"]
```

1. **Supabase Database**: Provision PostgreSQL instance and run Alembic migrations.
2. **Ollama host**: Run Ollama with the configured models on a GPU machine reachable from the backend.
3. **Render Backend**: Deploy FastAPI web service configured with the database and `OLLAMA_BASE_URL`.
4. **Vercel Frontend**: Deploy Vite SPA pointing `VITE_API_URL` to Render backend URL.

---

## 2. Step 1: Database Setup (Supabase)

1. Sign in to [Supabase](https://supabase.com) and create a new project.
2. Go to **Project Settings > Database** to retrieve:
   - **Host**, **Database**, **Port (5432)**, **User**, and **Password**.
3. Formulate your connection strings:
   - `DATABASE_URL`: `postgresql://postgres.[REF]:[ENCODED_PASS]@aws-1-ap-south-1.pooler.supabase.com:5432/postgres`
   - `DIRECT_URL`: `postgresql://postgres.[REF]:[ENCODED_PASS]@aws-1-ap-south-1.pooler.supabase.com:5432/postgres`
   > *Note*: If your password contains `@`, encode it as `%40`.
4. Apply Alembic migrations (001–007; 006/007 enable Row Level Security on every table) and import the dataset
   from a local terminal:
   ```bash
   cd backend
   # .env contains your Supabase DATABASE_URL / DIRECT_URL
   python scripts/supabase_check.py
   python -m alembic upgrade head
   python scripts/import_datasets.py --apply     # idempotent; --plan shows changes without writing
   ```
   Without the imported dataset, the backend answers `503 DATASET_UNAVAILABLE`. See `docs/DATABASE.md` (backups, recovery).

---

## 3. Step 2: AI Service (Ollama)

Render web services have no GPU, so the models must run on a separate host:

1. On a GPU machine (4 GB VRAM or more), install Ollama and run `ollama pull qwen3:4b`, `ollama pull qwen3:1.7b` and `ollama pull qwen3-embedding:0.6b`.
2. Make it reachable from the backend **over a private network only** (VPN, Tailscale, private networking or a tunnel with authentication). The Ollama API has no authentication, so never expose port 11434 publicly.
3. Set `OLLAMA_BASE_URL` on Render to that private address.
4. Optional (not needed): Supabase pgvector retrieval. Run `alembic/pgvector_ollama_migration.sql`, then `python scripts/backfill_ollama_embeddings.py --seed-canonical --apply`. Without it, the backend uses its local semantic index (built once, cached in `backend/data/cache/embeddings/`).
5. Recommended settings for a 4 GB GPU: `OLLAMA_NUM_CTX=4096`, `OLLAMA_THINK=false`, `OLLAMA_KEEP_ALIVE=30m` (see `docs/ARCHITECTURE.md`).

Without a reachable Ollama host, the backend still runs. Questions come from the curated bank, and answers are scored by a heuristic that is labelled as such in the UI.

---

## 4. Step 3: Backend Deployment (Render)

1. Sign in to [Render](https://render.com) and click **New > Web Service**.
2. Connect your Git repository.
3. Configure the Web Service settings:
   - **Name**: `interviewmind-backend`
   - **Root Directory**: `backend`
   - **Environment**: `Python 3`
   - **Region**: Select region closest to Supabase (e.g., Singapore / Frankfurt)
   - **Branch**: `main`
   - **Build Command**:
     ```bash
     pip install -r requirements.txt
     ```
   - **Start Command**:
     ```bash
     uvicorn main:app --host 0.0.0.0 --port $PORT
     ```
4. Set **Environment Variables** in Render Dashboard:
   | Variable Name | Value / Description |
   |---|---|
   | `DATABASE_URL` | Your Supabase connection string (Port 5432) |
   | `DIRECT_URL` | Your Supabase direct connection string |
   | `SUPABASE_URL` | `https://[YOUR_REF].supabase.co` |
   | `SUPABASE_PUBLISHABLE_KEY` | Your Supabase Publishable Key |
   | `SUPABASE_SECRET_KEY` | Your Supabase Secret Key |
   | `OLLAMA_BASE_URL` | Private URL of your Ollama host |
   | `HOST` | `0.0.0.0` |
   | `PORT` | `10000` (Render defaults to `$PORT`) |
   | `DEBUG` | `false` |
   | `CORS_ORIGINS` | `["https://your-app.vercel.app"]` |
5. Configure **Health Check Path**:
   - Health Check Path: `/api/health`
6. Deploy Web Service and copy your public service URL (e.g., `https://interviewmind-backend.onrender.com`).

---

## 5. Step 4: Frontend Deployment (Vercel)

1. Sign in to [Vercel](https://vercel.com) and click **Add New > Project**.
2. Import your Git repository.
3. Configure project settings:
   - **Framework Preset**: `Vite`
   - **Root Directory**: `frontend`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
4. Set **Environment Variables**:
   | Variable Name | Value |
   |---|---|
   | `VITE_API_URL` | `https://interviewmind-backend.onrender.com` (Your Render URL) |
5. Click **Deploy**.
6. SPA routing rewrite rules are pre-configured in `frontend/vercel.json`:
   ```json
   {
     "framework": "vite",
     "rewrites": [
       { "source": "/(.*)", "destination": "/index.html" }
     ]
   }
   ```

---

## 6. Post-Deployment Verification Checklist

- [ ] **Health Endpoint**: `https://interviewmind-backend.onrender.com/api/health` returns `{"status": "healthy"}`
- [ ] **Swagger Documentation**: `https://interviewmind-backend.onrender.com/docs` loads OpenAPI interface
- [ ] **Frontend Application**: `https://your-app.vercel.app` loads React UI cleanly
- [ ] **CORS**: Verify no CORS errors appear in browser developer console
- [ ] **Database Persistence**: Verify interview sessions create records in Supabase `interviews` table
- [ ] **AI Responses**: `GET /api/health` reports `ai_provider: ok` and interview answers show AI (not heuristic) scores
