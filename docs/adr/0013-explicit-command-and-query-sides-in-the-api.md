# 0013. Explicit command and query sides in the API, enforced by a test

Status: accepted. Extends [ADR-0003](0003-light-cqrs-in-the-api.md); supersedes nothing.

## Context

ADR-0003 separated reads from writes by convention: two ports and two handler classes, but all
in the same flat `application/` package (`commands.py`, `queries.py` and one `ports.py` holding
both ports). Nothing stopped a read handler from importing the write port, or `application` from
importing FastAPI or boto3; the rule lived only in reviewers' heads.

## Decision

- `exam_api.application` has two sub-packages that never import each other:
  - `application/write/`: `commands.py` (the command dataclasses), `handlers.py`
    (`CommandHandlers`), `ports.py` (`AnswerWriter`).
  - `application/read/`: `queries.py` (the query dataclasses), `handlers.py` (`QueryHandlers`),
    `ports.py` (`AnswerReader`).
- `AnswerStore` (both ports together) is only a wiring type, so it lives in `composition.py`,
  the one place that hands the same store to both sides.
- The dependency rule is a test. `.importlinter` declares three contracts for `exam_api` and
  `tests/architecture/test_dependency_rule.py` runs them with import-linter:
  1. layers: `entrypoints` > `composition` > `adapters` > `application` > `domain`;
  2. `application.write` and `application.read` are independent;
  3. `domain` and `application` import no boto3, botocore, fastapi, starlette, pydantic or mangum.
- The same test proves the contracts bite: it builds a clean scratch package, adds one forbidden
  import per contract and expects the run to fail naming that contract.
- The HTTP wire contract does not change.

## Consequences

- A broken boundary fails the suite with the offending import chain, not a review comment.
- Import paths changed (see the table in `packages/api/README.md`); names did not.
- One more dev dependency (`import-linter`) and a root `.importlinter` that the bot package
  extends with its own contracts.
- Adapters still implement both ports; the single table still backs both sides.

## Alternatives considered

- **Keep the convention only:** it already failed to stop a flat `ports.py` mixing both sides.
- **Hand-written `ast` import checks:** reimplements what import-linter does, with fewer contract
  types and worse reports.
- **A command bus or mediator:** not added; two handler classes need no dispatcher.
- **A separate read database or projections:** not added; one table, reads are always fresh.
- **Event sourcing:** not added; only the latest state of an answer matters.
