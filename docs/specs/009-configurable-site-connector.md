# Spec 009: the configurable site connector

`--site configured --site-config FILE` drives a practice-exam site from a TOML file. See
[ADR-0016](../adr/0016-configurable-site-connector.md) and
[the key reference](../architecture/configured-site.md). Every test runs against the invented
sample site served on 127.0.0.1; no real site is configured, contacted or named anywhere.

## The configuration file (`packages/bot/tests/adapters/test_site_config.py`, no browser)

| # | Behaviour | Test |
| --- | --- | --- |
| 1 | **Given** the shipped example for the sample site **Then** it is valid | `test_the_shipped_example_for_the_invented_sample_site_is_valid` |
| 2 | **Given** a required key or section missing **Then** the error names its dotted path and says it is required | `test_a_missing_required_key_is_named`, `test_a_missing_section_is_named` |
| 3 | **Given** a misspelled key or an unknown section **Then** it is refused, never ignored | `test_a_misspelled_key_is_refused_instead_of_ignored`, `test_an_unknown_section_is_refused` |
| 4 | **Given** a selector that is not a non-empty string **Then** the error names the key | `test_a_selector_must_be_a_non_empty_string` |
| 5 | **Given** `site.permission_confirmed` absent or not `true` **Then** the file is refused | `test_the_owner_must_confirm_they_may_automate_the_site` |
| 6 | **Given** an `exam_url` without `{exam}` or with another placeholder **Then** it is refused | `test_the_exam_url_must_have_the_exam_placeholder_and_no_other` |
| 7 | **Given** a timeout that is not a positive integer **Then** it is refused | `test_the_timeout_must_be_a_positive_integer` |
| 8 | **Given** a kind source other than `attribute` or `input`, or an attribute source without its attribute, or a mapping to an unknown kind **Then** it is refused naming the valid choices | `test_the_kind_source_must_be_known`, `test_the_attribute_kind_source_needs_its_selector_and_attribute`, `test_a_kind_mapping_may_only_name_known_kinds` |
| 9 | **Given** an exam and a base address **Then** the exam address is built from the template | `test_the_exam_address_is_built_from_the_exam_and_the_base_url` |
| 10 | **Given** a template that uses `{base_url}` and none is given **Then** it is an error; **Given** one written in the file **Then** it is used, and a given one wins | `test_a_base_url_is_needed_when_the_template_uses_one`, `test_a_base_url_written_in_the_file_is_used_when_none_is_given` |
| 11 | **Given** an address that is not `http` or `https` **Then** it is refused | `test_only_http_and_https_addresses_are_used` |
| 12 | **Given** only the required keys **Then** the optional parts have calm defaults | `test_the_optional_parts_have_calm_defaults` |
| 13 | **Given** a missing or broken file **Then** the error names the path | `test_a_missing_file_and_a_broken_file_are_reported_with_their_path` |

## The connector (`packages/bot/tests/adapters/test_configured_site_adapter.py`, real browser)

| # | Behaviour | Test |
| --- | --- | --- |
| 14 | **Given** a configuration with a start screen, a finish confirmation, a separate finish button, the kind read from the input type and other option selectors **Then** `ExamSiteContract` passes | `TestConfiguredSiteAdapterContract` |
| 15 | **Given** the shipped example, a guided flow and a fully changed configuration **Then** each question is presented with its kind and options in order | `test_presents_the_questions_with_their_kind_and_options` |
| 16 | **Given** a question with several answers **Then** all the chosen options are selected and graded | `test_several_answers_are_all_selected_and_graded` |
| 17 | **Given** graded feedback **Then** verdicts exist only for the selected options, and the question is right or wrong as the site says | `test_grading_reports_verdicts_only_for_what_was_selected` |
| 18 | **Given** a configured prefix **Then** it is removed from the question on the question page and on the results page alike | `test_a_prefix_the_site_puts_before_a_question_is_removed_everywhere` |
| 19 | **Given** an observer **Then** it hears `opened`, `question`, `selected`, `graded` | `test_the_observer_is_told_about_each_step` |
| 20 | **Given** the configured not-found marker **Then** an unknown exam raises `ExamNotFoundError` | `test_an_unknown_exam_is_reported_with_the_configured_marker` |
| 21 | **Given** a selector that matches nothing (question text, results, next) **Then** `SiteError` names the key, the selector and the timeout | `test_a_selector_that_matches_nothing_is_reported_with_its_key` |
| 22 | **Given** an option selector that matches nothing **Then** `SiteError` names `questions.option` | `test_options_that_match_nothing_are_reported_with_their_key` |
| 23 | **Given** a kind attribute the page lacks **Then** `SiteError` names `questions.kind`; **Given** a value with no mapping **Then** it is read as it is | `test_a_kind_attribute_the_page_does_not_have_is_reported`, `test_a_kind_value_without_a_mapping_is_read_as_it_is` |
| 24 | **Given** a next button that changes nothing **Then** `SiteError` says the page did not change instead of waiting forever | `test_a_next_button_that_changes_nothing_is_reported_instead_of_waiting_forever` |
| 25 | **Given** no base address anywhere **Then** a `SiteConfigError` is raised before any browser starts | `test_a_missing_base_url_is_a_configuration_error_before_any_browser_starts` |
| 26 | **Given** the sample site **Then** `--site sample` is the same connector with the shipped file and passes the same contract | `test_sample_site_adapter.py::TestSampleSiteAdapterContract`, `test_the_sample_site_is_the_connector_with_the_shipped_configuration` |

## Choosing it (`test_plugins.py`, `test_cli.py`)

| # | Behaviour | Test |
| --- | --- | --- |
| 27 | **Given** `site="configured"` and a file **Then** `build_site` returns the connector | `test_the_configured_site_is_chosen_by_name_and_read_from_a_file` |
| 28 | **Given** `site="configured"` without `site_config` **Then** `ConfigError` names the setting | `test_the_configured_site_needs_a_configuration_file` |
| 29 | **Given** an invalid file **Then** `ConfigError` names the file and the key | `test_an_invalid_site_configuration_is_a_config_error_naming_the_file` |
| 30 | **Given** a base address written in the file **Then** `--site-url` is not needed | `test_the_configured_site_may_take_its_address_from_the_file` |
| 31 | **Given** `--site configured` without `--site-config` **Then** exit code 2 naming `--site-config` | `test_the_configured_site_needs_site_config_on_the_command_line` |
| 32 | **Given** an invalid file **Then** exit code 2 with the file and the key | `test_an_invalid_site_configuration_is_refused_with_the_file_and_the_key` |
| 33 | **Given** the shipped example and `--serve-sample` **Then** the run prints `mastered exam 1 in 2 attempts` | `test_run_in_a_real_browser_from_a_site_configuration_file` |
| 34 | **Given** a selector that matches nothing **Then** the run exits 1 with the key and the selector on stderr | `test_a_selector_that_matches_nothing_stops_the_run_with_a_clear_message` |
| 35 | **Given** an exam the site does not have **Then** the run exits 1 with `error: the site has no exam N` and no traceback | `test_an_exam_the_site_does_not_have_is_reported_without_a_traceback` |

## Not covered by a test

Anything about a real site: none is configured here. Waiting for a page that reloads between
questions is exercised only through the sample site's single-page flow. Two questions with the
same text in a row would look to the connector as a page that did not change.
