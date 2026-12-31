# 0003. Light CQRS in the API: separate read and write ports and handlers

Status: accepted. Extended by [ADR-0013](0013-explicit-command-and-query-sides-in-the-api.md).

## Context

The first version of the API had every route talk to a boto3 table directly, with the table
created at import time. Nothing could run, or be tested, without AWS or a patched import. The
operations also fall into two clearly different groups: a few writes (`put`, `put batch`,
`delete`) and several reads (`get`, `list`, three searches). The reads are where the logic
lives (how each search interprets its fields), and they are the part that will keep growing.

## Decision

- The application layer has two ports in `application/ports.py`: `AnswerWriter` and
  `AnswerReader`. A store adapter implements both; a handler only receives the side it needs.
- Writes are commands (`PutAnswer`, `PutAnswers`, `DeleteAnswer`) handled by
  `CommandHandlers`; reads are queries (`GetAnswer`, `ListAnswers`, `SearchBeginsWith`,
  `SearchContains`, `SearchExact`) handled by `QueryHandlers`. Commands return nothing, queries
  change nothing.
- The HTTP adapter only builds a command or query and calls a handler method.
- `composition.py` is the single place that wires adapters to handlers.

## Consequences

- A read handler cannot write by construction, and its tests need only a reader.
- Both adapters (memory, DynamoDB) are checked by the same contract tests.
- A single table still backs both sides, so there is no consistency lag to reason about.
- Handlers are thin today; the separation costs a few small classes and is easy to undo.

## Alternatives considered

- **A command bus / mediator library:** indirection for eight operations that one object
  graph wires explicitly. Rejected: harder to read, no benefit at this size.
- **Separate databases or read projections:** the data is one small table, reads are always
  fresh, and there is nobody to serve a stale view to. Rejected: it adds sync problems to solve
  nothing.
- **Event sourcing:** the history of an answer has no value here, only its latest state.
  Rejected.
- **One repository port with all methods:** simplest, but a read use case could then call a
  write. Rejected in favour of the split, which is almost free.
