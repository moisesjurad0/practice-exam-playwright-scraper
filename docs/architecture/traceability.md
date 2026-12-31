# Traceability

Spec, behaviour, test. Every row below was generated from the Given/When/Then tables in
[`docs/specs`](../specs) and each test name was checked against the test sources, so none points
at a test that does not exist. `Spec` is the spec number; `Row` is the row in that spec.

Specs: [001 store answers](../specs/001-store-answers.md),
[002 search answers](../specs/002-search-answers.md),
[003 learn an exam](../specs/003-learn-an-exam.md),
[004 run the bot over HTTP](../specs/004-run-the-bot-over-http.md),
[005 delivery pipeline](../specs/005-delivery-pipeline.md),
[006 Terraform provisioning](../specs/006-terraform-provisioning.md),
[007 dependency rule](../specs/007-dependency-rule.md),
[008 plug points](../specs/008-plug-points.md),
[009 configurable site connector](../specs/009-configurable-site-connector.md).

Tests that need a real browser (Chromium) carry the `browser` marker: the sample-site adapter
tests, the configured-site adapter tests, `tests/e2e/test_the_bot_learns_the_sample_exam.py` and `test_cli.py::test_run_in_a_real_browser_against_the_sample_site`.

| Spec | Row | Behaviour | Test |
| --- | --- | --- | --- |
| 001 | 1 | Given an answer When it is put Then it can be read back identical, and the put answers with the write acknowledgement | `packages/api/tests/test_http_contract.py::test_put_then_get_returns_the_item`<br>`packages/api/tests/test_http_contract.py::test_single_put_answers_with_a_write_acknowledgement_only` |
| 001 | 2 | Given a stored answer When the same `id` and `answer_text` are put again Then the item is overwritten, not duplicated | `packages/api/tests/test_http_contract.py::test_put_same_key_overwrites_the_item`<br>`packages/api/tests/test_store_contract.py::test_put_with_the_same_key_overwrites` |
| 001 | 3 | Given an unknown key When it is read Then the response is `200` with empty `Items` and `Count` 0 | `packages/api/tests/test_http_contract.py::test_get_unknown_key_is_200_with_no_items`<br>`packages/api/tests/test_store_contract.py::test_get_of_an_unknown_key_is_none` |
| 001 | 4 | Given an answer whose text has spaces When it is read with a URL-encoded path Then it is found | `packages/api/tests/test_http_contract.py::test_get_decodes_spaces_in_answer_text` |
| 001 | 5 | Given an empty store When listing Then `Items` is empty | `packages/api/tests/test_http_contract.py::test_get_all_on_an_empty_table` |
| 001 | 6 | Given several answers When listing Then all of them come back, however many pages the store has | `packages/api/tests/test_http_contract.py::test_get_all_returns_every_item`<br>`packages/api/tests/test_dynamodb_store.py::test_list_all_follows_every_page`<br>`packages/api/tests/test_http_contract.py::test_list_walks_every_page_of_a_paged_dynamodb_store` |
| 001 | 7 | Given a list of answers When put as a batch Then all are written, including more than one store batch (25) | `packages/api/tests/test_http_contract.py::test_batch_put_writes_all_items`<br>`packages/api/tests/test_store_contract.py::test_put_many_writes_more_than_one_batch` |
| 001 | 8 | Given an empty list When put as a batch Then it is accepted and nothing is written | `packages/api/tests/test_http_contract.py::test_batch_put_empty_list_is_accepted`<br>`packages/api/tests/test_store_contract.py::test_put_many_of_nothing_is_fine` |
| 001 | 9 | Given a stored answer When it is deleted Then only that one disappears | `packages/api/tests/test_http_contract.py::test_delete_removes_only_that_item`<br>`packages/api/tests/test_store_contract.py::test_delete_removes_only_that_record` |
| 001 | 10 | Given an unknown key When deleting Then it is still `200` | `packages/api/tests/test_http_contract.py::test_delete_unknown_key_is_still_200`<br>`packages/api/tests/test_store_contract.py::test_delete_of_an_unknown_key_is_silent` |
| 001 | 11 | Given a body missing a field, with a wrongly typed field, or empty When put Then `422` and nothing is stored | `packages/api/tests/test_http_contract.py::test_put_missing_field_is_422`<br>`packages/api/tests/test_http_contract.py::test_put_wrong_type_is_422`<br>`packages/api/tests/test_http_contract.py::test_put_empty_body_is_422` |
| 001 | 12 | Given a batch with one invalid item When put Then `422` and nothing at all is written | `packages/api/tests/test_http_contract.py::test_batch_with_one_invalid_item_writes_nothing` |
| 001 | 13 | Given a batch body that is not a list When put Then `422` | `packages/api/tests/test_http_contract.py::test_batch_body_must_be_a_list` |
| 001 | 14 | Given any `question_type` text When put Then it is accepted (no enum) | `packages/api/tests/test_http_contract.py::test_question_type_is_not_restricted_to_the_enum` |
| 001 | 15 | Given the health routes When called Then `/ok` and `/test` answer `"ok"` | `packages/api/tests/test_http_contract.py::test_ok_routes_return_ok` |
| 001 | 16 | Given a delete Then it answers with the write acknowledgement | `packages/api/tests/test_http_contract.py::test_delete_answers_with_a_write_acknowledgement` |
| 001 | 17 | Given any read Then the body has exactly `Items` and `Count`, and each item exactly the six answer fields | `packages/api/tests/test_http_contract.py::test_responses_have_exactly_the_documented_fields` |
| 001 | 18 | Given a stored `exam_number` When read Then it is an `int` | `packages/api/tests/test_store_contract.py::test_values_keep_their_types`<br>`packages/api/tests/test_dynamodb_store.py::test_exam_number_comes_back_as_an_int` |
| 001 | 19 | Given no `CORS_ORIGINS` Then no CORS header is sent; given origins Then only those are allowed, and `*` is refused | `packages/api/tests/test_http_contract.py::test_cors_is_closed_by_default`<br>`packages/api/tests/test_http_contract.py::test_cors_allows_only_the_configured_origins`<br>`packages/api/tests/test_entrypoints.py::test_a_wildcard_origin_is_refused` |
| 001 | 20 | Given the command handlers When they run Then they write only through the write port | `packages/api/tests/test_handlers.py::test_put_answer_writes_through_the_writer_port`<br>`packages/api/tests/test_handlers.py::test_put_answers_writes_the_whole_batch`<br>`packages/api/tests/test_handlers.py::test_delete_answer_removes_the_record` |
| 001 | 21 | Given the API on Lambda Then importing the module touches no AWS resource, a request is served from DynamoDB, and a missing table name fails clearly | `packages/api/tests/test_entrypoints.py::test_importing_the_lambda_module_touches_no_aws_resource`<br>`packages/api/tests/test_entrypoints.py::test_lambda_handler_serves_the_api_from_dynamodb`<br>`packages/api/tests/test_entrypoints.py::test_lambda_handler_without_a_table_name_fails_clearly` |
| 002 | 1 | Given an empty body When searching Then everything is returned | `packages/api/tests/test_http_contract.py::test_begins_with_empty_body_returns_everything` |
| 002 | 2 | Given `answer_text: "Par"` Then Paris, Parma and "Paris is in France" | `packages/api/tests/test_http_contract.py::test_begins_with_answer_text_prefix` |
| 002 | 3 | Given `id: "q2"` Then only q2's answers | `packages/api/tests/test_http_contract.py::test_begins_with_id_prefix` |
| 002 | 4 | Given `answer_text: "Par"` and `is_correct: true` Then both must hold | `packages/api/tests/test_http_contract.py::test_begins_with_combines_filters_with_and` |
| 002 | 5 | Given a prefix nothing has Then `200` and empty `Items` | `packages/api/tests/test_http_contract.py::test_begins_with_no_match` |
| 002 | 6 | Given `last_modified: "2024-01"` Then matched as a prefix | `packages/api/tests/test_http_contract.py::test_begins_with_matches_last_modified_by_prefix` |
| 002 | 7 | Given an empty body Then everything is returned | `packages/api/tests/test_http_contract.py::test_contains_empty_body_returns_everything` |
| 002 | 8 | Given `question_type`, `exam_number` and `is_correct` Then all are exact filters | `packages/api/tests/test_http_contract.py::test_contains_exact_filters_on_type_number_and_flag` |
| 002 | 9 | Given `is_correct: false` Then it is a real filter, not "unset" | `packages/api/tests/test_http_contract.py::test_contains_false_flag_is_a_real_filter` |
| 002 | 10 | Given `last_modified: "01-01T"` Then a substring match; a text not present gives nothing | `packages/api/tests/test_http_contract.py::test_contains_last_modified_substring` |
| 002 | 11 | Given `answer_text: "France"` Then nothing, because `answer_text` stays a prefix filter (kept quirk) | `packages/api/tests/test_http_contract.py::test_contains_treats_answer_text_as_a_prefix_filter` |
| 002 | 12 | Given only `id` and `answer_text` Then that one answer (the key-only case that failed before) | `packages/api/tests/test_http_contract.py::test_query_eq_by_full_key`<br>`packages/api/tests/test_http_contract.py::test_query_eq_with_only_the_key_fields_works` |
| 002 | 13 | Given extra fields Then they must be equal; one mismatch gives nothing | `packages/api/tests/test_http_contract.py::test_query_eq_filters_on_other_attributes`<br>`packages/api/tests/test_http_contract.py::test_query_eq_with_several_filters_needs_all_of_them` |
| 002 | 14 | Given a partial `answer_text` Then no match: exact only | `packages/api/tests/test_http_contract.py::test_query_eq_never_does_prefix_matching` |
| 002 | 15 | Given a body missing `id` or `answer_text` Then `422` | `packages/api/tests/test_http_contract.py::test_query_eq_requires_id_and_answer_text` |
| 002 | 16 | Given a wrongly typed field Then `422` | `packages/api/tests/test_http_contract.py::test_search_rejects_wrong_types` |
| 002 | 17 | Given unknown fields in the body Then they are ignored | `packages/api/tests/test_http_contract.py::test_a_search_with_unknown_fields_ignores_them` |
| 002 | 18 | Given the matching rules Then they are the same for every store | `packages/api/tests/test_domain.py::test_empty_criteria_match_everything`<br>`packages/api/tests/test_domain.py::test_id_and_answer_text_are_always_prefix_filters`<br>`packages/api/tests/test_domain.py::test_type_number_and_flag_are_exact_filters`<br>`packages/api/tests/test_domain.py::test_last_modified_follows_the_text_match_mode`<br>`packages/api/tests/test_domain.py::test_all_given_criteria_must_hold`<br>`packages/api/tests/test_domain.py::test_exact_matching_compares_every_given_field_for_equality` |
| 002 | 19 | Given each store Then the same search contract passes on memory and DynamoDB | `packages/api/tests/test_dynamodb_store.py::test_search_*`<br>`packages/api/tests/test_store_contract.py::test_query_exact_*` |
| 002 | 20 | Given a store paged in small pages Then a filtered scan keeps following the cursor, since the filter runs after each page | `packages/api/tests/test_dynamodb_store.py::test_search_follows_every_page_and_filters_after_each` |
| 002 | 21 | Given `query_exact` criteria that include key fields Then they are ignored (DynamoDB forbids them in a query filter) | `packages/api/tests/test_store_contract.py::test_query_exact_ignores_key_fields_inside_the_criteria` |
| 003 | 1 | Given an unlearned exam When `LearnExam` runs Then the second attempt scores higher than the first | `packages/bot/tests/application/test_learn_exam.py::test_the_second_attempt_scores_higher_than_the_first` |
| 003 | 2 | Given the deterministic first-option guesser Then correct answers go 1, 4, 5 of 5 and the exam is mastered (100%) by attempt 3 | `packages/bot/tests/application/test_learn_exam.py::test_with_deterministic_guessing_the_exam_is_mastered_by_the_third_attempt` |
| 003 | 3 | Given any of 25 seeded random guessers Then the exam is mastered within as many attempts as its largest question has options | `packages/bot/tests/application/test_learn_exam.py::test_any_guesser_masters_the_exam_within_as_many_attempts_as_the_largest_question_has_options` |
| 003 | 4 | Given a perfect score Then it stops at once, even with a limit of 10 | `packages/bot/tests/application/test_learn_exam.py::test_it_stops_as_soon_as_the_score_is_perfect` |
| 003 | 5 | Given an attempt limit of 1 Then it stops after one attempt and the exam is not mastered | `packages/bot/tests/application/test_learn_exam.py::test_it_stops_at_the_attempt_limit_when_not_perfect` |
| 003 | 6 | Given a limit below 1 Then it is refused with "at least one attempt" | `packages/bot/tests/application/test_learn_exam.py::test_an_attempt_limit_below_one_is_refused` |
| 003 | 7 | Given each attempt Then only the verdicts that were new are saved (6, 6 and 1; 13 facts in all, one save per attempt) | `packages/bot/tests/application/test_learn_exam.py::test_each_attempt_stores_only_what_is_new` |
| 003 | 8 | Given an exam already learned When run again Then the first attempt is 100%, teaches nothing and stores nothing | `packages/bot/tests/application/test_learn_exam.py::test_running_again_on_a_learned_exam_is_perfect_at_once_and_stores_nothing` |
| 003 | 9 | Given the guess-only policy Then the score never improves and the exam is not mastered | `packages/bot/tests/application/test_learn_exam.py::test_guess_only_never_improves_because_it_does_not_learn` |
| 003 | 10 | Given an exam the site does not have Then `ExamNotFoundError` is raised | `packages/bot/tests/application/test_learn_exam.py::test_an_unknown_exam_is_reported` |
| 003 | 11 | Given an exam number below 1 Then it cannot be built | `packages/bot/tests/domain/test_exam_values.py::test_exam_number_must_be_positive` |
| 003 | 12 | Given a selection Then it must pick something, only presented options, exactly one for single choice, and keeps the presented order for multiple... | `packages/bot/tests/domain/test_exam_values.py::test_a_selection_must_pick_something`<br>`packages/bot/tests/domain/test_exam_values.py::test_a_selection_can_only_pick_presented_options`<br>`packages/bot/tests/domain/test_exam_values.py::test_single_choice_questions_take_exactly_one_option`<br>`packages/bot/tests/domain/test_exam_values.py::test_a_multiple_choice_selection_may_pick_several_and_keeps_presented_order` |
| 003 | 13 | Given an attempt Then a question is answered once, grading needs every question answered, and a graded attempt is closed | `packages/bot/tests/domain/test_attempt.py::test_a_question_can_be_answered_only_once`<br>`packages/bot/tests/domain/test_attempt.py::test_grading_needs_every_question_answered`<br>`packages/bot/tests/domain/test_attempt.py::test_a_graded_attempt_is_closed` |
| 003 | 14 | Given a graded attempt Then the event carries the score and what each selected option taught | `packages/bot/tests/domain/test_attempt.py::test_grading_scores_the_attempt`<br>`packages/bot/tests/domain/test_attempt.py::test_the_event_carries_what_each_selected_option_taught_us` |
| 003 | 15 | Given a fully correct question Then the unselected options are learned as wrong | `packages/bot/tests/domain/test_attempt.py::test_a_fully_correct_question_also_teaches_that_the_unselected_options_are_wrong` |
| 003 | 16 | Given the same fact learned twice Then the second time reports no change | `packages/bot/tests/domain/test_knowledge.py::test_learning_the_same_fact_twice_changes_nothing` |
| 003 | 17 | Given opposite verdicts for one option Then the latest wins and the option is never both correct and wrong | `packages/bot/tests/domain/test_knowledge.py::test_an_option_is_never_both_correct_and_wrong_so_the_latest_verdict_wins` |
| 003 | 18 | Given a known correct answer Then `KnowledgeFirst` uses it; given known wrong options Then it eliminates them before guessing | `packages/bot/tests/domain/test_policy.py::test_a_known_correct_answer_is_used`<br>`packages/bot/tests/domain/test_policy.py::test_options_known_wrong_are_eliminated_before_guessing` |
| 003 | 19 | Given a multiple-choice question Then known correct options are kept and one guess is added from the unknown ones; fully classified, it answers... | `packages/bot/tests/domain/test_policy.py::test_a_multiple_choice_keeps_what_is_known_and_adds_a_guess_from_the_unknown`<br>`packages/bot/tests/domain/test_policy.py::test_a_fully_classified_multiple_choice_answers_exactly_the_correct_options` |
| 003 | 20 | Given every option known wrong Then it guesses again instead of failing | `packages/bot/tests/domain/test_policy.py::test_when_everything_is_known_wrong_it_guesses_again_instead_of_failing` |
| 003 | 21 | Given the seeded random guesser Then it is repeatable and never returns an empty or foreign guess | `packages/bot/tests/domain/test_policy.py::test_the_seeded_random_guesser_is_repeatable`<br>`packages/bot/tests/domain/test_policy.py::test_the_random_guesser_never_returns_an_empty_or_foreign_guess` |
| 003 | 22 | Given the sample site Then it presents each question with its kind and options in order | `packages/bot/tests/adapters/test_sample_site_adapter.py::test_presents_the_questions_with_their_kind_and_options` |
| 003 | 23 | Given a graded attempt Then the adapter reports a verdict only for the options that were selected, and whether the whole question was correct | `packages/bot/tests/adapters/test_sample_site_adapter.py::test_grading_reports_verdicts_only_for_what_was_selected` |
| 003 | 24 | Given the adapter must satisfy the site contract Then `ExamSiteContract` passes on it | `packages/bot/tests/adapters/test_sample_site_adapter.py::TestSampleSiteAdapterContract` |
| 003 | 25 | Given the simulated site Then the same contract passes with no browser | `packages/bot/tests/adapters/test_contracts_in_process.py::TestSimulatedSite` |
| 003 | 26 | Given the bot, the sample site and a fresh API When exam 1 is learned with the first-option guesser Then attempt 1 is 40% and attempt 2 is 100% | `tests/e2e/test_the_bot_learns_the_sample_exam.py::test_the_second_attempt_scores_higher_and_reaches_100_percent` |
| 003 | 27 | Given that run Then the API holds 14 records, 7 of them correct | `tests/e2e/test_the_bot_learns_the_sample_exam.py::test_what_it_learned_is_in_the_api` |
| 003 | 28 | Given a second run Then it scores 100% on attempt 1, learns nothing new and the API still holds 14 records | `tests/e2e/test_the_bot_learns_the_sample_exam.py::test_a_second_run_knows_the_exam_and_stores_nothing_new` |
| 003 | 29 | Given exam 2 Then it goes 50% then 100% | `tests/e2e/test_the_bot_learns_the_sample_exam.py::test_another_exam_is_learned_the_same_way` |
| 004 | 1 | Given the bot API When `GET /ok` Then `{"API_status": "OK"}` | `packages/bot/tests/test_bot_api.py::test_ok_endpoint` |
| 004 | 2 | When `POST /run/1` Then the run is queued and the answer is `task queued..` | `packages/bot/tests/test_bot_api.py::test_run_starts_the_exam_and_says_it_is_queued` |
| 004 | 3 | Given exam 1 is running When `POST /run/1` Then `Task already executing/busy` and nothing starts | `packages/bot/tests/test_bot_api.py::test_run_refuses_an_exam_that_is_already_running` |
| 004 | 4 | Given exam 1 is running When `POST /run/2` Then exam 2 starts (an earlier version failed with HTTP 500 here) | `packages/bot/tests/test_bot_api.py::test_run_accepts_another_exam_while_one_is_running` |
| 004 | 5 | Given a run that raised Then the exam is free to run again | `packages/bot/tests/test_bot_api.py::test_an_exam_can_run_again_after_a_failed_run` |
| 004 | 6 | Given an exam number that is 0 or not a number Then HTTP 422 | `packages/bot/tests/test_bot_api.py::test_exam_numbers_must_be_positive` |
| 004 | 7 | Given new facts When saved Then one `PUT {base}/api/v1/questions/batch` carries one record per fact, with the `x-api-key` header when a key is set | `packages/bot/tests/adapters/test_http_answer_store.py::test_save_puts_one_record_per_fact_on_the_batch_route` |
| 004 | 8 | Given no facts When saved Then no request is sent | `packages/bot/tests/adapters/test_http_answer_store.py::test_saving_nothing_sends_nothing` |
| 004 | 9 | Given an exam When loaded Then one `POST .../search/contains` with `{"exam_number": n}` rebuilds the whole knowledge of that exam | `packages/bot/tests/adapters/test_http_answer_store.py::test_load_reads_one_exam_with_a_search_and_rebuilds_the_knowledge` |
| 004 | 10 | Given an HTTP error or a network failure Then it becomes a `StoreError` | `packages/bot/tests/adapters/test_http_answer_store.py::test_http_errors_become_store_errors`<br>`packages/bot/tests/adapters/test_http_answer_store.py::test_a_network_failure_becomes_a_store_error` |
| 004 | 11 | Given a real API Then `AnswerStoreContract` passes on `HttpAnswerStore` | `tests/e2e/test_http_answer_store_contract.py::TestHttpAnswerStore` |
| 004 | 12 | Given `exam-bot run --exam 1 --site simulated` Then it prints `attempt 1: 2/5 (40%)`, `attempt 2: 5/5 (100%)` and `mastered exam 1 in 2 attempts`,... | `packages/bot/tests/test_cli.py::test_run_prints_each_attempt_and_the_verdict` |
| 004 | 13 | Given `--strategy guess-only --attempts 2` Then it prints `not mastered after 2 attempts` and exits 1 | `packages/bot/tests/test_cli.py::test_run_with_guess_only_reports_that_it_did_not_master_the_exam` |
| 004 | 14 | Given `--store file --store-path answers.json` When run twice Then the second run is `mastered exam 1 in 1 attempt` | `packages/bot/tests/test_cli.py::test_what_a_file_store_learned_is_used_by_the_next_run` |
| 004 | 15 | Given `--exam 0` Then it is refused with exit code 2 | `packages/bot/tests/test_cli.py::test_an_exam_number_below_one_is_rejected` |
| 004 | 16 | Given `--site sample` without `--site-url` or `--serve-sample` Then it is refused with exit code 2 | `packages/bot/tests/test_cli.py::test_the_sample_site_needs_an_address_or_serve_sample` |
| 004 | 17 | Given `exam-bot run --exam 1 --serve-sample` in a real browser Then it prints `mastered exam 1 in 2 attempts` | `packages/bot/tests/test_cli.py::test_run_in_a_real_browser_against_the_sample_site` |
| 004 | 18 | Given an exam that never ran When `GET /run/1` Then `status` is `idle`, with no attempts | `packages/bot/tests/test_bot_api.py::test_the_status_of_an_exam_that_never_ran_is_idle` |
| 004 | 19 | Given an exam that is running Then `status` is `running` | `packages/bot/tests/test_bot_api.py::test_the_status_of_a_running_exam_says_so` |
| 004 | 20 | Given a finished run Then `status` is `finished` with one entry per attempt (`correct`, `total`, `percent`, `new_answers`) and `mastered` | `packages/bot/tests/test_bot_api.py::test_the_status_after_a_run_gives_every_attempt_and_whether_it_was_mastered` |
| 004 | 21 | Given a run that raised Then `status` is `failed` and the error text is not in the answer | `packages/bot/tests/test_bot_api.py::test_the_status_after_a_failed_run_says_failed_and_hides_the_error` |
| 004 | 22 | Given a failed run When the exam is run again Then the previous status is cleared | `packages/bot/tests/test_bot_api.py::test_a_new_run_clears_the_previous_status` |
| 004 | 23 | Given an exam number below 1 Then HTTP 422 | `packages/bot/tests/test_bot_api.py::test_the_status_needs_a_positive_exam_number` |
| 004 | 24 | Given `EXAM_BOT_STORE=http` and `EXAM_BOT_API_URL` Then the run stores what it learned in that API (14 records for exam 1) | `tests/e2e/test_the_bot_is_configured_by_environment.py::test_the_store_and_the_api_address_come_from_the_environment` |
| 004 | 25 | Given the same environment and `--store memory` Then the flag wins and the API stays empty | `tests/e2e/test_the_bot_is_configured_by_environment.py::test_a_flag_wins_over_the_environment` |
| 004 | 26 | Given an unknown `EXAM_BOT_STORE` Then the run is refused listing the valid names | `tests/e2e/test_the_bot_is_configured_by_environment.py::test_an_unknown_store_in_the_environment_lists_the_valid_ones` |
| 004 | 27 | Given neither variable Then the defaults are unchanged | `tests/e2e/test_the_bot_is_configured_by_environment.py::test_without_the_environment_the_defaults_are_unchanged` |
| 006 | 13 | Given the Dockerfile and the compose template Then the bot listens on the port the Dockerfile exposes, on every interface, and the host publishes port 80 to it | `tests/infra/test_host_wiring.py::test_the_dockerfile_exposes_and_listens_on_the_same_port`<br>`tests/infra/test_host_wiring.py::test_the_bot_listens_on_every_interface_so_the_published_port_reaches_it`<br>`tests/infra/test_host_wiring.py::test_the_host_publishes_port_80_to_the_port_the_bot_listens_on` |
| 006 | 14 | Given `main.tf` and the compose template Then the security group can open the published port, and compose reads the file cloud-init writes | `tests/infra/test_host_wiring.py::test_the_security_group_can_only_open_the_published_port`<br>`tests/infra/test_host_wiring.py::test_compose_reads_the_file_that_cloud_init_writes` |
| 006 | 15 | Given the `.env` example and the `container_env` example Then they name only settings the bot's CLI reads | `tests/infra/test_host_wiring.py::test_the_env_example_names_only_settings_the_bot_reads`<br>`tests/infra/test_host_wiring.py::test_the_tfvars_example_passes_only_settings_the_bot_reads`<br>`tests/infra/test_host_wiring.py::test_every_setting_the_host_may_pass_is_read_by_the_cli` |
| 007 | 1 | Given the repository as committed When import-linter runs the contracts Then every contract is kept | `tests/architecture/test_dependency_rule.py::test_the_repository_obeys_its_contracts` |
| 007 | 2 | Given a clean package When `domain` imports an adapter Then the run fails and names `api-layers` | `tests/architecture/test_dependency_rule.py::test_a_forbidden_import_breaks_the_build[domain-imports-an-adapter]` |
| 007 | 3 | Given a clean package When the write side imports the read side Then the run fails and names `api-write-and-read-are-independent` | `tests/architecture/test_dependency_rule.py::test_a_forbidden_import_breaks_the_build[write-side-imports-read-side]` |
| 007 | 4 | Given a clean package When `domain` imports boto3 Then the run fails and names `api-core-has-no-frameworks` | `tests/architecture/test_dependency_rule.py::test_a_forbidden_import_breaks_the_build[domain-imports-boto3]` |
| 007 | 5 | Given a clean package When `application` imports FastAPI Then the run fails and names `api-core-has-no-frameworks` | `tests/architecture/test_dependency_rule.py::test_a_forbidden_import_breaks_the_build[application-imports-fastapi]` |
| 007 | 6 | Given each scratch package above Then it passes before the violation is added, so the failure is caused by that import alone | `tests/architecture/test_dependency_rule.py::test_a_forbidden_import_breaks_the_build` |
| 008 | 1 | Given `Settings(site="simulated")` and the defaults Then the sample exam goes 40% then 100% | `packages/bot/tests/test_plugins.py::test_the_defaults_learn_the_sample_exam_in_two_attempts` |
| 008 | 2 | Given `strategy="guess-only"` Then only the configuration changed and the score stays 40% on every attempt | `packages/bot/tests/test_plugins.py::test_swapping_the_strategy_by_configuration_removes_the_learning` |
| 008 | 3 | Given `guesser="random"` with a seed Then the exam is still mastered within three attempts | `packages/bot/tests/test_plugins.py::test_swapping_the_random_guesser_in_still_masters_the_exam_within_three_attempts` |
| 008 | 4 | Given a store name Then `build_store` returns that adapter (`memory`, `file`) | `packages/bot/tests/test_plugins.py::test_the_store_is_chosen_by_name` |
| 008 | 5 | Given a strategy name Then `build_policy` returns that policy (`learning`, `guess-only`) | `packages/bot/tests/test_plugins.py::test_the_strategy_is_chosen_by_name` |
| 008 | 6 | Given the file store When run twice Then the second run is 100% at once | `packages/bot/tests/test_plugins.py::test_a_file_store_makes_the_second_run_perfect_at_once` |
| 008 | 7 | Given an unknown site, store, strategy or guesser name Then `ConfigError` says "choose one of" and lists the valid names | `packages/bot/tests/test_plugins.py::test_an_unknown_plugin_name_lists_the_valid_ones` |
| 008 | 8 | Given the file store without `store_path`, or the http store without `api_url` Then `ConfigError` names the missing setting | `packages/bot/tests/test_plugins.py::test_the_file_store_needs_a_path`<br>`packages/bot/tests/test_plugins.py::test_the_http_store_needs_an_api_url` |
| 008 | 9 | Given `SimulatedSite` Then `ExamSiteContract` passes | `packages/bot/tests/adapters/test_contracts_in_process.py::TestSimulatedSite` |
| 008 | 10 | Given the sample site's connector (a real browser) Then the same `ExamSiteContract` passes | `packages/bot/tests/adapters/test_sample_site_adapter.py::TestSampleSiteAdapterContract` |
| 008 | 11 | Given `InMemoryAnswerStore` and `JsonFileAnswerStore` Then `AnswerStoreContract` passes | `packages/bot/tests/adapters/test_contracts_in_process.py::TestInMemoryAnswerStore`<br>`packages/bot/tests/adapters/test_contracts_in_process.py::TestJsonFileAnswerStore` |
| 008 | 12 | Given `HttpAnswerStore` over a real API Then the same `AnswerStoreContract` passes | `tests/e2e/test_http_answer_store_contract.py::TestHttpAnswerStore` |
| 008 | 13 | Given `KnowledgeFirst` and `GuessOnly` Then `AnsweringPolicyContract` passes | `packages/bot/tests/adapters/test_contracts_in_process.py::TestKnowledgeFirstPolicy`<br>`packages/bot/tests/adapters/test_contracts_in_process.py::TestGuessOnlyPolicy` |
| 008 | 14 | Given a store that forgets what it saves Then the contract fails | `packages/bot/tests/test_contracts_bite.py::test_a_store_that_forgets_what_it_saves_fails_the_contract` |
| 008 | 15 | Given an adapter that imports another adapter, a core module that imports a browser or HTTP library, or the application importing an adapter Then... | `tests/architecture/test_dependency_rule.py::test_a_forbidden_import_in_the_bot_breaks_the_build` |
| 009 | 1 | Given the shipped example for the sample site Then it is valid | `packages/bot/tests/adapters/test_site_config.py::test_the_shipped_example_for_the_invented_sample_site_is_valid` |
| 009 | 2 | Given a required key or section missing Then the error names its dotted path and says it is required | `packages/bot/tests/adapters/test_site_config.py::test_a_missing_required_key_is_named`<br>`packages/bot/tests/adapters/test_site_config.py::test_a_missing_section_is_named` |
| 009 | 3 | Given a misspelled key or an unknown section Then it is refused, never ignored | `packages/bot/tests/adapters/test_site_config.py::test_a_misspelled_key_is_refused_instead_of_ignored`<br>`packages/bot/tests/adapters/test_site_config.py::test_an_unknown_section_is_refused` |
| 009 | 4 | Given a selector that is not a non-empty string Then the error names the key | `packages/bot/tests/adapters/test_site_config.py::test_a_selector_must_be_a_non_empty_string` |
| 009 | 5 | Given `site.permission_confirmed` absent or not `true` Then the file is refused | `packages/bot/tests/adapters/test_site_config.py::test_the_owner_must_confirm_they_may_automate_the_site` |
| 009 | 6 | Given an `exam_url` without `{exam}` or with another placeholder Then it is refused | `packages/bot/tests/adapters/test_site_config.py::test_the_exam_url_must_have_the_exam_placeholder_and_no_other` |
| 009 | 7 | Given a timeout that is not a positive integer Then it is refused | `packages/bot/tests/adapters/test_site_config.py::test_the_timeout_must_be_a_positive_integer` |
| 009 | 8 | Given a kind source other than `attribute` or `input`, or an attribute source without its attribute, or a mapping to an unknown kind Then it is refused naming the valid choices | `packages/bot/tests/adapters/test_site_config.py::test_the_kind_source_must_be_known`<br>`packages/bot/tests/adapters/test_site_config.py::test_the_attribute_kind_source_needs_its_selector_and_attribute`<br>`packages/bot/tests/adapters/test_site_config.py::test_a_kind_mapping_may_only_name_known_kinds` |
| 009 | 9 | Given an exam and a base address Then the exam address is built from the template | `packages/bot/tests/adapters/test_site_config.py::test_the_exam_address_is_built_from_the_exam_and_the_base_url` |
| 009 | 10 | Given a template that uses `{base_url}` and none is given Then it is an error; Given one written in the file Then it is used, and a given one wins | `packages/bot/tests/adapters/test_site_config.py::test_a_base_url_is_needed_when_the_template_uses_one`<br>`packages/bot/tests/adapters/test_site_config.py::test_a_base_url_written_in_the_file_is_used_when_none_is_given` |
| 009 | 11 | Given an address that is not `http` or `https` Then it is refused | `packages/bot/tests/adapters/test_site_config.py::test_only_http_and_https_addresses_are_used` |
| 009 | 12 | Given only the required keys Then the optional parts have calm defaults | `packages/bot/tests/adapters/test_site_config.py::test_the_optional_parts_have_calm_defaults` |
| 009 | 13 | Given a missing or broken file Then the error names the path | `packages/bot/tests/adapters/test_site_config.py::test_a_missing_file_and_a_broken_file_are_reported_with_their_path` |
| 009 | 14 | Given a configuration with a start screen, a finish confirmation, a separate finish button, the kind read from the input type and other option selectors Then `ExamSiteContract` passes | `packages/bot/tests/adapters/test_configured_site_adapter.py::TestConfiguredSiteAdapterContract` |
| 009 | 15 | Given the shipped example, a guided flow and a fully changed configuration Then each question is presented with its kind and options in order | `packages/bot/tests/adapters/test_configured_site_adapter.py::test_presents_the_questions_with_their_kind_and_options` |
| 009 | 16 | Given a question with several answers Then all the chosen options are selected and graded | `packages/bot/tests/adapters/test_configured_site_adapter.py::test_several_answers_are_all_selected_and_graded` |
| 009 | 17 | Given graded feedback Then verdicts exist only for the selected options, and the question is right or wrong as the site says | `packages/bot/tests/adapters/test_configured_site_adapter.py::test_grading_reports_verdicts_only_for_what_was_selected` |
| 009 | 18 | Given a configured prefix Then it is removed from the question on the question page and on the results page alike | `packages/bot/tests/adapters/test_configured_site_adapter.py::test_a_prefix_the_site_puts_before_a_question_is_removed_everywhere` |
| 009 | 19 | Given an observer Then it hears `opened`, `question`, `selected`, `graded` | `packages/bot/tests/adapters/test_configured_site_adapter.py::test_the_observer_is_told_about_each_step` |
| 009 | 20 | Given the configured not-found marker Then an unknown exam raises `ExamNotFoundError` | `packages/bot/tests/adapters/test_configured_site_adapter.py::test_an_unknown_exam_is_reported_with_the_configured_marker` |
| 009 | 21 | Given a selector that matches nothing (question text, results, next) Then `SiteError` names the key, the selector and the timeout | `packages/bot/tests/adapters/test_configured_site_adapter.py::test_a_selector_that_matches_nothing_is_reported_with_its_key` |
| 009 | 22 | Given an option selector that matches nothing Then `SiteError` names `questions.option` | `packages/bot/tests/adapters/test_configured_site_adapter.py::test_options_that_match_nothing_are_reported_with_their_key` |
| 009 | 23 | Given a kind attribute the page lacks Then `SiteError` names `questions.kind`; Given a value with no mapping Then it is read as it is | `packages/bot/tests/adapters/test_configured_site_adapter.py::test_a_kind_attribute_the_page_does_not_have_is_reported`<br>`packages/bot/tests/adapters/test_configured_site_adapter.py::test_a_kind_value_without_a_mapping_is_read_as_it_is` |
| 009 | 24 | Given a next button that changes nothing Then `SiteError` says the page did not change instead of waiting forever | `packages/bot/tests/adapters/test_configured_site_adapter.py::test_a_next_button_that_changes_nothing_is_reported_instead_of_waiting_forever` |
| 009 | 25 | Given no base address anywhere Then a `SiteConfigError` is raised before any browser starts | `packages/bot/tests/adapters/test_configured_site_adapter.py::test_a_missing_base_url_is_a_configuration_error_before_any_browser_starts` |
| 009 | 26 | Given the sample site Then `--site sample` is the same connector with the shipped file and passes the same contract | `packages/bot/tests/adapters/test_sample_site_adapter.py::TestSampleSiteAdapterContract`<br>`packages/bot/tests/test_plugins.py::test_the_sample_site_is_the_connector_with_the_shipped_configuration` |
| 009 | 27 | Given `site="configured"` and a file Then `build_site` returns the connector | `packages/bot/tests/test_plugins.py::test_the_configured_site_is_chosen_by_name_and_read_from_a_file` |
| 009 | 28 | Given `site="configured"` without `site_config` Then `ConfigError` names the setting | `packages/bot/tests/test_plugins.py::test_the_configured_site_needs_a_configuration_file` |
| 009 | 29 | Given an invalid file Then `ConfigError` names the file and the key | `packages/bot/tests/test_plugins.py::test_an_invalid_site_configuration_is_a_config_error_naming_the_file` |
| 009 | 30 | Given a base address written in the file Then `--site-url` is not needed | `packages/bot/tests/test_plugins.py::test_the_configured_site_may_take_its_address_from_the_file` |
| 009 | 31 | Given `--site configured` without `--site-config` Then exit code 2 naming `--site-config` | `packages/bot/tests/test_cli.py::test_the_configured_site_needs_site_config_on_the_command_line` |
| 009 | 32 | Given an invalid file Then exit code 2 with the file and the key | `packages/bot/tests/test_cli.py::test_an_invalid_site_configuration_is_refused_with_the_file_and_the_key` |
| 009 | 33 | Given the shipped example and `--serve-sample` Then the run prints `mastered exam 1 in 2 attempts` | `packages/bot/tests/test_cli.py::test_run_in_a_real_browser_from_a_site_configuration_file` |
| 009 | 34 | Given a selector that matches nothing Then the run exits 1 with the key and the selector on stderr | `packages/bot/tests/test_cli.py::test_a_selector_that_matches_nothing_stops_the_run_with_a_clear_message` |
| 009 | 35 | Given an exam the site does not have Then the run exits 1 with `error: the site has no exam N` and no traceback | `packages/bot/tests/test_cli.py::test_an_exam_the_site_does_not_have_is_reported_without_a_traceback` |

