# Database security report

## Access model

- The **backend is the only client of the database.** It connects server-side as the database owner (`postgres`) through
  `DATABASE_URL`, which bypasses RLS. The frontend never talks to Supabase: no Supabase URL or key exists anywhere in
  `frontend/src` (checked), and only `.env.example` files are tracked by git.
- `SUPABASE_SECRET_KEY` is read only by backend code (`app/core/config.py`, `ai_engine/vectorstores/supabase_store.py`).
  The publishable key is not used by the application.
- Scripts never print credentials: `supabase_check.py`, `import_datasets.py` (redacts the URL, the password and the secret key from errors),
  `with_supabase_direct.py` and `supabase_backup.py` print only the host or the project-ref prefix.

## Row Level Security and privileges (live, verified)

| Control | State | Verified by |
|---|---|---|
| RLS enabled | **every** table in `public` (23 tables incl. legacy `document_embeddings`) | `test_every_public_table_has_rls_and_no_api_role_grants` |
| Policies | none, so `anon` and `authenticated` get **no rows** (deny by default). No policy was weakened to make anything work | same |
| Table and sequence privileges for `anon`/`authenticated` | revoked (migrations 006 and 007) | same (`information_schema.role_table_grants` empty for both roles) |
| Legacy RPC functions `match_document_embeddings`, `match_document_embeddings_filtered`, `test_document_similarity` (two are `SECURITY DEFINER`, which bypasses RLS) | EXECUTE revoked from `PUBLIC`, `anon` and `authenticated` (007) | same, plus REST probe |
| REST API with the publishable key | `GET /rest/v1/{technical_questions, coding_test_cases, interviews, document_embeddings}` → **401** (`42501` permission denied); legacy RPC → 404 | live HTTP probe |

**Two exposures were found and closed during this work.** Before migration 007, `document_embeddings` granted `anon` every privilege
(RLS blocked row reads, but not TRUNCATE). The SECURITY DEFINER RPC functions let anyone holding the publishable key read
legacy content through `/rest/v1/rpc/...`.

Not changed: `public.rls_auto_enable` (a SECURITY DEFINER event-trigger helper created outside this project; event-trigger
functions cannot be called through the API). Review it in the dashboard if you did not create it.

## Hidden coding tests and reference material

- Hidden tests live in `coding_test_cases` with `visibility='hidden'`. The candidate API returns `public_problem_view()`,
  which contains examples only: no hidden tests, no reference solution. Verified against the Supabase-loaded catalogue in
  `test_runtime_catalogue_loads_from_supabase_and_hides_hidden_tests`, and by existing API tests.
- The question bank, reference answers and solutions are not reachable through Supabase APIs (no privileges).

## Candidate data: an open issue that needs your decision

- `interviews.resume_text` stores the **full raw resume** for every session that uploaded one (56 of 148 Supabase interviews).
  It is used to personalise questions during the session. There is **no retention limit**.
- Recommendation (not implemented, because it changes or deletes user data): clear `resume_text` when an interview is completed
  (keep `resume_match`, which holds only the structured analysis and evidence snippets), and purge sessions older than N days.
  Tell me if you want this. It would be a migration plus a service change, and the purge needs your explicit approval.
- Backups in `backups/supabase/` contain this candidate data. They are gitignored; store or delete them per your policy.

## Remaining recommendations

1. Rotate the database password if the old pooler connection string was ever shared. Then update `DATABASE_URL`/`DIRECT_URL` with the working connection string from the dashboard.
2. Future migrations that create tables in `public` must enable RLS. The integration test fails if any table lacks it.
3. Do not create RLS policies for `anon` unless a feature truly needs browser-side access; keep all data access in the backend.
