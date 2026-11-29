# Phase 3 QA report (2026-11-29)

Totals: normalised 19309, accepted 16207, rejected 2889, pending review 213. Existing unique question texts compared against (canonical_questions + reference_answers questions + Phase 1 candidate_questions, normalised): 4810.

All records: source_type=publicly_sourced, verification_status=unverified, review_status=pending_review. Nothing is labelled ai_generated or human_reviewed. `accepted` means 'passed automatic QA', not 'reviewed'.

## Method

- Exact duplicate: lower-case, URLs/markdown/punctuation removed, whitespace collapsed; checked against existing data (reject) and earlier Phase 3 records (reject later copy).
- Near duplicate: word-set Jaccard >= 0.8 (project standard), plus difflib token-set ratio >= 0.95 for pairs with Jaccard in [0.6, 0.8) (rapidfuzz not installed). Near duplicates go to pending review. Counts by method: {'existing/jaccard': 22, 'existing/token_set_ratio': 31, 'phase3/token_set_ratio': 7, 'phase3/jaccard': 13}.
- Invalid reference answers (reject): empty, < 20 chars after removing links/images/HTML, link-only, image-only, placeholder words (TODO, TBD, 'answer here') in short answers. Truncation is a flag only (heuristic: ends without terminal punctuation).
- Pending: possible third-party content (Credit:/Source:/adapted from/... or known textbook wording), privacy hits (non-example emails, phone-like numbers), near duplicates, questions whose code is only in the answer, exemplar answers not tied to one question.
- Roles: explicit topic->role rules in `ROLE_RULES`/`JAVA_EXTRA` of the script; 30s files without tags fall back to the language of the first answer code fence (topic_rule field); '*' only for behavioral; skill/ontology records are role-agnostic resources and get '*'. No valid role -> reject.
- Difficulty: only mapped from source levels (30s expertise 0/1/2, fullstack Junior/Middle/Senior, Java navigator stars 1/2/3, CodePrep intro+easy/medium/hard+expert); otherwise unknown.
- Skill extraction: placeholder-only sentences and identical (sentence + labels) duplicates within a source are rejected; TechWolf sentences overlap SkillSpan by design (flag only).
- DigiKlausur: empty student answers (all graded 0) rejected; Q1/Q2/Q9 pending (textbook wording in reference answer).

## Per-source summary

| source | raw records (as found) | normalised | accepted | rejected | pending | new unique vs canonical+Phase1 | unknown difficulty |
|---|---|---|---|---|---|---|---|
| thirty_seconds_of_interviews | question_md_files: 109; data/questions.json entries: 103 | 109 | 104 | 1 | 4 | 105 | 1% |
| fullstack_interview_questions | ### N. headings in topic READMEs: 817; README total claim: 817 | 817 | 790 | 8 | 19 | 796 | 0% |
| java_interview_qa | eng question files: 516; eng topic folders: 20; ru files (partial, ignored): 283 | 516 | 459 | 4 | 53 | 479 | 0% |
| codeprep_questions | questions: 110; questionCount field: 110 | 110 | 109 | 0 | 1 | 109 | 0% |
| llm_interview_hub | Q headings in Interview_QA: 115; README table rows: 115 | 115 | 110 | 0 | 5 | 114 | 100% |
| rag_interview_hub | Q headings in Interview_QA: 105; README table rows: 105 | 105 | 104 | 0 | 1 | 105 | 100% |
| amazon_leadership_principles | question-bank numbered questions: 96; principle pages: 16; sample answers: 16 | 112 | 93 | 1 | 18 | 93 | 100% |
| skillspan | train: 4800; dev: 3174; test: 3569 | 11543 | 8707 | 2836 | 0 | n/a (no comparable existing set) | 100% |
| techwolf_skill_extraction_tech | validation span rows: 293; validation unique sentences: 101; validation LABEL NOT PRESENT: 127; validation UNDERSPECIFIED: 13; test span rows: 1164; test unique sentences: 425; test LABEL NOT PRESENT: 390; test UNDERSPECIFIED: 100 | 526 | 526 | 0 | 0 | n/a (no comparable existing set) | 100% |
| techwolf_skill_extraction_house | validation span rows: 231; validation unique sentences: 77; validation LABEL NOT PRESENT: 87; validation UNDERSPECIFIED: 8; test span rows: 891; test unique sentences: 326; test LABEL NOT PRESENT: 278; test UNDERSPECIFIED: 45 | 403 | 403 | 0 | 0 | n/a (no comparable existing set) | 100% |
| mind_tech_ontology | skills: 3333; concepts: 974; skills with 'type' as string not list: 33; relation links (sum of list fields): 14916 | 4307 | 4307 | 0 | 0 | n/a (no comparable existing set) | 100% |
| digiklausur_asag | rows: 646; questions: 17; grade distribution: {'2': 333, '1': 219, '0': 94}; empty student answers: 39; student notebooks (not processed): 39 | 646 | 495 | 39 | 112 | n/a (no comparable existing set) | 100% |

