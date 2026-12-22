# Appendix D: Representative Test Cases

{ref:tabD_tests} lists 25 representative test functions from the backend suite (`backend/tests`) and the frontend suite (`frontend/src/pages/Coding/__tests__`), with the purpose of each. All of them belong to the suites reported in Chapter 13: the backend suite had 1,075 passed, 23 skipped and 0 failed, and the frontend suite had 13 passed. The opt-in integration tests (Supabase, live Judge0, Ollama smoke tests) are left out of this list because they are skipped unless their environment is configured.

[[TABLE:tabD_tests|Representative test functions and their purpose.]]
| No. | Test function | File | Purpose |
|---|---|---|---|
| 1 | `test_resume_upload_rejects_doc_and_oversized_files` | test_health.py | Reject legacy .doc and files over 5 MB |
| 2 | `test_corrupt_or_empty_pdf_never_raises` | test_resume_documents_and_metrics.py | Unreadable PDFs give empty text, not a crash |
| 3 | `test_java_is_not_javascript` | test_resume_evidence_accuracy.py | Word-boundary skill matching |
| 4 | `test_typescript_supports_javascript_as_labelled_equivalent` | test_resume_evidence_accuracy.py | Equivalent evidence is labelled as such |
| 5 | `test_d_listed_only_skills_earn_no_practical_credit` | test_deterministic_scoring_v3.py | Practical evidence requires use in projects or work |
| 6 | `test_alternative_group_counts_once` | test_deterministic_scoring_v3.py | "Any one of" skill groups are not over-penalised |
| 7 | `test_case8_metrics_must_match_the_resume` | test_ai_insights_validation.py | AI insights cannot invent numbers |
| 8 | `test_case10_duplicate_requests_generate_once` | test_ai_insights_validation.py | Identical insight requests share one job |
| 9 | `test_difficulty_escalates_across_turns` | test_adaptive_interview.py | Difficulty rises after repeated strong answers |
| 10 | `test_interview_never_stalls_on_one_topic` | test_adaptive_misconceptions.py | Depth cap forces a topic transition |
| 11 | `test_evaluation_failure_propagates_instead_of_fabricating` | test_evaluation_pipeline.py | No invented score when the LLM fails |
| 12 | `test_anti_gaming_property` | test_fallback_evaluation.py | Filler padding raises the fallback score by at most 1 |
| 13 | `test_missing_model_uses_fallback_model` | test_ollama_provider.py | Primary model error switches to the fallback model |
| 14 | `test_embed_validates_count_and_dimensions` | test_ollama_provider.py | Embedding vectors of the wrong size are refused |
| 15 | `test_question_bank_uses_semantic_scores_when_ready` | test_local_vector_index.py | Cosine similarity enters the retrieval ranking |
| 16 | `test_parse_llm_question_multiple_json_objects_rejected` | test_question_generation_parsing.py | Ambiguous LLM output is rejected |
| 17 | `test_selection_is_role_relevant_deterministic_and_never_repeats` | test_coding_round.py | Problem selection stays in the role, is repeatable and does not repeat |
| 18 | `test_full_round_draft_run_submit_adapt_complete_and_stage4` | test_coding_round.py | Complete coding-round lifecycle through the API |
| 19 | `test_infinite_loops_time_out_per_test` | test_execution_engine.py | Per-test time limits |
| 20 | `test_sql_cannot_modify_data_attach_files_or_run_pragmas` | test_execution_engine.py | Read-only SQL sandbox |
| 21 | `test_judge0_internal_errors_are_never_accepted` | test_execution_providers.py | Provider errors are never judged as passes |
| 22 | `test_driver_payload_never_contains_expected_outputs` | test_execution_drivers.py | Expected outputs never enter the sandbox |
| 23 | `test_import_is_idempotent_prunes_stale_tests_and_retires_superseded` | test_coding_dataset_v2.py | Re-import changes nothing; superseded problems retired |
| 24 | `test_stage_scores_exclude_unmeasured_stages_and_plan_links_evidence` | test_evaluation_pipeline.py | Stage 4 weighting and evidence links |
| 25 | "submit asks for confirmation, then shows the evaluation and the next-problem button" | CodingPage.test.tsx | Frontend submit flow is final and confirmed |
