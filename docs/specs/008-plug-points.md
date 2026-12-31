# Spec 008: plug points

The bot has three plug points: the exam site, the answer store and the answering policy (with its
guesser). Each is chosen by name through a registry in `exam_bot/plugins.py`, and each has a
contract suite in `exam_bot/testing/contracts.py` that every adapter must pass. See
[ADR-0014](../adr/0014-plugins-by-name-registry.md) and [the plugging guide](../architecture/plugging.md).

## Choosing by name (`packages/bot/tests/test_plugins.py`)

| # | Behaviour | Test |
| --- | --- | --- |
| 1 | **Given** `Settings(site="simulated")` and the defaults **Then** the sample exam goes 40% then 100% | `test_the_defaults_learn_the_sample_exam_in_two_attempts` |
| 2 | **Given** `strategy="guess-only"` **Then** only the configuration changed and the score stays 40% on every attempt | `test_swapping_the_strategy_by_configuration_removes_the_learning` |
| 3 | **Given** `guesser="random"` with a seed **Then** the exam is still mastered within three attempts | `test_swapping_the_random_guesser_in_still_masters_the_exam_within_three_attempts` |
| 4 | **Given** a store name **Then** `build_store` returns that adapter (`memory`, `file`) | `test_the_store_is_chosen_by_name` |
| 5 | **Given** a strategy name **Then** `build_policy` returns that policy (`learning`, `guess-only`) | `test_the_strategy_is_chosen_by_name` |
| 6 | **Given** the file store **When** run twice **Then** the second run is 100% at once | `test_a_file_store_makes_the_second_run_perfect_at_once` |
| 7 | **Given** an unknown site, store, strategy or guesser name **Then** `ConfigError` says "choose one of" and lists the valid names | `test_an_unknown_plugin_name_lists_the_valid_ones` |
| 8 | **Given** the file store without `store_path`, or the http store without `api_url` **Then** `ConfigError` names the missing setting | `test_the_file_store_needs_a_path`, `test_the_http_store_needs_an_api_url` |

## Contract suites

| # | Behaviour | Test |
| --- | --- | --- |
| 9 | **Given** `SimulatedSite` **Then** `ExamSiteContract` passes | `adapters/test_contracts_in_process.py::TestSimulatedSite` |
| 10 | **Given** the sample site's connector (a real browser) **Then** the same `ExamSiteContract` passes | `adapters/test_sample_site_adapter.py::TestSampleSiteAdapterContract` |
| 11 | **Given** `InMemoryAnswerStore` and `JsonFileAnswerStore` **Then** `AnswerStoreContract` passes | `TestInMemoryAnswerStore`, `TestJsonFileAnswerStore` |
| 12 | **Given** `HttpAnswerStore` over a real API **Then** the same `AnswerStoreContract` passes | `tests/e2e/test_http_answer_store_contract.py::TestHttpAnswerStore` |
| 13 | **Given** `KnowledgeFirst` and `GuessOnly` **Then** `AnsweringPolicyContract` passes | `TestKnowledgeFirstPolicy`, `TestGuessOnlyPolicy` |
| 14 | **Given** a store that forgets what it saves **Then** the contract fails | `packages/bot/tests/test_contracts_bite.py::test_a_store_that_forgets_what_it_saves_fails_the_contract` |

## The boundary around the plug points

| # | Behaviour | Test |
| --- | --- | --- |
| 15 | **Given** an adapter that imports another adapter, a core module that imports a browser or HTTP library, or the application importing an adapter **Then** the build fails naming `bot-adapters-are-independent`, `bot-core-has-no-frameworks` or `bot-layers` | `tests/architecture/test_dependency_rule.py::test_a_forbidden_import_in_the_bot_breaks_the_build` |

## Not covered by a test

Only the contract for a broken store is proved to bite (row 14). The site and policy contracts
are not mutation-tested, and the guesser has no contract suite of its own (it is exercised through
the policy suite and `test_policy.py`).
