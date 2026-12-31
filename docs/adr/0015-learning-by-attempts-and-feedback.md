# 0015. Learning by attempts and feedback

Status: accepted. Replaces the "collect every question and answer" behaviour of the first bot; the stored record format is unchanged ([ADR-0004](0004-keep-the-wire-contract-and-dynamodb-key-design.md)).

## Context

The first bot walked an exam and saved the answers it read. The original project also answered
questions, learned from the grading, kept an answer cache and had flags to turn those parts off.
The rebuild keeps that ability without the per-question calls and the tangle of flags.

## Decision

- **Attempts.** `LearnExam` repeats attempts until the score is perfect or the attempt limit is
  reached (default 5). Each attempt answers every question with an `AnsweringPolicy`, then takes
  the site's grading.
- **Facts from feedback.** The site reports a verdict per selected option. `Attempt.grade` turns
  them into `Fact`s. When a question was fully correct, every unselected option is also a fact:
  wrong. This inference is safe because a question counts as correct only if exactly the right
  options were chosen.
- **Policy.** `KnowledgeFirst` uses known correct options, removes known wrong ones and guesses
  among the rest; `GuessOnly` ignores knowledge. Each attempt that still has doubt adds at least
  one verdict, so mastery needs at most as many attempts as the largest question has options.
- **Idempotent storage.** `ExamKnowledge.learn` returns only the facts that changed, and only those
  are saved. A second run over a learned exam stores nothing.
- **One bulk load per run.** The store loads the whole knowledge of an exam at the start with one
  `POST /search/contains {"exam_number": n}`: the original bot's "cache".
- **The per-question lookup is not kept.** The original made N requests for N questions, which
  gains nothing over one request at this size. The API search route remains available.
- **The original flags, mapped:**

| Original flag | Now |
| --- | --- |
| `do_correct_answers=false` | `--strategy guess-only` |
| `do_correct_answers_cache` | the bulk load of the exam at the start of a run |
| `dont_store_answers` | `--store memory` (the default) |
| `dont_overwrite` | `ExamKnowledge.learn` returns only changes |

## Consequences

- Against the invented sample site with the first-option guesser: exam 1 goes 40% then 100%,
  exam 2 goes 50% then 100%; with 25 random seeds the exam is mastered in at most 3 attempts.
- A run on a learned exam makes one read request and no writes.
- If an exam grows to thousands of questions the bulk load would need paging or a narrower query.

## Alternatives considered

- **Per-question lookup as in the original:** more requests, same answer.
- **Keep the four flags:** booleans multiply into untested combinations; named strategies and
  stores replace them.
- **Learn only from fully correct questions:** discards what every wrong attempt teaches.
