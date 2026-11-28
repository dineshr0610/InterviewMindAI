# Stage 1 real-world resume analysis: debug report

Date 2026-11-28, branch `feature/data-repair` (local only; nothing pushed or merged).
Statuses: **PASS**, **FAIL**, **BLOCKED**, **NOT TESTED**.

The real resume used for diagnosis is your own PDF in `meadia/`. It was read, never modified,
copied or uploaded anywhere outside this machine. No resume text or personal details are reproduced here;
only counts, scores and skill names.

## 1. Root cause of the original failure

The app *ran*, but Stage 1 produced a misleading result for a real resume. I reproduced it through
the running API (`/api/interview/resume/upload` → `/api/interview/resume/analyze`):
**Frontend Developer = 18.1 / 100**, project experience 9.2 %, "Tailwind CSS" reported missing although the
resume names Tailwind four times. (Your screenshot showed 30.6; the current backend returned 18.1 for the same
file, so the screenshot came from an older backend process. That earlier state could not be reproduced.)

There was no single cause. These defects stacked up, each confirmed with runtime evidence:

| # | Layer | Defect (evidence) | Effect |
|---|---|---|---|
| 1 | Extraction / sections | "Volunteering & Leadership" was not a known heading → its entries were parsed **as projects** | Volunteering counted as project evidence |
| 2 | Extraction / items | A URL line (`<name>.ccbp.tech`, `github.com/...`) became a **new project** and took the real project's bullets; a project title ≥ 75 characters was not recognised as a title; a stray icon glyph (`/`, `♂`) in front of a title made it look like a continuation line | 3 projects were split into 6 fragments; a later project merged into the previous one |
| 3 | Skill aliases | Only 25 alias entries for 173 canonical skills: "Tailwind" ≠ "Tailwind CSS", "Vue.js"/"vuejs", "Postgres", "nextjs", "springboot"… | Clear evidence reported as **missing** |
| 4 | False evidence | The JavaScript alias `js` matched inside "Vue.js"/"Node.js" and was reported as an explicit mention | Wrong phrase shown as proof |
| 5 | Evidence choice | Any explicit mention always beat stronger indirect evidence: "JavaScript" in a skills list (0.75) beat Vue.js used in a project (0.85) | Practical use hidden |
| 6 | Role data | Frontend: TypeScript was the **only** member of a "pick 1" language group → **mandatory**. Frameworks required 2 of React/Angular/Vue/Next. Full stack forced TS/Python/Java even though JavaScript/Node serves the backend | A JavaScript + Vue candidate was penalised for "missing" TypeScript and a second framework |
| 7 | Scoring | Required vs preferred (stored in `role_skills.requirement`) was **ignored**: the Stage 1 view dropped it. Project and experience scores divided by the whole ~30-skill universe and ignored alternative groups (React **and** Angular **and** Vue all counted as needed) | Strong project evidence scored 9 %; scores unrealistically low; nice-to-haves weighed as much as must-haves |
| 8 | Integration | `fetchResumeAnalysis` swallowed errors (`console.warn`); when the backend was unreachable on a role change, the **previous role's score stayed on screen** | Stale and silent results |
| 9 | Integration | AI status `disabled` was rendered as the warning "AI assessment unavailable" and "Baseline matching only" | Looked like a failure when it was the configured mode |
| 10 | Integration | The legacy keyword matcher still decided Stage 2's `question_mode`/`role_relevance` | Two analysers still steered behaviour |
| 11 | Ambiguity | Lowercase "react" (the verb: "react quickly to…") matched React; indirect rules skipped the ambiguity check | False positive on non-technical resumes |

Data-pipeline defect found while verifying (**reported to the dataset session, which fixed it**, with regression test `test_link_table_changes_are_updated_not_reported_unchanged`):
`app/data/importer.py` never updates existing rows of link tables that have no hash column (`role_skills`,
`coding_test_cases`, …). A re-import reports them `unchanged`, so **requirement/group changes never reach the
database**. Verified: an import into a scratch copy reported `role_skills unchanged=258` after the requirement
changes above.

