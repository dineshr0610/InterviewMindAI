# Collection log, Phase 3 (2026-11-29)

The owner approved the 16 "recommended" sources from `../dataset_discovery_phase2/extended_source_catalogue.csv`. The script is `download_sources.py`; every downloaded file's URL, size, SHA-256 and time is in `raw/manifest_original_download.json`. Those manifest paths say `downloads/...` because the files were later moved here.

| Source | Outcome |
|---|---|
| 14 sources (SkillSpan, TechWolf skill-extraction tech and house, TechWolf working histories, WorkRB, MIND ontology, 30-seconds-of-interviews, fullstack questions, Java Q&A, CodePrep, LLM hub, RAG hub, Amazon leadership principles, DigiKlausur) | Collected into `raw/<source>/`. Originals are unmodified; repository zips are extracted beside them in `extracted/`. The Java repo's Russian folder could not be extracted (Windows path length); its English content is complete and the zip is intact. |
| TechWolf anonymous working histories | Collected, but anonymised career data is treated as privacy-adjacent: counted and described only, not normalised, pending privacy review. |
| **Djinni CVs and job descriptions** (`lang-uk/recruitment-dataset-candidate-profiles-english`, `…-job-descriptions-english`) | **Deleted** on the owner's approval. Redistribution and privacy permissions for real-person CV and job data were not established, and no privacy review approved their use. The files were downloaded before the owner's "do not collect real CVs" instruction arrived, then quarantined. They were never opened, parsed, normalised or imported. The URLs, stated licence, sizes and SHA-256 hashes are kept in `privacy_decision_djinni.json`, and both are removed from `download_sources.py`. A search of all staging folders afterwards found no Djinni files or content. |
| **Mohler ASAG** (`nkazi/MohlerASAG`) | **Quarantined** in `quarantine_pending_licence_check/`. The original UNT README (2011, shipped with the download) states no licence and only asks for a citation. The CC-BY-4.0 tag comes from the person who mirrored it on Hugging Face, not from the original authors. It will not be processed or imported until the original terms are established. |

Normalisation and QA of the collected sources: see `source_inspection.md`, `qa_report.md` and `normalize_and_qa.py`.
