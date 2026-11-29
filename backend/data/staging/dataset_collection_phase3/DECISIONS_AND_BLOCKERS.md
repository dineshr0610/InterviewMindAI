# Open decisions and blockers (2026-11-29)

The inventory is `source_inventory.csv`: one ID per dataset, S01–S17.

You approved 16 catalogue rows. Row 2 covers two Hugging Face datasets (TechWolf skill-extraction "tech" and "house"), so there are 17 actual datasets. DigiKlausur is approval row 16, so it was approved.

The held records and their reasons are in `blockers/` (run `resolve_blockers.py`). The QA files are never modified.

## Blockers, all held and none resolved by assumption

| Source | Held | Decision needed |
|---|---:|---|
| S04 TechWolf working histories | All (not normalised) | Privacy review: one phone-like string, and the dataset card describes the data both as real resumes and as synthetic. |
| S16 Mohler | All (quarantined) | Confirm the original UNT/authors' licence. The CC-BY tag comes from the mirror, not the authors. |
| S11 Java | 85 + 2 | 85 answers may quote OpenJDK/HotSpot/PostgreSQL (GPL) code: rewrite or exclude. 2 contain an email address: redact or exclude. |
| S10 Fullstack | 18 | Email addresses in answers (held conservatively, even if they look like placeholders). |
| S09 30-seconds | 1 | Answer credited to W3C; the W3C document licence differs from MIT. |
| S13 / S14 LLM, RAG hubs | 110 / 104 | The source gives no difficulty. A heuristic proposal is stored as `difficulty_inferred` with `difficulty_inference_method` (heuristic-v1). `difficulty` stays `unknown` until a reviewer accepts it. |
| S15 Amazon leadership principles | 93 | Behavioral questions keep their behavioral category. They are not mapped to technical roles without a product decision (see schema proposal 2). No brand or trademark rights. |
| S17 DigiKlausur | 495 | Benchmark only until student consent, pseudonymous IDs and MPL-2.0 file-level copyleft are reviewed. |
| S01–S03, S08 | 13,943 | Benchmark or taxonomy data; there is no question-bank import path. |

**Import candidates: 1,356** (S09 103, S10 772, S11 372, S12 109). All are `pending_review`, so a human reviewer must approve them. Automated QA is never recorded as human review.

## Importer changes

### Done in this change (`app/data/bundle.py`, test `tests/test_dataset_provenance.py`)
- **AI-generated labelling:** every provenance starting with `ai_generated` (plus the older `Antigravity_Internal_Knowledge`) is now stored as `verification_status = ai_generated_draft`, with trust level `ai_generated`. Previously, Phase 1 AI rows would have been imported as `unverified`.
- **Effect in the dry run:** 46 of 46 AI-generated rows that would be imported are now labelled as AI drafts (previously 0).

### Proposed, needing your approval (schema changes, not made)
1. **CC-BY attribution:** a new additive Alembic migration `008`.
   - **Columns:** add `attribution TEXT`, `source_url TEXT` and `source_record_id VARCHAR(200)` to `technical_questions` and `question_reference_answers`. Both already have `license`.
   - **Source registry:** add `license` and `attribution` per source to `dataset_sources`.
   - **Importer:** `bundle.py` copies these fields from each source record into the row, and rejects any record from a `CC-BY*` source that has an empty `attribution`.
   - **API:** expose attribution wherever a question or reference answer is shown.
2. **Behavioral questions:** support a role-independent bank instead of copying questions to every role. Either:
   - (a) a nullable `role_id` with a CHECK constraint that allows NULL only when `intent = 'behavioral'`; or
   - (b) a separate `behavioral_questions` table.

   Stage 2 would then draw behavioral questions explicitly. Today the importer rejects role `*` (`unknown_role`): 174 Phase 1 rows and 93 S15 rows in the dry run.
3. **Difficulty provenance:** add `difficulty_source` (`source` or `inferred:<method>`) so an approved inferred difficulty stays distinguishable from a source-provided one.
4. **Review status:** add a `review_status` column (`pending_review`, `human_reviewed`, `rejected`) separate from `verification_status`. It is set only by an explicit human-review step, never by automated QA.

## Dry run (`../import_dry_run_2026-11-29/dry_run_report.json`, temporary copy, no database)
- **Baseline:** the 3,146 active questions are preserved unchanged.
- **Offered:** 8,602 candidate role rows from Phase 1 and Phase 3, of which 7,928 would pass the current validator.
- **Rejected:** unknown role `*` (267), unknown difficulty (326), short text (81), near-duplicate (1).
- **Not imported:** nothing was imported; this run only validated a temporary copy.
