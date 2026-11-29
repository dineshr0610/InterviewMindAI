# New dataset statistics

**Records collected in Phase 2: 0.** Collection waits for source approval (no downloads were made).

| Stage | Recommended | With caveats | Not suitable |
|---|---:|---:|---:|
| 1-2 resume / job matching | 7 | 12 | 9 |
| 3 technical interview | 7 | 19 | 13 |
| 4 answer evaluation | 2 | 7 | 11 |

Total sources catalogued: 87 (plus 36 reviewed in Phase 1, listed in `../dataset_expansion_2026-11-29/README.md`).

Record counts below are as stated by each source, not measured by us:

| Recommended source | Stated records | Format |
|---|---|---|
| SkillSpan (HF mirror jjzha/skillspan) | 11543 sentences (train 4800 / validation 3174 / test 3569) | JSON; BIO token tags (tags_skill, tags_knowledge, source) |
| TechWolf skill-extraction-tech / skill-extraction-house (ESCO-linked SkillSpan) | tech: 1457 rows (val 293 / test 1164); house: 1122 rows (val 231 / test 891) | CSV (sentence, span, sub_span, label) |
| TechWolf anonymous-working-histories | 2164 career paths (train 1720 / val 217 / test 227); up to 17 experiences each | CSV (title_i, description_i, start_i, end_i, ESCO_uri_i, ESCO_title_i) |
| WorkRB (Work Research Benchmark) | Per README e.g. Job2Skill 3039 queries x 13939 targets; SkillMatch-1K 900 queries | Python toolkit that downloads ontologies/datasets |
| Djinni Recruitment Dataset - English candidate CVs | 210250 CVs (English part) | Parquet (Position, Primary Keyword, Experience Years, English Level, Highlights, CV text) |
| Djinni Recruitment Dataset - English job descriptions | 141897 job descriptions | Parquet (Position, Long Description, Company Name, Exp Years, Primary Keyword, English Level, Published) |
| MIND Tech Skills & Concepts Ontology | unverified | Ontology files (format details unverified) |
| 30-seconds-of-interviews | 110 entries in questions/ folder (incl. one config file, so ~109 Q+A files) | Markdown (one file per question) |
| Fullstack Interview Questions & Answers | 800+ claimed; README topic table lists 32-50 per topic across 18 topics | Markdown per topic folder |
| Java interview questions and answers (500+) | 516 numbered questions in README ToC (20 categories) | Markdown (README index; answers in eng/ ua/ ru/ folders + GitHub Pages) |
| CodePrep Open Interview Questions | 110 questions, 11 technologies | JSON + JSON Schema |
| LLM-Interview-Questions-and-Answers-Hub | 100+ (per description; README table) | Markdown (index + Interview_QA/*.md answers) |
| RAG-Interview-Questions-and-Answers-Hub | 100+ (per description; README table) | Markdown (index + Interview_QA/*.md answers) |
| Amazon Leadership Principles interview guide | 'More than 90 questions' (README claim, unverified) | Markdown (guides/question-bank.md; principles/) |
| Mohler ASAG (Texas/UNT data structures, 2011 extended) | 2442 unique responses (2273 open-ended + 169 closed-ended); 87 questions | parquet (configs raw/cleaned/parsed/annotations) |
| DigiKlausur ASAG-Dataset | 646 entries (per ASAG2024 paper table) | GitHub repo (file layout not inspected) |