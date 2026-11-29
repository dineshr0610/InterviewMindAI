# Dataset expansion, 2026-11-29 (staging only)

This folder holds candidate records for the question bank, answers, evaluation cases and job descriptions.
**Nothing here has been imported.** `data/sources/` and the database are unchanged.

Every record carries:
- its source URL, licence and attribution, or the label `ai_generated`;
- `verification_status: pending_review`.

A reviewer approves records before they are appended to `data/sources/` and imported with `scripts/import_datasets.py --plan`, then `--apply`.

| File | What it is |
|---|---|
| `generate_gap_records.py` | Writes the AI-generated gap records (Claude, this task) |
| `build_staging.py` | Normalises the downloads and generated files into the canonical schema, validates them, de-duplicates them against the existing 3,146 questions, and writes `merged/` (run with `python -I build_staging.py`) |
| `downloads/` | Raw copies of the two CC-BY-4.0 sources, unmodified |
| `merged/candidate_*.jsonl` | Validated candidates |
| `merged/rejected_records.jsonl` | Rejected records, each with a reason |
| `merged/merge_report.json` | Statistics |

## 1. Existing dataset audit (summary)

`docs/DATASETS.md` describes the schema. This audit was run with `scripts/audit_datasets.py` plus a profile of the source files.

| Area | Finding |
|---|---|
| Questions | 3,146 in total: 588 easy, 1,467 medium, 1,091 hard. 1,074 have the vague topic `General`. |
| Provenance | 1,103 `fallback`, 995 AI-drafted, 823 `knowledge_base`, 202 `unknown`, about 23 public. |
| Behavioral | **0** questions. |
| CS fundamentals | Operating systems about 2–15 mentions; DBMS theory 3 to 11 (normalisation); networking 104; OOP about 160. |
| Reference answers | 1,209, all unverified (995 AI drafts). |
| Evaluation cases | 10, covering 4 roles. |
| Job descriptions | None. |
| Synthetic resumes | 20 (test fixtures). |

## 2. Public source catalogue

Two research passes checked each dataset on its own page (Hugging Face API, Kaggle API, GitHub API or official site).
This is not an exhaustive survey. "Unverified" means the page did not state the fact.

### Imported into staging