'new unique' = accepted + pending questions that are not exact or near duplicates of existing data and not exact duplicates within Phase 3 (near duplicates within Phase 3 are still counted once each).

Not normalised: workrb (code only, 0 records), techwolf_working_histories (2164 career paths, pending_privacy_review).

### thirty_seconds_of_interviews

- Record types: {'technical_question': 109}
- Difficulty: {'easy': 18, 'medium': 58, 'hard': 32, 'unknown': 1}
- Rejected by reason: {'exact_duplicate_of_existing': 1}
- Pending by reason: {'possible_third_party_content_in_answer': 1, 'near_duplicate_of_existing': 3}
- Flags (not blocking): {'answer_references_image': 1}
- Roles (accepted): {'frontend_developer': 104, 'full_stack_developer': 104, 'backend_developer': 4}
- Topics: {'javascript': 54, 'react': 23, 'html': 10, 'css': 10, 'accessibility': 7, 'node': 4, 'security': 1}

### fullstack_interview_questions

- Record types: {'technical_question': 817}
- Difficulty: {'easy': 209, 'medium': 371, 'hard': 237}
- Rejected by reason: {'exact_duplicate_of_existing': 6, 'exact_duplicate_within_phase3': 2}
- Pending by reason: {'near_duplicate_of_existing': 13, 'near_duplicate_of_phase3': 5, 'question_context_incomplete_code_only_in_answer': 1}
- Flags (not blocking): {'example_email_only_in_reference_answer': 20, 'answer_references_image': 155, 'topic_role_mismatch_suspect': 4}
- Roles (accepted): {'backend_developer': 476, 'full_stack_developer': 696, 'devops_cloud_engineer': 94, 'database_developer': 93, 'frontend_developer': 351}
- Topics: {'postgres': 50, 'databases': 49, 'devops': 49, 'aws': 48, 'frontend': 48, 'javascript': 48, 'api': 47, 'nestjs': 47, 'react': 47, 'security': 47, 'backend': 46, 'nodejs': 46, 'react-native': 45, 'typescript': 43, 'microservices': 42, 'nextjs': 42, 'testing': 41, 'system-design': 32}

### java_interview_qa

