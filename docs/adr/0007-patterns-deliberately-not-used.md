# 0007. Patterns deliberately not used

> Superseded in part by [ADR-0012](0012-tactical-ddd-where-the-learning-domain-holds-invariants.md): the "DDD aggregates" row no longer holds for the bot. The other rows still do.

Status: Superseded in part by ADR-0012

## Context

A showcase repository is tempting to decorate with every pattern name. Each one adds files and
concepts; for this size most would be noise. This record lists what was considered and left out,
so the absence is a decision and not an omission.

## Decision

| Pattern | Used? | Why |
| --- | --- | --- |
| Hexagonal (ports and adapters) | yes | [ADR-0001](0001-hexagonal-architecture.md): two real swaps exist (DynamoDB and memory; sample site and any other) |
| CQRS, light | yes | [ADR-0003](0003-light-cqrs-in-the-api.md): separate read and write ports and handlers |
| Small domain model | yes | immutable value objects with the rules that belong to them |
| Command bus / mediator | no | two handler classes need no dispatcher |
| Separate read database, projections | no | one table; nothing to keep in sync |
| Event sourcing, domain events | no | no behaviour depends on history |
| DDD aggregates, repositories per aggregate | no | the model is one record with a composite key; there is no invariant spanning records |
| Dependency-injection container | no | one composition root with plain constructors |
| ORM / object mapper | no | the API stores flat records through boto3 |
| Generated API client | no | the bot calls one route; the original carried a generated client for what is one route |
| Retry/circuit-breaker library | no | one HTTP call, one failure mode, reported as `StoreError` |
| Plugin loading for adapters | no | see [ADR-0005](0005-site-adapter-port-in-the-bot.md) |

## Consequences

- Fewer files and less to explain. If a second aggregate or a real async workflow appears,
  revisit this table first.
- Anyone expecting DDD vocabulary will find a small model and ports, not a framework of patterns.
