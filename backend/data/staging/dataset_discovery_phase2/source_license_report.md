# Source licence report (Phase 2 discovery, 2026-11-29)

87 sources were checked on their own pages by three research passes; nothing was downloaded. Every 'recommended' source's licence was re-checked independently (HF API or the repository LICENSE file) and matched. Other rows are as verified by the research pass; 'unverified' means the page did not say.

Redistribution: 54 yes, 26 unclear, 7 no. Publicly accessible is not the same as redistributable: no licence, NC or ND counts as no/unclear; CC BY-SA requires share-alike; Kaggle data is also subject to Kaggle's terms; scraped job boards carry ToS risk.

## Recommended (licence spot-checked)

| Stage | Source | Licence | Redistribution | Records | URL |
|---|---|---|---|---|---|
| 1-2 resume / job matching | SkillSpan (HF mirror jjzha/skillspan) | CC-BY-4.0 (HF card); GitHub repo kris927b/SkillSpan is MIT | yes | 11543 sentences (train 4800 / validation 3174 / test 3569) | https://huggingface.co/datasets/jjzha/skillspan |
| 1-2 resume / job matching | TechWolf skill-extraction-tech / skill-extraction-house (ESCO-linked SkillSpan) | CC-BY-4.0 | yes | tech: 1457 rows (val 293 / test 1164); house: 1122 rows (val 231 / test 891) | https://huggingface.co/datasets/TechWolf/skill-extraction-tech |
| 1-2 resume / job matching | TechWolf anonymous-working-histories | CC-BY-4.0 | yes | 2164 career paths (train 1720 / val 217 / test 227); up to 17 experiences each | https://huggingface.co/datasets/TechWolf/anonymous-working-histories |
| 1-2 resume / job matching | WorkRB (Work Research Benchmark) | Apache-2.0 (code); bundled datasets keep their own licenses | unclear | Per README e.g. Job2Skill 3039 queries x 13939 targets; SkillMatch-1K 900 queries | https://github.com/techwolf-ai/workrb |
| 1-2 resume / job matching | Djinni Recruitment Dataset - English candidate CVs | MIT (HF card); companion GitHub Stereotypes-in-LLMs/recruitment-dataset is Apache-2.0 | yes | 210250 CVs (English part) | https://huggingface.co/datasets/lang-uk/recruitment-dataset-candidate-profiles-english |
| 1-2 resume / job matching | Djinni Recruitment Dataset - English job descriptions | MIT (HF card) | yes | 141897 job descriptions | https://huggingface.co/datasets/lang-uk/recruitment-dataset-job-descriptions-english |
| 1-2 resume / job matching | MIND Tech Skills & Concepts Ontology | MIT (GitHub license field and README) | yes | unverified | https://github.com/MIND-TechAI/MIND-tech-ontology |
| 3 technical interview | 30-seconds-of-interviews | MIT | yes (keep MIT notice) | 110 entries in questions/ folder (incl. one config file, so ~109 Q+A files) | https://github.com/Chalarangelo/30-seconds-of-interviews |
| 3 technical interview | Fullstack Interview Questions & Answers | MIT | yes (keep MIT notice) | 800+ claimed; README topic table lists 32-50 per topic across 18 topics | https://github.com/ivankupach/fullstack-interview-questions |
| 3 technical interview | Java interview questions and answers (500+) | MIT | yes (keep MIT notice) | 516 numbered questions in README ToC (20 categories) | https://github.com/ViacheslavChernyshov/java-interview-questions-and-answers |
| 3 technical interview | CodePrep Open Interview Questions | CC-BY-4.0 | yes (attribution line required: Questions from CodePrep (https://codeprep.dev), CC-BY-4.0) | 110 questions, 11 technologies | https://github.com/codeprepdev/codeprep-questions |
| 3 technical interview | LLM-Interview-Questions-and-Answers-Hub | Apache-2.0 (GitHub license field) | yes (keep license) | 100+ (per description; README table) | https://github.com/KalyanKS-NLP/LLM-Interview-Questions-and-Answers-Hub |
| 3 technical interview | RAG-Interview-Questions-and-Answers-Hub | Apache-2.0 (GitHub license field) | yes (keep license) | 100+ (per description; README table) | https://github.com/KalyanKS-NLP/RAG-Interview-Questions-and-Answers-Hub |
| 3 technical interview | Amazon Leadership Principles interview guide | CC-BY-4.0 (NOTICE: free repo content only; no trademark rights) | yes (attribution required; must not imply endorsement) | 'More than 90 questions' (README claim, unverified) | https://github.com/design-gurus/amazon-leadership-principles |
| 4 answer evaluation | Mohler ASAG (Texas/UNT data structures, 2011 extended) | CC-BY-4.0 (HF tag; upstream terms not discussed on card) | yes | 2442 unique responses (2273 open-ended + 169 closed-ended); 87 questions | https://huggingface.co/datasets/nkazi/MohlerASAG |
| 4 answer evaluation | DigiKlausur ASAG-Dataset | MPL-2.0 (GitHub API) | yes | 646 entries (per ASAG2024 paper table) | https://github.com/DigiKlausur/ASAG-Dataset |

## Usable with caveats

| Stage | Source | Licence | Redistribution | Caveat |
|---|---|---|---|---|
| 1-2 resume / job matching | Green et al. Benchmark Corpus for Entity Recognition in Job Descriptions | CC-BY-4.0 (GitHub license field) | yes | Crowd labels (noisier than expert); underlying JD text comes from a Kaggle dataset whose own license is unverified; HF mirror (cc-by-4.0) exposes only skill tag |
| 1-2 resume / job matching | SkillSkape (JobSkape synthetic job postings) | HF card: no license tag; GitHub magantoine/JobSkape: MIT | unclear | Synthetic text; MIT covers the code repo while the HF data card states no license (confirm with authors before redistribution); ESCO labels not our 173 skills |
| 1-2 resume / job matching | TechWolf skill-extraction-techwolf | CC-BY-4.0 | yes | Small; generic (not tech-specific) distribution; test only |
| 1-2 resume / job matching | TechWolf graded skill-extraction sets (Tech/House/TechWolf/SkillSkape-graded) | CC-BY-4.0 | yes | Graded against ESCO not our skills; recent with little community use yet |
| 1-2 resume / job matching | TechWolf Synthetic-ESCO-skill-sentences | CC-BY-4.0 | yes | Synthetic, one skill per sentence; ESCO-centric with few modern tool names |
| 1-2 resume / job matching | Stack Overflow Developer Survey | ODbL 1.0 (database), DbCL 1.0 (contents) | yes | ODbL share-alike applies to derived databases; self-selected respondents; usage is not job requirement |
| 1-2 resume / job matching | Synthetic resumes with quality tiers (asenion-ai sampled-local-resumes) | Apache-2.0 | yes | Quality tiers are folder names with undocumented criteria; generator unknown; not loadable via datasets-server |
| 1-2 resume / job matching | JobAnalyze job descriptions (JobSelect) | MIT (tag) | yes | No card text; source and labelling method unknown; small |
| 1-2 resume / job matching | U.S. Technology Jobs on Dice.com | CC BY-SA 4.0 (Kaggle) | yes | 2017 data with outdated stacks; scraped site ToS may differ; ShareAlike obligations |
| 1-2 resume / job matching | Job Dataset (synthetic, ravindrasinghrana) | CC0 (Kaggle) | yes | Synthetic; generator and realism undocumented; includes gender preference field |
| 1-2 resume / job matching | Job Title and Job Description Dataset (kshitizregmi) | CC0 (Kaggle) but description says research/educational use only | unclear | CC0 label conflicts with third-party scraped content and 'research only' wording |
| 1-2 resume / job matching | Recruitment dataset (surendra365) | ODbL (database), DbCL (contents) | yes | Label method undocumented; demographic columns risk biased models; mixed provenance |
| 3 technical interview | in28minutes spring-interview-guide | MIT | yes (keep MIT notice) | Written answers not confirmed in README (may be in notes.md/PDF - unverified); dated (SOAP heavy) |
| 3 technical interview | test-your-sysadmin-skills | MIT | yes (keep MIT notice) | Many answers missing or link to Quora/StackExchange (linked texts are not MIT); trimming needed |
| 3 technical interview | react-interview (Pau1fitz) | MIT (GitHub license field; README has no license section) | yes (keep MIT notice) | Small; some answers dated (class components) |
| 3 technical interview | Front End Interview Handbook | MIT | yes (keep MIT notice) | Trivia answers respond to the h5bp list (already reviewed); heavy GreatFrontEnd promotion; count unverified |
| 3 technical interview | front-end-interview-questions (wwwebman) | MIT | yes (keep MIT notice) | Answer coverage unverified; small |
| 3 technical interview | Frontend Interview Prep (sumitsingh4411) | MIT | yes (keep MIT notice) | Mostly a question INDEX pointing to external resources; few fully solved; promotes a paid site (UIRound); provenance of prep sheets unclear |
| 3 technical interview | Python-Interview-Questions (kh4sh3i) | CC0-1.0 (GitHub license field) | unclear (CC0 claimed; sources not stated, provenance unverified) | Possible copy from other sites/repos so CC0 may not be valid; dated |
| 3 technical interview | Backend-NodeJS-Golang-Interview_QA | MIT | yes (keep MIT notice) | Dated (2021); sources not stated; Go is not a platform role |
| 3 technical interview | nodejs-interview-questions (aswanth6000) | MIT | yes (keep MIT notice) | Extremely large single README suggests templated/AI-generated text; heavy dedup and review needed |
| 3 technical interview | data-science-interview-questions-and-answers | MIT | unclear (MIT on repo but README cites a Google Doc as source) | Small; derived source; overlaps staged alexeygrigorev set |
| 3 technical interview | ai-engineering-interview-questions (Outcome School) | Apache-2.0 | yes (keep license) | Answers are links to videos/blog, not text; question-only for import |
| 3 technical interview | machine-learning-interview-questions (Outcome School) | Apache-2.0 | yes (keep license) | Answers are external links only |
| 3 technical interview | Microservices interview questions (DesignGurus) | CC-BY-4.0 | yes (attribution required) | Very new; count unverified; marketing tone |
| 3 technical interview | Concurrency interview guide (DesignGurus) | CC-BY-4.0 | yes (attribution required) | Very new; count unverified |
| 3 technical interview | Frontend system design interview (DesignGurus) | CC-BY-4.0 | yes (attribution required) | Guide format, few discrete questions |
| 3 technical interview | Data Engineering Interview Questions (datadriven) | CC-BY-SA-4.0 | yes WITH share-alike (derivatives must be CC BY-SA) | Repo holds titles/metadata only; full problem text and solutions are on vendor site (not covered); share-alike |
| 3 technical interview | advanced-java (doocs) | CC-BY-SA-4.0 | yes WITH share-alike | Chinese language (translation needed); share-alike |
| 3 technical interview | CrackingTheSQLInterview | MIT (GitHub license field) | yes (keep MIT notice) | Not discrete Q+A format; large share of non-Latin-script text (language unverified) |
| 3 technical interview | Synth_Java-Interview | MIT | yes | Synthetic; casual low-depth answers |
| 4 answer evaluation | ASAG2024 combined benchmark | no single licence; card says source dataset licences apply | unclear | mixed per-source licences; heterogeneous scales collapsed to 0-1; mostly science rows; CU-NLP and Stita upstream terms not verified |
| 4 answer evaluation | Beetle (SemEval-2013 Task 7 SRA) | CC-BY-4.0 (HF tag) | yes | not computing; categorical labels not numeric scores; very short answers |
| 4 answer evaluation | EngSAF (Engineering Short Answer Feedback) | no licence (GitHub API null); README terms: on request, purpose-limited, redistribution prohibited | no | access by request; feedback is LLM-generated not human; 3-level labels |
| 4 answer evaluation | RiceChem (Automated Long Answer Grading) | no licence (GitHub API null); dataset via Google form | unclear | chemistry not computing; access by request; licence unstated |
| 4 answer evaluation | SAF Micro Job German | CC-BY-4.0 | yes | German; non-technical domain; only 8 questions |
| 4 answer evaluation | HelpSteer2 | CC-BY-4.0 | yes | LLM responses not candidate answers; not interview-specific; domain mix not classified |
| 4 answer evaluation | Prometheus Feedback Collection | CC-BY-4.0 | yes | not human-scored; synthetic; general domain |

## Not suitable

See `rejected_records.csv` (reason per source).

## Obligations if collected
- CC BY 4.0 / MIT / Apache-2.0: keep attribution and licence text with every record (`license`, `attribution`, `source_url`).
- MPL-2.0 (DigiKlausur): file-level copyleft; keep modified files under MPL.
- Real-person data (Djinni CVs, working histories): PII scan and privacy review before any use; keep isolated.