- Record types: {'technical_question': 516}
- Difficulty: {'hard': 113, 'easy': 84, 'medium': 319}
- Rejected by reason: {'exact_duplicate_of_existing': 2, 'exact_duplicate_within_phase3': 2}
- Pending by reason: {'near_duplicate_of_existing': 33, 'near_duplicate_of_phase3': 10, 'possible_third_party_content_in_answer': 10, 'privacy_email_address_in_reference_answer': 1}
- Flags (not blocking): {'example_email_only_in_reference_answer': 23, 'code_comment_cites_upstream_source': 74, 'answer_ends_without_terminal_punctuation': 11}
- Roles (accepted): {'java_developer': 459, 'backend_developer': 459, 'database_developer': 62, 'devops_cloud_engineer': 20}
- Topics: {'Kafka': 30, 'Hibernate JPA': 30, 'Collections': 30, 'HashMap equals hashCode': 29, 'Immutability': 29, 'Spring Spring Boot': 29, 'Exceptions': 29, 'Stream API': 29, 'CompletableFuture and Asynchrony': 28, 'Memory and Garbage Collection': 28, 'Records and Generics': 27, 'Multithreading': 27, 'Microservices': 26, 'Docker Kubernetes': 24, 'String': 23, 'Transactions': 22, 'OOP and SOLID': 22, 'Databases SQL PostgreSQL': 21, 'REST HTTP': 17, 'Design Patterns': 16}

### codeprep_questions

- Record types: {'technical_question': 110}
- Difficulty: {'easy': 40, 'medium': 28, 'hard': 42}
- Rejected by reason: none
- Pending by reason: {'near_duplicate_of_existing': 1}
- Flags (not blocking): {'statement_not_question_true_false_format': 16, 'topic_role_mismatch_suspect': 1}
- Roles (accepted): {'frontend_developer': 49, 'full_stack_developer': 89, 'backend_developer': 50, 'database_developer': 10, 'data_analyst': 10, 'ai_engineer': 10, 'python_developer': 10}
- Topics: {'javascript': 10, 'typescript': 10, 'react': 10, 'web-platform': 10, 'css': 10, 'nodejs': 10, 'http-apis': 10, 'databases-sql': 10, 'system-design': 10, 'ai-engineering': 10, 'python': 10}

### llm_interview_hub

- Record types: {'technical_question': 115}
- Difficulty: {'unknown': 115}
- Rejected by reason: none
- Pending by reason: {'near_duplicate_of_phase3': 4, 'near_duplicate_of_existing': 1}
- Flags (not blocking): {'answer_ends_without_terminal_punctuation': 8, 'answer_references_image': 3, 'topic_role_mismatch_suspect': 1}
- Roles (accepted): {'ai_engineer': 110, 'machine_learning_engineer': 110}
- Topics: {'llm': 115}

### rag_interview_hub

- Record types: {'technical_question': 105}
- Difficulty: {'unknown': 105}
- Rejected by reason: none
- Pending by reason: {'near_duplicate_of_phase3': 1}
- Flags (not blocking): {'answer_ends_without_terminal_punctuation': 7, 'answer_references_image': 3}
- Roles (accepted): {'ai_engineer': 104}
- Topics: {'rag': 105}

### amazon_leadership_principles

- Record types: {'behavioral_question': 96, 'reference_answer': 16}
- Difficulty: {'unknown': 112}
- Rejected by reason: {'exact_duplicate_of_existing': 1}
- Pending by reason: {'exemplar_answer_linked_to_principle_not_question': 16, 'near_duplicate_of_existing': 2}
- Flags (not blocking): none
- Roles (accepted): {'*': 93}
- Topics: {'behavioral': 112}

### skillspan

- Record types: {'skill_extraction': 11543}
- Difficulty: {'unknown': 11543}
- Rejected by reason: {'placeholder_or_punctuation_only_sentence': 369, 'exact_duplicate_sentence_and_labels_within_source': 2467}
- Pending by reason: none
- Flags (not blocking): none
- Roles (accepted): {'*': 8707}
- Topics: {'skill_extraction': 11543}

### techwolf_skill_extraction_tech

- Record types: {'skill_extraction': 526}
- Difficulty: {'unknown': 526}
- Rejected by reason: none
- Pending by reason: none
- Flags (not blocking): {'sentence_derived_from_skillspan': 526}
- Roles (accepted): {'*': 526}
- Topics: {'skill_extraction': 526}