## 2. Files and functions changed

| File | Change |
|---|---|
| `backend/app/resume_processing/parser.py` | New `activities` section (volunteering, leadership, extracurricular); combined headings ("X & Y"); letter-spaced headings ("P R O J E C T S"); "Awards"/"Honors" headings; `_is_url_line` (links attach to their item, never start one, never glue onto a bullet); `_looks_like_item_title` (long titles); `_ICON_PREFIX` strips icon glyphs; `_is_continuation` treats separator/date lines as titles |
| `backend/app/resume_processing/evidence.py` | `WORD_PREFIX` (a match preceded by "." is part of another name); `skill_variants()` ("X.js" ↔ "xjs" ↔ "x js", hyphen ↔ space); frontend rules (JavaScript ← React/Vue/Angular/Node/Next/TS, State Management, Component Architecture, DOM, Responsive Web Design with Tailwind/Bootstrap **implied only**, Git ← GitHub **implied only**); `activities` section confidence 0.80; ambiguity check applied to indirect rules; React verb rule; clearer "equivalent" reason |
| `backend/app/resume_processing/matcher.py` | `_match_single_skill`: strongest evidence wins (ties → explicit), aliases include `skill_variants`; umbrella terms ("API") already covered by a matched role skill are not listed as other skills |
| `backend/app/resume_processing/normalizer.py`, `extractor.py` | Same variants and `WORD_PREFIX` |
| `backend/app/resume_processing/scorer.py` | **Rewritten: scoring rules v2** (section 5) |
| `backend/app/resume_processing/schemas.py`, `service.py` | New output fields: `required_coverage`, `preferred_coverage`, `practical_evidence`, `resume_completeness`, `missing_sections`, `missing_preferred`, `has_work_experience`, `score_explanation`, `scoring_version` |
| `backend/app/services/interview_service.py` | Stage 2 `question_mode`/`role_relevance` now derived from the canonical Module 1 result |
| `backend/app/data/catalog.py` | `technical_roles_view` exposes `_requirements` (required / preferred / option per skill) |
| `backend/app/data/bundle.py` | Supports a `preferred` key in requirement overrides (optional extras: not required, not grouped) |
| `backend/data/sources/roles/role_requirement_overrides.json` | v1.1.0: frontend TypeScript preferred, frontend frameworks "any 1"; full-stack TypeScript/Python/Java preferred |
| `backend/data/sources/roles/skill_aliases.json` | 25 → 55 entries (+72 curated aliases; risky ones such as "aria", "promise", "yarn" deliberately left out) |
| `frontend/src/pages/Home/index.tsx` | Analysis errors shown (`analysis-error` alert); only the latest request may update the screen; failed re-analysis clears the old result; submit does not silently continue after a failed analysis |
| `frontend/src/components/interview/PreInterviewAnalysisModal.tsx` | "How this score was calculated" panel (required, preferred, practical, completeness, plus explanations); AI "turned off" shown as neutral info; evidence list open by default; preferred gaps marked "(preferred)"; "Other skills found (not required for this role)" |
| `frontend/src/services/api.ts` | Unreachable backend → "Cannot reach the backend at … Check that it is running" |
| Tests | `tests/test_resume_real_world_regressions.py` (new, 14 tests); `tests/test_deterministic_scoring_v3.py` rewritten for v2 (13 tests); `tests/fixtures/resume_cases.py` +4 cases (18 total); stronger metrics guard |

The four stages were otherwise untouched; the only Stage 2 change is item 10 above.

## 3. Before → after

### Real resume, all 10 roles (canonical analyser; live API on a database-backed server)