## Specs without pytest tests

Specs 005 (delivery pipeline) and 006 (Terraform provisioning, rows 1 to 12) describe what the GitHub Actions
workflows and the Terraform example do. They are not covered by tests in this suite: their
checks are the CI jobs themselves (`lint`, `test`, `e2e`, `terraform`, `docker`), a YAML parse and
`terraform validate` run locally, and review. Their rows point at workflow steps, not at test
names. CI runs on GitHub Actions; the manual deploy, publish and Terraform workflows have not run.

## Gaps: behaviour with no test

Listed rather than invented.

| Behaviour | Where it lives | State |
| --- | --- | --- |
| The `bot-and-api-are-separate-contexts` contract breaks the build when the bot imports the API | `.importlinter` | The contract is run on the real repository (`test_the_repository_obeys_its_contracts`), but no scratch-package test adds a forbidden import to prove it bites. The bite tests cover `bot-layers`, `bot-core-has-no-frameworks` and `bot-adapters-are-independent`. |
| `exam-bot serve` starts the bot API | `exam_bot/cli.py` | No test runs the `serve` command; `create_app` itself is tested. |
| `--headed`, `--slow-mo`, `--channel` browser options | `exam_bot/cli.py`, `browser.py` | Not tested. |
| `HttpAnswerStore` sends no `x-api-key` header when no key is set | `adapters/http_store.py` | Only the case with a key is asserted. |
| Under `guess-only`, facts are still stored (the CLI shows 8 new answers on attempt 1 of exam 1) | `application/learn.py` | The guess-only test checks scores, not what is stored. |
| Site and policy contracts fail on a broken adapter | `testing/contracts.py` | Only the store contract has a "bites" test. |
| The guesser has no contract suite | `domain/policy.py` | Exercised through the policy suite and `test_policy.py`. |
| The mastery bound on the sample exam with a random guesser, over many seeds | `test_plugins.py` | Over 25 seeds it is tested on a five-question exam whose largest question has three options; on the sample exam only seed 3 is run. |