| Source | Licence | Used for |
|---|---|---|
| [adithegod/asked_before_cs_interview_questions](https://huggingface.co/datasets/adithegod/asked_before_cs_interview_questions) | CC-BY-4.0 | 1,770 questions across 15 subjects; 1,490 in scope. Questions only; the dataset card says drafting was AI-assisted. |
| [alexeygrigorev/data-science-interviews](https://github.com/alexeygrigorev/data-science-interviews) | CC-BY-4.0 | ML and data questions with community-written answers. The README warns to double-check the answers. |

### Recommended next, not yet imported

| Source | Licence |
|---|---|
| sudheerj/reactjs-interview-questions | MIT |
| lydiahallie/javascript-questions | MIT |

These two fill the frontend gap.

Also recommended:
- donnemartin/system-design-primer (CC BY 4.0): prose, needs manual extraction.
- Kaggle lorenzoscaturchio/ml-interview-qa (CC BY 4.0, 119 Q&A).
- yangshun/tech-interview-handbook (MIT): behavioral prompts.
- For stage 4 grading calibration:
  - SAF communication networks (CC-BY-4.0, 2,981 graded answers with feedback);
  - SciEntsBank (CC-BY-4.0).
- For stage 1 skills: O*NET 31.0 (CC BY 4.0, attribution required).

### Usable with caveats

| Source | Caveat |
|---|---|
| TechWolf vacancy-job-to-skill (Apache-2.0) | Noisy skill tags |
| Avature Job-Title-Similarity (Apache-2.0) | — |
| lukebarousse/data_jobs (Apache-2.0) | Data roles only |
| syedmharis SE questions (MIT, 250) | Brief answers; collection method not stated |
| b-mc2/sql-create-context (CC-BY-4.0) | Text-to-SQL items, not interview phrasing |
| MBPP (CC-BY-4.0) and HumanEval (MIT) | Coding benchmarks; LLMs have likely seen them |
| Resume corpora: ResumeAtlas (MIT), Kaggle snehaanbhawal (CC0), Mehyaar NER (MIT), ResumeBench (CC-BY-4.0, gated) | Contain real-looking personal data; need a PII review first |

### Not usable

- **No licence:**
  - Vineeshsuiii / nitinnovtech grading sets;
  - K-areem;
  - Ankshi;
  - cnamuangtoun resume-job fit;
  - sudheerj JavaScript;
  - chiphuyen ml-interviews-book;
  - Devinterview-io.
- **Licence forbids our use:** devops-exercises (CC BY-NC-ND); nudratabbas (NC); Ebazhanov (AGPL, reproduces LinkedIn assessments).
- **Unreliable labels:** netsol (GPT-4o scores, contains PII); nonameee12233 (unclear labels).
- **ESCO:** licence not stated on the download page; check the legal notice before use.
- **MIT Interview dataset:** requires permission.
- **LinkedIn-scraped job sets:** open licences, but the data was scraped, which carries terms-of-service risk.

**Main gap in the public data:** no permissively licensed set of technical interview answers with human scores was found.

## 3. Gap report and what was generated

| Gap | Filled by |
|---|---|
| Behavioral questions (0) | 150 adithegod Behavioral/HR questions, plus 24 AI-generated questions with a STAR rubric and follow-ups |
| OS / DBMS / networking / OOP / DSA fundamentals | adithegod subjects, plus 18 AI-written fundamentals with reference answers and rubrics (46 role rows) |
| ML/data reference answers | 151 community-answered questions (Grigorev) |
| Evaluation cases (10, 4 roles) | 18 AI-written cases (excellent / partial / misconception) for 6 roles: 4 that had none (data analyst, DevOps, full stack, Java) and 2 that had a few (frontend, ML engineer). AI engineer and database developer still have none. |
| Job descriptions (0) | 10 synthetic job descriptions built from each role's catalogue requirements (`generated: true`) |
| Frontend questions | **Still open.** Import sudheerj / lydiahallie (MIT) next. |
| Human-verified answers | **Still open.** This needs human review; it cannot be generated. |

Synthetic resumes were not generated. The 20 labelled fixtures already cover every role, and real-resume corpora need a PII review.

## 4. Results (`merged/merge_report.json`)

Candidate question rows:

| Source | Rows | Unique questions |
|---|---:|---:|
| adithegod | 4,526 | 1,474 |
| Grigorev | 439 | 151 |
| AI-generated | 70 | 42 |
| **Total** | **5,035** | |

One question can map to several roles, so rows exceed unique questions.

Rows per role:

| Role | Rows |
|---|---:|
| backend_developer | 981 |
| full_stack_developer | 679 |
| machine_learning_engineer | 590 |
| java_developer | 526 |
| python_developer | 526 |
| devops_cloud_engineer | 513 |
| data_analyst | 450 |
| ai_engineer | 441 |
| behavioral (all roles) | 174 |
| database_developer | 154 |
| frontend_developer | 1 |

Other candidates:
- **Reference answers:** 485 (439 community-written, 46 AI-generated).
- **Evaluation cases:** 18 (AI-generated).
- **Job descriptions:** 10 (AI-generated).

**Rejected: 365.** Each rejected record has its reason in `merged/rejected_records.jsonl`:
- 280 out-of-scope subjects (aptitude, verbal, guesstimates);
- 61 near-duplicates and 10 exact duplicates of the existing bank or of each other (word Jaccard ≥ 0.8 per role);
- 14 source questions with no community answer.

## 5. Before import

1. Review a sample per source; the adithegod card says drafting was AI-assisted.
2. Decide whether the role fan-out (one subject mapped to several roles) is wanted.
3. Add `license`, `attribution` and `source_record_id` to the import schema or the `dataset_sources` table so attribution survives. CC BY requires attribution.
4. Append the approved records to `data/sources/`, then run `python scripts\import_datasets.py --plan` before `--apply`.
