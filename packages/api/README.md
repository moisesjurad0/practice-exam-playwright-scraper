# exam-api

A small HTTP API that stores and searches the answers a collector bot gathers for practice
questions. FastAPI, hexagonal layout, light CQRS. All data in the examples is invented.

> **Not for production.** There is no authentication or authorisation on any route, and the
> in-memory store forgets everything on restart. See [Known limits](#known-limits).

## Routes

Base path `/api/v1/questions`. An answer is identified by `id` (the question text) plus
`answer_text`; writing the same pair again overwrites it.

| Method | Path | What it does | Response |
|---|---|---|---|
| `PUT` | `/` | Create or overwrite one answer | `{"ResponseMetadata": {"HTTPStatusCode": 200}}` |
| `PUT` | `/batch` | Create or overwrite a list of answers (all validated first) | `{"message": "Items updated successfully"}` |
| `GET` | `/` | Every answer | `{"Items": [...], "Count": n}` |
| `GET` | `/{id}/{answer_text}` | One answer; an unknown key gives empty `Items` | `{"Items": [...], "Count": n}` |
| `DELETE` | `/{id}/{answer_text}` | Remove one answer; an unknown key is not an error | `{"ResponseMetadata": {"HTTPStatusCode": 200}}` |
| `POST` | `/search/begins_with` | Filter by the fields given (all optional, combined with AND) | `{"Items": [...], "Count": n}` |
| `POST` | `/search/contains` | Same, but `last_modified` is a substring match | `{"Items": [...], "Count": n}` |
| `POST` | `/search/query_eq` | `id` and `answer_text` required; other fields must be equal | `{"Items": [...], "Count": n}` |

Plus `GET /ok` and `GET /test`, which return `"ok"`, and the generated `/docs`.

Search semantics (kept from the first version, see [ADR-0004](../../docs/adr/0004-keep-the-wire-contract-and-dynamodb-key-design.md)):
`id` and `answer_text` are always prefix filters; `exam_number`, `question_type` and `is_correct`
are exact; `last_modified` is a prefix in `begins_with` and a substring in `contains`.

An answer looks like this:

```json
{
  "id": "Which city is the capital of France?",
  "answer_text": "Paris",
  "exam_number": 1,
  "question_type": "RADIO",
  "is_correct": true,
  "last_modified": "2024-01-01T00:00:00"
}
```

`question_type` is free text on purpose. Invalid bodies get `422`.

## Layout

```text
src/exam_api/
  domain/        AnswerRecord, AnswerCriteria and the matching rules (no framework)
  application/
    write/       commands.py, handlers.py (CommandHandlers), ports.py (AnswerWriter)
    read/        queries.py, handlers.py (QueryHandlers), ports.py (AnswerReader)
  adapters/
    memory.py    both ports in a dict: local runs and the end-to-end test
    dynamodb.py  both ports on one table (boto3), follows every scan page
    http/        FastAPI routes and pydantic models; they only call the handlers
  composition.py the one place that wires adapters to handlers (also defines AnswerStore)
  entrypoints/   local.py (uvicorn, memory) and lambda_handler.py (Mangum, DynamoDB)
```

`write` and `read` never import each other, and `domain`/`application` import no framework:
`uv run lint-imports` checks it (`tests/architecture`, [spec 007](../../docs/specs/007-dependency-rule.md)).

Why reads and writes are separate: [ADR-0003](../../docs/adr/0003-light-cqrs-in-the-api.md),
made explicit in [ADR-0013](../../docs/adr/0013-explicit-command-and-query-sides-in-the-api.md).
Behaviours with their tests: [001](../../docs/specs/001-store-answers.md),
[002](../../docs/specs/002-search-answers.md).

## Run it locally

From the repository root:

```bash
uv run uvicorn exam_api.entrypoints.local:app --port 8000
```

This uses the in-memory store; nothing needs AWS. Settings come from environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `STORE` | `memory` | `memory` or `dynamodb` |
| `API_TABLE_PYSICAL_ID` | unset | DynamoDB table name (required for `dynamodb` and on Lambda) |
| `CORS_ORIGINS` | none | Comma-separated allowed browser origins. `*` is refused |
| `ROOT_PATH` | empty | URL prefix when served behind a proxy such as an API Gateway stage |

## Tests

```bash
uv run pytest packages/api -q
uv run ruff check packages/api && uv run ruff format --check packages/api
uv run mypy packages/api/src packages/api/tests
```

The HTTP contract suite and the store contract suite run against both adapters: the memory
store and DynamoDB through [moto](https://github.com/getmoto/moto), so no AWS account,
credentials or network are involved.

## Build for Lambda

`template.yaml` is an AWS SAM example (pay-per-request table, one function behind API Gateway).
**It has never been deployed.** `sam validate --lint` passes on it. To assemble the code
directory its `CodeUri` points at, from the repository root:

```bash
uv export --no-dev --no-hashes --package exam-api --no-emit-workspace --no-annotate \
  --no-emit-package uvicorn --no-emit-package click --no-emit-package h11 \
  -o packages/api/requirements-lambda.txt
uv pip install --target packages/api/build/lambda --python-platform x86_64-manylinux2014 \
  --python-version 3.14 --only-binary :all: -r packages/api/requirements-lambda.txt
cp -r packages/api/src/exam_api packages/api/build/lambda/
sam validate --lint --template packages/api/template.yaml
```

`requirements-lambda.txt` is generated from the lock file; regenerate it instead of editing it.

## Known limits

- **No authentication.** Anyone who can reach the API can read, overwrite and delete data. The
  template marks where an API key or authorizer would go.
- **Searches are scans.** `GET /` and the three search routes read the whole table (every page).
  Fine for a practice collection, wasteful for a large one.
- **`PUT /batch` is not atomic.** Bodies are validated before anything is written, but a failure
  in the store midway can leave part of the batch written.
- **The memory store is single-process and non-persistent.**
- Listing order is whatever the store returns.
