# 0012. Tactical DDD where the learning domain holds invariants

Status: accepted. Supersedes ADR-0007's "DDD aggregates" row, and the "domain events" half of its event row, for the bot ([ADR-0007](0007-patterns-deliberately-not-used.md)); the rest of that table stays valid.

## Context

ADR-0007 said no aggregates and no DDD vocabulary. That was true of the first bot: it walked an
exam, read every question once and saved flat records. There was no state that could be wrong,
so no invariant to protect.

The bot now learns: it takes attempts, reads graded feedback and builds knowledge. That brings
rules a flat record cannot carry: a question is answered once, a graded attempt is closed, an
option is never both correct and wrong, saving the same fact twice must not duplicate it.

## Decision

Use a small tactical DDD in `exam_bot.domain`, only where an invariant needs a home. Details and
the invariant of each piece are in [tactical-ddd.md](../architecture/tactical-ddd.md).

- Two aggregate roots: `Attempt` and `ExamKnowledge`.
- Value objects: `ExamNumber`, `ExamQuestion`, `Selection` (validated factory), `Verdict`,
  `Fact`, `Score`.
- One domain event, `AttemptGraded`, used as the return value of `Attempt.grade`. There is no
  event bus.
- `AnsweringPolicy` (`KnowledgeFirst`, `GuessOnly`) with a `Guesser` as a domain policy.
- The `AnswerStore` port plays the role of the repository. There is no repository class per
  aggregate.
- The API (`exam_api`) stays as ADR-0003 and ADR-0013 describe: its model is one flat record
  with a composite key and holds no cross-record invariant, so this decision does not touch it.

Everything else in ADR-0007's table stays out: command bus, event sourcing, saga, specification,
unit of work, DI container, factory classes.

## Consequences

- The rules live in the types that own them and each has a unit test with no I/O.
- The domain reads in the language of the problem (see [the glossary](../architecture/glossary.md)).
- More concepts for a reader than the first bot had. The cost is bounded: two roots and a few
  value objects. If a third aggregate appears, or a rule that spans two roots, revisit this record.
- The dependency rule is unchanged and tested: the domain imports no framework.

## Alternatives considered

- **Keep ADR-0007 as it was:** the invariants would stay as scattered checks in the use case.
- **Full DDD (repository per aggregate, event bus, specifications):** two small aggregates and
  one use case would not earn those files.
- **Anaemic dataclasses plus a service:** simplest to write, but nothing would stop an attempt
  from being graded twice or a fact from contradicting itself.
