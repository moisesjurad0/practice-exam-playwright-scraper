# 0004. Keep the wire contract and the DynamoDB key design

Status: accepted

## Context

The collector bot and any saved client already speak the first version's HTTP contract, whose
responses were DynamoDB responses passed straight through. Rebuilding the internals should not
force every client to change, and the behaviours of the old API were pinned by tests before the
rebuild.

## Decision

- **Key design is unchanged:** partition key `id` (the question text), sort key `answer_text`.
  One item is one answer option, and a question's options share a partition.
- **Wire shapes are unchanged:** reads answer `{"Items": [...], "Count": n}`; a single `PUT`
  and `DELETE` answer `{"ResponseMetadata": {"HTTPStatusCode": 200}}` (a DynamoDB leftover, kept
  because clients may read it); `PUT /batch` answers `{"message": "Items updated successfully"}`.
- **Routes, status codes and validation are unchanged:** `422` for invalid bodies, `200` with
  empty `Items` for an unknown key, `question_type` is free text.
- **Search semantics are unchanged, quirks included:** `id` and `answer_text` are prefix
  filters in `begins_with` *and* `contains`; `exam_number`, `question_type`, `is_correct` are
  exact; `last_modified` follows the route. The rules live in one function
  (`domain.answer.matches`) used by the memory store and mirrored by the DynamoDB filter.
- **Deliberate fixes:** scans follow `LastEvaluatedKey` so no page is dropped, and `query_eq`
  works with only the key fields.
- **Removed on purpose:** the wide-open CORS default (now an explicit `CORS_ORIGINS` list).

## Consequences

- Existing clients keep working; the contract suite is the proof, and it runs on two stores.
- The odd `ResponseMetadata` block and the prefix-only `answer_text` in `contains` stay until a
  versioned API replaces them.
- Every search is a scan, because the filters do not line up with the key. Acceptable at this
  size; a different access pattern would need a new index, and would be its own decision.
- The key is `(question text, answer text)`, so two answers with identical text to one
  question are the same item by design.

## Alternatives considered

- **Tidy the wire format** (flat list, 201 on create, proper `contains`): cleaner, but breaks
  clients for no gain today. Could ship as `/api/v2` later.
- **A generated `uuid` key:** would allow duplicate answer texts, but loses the natural
  idempotent overwrite and the `get by (id, answer_text)` route.
- **A global secondary index per search:** the searches are free-form combinations, so no
  single index serves them.
