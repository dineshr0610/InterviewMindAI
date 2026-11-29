# Phase 3 source inspection (2026-11-29)
All counts below were computed by `normalize_and_qa.py` from the files in `raw/`. Licence and attribution text was re-read from each download. Privacy counts are regex hits only (emails, phone-like numbers, social-profile links); no values are printed anywhere. Quarantined folders were not opened.
## Download integrity (manifest sha256)
| source | files in manifest | sha256 ok | mismatch | missing in raw/ |
|---|---|---|---|---|
| skillspan | 4 | 4 | 0 | 0 |
| techwolf_skill_extraction_tech | 3 | 3 | 0 | 0 |
| techwolf_skill_extraction_house | 3 | 3 | 0 | 0 |
| techwolf_working_histories | 4 | 4 | 0 | 0 |
| workrb | 1 | 1 | 0 | 0 |
| mind_tech_ontology | 1 | 1 | 0 | 0 |
| thirty_seconds_of_interviews | 1 | 1 | 0 | 0 |
| fullstack_interview_questions | 1 | 1 | 0 | 0 |
| java_interview_qa | 1 | 1 | 0 | 0 |
| codeprep_questions | 1 | 1 | 0 | 0 |
| llm_interview_hub | 1 | 1 | 0 | 0 |
| rag_interview_hub | 1 | 1 | 0 | 0 |
| amazon_leadership_principles | 1 | 1 | 0 | 0 |
| digiklausur_asag | 1 | 1 | 0 | 0 |

