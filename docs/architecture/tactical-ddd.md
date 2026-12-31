# Tactical DDD in the bot

Why and where: [ADR-0012](../adr/0012-tactical-ddd-where-the-learning-domain-holds-invariants.md).
The rule of thumb is that a piece gets a DDD name only if it protects an invariant. The code is
in `packages/bot/src/exam_bot/domain/`. The API (`exam_api`) has no aggregates: its model is one
flat record with no rule spanning records.

## Aggregates

| Aggregate root | Invariants it protects | Tests |
| --- | --- | --- |
| **`Attempt`** | A question is answered once. Nothing changes after grading. Grading needs every question answered and happens once. | `domain/test_attempt.py` |
| **`ExamKnowledge`** | For a question, an option is known correct or known wrong, never both; a newer verdict replaces an older one. `learn` returns only what actually changed, which makes storing the result idempotent. | `domain/test_knowledge.py` |

`Attempt` is short-lived: one per pass. `ExamKnowledge` is loaded at the start of a run and
grows across attempts. They never reference each other: the use case passes facts from one to
the other.

## Value objects

All are immutable.

| Value object | What it guarantees |
| --- | --- |
| `ExamNumber` | Positive. An invalid number cannot be built. |
| `ExamQuestion` | A question as the site shows it: text, kind, ordered options. |
| `Selection` | Built only through the validated factory `Selection.of`: non-empty, options of the question only, exactly one for `RADIO` and `RADIO_BOOL`, presented order kept. |
| `Verdict` | The site's judgement of one selected option. |
| `Fact` | One learned verdict about one option of one question. |
| `Score` | Correct over total, with `percent` and `is_perfect`. |

## Domain event

`AttemptGraded` (attempt number, `Score`, the facts learned) is the **return value** of
`Attempt.grade`. There is no event bus, no handler registry and no publishing: the use case
receives the value and passes the facts to `ExamKnowledge.learn`.

## Policy

`AnsweringPolicy.choose(question, knowledge) -> Selection` is a domain policy with two
implementations:

- `KnowledgeFirst`: use known correct options, eliminate known wrong ones, guess only among the rest.
- `GuessOnly`: ignore knowledge. This is the bot without learning.

Both take a `Guesser` (`FirstOptionGuesser`, `SeededRandomGuesser`), which picks among options
nothing is known about. Making the guesser a parameter keeps tests deterministic.

## The termination bound

Each unresolved question gains at least one verdict per attempt, so under `KnowledgeFirst` an
exam is mastered in at most as many attempts as its largest number of options. This is tested
rather than only argued: `test_any_guesser_masters_the_exam_within_as_many_attempts_as_the_largest_question_has_options`
runs 25 seeds on an exam whose largest question has three options and expects at most three attempts.

## Patterns not used, and why

| Pattern | Why not |
| --- | --- |
| Repository per aggregate | The `AnswerStore` port is the repository: `load` returns an `ExamKnowledge`, `save` takes facts. `Attempt` is never persisted. |
| Domain-event bus | One event, used as a return value; nobody subscribes. |
| Saga / process manager | `LearnExam` is one loop in one process. |
| Specification pattern | Selection rules are a few lines in `Selection.of`; no combinable predicates. |
| Factory classes | `Attempt.start` and `Selection.of` are enough. |
| Unit of work | One `save` per attempt; no multi-aggregate transaction. |
| Mediator / command bus | One use case needs no dispatcher. |
| Event sourcing | Facts are stored as current state, not as history. |
| Anti-corruption layer inside the domain | The only translation is `adapters/http_store.py`, at the edge ([context-map.md](context-map.md)). |