### techwolf_skill_extraction_house

- Record types: {'skill_extraction': 403}
- Difficulty: {'unknown': 403}
- Rejected by reason: none
- Pending by reason: none
- Flags (not blocking): {'sentence_derived_from_skillspan': 403}
- Roles (accepted): {'*': 403}
- Topics: {'skill_extraction': 403}

### mind_tech_ontology

- Record types: {'ontology_entry': 4307}
- Difficulty: {'unknown': 4307}
- Rejected by reason: none
- Pending by reason: none
- Flags (not blocking): {'source_type_field_is_string_not_list': 33}
- Roles (accepted): {'*': 4307}
- Topics: {'skill': 3333, 'concept': 974}

### digiklausur_asag

- Record types: {'candidate_response': 646}
- Difficulty: {'unknown': 646}
- Rejected by reason: {'empty_student_answer': 39}
- Pending by reason: {'reference_answer_likely_textbook_wording': 112}
- Flags (not blocking): {'student_exam_work_consent_not_documented': 646, 'short_student_answer': 1}
- Roles (accepted): {'machine_learning_engineer': 495, 'ai_engineer': 495}
- Topics: {'neural_networks': 646}

## Role coverage of accepted questions (all sources)

| role | accepted questions |
|---|---|
| backend_developer | 989 |
| full_stack_developer | 889 |
| frontend_developer | 504 |
| java_developer | 459 |
| ai_engineer | 224 |
| database_developer | 165 |
| devops_cloud_engineer | 114 |
| machine_learning_engineer | 110 |
| * | 93 |
| data_analyst | 10 |
| python_developer | 10 |

## Remaining gaps

Keyword hits in accepted+pending question text:

| area | questions |
|---|---|
| frontend (HTML/CSS/browser/React) | 105 |
| operating systems | 6 |
| DBMS theory (normalisation/ACID/indexing/transactions) | 119 |
| data analysis (pandas/statistics/BI) | 3 |

- Frontend: covered by 30s, fullstack (frontend/javascript/typescript/react/nextjs) and CodePrep; Angular/Vue absent.
- Operating systems: essentially absent (only incidental hits such as Java threads/mutexes); needs a dedicated licensed source.
- DBMS: fullstack databases/postgres + Java SQL/Transactions/Hibernate give practical coverage; formal theory (normal forms, relational algebra) is thin.
- data_analyst: only CodePrep databases-sql maps to it; no pandas/statistics/BI interview source.
- python_developer: only 10 CodePrep questions.
- Behavioral answers: only 16 DesignGurus exemplar STAR answers (per principle, pending); no graded behavioral answers.
- Evaluation data: DigiKlausur gives 607 human-graded short answers for 17 ML questions (single grader, 0-2); no graded answers for software-engineering questions. Mohler (data structures) remains quarantined for licence.
- Difficulty: LLM/RAG hubs, Amazon LP and DigiKlausur have no source difficulty (unknown).

## Licence / copyright notes

- MIT (30s, fullstack, Java, MIND) and Apache-2.0 (LLM/RAG hubs): keep licence text and copyright notice with redistributed data; Apache requires a change statement (in attribution).
- CC-BY-4.0 (CodePrep, DesignGurus, SkillSpan, TechWolf): attribution string stored per record; DesignGurus NOTICE forbids implying endorsement and grants no trademark rights; Amazon trademarks are not licensed by anyone here.
- MPL-2.0 (DigiKlausur): file-level copyleft on asag_dataset.csv; derived JSONL should be distributed under MPL-2.0 too.
- Third-party text: SkillSpan/TechWolf sentences come from real job ads; DigiKlausur reference answers partly follow a textbook; one 30s answer credits W3C for a code sample; Java answers quote OpenJDK (GPL-2.0+CE) / PostgreSQL source fragments. AI-assisted authorship of fullstack/Java/CodePrep cannot be verified.
