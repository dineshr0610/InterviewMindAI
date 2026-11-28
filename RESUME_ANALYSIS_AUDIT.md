# Stage 1 resume analysis audit

The full pipeline was traced: upload → validation → PDF/DOCX extraction → cleaning → sections → skill extraction →
project and experience items → role matching → scoring → recommendations → API → frontend.

## Bugs found and fixed

| # | Step | Bug (root cause) | Fix |
|---|---|---|---|
| 1 | Sections | PDF extraction wraps long bullets; each short continuation line became a **new project/role item**, fragmenting project and experience evidence | Continuation lines are joined to their bullet (`parser._is_continuation`) |
| 2 | Extraction | A corrupt or encrypted PDF raised from the PDF reader inside the analyser | Returns no text and logs the error type; the upload endpoint answers 400 "Unable to read" |
| 3 | Skills | Case-insensitive matching made **"Go" match "go live" and "Go-to"**, and **"R" match "R&D"** | Ambiguous names (Go, R, C, TS) are matched case-sensitively with context rules |
| 4 | Skills | Concept associations used raw substrings: "ml" ⊂ "html", "rag" ⊂ "storage" | Whole-word matching with plural endings |
| 5 | Skills | A duplicate `"machine learning"` dictionary key silently discarded half its evidence phrases | Merged |
| 6 | Evidence | When no snippet was found the matcher **invented evidence text** ("Demonstrated knowledge of X") | Removed; every evidence string is verbatim resume text |
| 7 | Evidence | Snippet search returned the *first* section in dictionary order (Summary beat Projects); a label mismatch meant the work-experience confidence boost never applied | Strongest section wins; section-based confidence |
| 8 | Evidence | Skills-list mentions counted the same as demonstrated use | Confidence: project/work 0.95, summary 0.82, certifications 0.80, **skills list 0.75**, education 0.70 |
| 9 | Evidence | Related technologies were treated as proof (GraphQL/REST/gRPC ⇒ "API Design" confirmed) | Evidence types: **explicit**, **equivalent** (Kafka ⇒ Message Queues, capped 0.85) and **implied** (GraphQL ⇒ API Design, capped 0.65, so a *partial* match only). Each match carries the matched phrase, section and reason |
| 10 | Matching | Every alternative language or framework counted as required (a Go/TypeScript backend engineer was "missing" Java, C#, Python, .NET…) | Alternative groups (any N of a group), plus per-role must-haves in `role_requirement_overrides.json` (HTML/CSS/JS for frontend, SQL for data roles) |
| 11 | Matching | Clear evidence missed: Kafka → Message Queues, PostgreSQL → SQL, distributed locks → Concurrency, Golang → Go, k8s → Kubernetes, "A/B tests" | Curated equivalent rules and aliases |
| 12 | Matching | Catalogue ids with underscores (`machine_learning_engineer`, `full_stack_developer`, …) did not resolve; "ui" matched inside other words | Fixed; one ML role id everywhere |
| 13 | Scoring | Partial evidence earned zero credit | Proportional credit at its (lower) confidence |
| 14 | Consistency | **Two analysers ran side by side.** The legacy keyword matcher's `resume_strength`/skill lists fed Stage 2 and 4 while Module 1's score was shown in Stage 1 (live run: 23 vs 47.6 for the same resume) | Module 1 is the only source; resume strength = how well the role's skills are *demonstrated* in projects and work |
| 15 | Honesty | No resume → `resume_strength = 0` was reported in Stage 4 as a *measured* zero | `null` → "Not measured" |
| 16 | Honesty | AI analysis timeouts: the deterministic result was returned but the UI said "AI assessment unavailable" even while the analysis was still running | `ai_analysis_status` (`ready`/`pending`/`failed`/`disabled`) shown in the UI; AI analysis is off by default on 4 GB GPUs |
| 17 | Frontend | Partial (implied) matches were never displayed; missing skills were silently truncated to 8; no evidence type or reason | Partial evidence listed separately as "suggested, not proven"; all missing skills shown; type, section, confidence and reason per match |
| 18 | Dependencies | `python-docx` (DOCX extraction) was not in `requirements.txt` | Added |
| 19 | Upload | The whole file was read before the size check; `.doc` was accepted but could not be parsed | Bounded read; `.doc` rejected |

## Synthetic labelled test set

`backend/tests/fixtures/resume_cases.py` has 14 fictional resumes: strong backend, strong frontend, full stack,
ML engineer, DevOps/cloud, Java/Spring, Python backend, alternative skill names, weak/vague evidence, an unrelated
chef, data analyst, cybersecurity, mobile (Android) and a poorly formatted one. Each has labels for **must detect**,
**must not detect** (false-positive traps) and **implied only**, plus relevant and unrelated roles.
Document edge cases are generated inside tests: a text PDF, PDF wrapped lines, corrupt/empty/garbage PDFs, an image-only PDF, a DOCX with tables, and the upload endpoint itself.
**No real CV is used** by any test any more.

`python scripts/evaluate_resume_analysis.py` scores every resume against all 10 roles.

### Before / after (same fixtures, same script)

"Before" is the state at the start of this phase (tag `backup/pre-data-repair`), which already included the
previous phase's word-boundary fixes. The labels are mine and the set is small (14 resumes, ~150 labelled skill
decisions), so treat these numbers as regression signals, not benchmark claims.

