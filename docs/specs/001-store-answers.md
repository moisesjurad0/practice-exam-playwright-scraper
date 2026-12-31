# Spec 001: store answers

Writing, reading one, listing and deleting answers over HTTP. Routes are under
`/api/v1/questions`. Tests named below live in `packages/api/tests`; those from
`test_http_contract.py` run on the memory store **and** on DynamoDB (moto).

| # | Behaviour | Tests |
|---|---|---|
| 1 | **Given** an answer **When** it is put **Then** it can be read back identical, and the put answers with the write acknowledgement | `test_put_then_get_returns_the_item`, `test_single_put_answers_with_a_write_acknowledgement_only` |
| 2 | **Given** a stored answer **When** the same `id` and `answer_text` are put again **Then** the item is overwritten, not duplicated | `test_put_same_key_overwrites_the_item`, `test_put_with_the_same_key_overwrites` |
| 3 | **Given** an unknown key **When** it is read **Then** the response is `200` with empty `Items` and `Count` 0 | `test_get_unknown_key_is_200_with_no_items`, `test_get_of_an_unknown_key_is_none` |
| 4 | **Given** an answer whose text has spaces **When** it is read with a URL-encoded path **Then** it is found | `test_get_decodes_spaces_in_answer_text` |
| 5 | **Given** an empty store **When** listing **Then** `Items` is empty | `test_get_all_on_an_empty_table` |
| 6 | **Given** several answers **When** listing **Then** all of them come back, however many pages the store has | `test_get_all_returns_every_item`, `test_list_all_follows_every_page`, `test_list_walks_every_page_of_a_paged_dynamodb_store` |
| 7 | **Given** a list of answers **When** put as a batch **Then** all are written, including more than one store batch (25) | `test_batch_put_writes_all_items`, `test_put_many_writes_more_than_one_batch` |
| 8 | **Given** an empty list **When** put as a batch **Then** it is accepted and nothing is written | `test_batch_put_empty_list_is_accepted`, `test_put_many_of_nothing_is_fine` |
| 9 | **Given** a stored answer **When** it is deleted **Then** only that one disappears | `test_delete_removes_only_that_item`, `test_delete_removes_only_that_record` |
| 10 | **Given** an unknown key **When** deleting **Then** it is still `200` | `test_delete_unknown_key_is_still_200`, `test_delete_of_an_unknown_key_is_silent` |
| 11 | **Given** a body missing a field, with a wrongly typed field, or empty **When** put **Then** `422` and nothing is stored | `test_put_missing_field_is_422`, `test_put_wrong_type_is_422`, `test_put_empty_body_is_422` |
| 12 | **Given** a batch with one invalid item **When** put **Then** `422` and nothing at all is written | `test_batch_with_one_invalid_item_writes_nothing` |
| 13 | **Given** a batch body that is not a list **When** put **Then** `422` | `test_batch_body_must_be_a_list` |
| 14 | **Given** any `question_type` text **When** put **Then** it is accepted (no enum) | `test_question_type_is_not_restricted_to_the_enum` |
| 15 | **Given** the health routes **When** called **Then** `/ok` and `/test` answer `"ok"` | `test_ok_routes_return_ok` |
| 16 | **Given** a delete **Then** it answers with the write acknowledgement | `test_delete_answers_with_a_write_acknowledgement` |
| 17 | **Given** any read **Then** the body has exactly `Items` and `Count`, and each item exactly the six answer fields | `test_responses_have_exactly_the_documented_fields` |
| 18 | **Given** a stored `exam_number` **When** read **Then** it is an `int` | `test_values_keep_their_types`, `test_exam_number_comes_back_as_an_int` |
| 19 | **Given** no `CORS_ORIGINS` **Then** no CORS header is sent; **given** origins **Then** only those are allowed, and `*` is refused | `test_cors_is_closed_by_default`, `test_cors_allows_only_the_configured_origins`, `test_a_wildcard_origin_is_refused` |
| 20 | **Given** the command handlers **When** they run **Then** they write only through the write port | `test_put_answer_writes_through_the_writer_port`, `test_put_answers_writes_the_whole_batch`, `test_delete_answer_removes_the_record` |
| 21 | **Given** the API on Lambda **Then** importing the module touches no AWS resource, a request is served from DynamoDB, and a missing table name fails clearly | `test_importing_the_lambda_module_touches_no_aws_resource`, `test_lambda_handler_serves_the_api_from_dynamodb`, `test_lambda_handler_without_a_table_name_fails_clearly` |
