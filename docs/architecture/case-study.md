# Case study: a bot that learns a practice exam

This is a practice project against an invented exam site. It runs on one machine; it has no
production scale, no users and no uptime to speak of. What it does show is how a small system can
be split so that each part is easy to replace and each rule has a test.

## Problem

A bot should take attempts at a practice exam and get better. The first version only collected
the questions and answers it was shown. The original project went further (it answered questions
and learned from the grading), but it did so with a per-question API lookup, four boolean flags and
a scraper mixed with storage and the runner. The goal was to rebuild that in a way that can be
read, swapped and tested.

## Decisions

- **Ports and adapters in both packages** ([ADR-0001](../adr/0001-hexagonal-architecture.md)), with
  the dependency rule enforced by import-linter contracts that are tested to break the build.
- **Two bounded contexts that share no code** ([context-map.md](context-map.md)): the bot learns,
  the API keeps answer records. The bot's `HttpAnswerStore` is the anti-corruption layer.
- **A small tactical DDD for the bot only** ([ADR-0012](../adr/0012-tactical-ddd-where-the-learning-domain-holds-invariants.md)):
  `Attempt` and `ExamKnowledge` own the rules; everything else stays plain.
- **Learning by attempts** ([ADR-0015](../adr/0015-learning-by-attempts-and-feedback.md)): facts come
  from graded feedback, only changes are stored, one bulk load per run replaces N lookups.
- **Plug points chosen by name** ([ADR-0014](../adr/0014-plugins-by-name-registry.md)), each with a
  second trivial adapter and a contract suite.
- **An invented site and invented data** ([ADR-0008](../adr/0008-invented-sample-site-and-data.md)),
  so everything is reproducible offline.

## Measured result

All numbers come from the tests and the CLI, against the invented sample site.

| Measure | Result |
| --- | --- |
| Exam 1, deterministic first-option guesser | 40% (2 of 5) on attempt 1, 100% (5 of 5) on attempt 2 |
| Exam 2, same guesser | 50% on attempt 1, 100% on attempt 2 |
| A second run on a learned exam | 100% on attempt 1, nothing new stored |
| Answer records in the API after exam 1 | 14, of which 7 are correct |
| Random guessers (25 seeds, an exam whose largest question has 3 options) | mastered in at most 3 attempts |
| Without learning (`--strategy guess-only`) | the score stays at 40%; the exam is never mastered |

Tests: 312 in total across the API, bot, end-to-end and architecture suites, split as follows.

| Folder | Tests |
| --- | --- |
| `packages/api/tests` | 148 |
| `packages/bot/tests` | 146 |
| `tests/e2e` | 9 |
| `tests/architecture` | 9 |
| **Total** | **312** |

The totals are collection counts (`uv run pytest <folder> --collect-only -q`). 14 of the 312 are
marked `browser` (the sample-site adapter, the end-to-end learning run and one CLI test) and need
Chromium; the other 298 pass with `uv run pytest -m "not browser"`.

## Limits

The exam is invented and has five questions. Nothing here was run at scale or against a real
site, and the Lambda, DynamoDB and Terraform parts are validated locally but not deployed from this
repository. The mastery bound is a property of the policy, tested on small exams.