| Metric | Before | After |
|---|---|---|
| Recall of labelled must-detect skills | 0.971 | **1.000** |
| Precision of confirmed matches (labelled skills) | 0.978 | **1.000** |
| Confirmed false positives | 3 (Go ×2, R) | **0** |
| Implied evidence reported as confirmed | 1 (API Design) | **0** |
| Role checks (relevant role ≥ 15 points above unrelated; weak/unrelated stay low) | 12/15 | 12/15 |

| Resume | Best role, before | Best role, after |
|---|---|---|
| strong_backend | Backend 53.5 | Backend 55.3 |
| strong_frontend | Frontend 49.7 | Frontend 51.6 |
| ml_engineer | ML 50.6 | ML 52.8 |
| devops_cloud | DevOps 38.5 | DevOps 43.0 |
| java_spring | Java 41.0 | Java 44.9 |
| data_analyst | Data Analyst 39.0 | Data Analyst 45.4 |
| weak_evidence (skills list only) | 16.8 | **10.8** (listed-only skills no longer score like demonstrated ones) |
| unrelated_chef | 3.7 | **0.0** |

The three role checks that still miss the 15-point margin (full_stack, alternative_names, poorly_formatted) all rank the
correct role **first**. They are just closer than 15 points to an unrelated role. I left them failing rather than relabelling.

## Scoring (explainable)

`role_match_score` = weighted average of five deterministic sub-scores, re-normalised over the measurable ones.
Weights (`scorer.py`): core skills 0.25, technical concepts 0.20, frameworks/tools 0.15, project evidence 0.20, work-experience evidence 0.20.
Each sub-score = Σ (best confidence per required skill) / number of required units. Alternative groups contribute their
`group_min` units, not one per option. Repeated mentions add nothing, because only the strongest evidence per skill counts.
`resume_strength` = mean of the project and work-experience sub-scores (evidence depth).

## Remaining limitations

- **Calibration.** Strong, well-matched resumes score about 45–55, because every role lists 23–32 skills and concepts and few resumes mention most of them. Ordering is correct, but the absolute number reads low. Recommended next step: display bands calibrated on a larger labelled set (for example, strong ≥ 45) rather than raw percentages.
- Image-only (scanned) PDFs yield no text; there is no OCR. The API says the file could not be read.
- The evidence rules are curated English phrases; unusual phrasing can still be missed (it falls into "missing", never into a false match).
- AI qualitative analysis is optional and off by default on 4 GB GPUs (`RESUME_AI_MODE`).
