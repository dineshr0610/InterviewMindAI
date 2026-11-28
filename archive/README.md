# Archive

`legacy_datasets/` holds the superseded question banks (V1, V2, V2-generated and the knowledge base). They are **not
imported or served**, but maintenance scripts read them:

- `backend/scripts/build_reference_answers.py` regenerates `data/sources/questions/reference_answers.jsonl` from V1/V2;
- `backend/scripts/audit_datasets.py` and `backend/scripts/reconcile_legacy_embeddings.py` use them for audits.

Keep this folder until those scripts no longer need it. Obsolete code and superseded reports were removed from the
working tree; they remain recoverable from git history (for example `git show 0693b2c:<path>`).