| Role | Before | After | Required | Preferred | Practical | Matched / partial |
|---|---|---|---|---|---|---|
| Full Stack Developer | 36.2 | **54.7** | 62.6 | 37.5 | 45.9 | 14 / 3 |
| Backend Developer | 33.1 | **51.0** | 49.1 | 75.0 | 41.2 | 12 / 4 |
| Frontend Developer | **18.1** | **38.9** | 47.7 | 14.2 | 32.7 | 9 / 2 |
| Python Developer | 16.8 | 24.1 | 21.7 | 50.0 | 14.2 | 7 / 0 |
| AI Engineer | 10.7 | 23.4 | 15.6 | 75.0 | 11.2 | 5 / 0 |
| Machine Learning Engineer | 12.2 | 20.2 | 18.8 | 50.0 | 5.6 | 6 / 0 |
| Database Developer | 14.1 | 18.0 | 20.6 | 18.8 | 11.2 | 5 / 0 |
| Java Developer | 13.1 | 17.6 | 20.0 | 18.8 | 11.2 | 5 / 0 |
| Data Analyst | 11.9 | 14.8 | 22.6 | 0.0 | 5.0 | 5 / 0 |
| DevOps / Cloud Engineer | 11.0 | 14.8 | 17.6 | 16.7 | 6.8 | 5 / 0 |

Interpretation: a student MERN/Vue resume with projects and no work experience now ranks **Full Stack > Backend > Frontend**,
well above unrelated roles (gap ≥ 14.8 points from Frontend to the best unrelated role, 30.6 points from Full Stack).
Resume completeness is 80 % (no work-experience section, which is reported and not hidden).

Frontend detail after the fix:
- **Matched:** Responsive Web Design (explicit, Projects), JavaScript (equivalent: Vue in a project), HTML, CSS, Git (Skills list), REST API, Vue, Tailwind CSS (Projects), Web Accessibility (Skills).
- **Partial (implied):** HTTP (from REST API) and Component Architecture (from Vue).
- **Missing required:** DOM, Frontend Architecture, Asynchronous JavaScript, Promises, Event Loop, State Management.
- **Missing preferred:** TypeScript, Redux, React Router, npm, Webpack, Vite, Chrome DevTools, Jest, Cypress, React Testing Library.

Before the fix, "js" from "Vue.js" was the JavaScript evidence and Tailwind was missing.

Document structure before → after: projects 6 fragments → **3 projects**; the volunteering section is now separate ("Activities & Leadership").

### Synthetic benchmark (`scripts/evaluate_resume_analysis.py`)

| Metric | Before (14 cases) | After (18 cases) |
|---|---|---|
| Recall of labelled skills | 1.000 | **1.000** |
| Precision of confirmed matches | 1.000 | **1.000** |
| Confirmed false positives | 0 | **0** (the new ambiguous-terms case found one, "react" the verb; fixed) |
| Implied reported as confirmed | 0 | **0** |
| Role checks (relevant ≥ 15 above unrelated) | 12/15 | **18/19** |

The 4 new cases are a fresher with projects only, ambiguous terms, equivalent names and a Python developer.
The one remaining miss is `alternative_names`: Full Stack 24.8 vs Backend 17.0, which ranks correctly but with a 12.3-point gap.
I left that label unchanged rather than tuning to it.

## 4. Real upload tests

| Test | Result |
|---|---|
| Real PDF upload through the API (2,312 characters extracted) | **PASS** |
| DOCX upload through the API (built in memory from the same text, never written to disk; 2,338 characters) | **PASS**: identical scores to the PDF for all 10 roles |
| Uploaded text reaches the canonical analyser (API result equals a direct `ResumeProcessingService` call) | **PASS** (automated test) |
| Runtime reads role requirements and skill relationships from the database (verification server: `DATABASE_URL` = scratch copy of the local DB, `DB_FALLBACK_TO_SQLITE=false`; catalogue loaded from the DB, `_requirements` present) | **PASS** on a scratch copy |
| Browser UI (Vite dev server → verification backend): upload, select role, result, modal | **PASS**: UI showed 48.8 for Frontend, exactly the API value (score, five sub-scores, 13 matches); explanations, evidence type, section, confidence and reason shown per skill |
| Browser: backend unreachable during a role change | **PASS** after fix: before, the old score stayed with no error; now "Resume analysis failed: Cannot reach the backend…" and no stale score |
| Browser upload of *your* PDF | **NOT TESTED**: the browser test used the synthetic resume; your PDF was verified through the same API endpoints |
| Your local DB (`interviewmind_local.db`) updated with the new role requirements | **PASS**: after the importer fix the dataset session backed it up (`backups/20261128T100330`) and re-imported. I checked the rows myself: frontend TypeScript is preferred with no group, frameworks need 1, and full-stack TS/Python/Java are preferred. Your resume scored against the real local DB gives the same results as section 3 (Frontend 38.9, Full Stack 54.7) |
| Supabase holds the new role requirements | Reported by the dataset session (its import ran after these source edits; a `--plan` run shows 0 changes). **NOT TESTED** by this session |

