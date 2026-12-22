# Appendix A: API Endpoint Catalogue

All application endpoints registered by `backend/main.py`, taken from `app/api/routes`; generated documentation is also served at `/docs`, `/redoc` and `/openapi.json`.

## Health and Root Endpoints

No credentials are required.

[[TABLE:tabA_health|Health and root endpoints.]]
| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Service name, version and links to documentation and health |
| GET | `/api/health` | Live database check, catalogue status and retry state, Ollama and model status, resume AI mode |

## Interview Router

Prefix `/api/interview`; interviews are addressed by UUID (no login).

[[TABLE:tabA_interview|Interview router endpoints (Stages 1, 2 and 4).]]
| Method | Path | Purpose |
|---|---|---|
| GET | `/roles` | List the catalogue roles and their requirements |
| GET | `/roles/normalize` | Normalise a role name or alias (query `role`) |
| POST | `/resume/upload` | Upload a PDF or DOCX resume (max 5 MB) and return extracted text |
| POST | `/resume/analyze` | Stage 1 analysis of resume text against one role; may start an AI insights job |
| GET | `/resume/ai-insights/{job_id}` | Status and result of the AI resume insights job |
| POST | `/resume/ai-insights/{job_id}/retry` | Retry a failed AI insights job |
| POST | `/start` | Create an interview (re-runs Stage 1 on the resume) and return the first question |
| POST | `/answer` | Submit an answer (optional idempotency key); return evaluation and next question |
| GET | `/{interview_id}` | Interview status and current state |
| GET | `/{interview_id}/history` | Question and answer transcript with coding result |
| POST | `/{interview_id}/end` | End the interview and build the final assessment |
| GET | `/{interview_id}/assessment` | Stored final assessment (Stage 4 report) |
| POST | `/{interview_id}/assessment/ai-explanation` | Start or reuse the AI explanation of the report |
| GET | `/assessment/ai-explanation/{job_id}` | Status and result of a report explanation job |
| GET | `/candidate/{candidate_name}/progress` | Completed assessments stored for a candidate name |
| POST | `/{interview_id}/coding/problem` | Legacy single-problem coding assessment (not used by the current UI) |
| POST | `/{interview_id}/coding/submit` | Legacy single-problem submission (not used by the current UI) |

## Coding Router

Prefix `/api/coding`; `/sessions/{session_id}/...` endpoints require `X-Coding-Session-Token`, and `{position}` is the zero-based problem index.

[[TABLE:tabA_coding|Coding router endpoints (Stage 3).]]
| Method | Path | Purpose |
|---|---|---|
| GET | `/languages` | Languages that really execute on this server, with provider |
| GET | `/config` | Round configuration: problem count, duration, limits, scoring weights |
| POST | `/sessions` | Start a coding round for a completed interview; returns the token once |
| GET | `/interviews/{interview_id}/sessions` | Sessions of an interview (no code, no tokens) |
| GET | `/sessions/{session_id}` | Session state, used to resume after a refresh |
| GET | `/sessions/{session_id}/problems/{position}` | Problem statement, examples, starter code and saved draft |
| PUT | `/sessions/{session_id}/problems/{position}/draft` | Auto-save a code draft |
| POST | `/sessions/{session_id}/problems/{position}/run` | Run code against the visible examples only |
| POST | `/sessions/{session_id}/problems/{position}/submit` | Final submission: all tests, scored on the server |
| POST | `/sessions/{session_id}/problems/{position}/skip` | Skip the problem (scores 0) |
| GET | `/sessions/{session_id}/submissions` | Submission history of the session |
| GET | `/sessions/{session_id}/submissions/{submission_id}` | Status and evaluation of one submission |
| POST | `/sessions/{session_id}/complete` | Finish the round and send results to the final report |
| GET | `/sessions/{session_id}/results` | Skill-wise results of the round |

## Administrator Router

Prefix `/api/admin/coding`; all endpoints require `X-Admin-Key` matching `ADMIN_API_KEY` (503 if unset or shorter than 16 characters).

[[TABLE:tabA_admin|Administrator router endpoints.]]
| Method | Path | Purpose |
|---|---|---|
| GET | `/execution` | Execution provider health, language status and daily usage |
| POST | `/execution/refresh-languages` | Re-probe language availability |
| POST | `/dataset/validate` | Validate coding dataset sources (no execution, no writes) |
| GET | `/dataset/report` | Last generated dataset quality report |
| POST | `/dataset/import` | Import the catalogue (dry run by default; `apply=true` writes in one transaction) |
| GET | `/dataset/import-logs` | Recent import log entries |
| GET | `/problems` | Paginated list of coding problems with filters |
| PATCH | `/problems/{problem_id}` | Activate or deactivate a problem |
| GET | `/roles/{role_id}/blueprint` | Read a role's coding blueprint |
| PUT | `/roles/{role_id}/blueprint` | Replace a role's coding blueprint |
