# Normalised candidate datasets (empty)

This folder is empty on purpose: no source has been approved for collection yet. See `../collection_log.md`.

Once sources are approved, each one gets:
- `<source>.jsonl` in the canonical schema, with `provenance`, `license`, `attribution`, `source_url`, `source_record_id` and `verification_status: pending_review`;
- its original files kept unmodified under `../downloads/<source>/`.

Records containing personal data go under `restricted/` until a privacy review.