The scratch database and the in-memory DOCX are temporary verification artefacts. The verification servers (ports 8011 and 5173) are stopped.
Your own servers on ports 8000 and 3000 were not touched.

## 5. Scoring rules v2 (what each score means)

- **Required skills (60 %):** share of the role's must-have units that the resume evidences. Each unit earns the confidence of its best evidence:
  - project or work use: 0.95;
  - summary: 0.82;
  - skills list: 0.75;
  - equivalent technology: up to 0.85;
  - implied: up to 0.65.

  "Pick N of" groups, such as one frontend framework, count as N units.
- **Preferred skills (15 %):** the same for nice-to-haves. On their own they can never make a strong match (a test asserts preferred-only = 15).
- **Practical evidence (25 %):** required units whose best evidence is use in Projects or Work Experience. A skill that is only listed earns nothing here.
- **Project / work experience (breakdown):** practical evidence split by section. With no work-experience section this is 0 and flagged.
- **Resume completeness:** standard sections present. Shown, but not part of the role match.
- Repeated mentions never add points (tested). Nothing is curved: 100 means every required skill is shown in project or work use. A score of about 50–60 already means most must-haves are evidenced, half of them in practice.

## 6. Remaining limitations

- A backend that was already running keeps its old catalogue and code until it is restarted (`stop.bat`, then `run.bat`).
- Image-only PDFs (no OCR) yield no text; the API says so.
- pypdf splits some letter-spaced words (a title came out with stray spaces). A repair was tried and **reverted** because it corrupted "A/B tests". This is cosmetic only.
- Knowledge concepts that resumes rarely state (Event Loop, Promises, DOM) are reported as missing for frontend unless written. That is honest, but it keeps frontend scores modest for project-only resumes.
- The legacy keyword matcher still supplies Stage 2's question-grounding inventory (topics, evidence snippets). Scores, skill lists and question mode now come from the canonical analyser.
- The canonical skill name "Application Programming Interface" (aliases api/apis) remains in the data; it is hidden when a more specific skill (REST API) covers it.
- `alternative_names` role-separation margin is 12.3 (< 15).

## 7. Tests actually executed

| Suite | Where | Result |
|---|---|---|
| Full backend `pytest` | local; SQLite and source-bundle catalogue; AI mocked | **402 passed, 13 skipped**, 0 failed |
| `test_resume_real_world_regressions.py` (new) | local, including API via ASGI with generated PDF and DOCX | 14 passed |
| `test_deterministic_scoring_v3.py` (rewritten for v2) | local | 13 passed |
| Synthetic benchmark | local | see section 3 |
| Real resume through the live HTTP API, all 10 roles, PDF + DOCX | verification backend on a scratch DB copy | **PASS** |
| Browser UI flow (upload → analyse → modal → error state) | built-in browser against the verification servers | **PASS** |
| Frontend `tsc -b`, `vite build` | local | **PASS** (exit 0) |
| Supabase-backed Stage 1 | not run by this session | **NOT TESTED** (owned by the Supabase session) |
| Real Ollama | not needed (AI analysis is off by default, and the deterministic analysis is authoritative) | **NOT TESTED** |
