# Dataset coverage comparison

**Columns:**
- **Existing:** the canonical data in `backend/data/sources/`, measured on 2026-11-29.
- **Phase 1 staged:** `../dataset_expansion_2026-11-29/merged/`. It is pending review and not imported.
- **Phase 2 candidates:** recommended sources in `extended_source_catalogue.csv`. Their record counts are as each source states them, and nothing has been collected yet.

Duplicates against our data can only be measured after download. Phase 1 found 71 duplicates in 1,740 in-scope rows when it compared against the existing bank (Jaccard ≥ 0.8 per role); expect similar overlap for generic CS questions.

| Need | Existing | Phase 1 staged | Phase 2 candidates (stated) | Remaining gap |
|---|---|---|---|---|
| Frontend / React / JS Q&A | Present in bank (AI-drafted) | 1 question | 30-seconds-of-interviews (about 109, with answers); ivankupach fullstack (800+ claimed, with answers); CodePrep (110, with answers) | Angular and Vue: no permissive Q&A found |
| Java / Spring | Present (AI-drafted) | Fan-out from OOP / OS | ViacheslavChernyshov (516, with answers, MIT) | Spring answers need checking |
| Python / Django | Present (AI-drafted) | Fan-out | None recommended | Django: nothing verified |
| OS / DBMS with answers | About 15 / about 11 mentions | About 590 OS and 592 DBMS rows, **no answers**; 18 AI answers | None strong | **Human-written OS/DBMS answers** |
| AI engineer (LLM / RAG) | Present (AI-drafted) | Fan-out from ML | KalyanKS LLM and RAG hubs (100+ each, with answers) | — |
| Behavioral | 0 | 174 questions (150 public, 24 AI with STAR rubric) | design-gurus leadership principles (90+ claimed; STAR answers not confirmed) | Model answers and rubrics |
| Answer evaluation, human-scored | 10 author-labelled | 18 AI-written | Mohler ASAG (2,442 answers, 2 human graders, data structures); DigiKlausur (646 ML answers, scored 0–2) | Human scores for interview-style answers across roles |
| Resume skill extraction | 20 synthetic fixtures | — | SkillSpan (11,543 sentences); TechWolf skill-extraction tech / house (1,457 / 1,122) | Project/experience labels on real resumes |
| Real resumes / JDs | None | 10 templated JDs | Djinni CVs 210,250 / JDs 141,897 (MIT; real, anonymised; PII scan needed) | Required vs preferred labels in JDs |
| Resume–job matching with human scores | None | — | None with a clear licence | **Open** |
| Skill taxonomy / implications | 173 skills, aliases | — | MIND tech ontology (MIT); TechWolf working histories | — |

Each Phase 2 source would add real value only after collection, de-duplication against both the canonical bank and Phase 1, and review. The figures above are sizes stated by the sources, not measured value.
