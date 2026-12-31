# Spec 004: run the bot over HTTP

The bot has its own small API (`exam_bot.api`) that starts a `LearnExam` run in the background, and
an answer store (`HttpAnswerStore`) that talks to the Questions API. The work behind `POST /run/{exam}`
is any callable `ExamNumber -> LearningReport`, so these tests need no browser.

| # | Behaviour | Test |
| --- | --- | --- |
| 1 | **Given** the bot API **When** `GET /ok` **Then** `{"API_status": "OK"}` | `test_bot_api.py::test_ok_endpoint` |
| 2 | **When** `POST /run/1` **Then** the run is queued and the answer is `task queued..` | `test_run_starts_the_exam_and_says_it_is_queued` |
| 3 | **Given** exam 1 is running **When** `POST /run/1` **Then** `Task already executing/busy` and nothing starts | `test_run_refuses_an_exam_that_is_already_running` |
| 4 | **Given** exam 1 is running **When** `POST /run/2` **Then** exam 2 starts (an earlier version failed with HTTP 500 here) | `test_run_accepts_another_exam_while_one_is_running` |
| 5 | **Given** a run that raised **Then** the exam is free to run again | `test_an_exam_can_run_again_after_a_failed_run` |
| 6 | **Given** an exam number that is 0 or not a number **Then** HTTP 422 | `test_exam_numbers_must_be_positive` |

## The bot talks to the Questions API (`test_http_answer_store.py`)

| # | Behaviour | Test |
| --- | --- | --- |
| 7 | **Given** new facts **When** saved **Then** one `PUT {base}/api/v1/questions/batch` carries one record per fact, with the `x-api-key` header when a key is set | `test_http_answer_store.py::test_save_puts_one_record_per_fact_on_the_batch_route` |
| 8 | **Given** no facts **When** saved **Then** no request is sent | `test_saving_nothing_sends_nothing` |
| 9 | **Given** an exam **When** loaded **Then** one `POST .../search/contains` with `{"exam_number": n}` rebuilds the whole knowledge of that exam | `test_load_reads_one_exam_with_a_search_and_rebuilds_the_knowledge` |
| 10 | **Given** an HTTP error or a network failure **Then** it becomes a `StoreError` | `test_http_errors_become_store_errors`, `test_a_network_failure_becomes_a_store_error` |
| 11 | **Given** a real API **Then** `AnswerStoreContract` passes on `HttpAnswerStore` | `tests/e2e/test_http_answer_store_contract.py::TestHttpAnswerStore` |

## Command line (`test_cli.py`)

| # | Behaviour | Test |
| --- | --- | --- |
| 12 | **Given** `exam-bot run --exam 1 --site simulated` **Then** it prints `attempt 1: 2/5 (40%)`, `attempt 2: 5/5 (100%)` and `mastered exam 1 in 2 attempts`, exit code 0 | `test_run_prints_each_attempt_and_the_verdict` |
| 13 | **Given** `--strategy guess-only --attempts 2` **Then** it prints `not mastered after 2 attempts` and exits 1 | `test_run_with_guess_only_reports_that_it_did_not_master_the_exam` |
| 14 | **Given** `--store file --store-path answers.json` **When** run twice **Then** the second run is `mastered exam 1 in 1 attempt` | `test_what_a_file_store_learned_is_used_by_the_next_run` |
| 15 | **Given** `--exam 0` **Then** it is refused with exit code 2 | `test_an_exam_number_below_one_is_rejected` |
| 16 | **Given** `--site sample` without `--site-url` or `--serve-sample` **Then** it is refused with exit code 2 | `test_the_sample_site_needs_an_address_or_serve_sample` |
| 17 | **Given** `exam-bot run --exam 1 --serve-sample` in a real browser **Then** it prints `mastered exam 1 in 2 attempts` | `test_run_in_a_real_browser_against_the_sample_site` (browser) |

## Seeing what a run did (`test_bot_api.py`)

`GET /run/{exam}` answers with the status of the last run of that exam, so a person (or a video)
can see the scores without reading logs.

| # | Behaviour | Test |
| --- | --- | --- |
| 18 | **Given** an exam that never ran **When** `GET /run/1` **Then** `status` is `idle`, with no attempts | `test_the_status_of_an_exam_that_never_ran_is_idle` |
| 19 | **Given** an exam that is running **Then** `status` is `running` | `test_the_status_of_a_running_exam_says_so` |
| 20 | **Given** a finished run **Then** `status` is `finished` with one entry per attempt (`correct`, `total`, `percent`, `new_answers`) and `mastered` | `test_the_status_after_a_run_gives_every_attempt_and_whether_it_was_mastered` |
| 21 | **Given** a run that raised **Then** `status` is `failed` and the error text is not in the answer | `test_the_status_after_a_failed_run_says_failed_and_hides_the_error` |
| 22 | **Given** a failed run **When** the exam is run again **Then** the previous status is cleared | `test_a_new_run_clears_the_previous_status` |
| 23 | **Given** an exam number below 1 **Then** HTTP 422 | `test_the_status_needs_a_positive_exam_number` |

## Configuring the container by environment (`tests/e2e/test_the_bot_is_configured_by_environment.py`)

A container has no command line to edit. The Terraform host writes plain settings to `.env`, and
docker compose gives them to the bot.

| # | Behaviour | Test |
| --- | --- | --- |
| 24 | **Given** `EXAM_BOT_STORE=http` and `EXAM_BOT_API_URL` **Then** the run stores what it learned in that API (14 records for exam 1) | `test_the_store_and_the_api_address_come_from_the_environment` |
| 25 | **Given** the same environment and `--store memory` **Then** the flag wins and the API stays empty | `test_a_flag_wins_over_the_environment` |
| 26 | **Given** an unknown `EXAM_BOT_STORE` **Then** the run is refused listing the valid names | `test_an_unknown_store_in_the_environment_lists_the_valid_ones` |
| 27 | **Given** neither variable **Then** the defaults are unchanged | `test_without_the_environment_the_defaults_are_unchanged` |

Learning over HTTP end to end, for example
`uv run exam-bot run --exam 1 --serve-sample --store http --api-url http://127.0.0.1:8000`,
needs the API running; the API key is read from `QUESTIONS_API_KEY`.