Mismatch/missing for zipped repos means the manifest path basename differs from the zip in raw/ (checked by basename only); treat as 'not verified', not as corruption.
## thirty_seconds_of_interviews
- URL: https://github.com/Chalarangelo/30-seconds-of-interviews  
- Licence: MIT
- Phase 2 catalogue stated count: 110 entries in questions/ folder (incl. one config file, so ~109 Q+A files)
- Actual raw counts: question_md_files: 109; data/questions.json entries: 103
- Raw privacy scan: files_scanned: 117; non_example_emails: 2; example_domain_emails: 0; phone_like_numbers: 0; social_profile_links: 4
- Identity: README/package.json and LICENSE (MIT, Copyright (c) 2018 Stefan Fejes); downloaded from Chalarangelo/30-seconds-of-interviews (README badges point at the 30-seconds org).
- Structure: questions/*.md (### question, #### Answer, #### Good to hear, ##### Additional links, <!-- tags --> and <!-- expertise: 0|1|2 --> comments; template defines 0 easy / 1 intermediate / 2 hard). data/questions.json is a build artifact holding only 103 entries; 6 Q/A md files are missing from it, so the md files are the source of truth.
- Third-party content: one answer (accessibility-aria) carries 'Credit: W3C ARIA 1.1 Combobox example' for its code sample (W3C document licence, not MIT); several answers link to StackOverflow but quote no text. Flagged via the third-party heuristic.
- Privacy: no personal data in content (author credit only).
- Limits: dated (2018-2022 era, pre-React 19), frontend/JavaScript only.

## fullstack_interview_questions
- URL: https://github.com/ivankupach/fullstack-interview-questions  
- Licence: MIT
- Phase 2 catalogue stated count: 800+ claimed; README topic table lists 32-50 per topic across 18 topics
- Actual raw counts: ### N. headings in topic READMEs: 817; README total claim: 817
- Raw privacy scan: files_scanned: 22; non_example_emails: 0; example_domain_emails: 31; phone_like_numbers: 0; social_profile_links: 0
- Identity: README title 'Fullstack Interview Questions & Answers', LICENSE MIT Copyright (c) 2026 Ivan Kupach; repo ivankupach/fullstack-interview-questions.
- Structure: 18 topic folders, each README.md has '### N. question' blocks with a level badge (Junior/Middle/Senior), #hashtags, a markdown answer and '[Back to top]'; 155 Mermaid .mmd + 156 PNG diagrams referenced by answers (images not imported, the answer text keeps the image links).
- No statement of copying from third parties. Very new repo (2026) with highly uniform style; AI-assisted authorship is plausible but cannot be verified, so nothing is labelled ai_generated; content stays 'publicly_sourced' and 'unverified'.
- Privacy: no personal data found (regex scan; example-domain emails in code samples only).

## java_interview_qa
- URL: https://github.com/ViacheslavChernyshov/java-interview-questions-and-answers  
- Licence: MIT
- Phase 2 catalogue stated count: 516 numbered questions in README ToC (20 categories)
- Actual raw counts: eng question files: 516; eng topic folders: 20; ru files (partial, ignored): 283
- Raw privacy scan: files_scanned: 566; non_example_emails: 1; example_domain_emails: 57; phone_like_numbers: 0; social_profile_links: 0
- Identity: README 'Java Interview Questions and Answers', LICENSE MIT Copyright (c) 2026 Viacheslav Chernyshov.
- Structure: eng/<N. Topic>/<NN. Title>.md, one question per file, answers in three layers (Junior/Middle/Senior + 'Interview Cheat Sheet' + tricky questions); per-topic '00. Section Navigator.md' gives 1-3 star difficulty used for the difficulty mapping (1 easy, 2 medium, 3 hard). Titles are topic phrases ('Why String is Immutable'), not always question sentences.
- Only English (eng/) was used. ru/ is partial on disk (Windows path-length extraction failure) and was ignored; the ua/ folder referenced by README is not present in the extracted tree.
- No third-party copying statement in README/LICENSE, but answers embed code labelled as OpenJDK/HotSpot or PostgreSQL source excerpts (OpenJDK is GPL-2.0 with Classpath Exception, not MIT): explicit 'source:'/'excerpt from' cases go to pending review, other '// OpenJDK ...' code comments are flagged (code_comment_cites_upstream_source). Answers are very long (whole file bodies incl. related-question link footers); quality and accuracy unverified.

## codeprep_questions
- URL: https://github.com/codeprepdev/codeprep-questions  
- Licence: CC-BY-4.0
- Phase 2 catalogue stated count: 110 questions, 11 technologies
- Actual raw counts: questions: 110; questionCount field: 110
- Raw privacy scan: files_scanned: 4; non_example_emails: 0; example_domain_emails: 0; phone_like_numbers: 0; social_profile_links: 0
- Identity: README 'CodePrep Open Interview Questions', LICENSE CC-BY-4.0 full text, data/questions.json metadata license CC-BY-4.0, attribution 'CodePrep - https://codeprep.dev'.
- Required attribution line (README): 'Questions from CodePrep (https://codeprep.dev), CC-BY-4.0.' This line is used verbatim in every record plus a change note.
- Structure: one JSON object with 110 questions across 11 technologies, 7 formats (MCQ_SINGLE, MCQ_MULTI, TRUE_FALSE, CODE_OUTPUT, FIND_THE_BUG, SHORT_ANSWER, FLASHCARD), difficulty 1-5 (intro/easy -> easy, medium -> medium, hard/expert -> hard). The answer object is rendered deterministically into reference_answer text (correct option text / value / expected output + verbatim explanation).
- README says the sample is 'regenerated from the same source' / 'generated from the upstream bank'; how the upstream bank was authored is not stated (AI generation cannot be excluded, not verifiable). Quiz formats (MCQ/TF) are not open interview questions; flagged.

## llm_interview_hub
- URL: https://github.com/KalyanKS-NLP/LLM-Interview-Questions-and-Answers-Hub  
- Licence: Apache-2.0
- Phase 2 catalogue stated count: 100+ (per description; README table)
- Actual raw counts: Q headings in Interview_QA: 115; README table rows: 115
- Raw privacy scan: files_scanned: 42; non_example_emails: 0; example_domain_emails: 0; phone_like_numbers: 0; social_profile_links: 78
- Identity: README '100+ LLM interview questions', LICENSE Apache-2.0; each file starts 'Authored by Kalyan KS' with Twitter/LinkedIn links (author attribution, kept out of records).
- Structure: Interview_QA/QA_a-b.md, '## Q<n>: question' + '### Answer'; promotional sections (newsletter, toolkit, book with discount code) stripped. README advertises a paid book with the same questions; the free repo content is what the Apache-2.0 licence covers.
- Apache-2.0 obligations: keep a copy of the licence, state changes (done in attribution), no NOTICE file present.
- Within-source duplicate: Q11 and Q34 are the identical question.

## rag_interview_hub
- URL: https://github.com/KalyanKS-NLP/RAG-Interview-Questions-and-Answers-Hub  
- Licence: Apache-2.0
- Phase 2 catalogue stated count: 100+ (per description; README table)
- Actual raw counts: Q headings in Interview_QA: 105; README table rows: 105
- Raw privacy scan: files_scanned: 38; non_example_emails: 0; example_domain_emails: 0; phone_like_numbers: 0; social_profile_links: 70
- Identity: README '100+ RAG interview questions', LICENSE Apache-2.0, same author/format as the LLM hub.
- Structure: 105 Q/A in Interview_QA; README table has 105 rows (README wording sometimes differs slightly from the file heading, file heading used).

## amazon_leadership_principles
- URL: https://github.com/design-gurus/amazon-leadership-principles  
- Licence: CC-BY-4.0
- Phase 2 catalogue stated count: 'More than 90 questions' (README claim, unverified)
- Actual raw counts: question-bank numbered questions: 96; principle pages: 16; sample answers: 16
- Raw privacy scan: files_scanned: 29; non_example_emails: 0; example_domain_emails: 0; phone_like_numbers: 0; social_profile_links: 0
- Identity: README/NOTICE.md: Copyright DesignGurus.io, created by Arslan Ahmad; LICENSE CC-BY-4.0.
- NOTICE restrictions: licence covers only the free repo content (principle pages, question bank, cheat sheets), not paid DesignGurus courses; no rights to DesignGurus/Grokking names or logos; attribution must not suggest endorsement. Required credit: 'Adapted from Amazon Leadership Principles (link) by DesignGurus.io, licensed under CC BY 4.0' plus a statement of changes - used verbatim.
- Trademark: 'Amazon' and the leadership-principle names are Amazon's; the questions themselves are generic STAR prompts. Do not present the data as Amazon material.
- Structure: 16 principle pages, each with 6 questions (=96, same as guides/question-bank.md), 'What the interviewer listens for' bullets (kept as evaluation_hints), a weak/strong table and ONE sample STAR answer per principle (16 exemplar answers, not tied to a single question -> pending review).

## skillspan
- URL: https://huggingface.co/datasets/jjzha/skillspan  
- Licence: CC-BY-4.0
- Phase 2 catalogue stated count: 11543 sentences (train 4800 / validation 3174 / test 3569)
- Actual raw counts: train: 4800; dev: 3174; test: 3569
- Raw privacy scan: files_scanned: 3; non_example_emails: 0; example_domain_emails: 0; phone_like_numbers: 0; social_profile_links: 0
- Identity: HF card jjzha/skillspan (license cc-by-4.0), citation Zhang et al. NAACL 2022.
- Structure: JSON-lines sentences with tokens + BIO tags_skill + tags_knowledge, idx (document) and source tech|house; README counts train 4800 / dev 3174 / test 3569 match the files exactly.
- Third-party content: sentences are from real job postings (StackOverflow job ads = tech, STAR = house) anonymised by the authors with placeholders (<ORGANIZATION>, <ADDRESS>, <LOCATION>, ...). The CC-BY-4.0 grant comes from the dataset authors; underlying posting text belongs to the advertisers.
- Normalised one record per sentence; sentences without any skill/knowledge tag are kept as negatives; placeholder-only sentences and exact (sentence+labels) duplicates are rejected.

## techwolf_skill_extraction_tech
- URL: https://huggingface.co/datasets/TechWolf/skill-extraction-tech  
- Licence: CC-BY-4.0
- Phase 2 catalogue stated count: tech: 1457 rows (val 293 / test 1164); house: 1122 rows (val 231 / test 891)
- Actual raw counts: validation span rows: 293; validation unique sentences: 101; validation LABEL NOT PRESENT: 127; validation UNDERSPECIFIED: 13; test span rows: 1164; test unique sentences: 425; test LABEL NOT PRESENT: 390; test UNDERSPECIFIED: 100
- Raw privacy scan: files_scanned: 2; non_example_emails: 0; example_domain_emails: 0; phone_like_numbers: 0; social_profile_links: 0
- Identity: HF card TechWolf/skill-extraction-tech (cc-by-4.0), Decorte et al. RecSys-in-HR 2022; extension of SkillSpan TECH with ESCO v1.1.0 labels.
- Structure: CSV span rows (sentence, span, sub_span, label incl. 'LABEL NOT PRESENT' and 'UNDERSPECIFIED'); grouped into one record per sentence (labels.spans). Sentences overlap SkillSpan by design.
- README contact email is the dataset maintainer's published contact (not content).

## techwolf_skill_extraction_house
- URL: https://huggingface.co/datasets/TechWolf/skill-extraction-house  
- Licence: CC-BY-4.0
- Phase 2 catalogue stated count: tech: 1457 rows (val 293 / test 1164); house: 1122 rows (val 231 / test 891)
- Actual raw counts: validation span rows: 231; validation unique sentences: 77; validation LABEL NOT PRESENT: 87; validation UNDERSPECIFIED: 8; test span rows: 891; test unique sentences: 326; test LABEL NOT PRESENT: 278; test UNDERSPECIFIED: 45
- Raw privacy scan: files_scanned: 2; non_example_emails: 0; example_domain_emails: 0; phone_like_numbers: 0; social_profile_links: 0
- Identity/structure as the TECH subset but for SkillSpan HOUSE. Contains non-tech postings (healthcare, etc.), so it is less relevant for software roles.

## mind_tech_ontology
- URL: https://github.com/MIND-TechAI/MIND-tech-ontology  
- Licence: MIT
- Phase 2 catalogue stated count: unverified
- Actual raw counts: skills: 3333; concepts: 974; skills with 'type' as string not list: 33; relation links (sum of list fields): 14916
- Raw privacy scan: files_scanned: 30; non_example_emails: 0; example_domain_emails: 0; phone_like_numbers: 0; social_profile_links: 0
- Identity: README 'Tech Skills & Concepts Ontology by MIND', LICENSE MIT Copyright (c) 2025 or-mihai-or-gheorghe.
- Structure: __aggregated_skills.json (3333 skills with synonyms, type, implies*, domains, patterns...) and __aggregated_concepts.json (974 concepts with synonyms, category); per-category files duplicate the aggregate. README stats (3333 skills / 974 concepts / 10897 relations) - skills and concepts match exactly; relation count computed differently (see raw counts).
- Data quality: some 'type' values are strings instead of lists (flagged).

## digiklausur_asag
- URL: https://github.com/DigiKlausur/ASAG-Dataset  
- Licence: MPL-2.0
- Phase 2 catalogue stated count: 646 entries (per ASAG2024 paper table)
- Actual raw counts: rows: 646; questions: 17; grade distribution: {'2': 333, '1': 219, '0': 94}; empty student answers: 39; student notebooks (not processed): 39
- Raw privacy scan: files_scanned: 42; non_example_emails: 0; example_domain_emails: 0; phone_like_numbers: 0; social_profile_links: 0
- Identity: README 'ASAG-Dataset ... exam of neural network course ... University of Applied Sciences Bonn-Rhein-Sieg', 38 students x 17 questions = 646, single human grader, integer 0/1/2; LICENSE MPL-2.0 (a code licence applied to data; file-level copyleft: redistributed copies of the covered file must stay MPL-2.0).
- Structure: asag_dataset.csv (question, student_answer, grades_round, ref_answer + NLP features); grades.csv (per pseudonymous exam id usbNN); 39 student notebooks (not processed).
- Third-party wording: reference answers for Q1, Q2 and Q9 closely follow standard textbook definitions (Haykin, 'Neural Networks'); flagged pending.
- Privacy: students identified only by pseudonymous ids (usbNN) in grades.csv/notebook filenames; no emails found; consent for publishing student exam answers is not documented in the README.

## workrb
- Phase 2 catalogue stated count: Per README e.g. Job2Skill 3039 queries x 13939 targets; SkillMatch-1K 900 queries
- Identity: README 'WorkRB', LICENSE Apache-2.0, NOTICE 'Techwolf WorkRB, Copyright 2025 Techwolf BV'.
- Contents: Python benchmark code only (tasks, metrics, models, tests); no bundled dataset files. Tasks download data at runtime from ESCO and HF datasets (see list); each dataset keeps its own licence. No records produced.
- Python files: 70; task modules: base, classification_base, freelancer_project_matching, graded_beir, job2skill, job2skill, job_similarity, jobnorm, melo, mels, ranking_base, skill2job, skill_extraction, skill_similarity, skillnorm; bundled data files: 0; README task rows: 21
- HF datasets referenced in src: huggingface.co/datasets/Avature/Job-Title-Similarity, huggingface.co/datasets/Avature/MELO-Benchmark, huggingface.co/datasets/Avature/MELS-Benchmark, huggingface.co/datasets/MaltCompany/Freelancer-Project-Matching

## techwolf_working_histories
- Phase 2 catalogue stated count: 2164 career paths (train 1720 / val 217 / test 227); up to 17 experiences each
- Raw privacy scan: files_scanned: 3; non_example_emails: 0; example_domain_emails: 0; phone_like_numbers: 1; social_profile_links: 0
- Identity: HF card TechWolf/anonymous-working-histories, cc-by-4.0; card title says 'Structured Anonymous Career Paths extracted from Resumes' while pretty_name says 'Synthetic ESCO skill sentences' (card inconsistency).
- Structure: wide CSV, one row per career path, up to 17 experiences each with uuid/title/description/start/end/ESCO_uri/ESCO_title; industry column with 24 values that match the categories of a public scraped resume dataset (provenance of the underlying resumes not documented - possible third-party origin).
- Treated as personal-data-adjacent: counted and described only, no normalisation, status pending_privacy_review.
- Career paths per split: {'train': 1720, 'validation': 217, 'test': 227} (total 2164); total experiences: 9919; columns: 122; experiences with ESCO uri: 9919
- Email-like hits in titles/descriptions: 0; phone-like hits: 1
- Experiences per path: {2: 96, 3: 579, 4: 704, 5: 263, 6: 195, 7: 145, 8: 81, 9: 47, 10: 29, 11: 9, 12: 5, 13: 5, 14: 3, 15: 2, 17: 1}
- Industries (24): {'FINANCE': 108, 'SALES': 107, 'ACCOUNTANT': 106, 'BUSINESS-DEVELOPMENT': 106, 'ADVOCATE': 104, 'CHEF': 103, 'CONSULTANT': 103, 'FITNESS': 102, 'INFORMATION-TECHNOLOGY': 102, 'PUBLIC-RELATIONS': 99, 'BANKING': 98, 'HR': 98, 'HEALTHCARE': 98, 'ENGINEERING': 97, 'ARTS': 93, 'AVIATION': 92, 'TEACHER': 91, 'DESIGNER': 90, 'CONSTRUCTION': 88, 'APPAREL': 87, 'DIGITAL-MEDIA': 82, 'AGRICULTURE': 62, 'AUTOMOBILE': 29, 'BPO': 19}
- Status: pending_privacy_review (not normalised).

## Not processed

- quarantine_pending_privacy_review/ (Djinni real CVs/JDs) and quarantine_pending_licence_check/ (Mohler, original README states no licence): not opened.
