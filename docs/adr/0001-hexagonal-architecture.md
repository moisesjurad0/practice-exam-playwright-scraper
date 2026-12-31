# 0001. Hexagonal architecture in both packages

Status: accepted

## Context

Both parts of this project have a core that is small and an outside that changes: the API talks
to DynamoDB today and to memory in tests and demos; the bot talks to one exam site today and
could talk to another. Early versions of both mixed the two: routes called boto3 directly, and
the bot's scraping code, runner and storage knew about each other.

## Decision

Each package separates a **core** (domain and application, no I/O) from **adapters** that
implement **ports** owned by the core.

- `exam_api`: `domain/` (answer record and matching rules), `application/` (handlers and the
  `AnswerWriter` / `AnswerReader` ports), `adapters/` (HTTP, DynamoDB, memory), `composition.py`
  (the only place that wires them).
- `exam_bot`: `domain/` (attempt, knowledge, answering policy), `application/` (ports `ExamSite`,
  `AnswerStore`, and the `LearnExam` use case), `adapters/`, `plugins.py` (composition root).

The dependency rule is checked by reading imports, not by a tool: `domain` and `application`
never import `boto3`, `fastapi`, `httpx` or `playwright`.

## Consequences

- The same HTTP contract tests run against the memory adapter and DynamoDB (through `moto`).
- The end-to-end test and the demo GIF run the real API with an in-memory store: no AWS.
- Adding a site or a store is a new class, not a change to the core.
- Cost: a few more files and some indirection for a small codebase. That is accepted because
  swapping adapters is exactly what the tests and the demo do every run.

## Alternatives considered

- **Layered by framework** (routes, services, models): rejected, it leaves the framework and
  boto3 in the middle of the logic.
- **Full DDD** with aggregates, repositories per aggregate and domain events: see
  [ADR-0007](0007-patterns-deliberately-not-used.md).
