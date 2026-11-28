# InterviewMind AI: backend

FastAPI service for the four interview stages (Python 3.10+). Entry point `main.py`; configuration in `.env`
(template `.env.example`).

```bash
pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
python -m pytest -q
```

See the project documentation: [setup](../docs/SETUP.md), [architecture](../docs/ARCHITECTURE.md),
[datasets](../docs/DATASETS.md), [database](../docs/DATABASE.md).
