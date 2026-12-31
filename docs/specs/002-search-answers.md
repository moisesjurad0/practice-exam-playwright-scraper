# Spec 002: search answers

Three POST routes under `/api/v1/questions/search`. Fields are optional except in `query_eq`;
the ones given are combined with AND. Tests are in `packages/api/tests`; HTTP tests run on both
stores.

Field rules: `id` and `answer_text` are **prefix** filters (in `begins_with` and `contains`);
`exam_number`, `question_type`, `is_correct` are **exact**; `last_modified` is a prefix in
`begins_with` and a substring in `contains`.

Seed used below (invented): question `q1` has answers Paris (correct), Parma, Lyon; question
`q2` has "Paris is in France" (correct) and Rome.

## begins_with

| # | Behaviour | Tests |
|---|---|---|
| 1 | **Given** an empty body **When** searching **Then** everything is returned | `test_begins_with_empty_body_returns_everything` |
| 2 | **Given** `answer_text: "Par"` **Then** Paris, Parma and "Paris is in France" | `test_begins_with_answer_text_prefix` |
| 3 | **Given** `id: "q2"` **Then** only q2's answers | `test_begins_with_id_prefix` |
| 4 | **Given** `answer_text: "Par"` and `is_correct: true` **Then** both must hold | `test_begins_with_combines_filters_with_and` |
| 5 | **Given** a prefix nothing has **Then** `200` and empty `Items` | `test_begins_with_no_match` |
| 6 | **Given** `last_modified: "2024-01"` **Then** matched as a prefix | `test_begins_with_matches_last_modified_by_prefix` |

## contains

| # | Behaviour | Tests |
|---|---|---|
| 7 | **Given** an empty body **Then** everything is returned | `test_contains_empty_body_returns_everything` |
| 8 | **Given** `question_type`, `exam_number` and `is_correct` **Then** all are exact filters | `test_contains_exact_filters_on_type_number_and_flag` |
| 9 | **Given** `is_correct: false` **Then** it is a real filter, not "unset" | `test_contains_false_flag_is_a_real_filter` |
| 10 | **Given** `last_modified: "01-01T"` **Then** a substring match; a text not present gives nothing | `test_contains_last_modified_substring` |
| 11 | **Given** `answer_text: "France"` **Then** nothing, because `answer_text` stays a prefix filter (kept quirk) | `test_contains_treats_answer_text_as_a_prefix_filter` |

## query_eq

| # | Behaviour | Tests |
|---|---|---|
| 12 | **Given** only `id` and `answer_text` **Then** that one answer (the key-only case that failed before) | `test_query_eq_by_full_key`, `test_query_eq_with_only_the_key_fields_works` |
| 13 | **Given** extra fields **Then** they must be equal; one mismatch gives nothing | `test_query_eq_filters_on_other_attributes`, `test_query_eq_with_several_filters_needs_all_of_them` |
| 14 | **Given** a partial `answer_text` **Then** no match: exact only | `test_query_eq_never_does_prefix_matching` |
| 15 | **Given** a body missing `id` or `answer_text` **Then** `422` | `test_query_eq_requires_id_and_answer_text` |

## Common

| # | Behaviour | Tests |
|---|---|---|
| 16 | **Given** a wrongly typed field **Then** `422` | `test_search_rejects_wrong_types` |
| 17 | **Given** unknown fields in the body **Then** they are ignored | `test_a_search_with_unknown_fields_ignores_them` |
| 18 | **Given** the matching rules **Then** they are the same for every store | `test_empty_criteria_match_everything`, `test_id_and_answer_text_are_always_prefix_filters`, `test_type_number_and_flag_are_exact_filters`, `test_last_modified_follows_the_text_match_mode`, `test_all_given_criteria_must_hold`, `test_exact_matching_compares_every_given_field_for_equality` |
| 19 | **Given** each store **Then** the same search contract passes on memory and DynamoDB | `test_search_*` and `test_query_exact_*` in `test_store_contract.py` |
| 20 | **Given** a store paged in small pages **Then** a filtered scan keeps following the cursor, since the filter runs after each page | `test_search_follows_every_page_and_filters_after_each` |
| 21 | **Given** `query_exact` criteria that include key fields **Then** they are ignored (DynamoDB forbids them in a query filter) | `test_query_exact_ignores_key_fields_inside_the_criteria` |
