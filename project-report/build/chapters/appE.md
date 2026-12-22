# Appendix E: Glossary

{ref:tabE_glossary} defines the technical terms used in this report, in the sense in which InterviewMind AI uses them.

[[TABLE:tabE_glossary|Glossary of terms.]]
| Term | Definition |
|---|---|
| Adaptive difficulty | Rule-based change of question or problem difficulty from the candidate's last result |
| Alias map | Table that maps spellings and synonyms of a skill to one canonical name |
| Alternative group | Set of role skills where knowing any k options is enough (e.g. one frontend framework) |
| AppContainer | Windows isolation boundary that blocks network and host-file access for sandboxed code |
| Circuit breaker | Guard that stops calls to a failing remote service for a cool-down period |
| Comparison mode | Rule used by the judge to compare outputs: exact, unordered, float, sql_rows or text |
| Cosine similarity | Dot product of two vectors divided by the product of their norms; measures direction similarity |
| Deterministic method | Procedure that always returns the same output for the same input |
| Embedding | Fixed-length numeric vector that represents the meaning of a text |
| Evidence class | Stage 1 label of how a skill is supported: Direct, Equivalent, Partial, Listed only, Shown in use |
| Fallback (labelled) | Simpler method used when an AI step fails, always marked as such in the output |
| Grounding filter | Check that removes LLM statements not supported by the resume or role data |
| Harness | Generated wrapper program that calls the candidate's function with test inputs |
| Heuristic | Hand-written scoring rule based on reasoning rather than training data |
| Hidden test | Test case whose input and expected output are never shown to the candidate |
| Idempotent import | Import that leaves the database unchanged when run again with the same data |
| Jaccard similarity | Size of the intersection of two word sets divided by the size of their union |
| Job Object | Windows mechanism that limits a process group's CPU time, memory and process count |
| Large language model (LLM) | Neural model that generates text; here run locally through Ollama |
| Misconception | Factually false statement made by the candidate, as reported by the evaluator |
| Negative control | Verification step that requires the unsolved starter code to fail the tests |
| Nonce | Random value generated for one run, used to mark genuine result lines |
| Ollama | Local runtime that serves the chat and embedding models through an HTTP API |
| pgvector | PostgreSQL extension for storing and searching vectors (optional in this project) |
| Prompt injection | Attempt to make an LLM follow instructions hidden in user-supplied text |
| Rate limiting | Restricting how many requests are allowed in a time window (sliding window here) |
| Retrieval-augmented generation (RAG) | Placing retrieved documents in an LLM prompt to inform generation |
| Role match | Stage 1 score: 60% required, 15% preferred skills and 25% practical evidence |
| Row-Level Security (RLS) | PostgreSQL feature that restricts which rows a database role can access |
| Sandbox | Isolated environment that runs untrusted candidate code with resource limits |
| Structured output | LLM response constrained to a JSON schema and validated before use |
| Training plan | Stage 4 schedule of focus areas, each linked to evidence and a measurable target |
| Unmeasured stage | Stage the candidate did not complete; excluded from the overall score, never counted as zero |
