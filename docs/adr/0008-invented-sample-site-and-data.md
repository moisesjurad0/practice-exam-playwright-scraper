# 0008. An invented sample site and invented data

Status: accepted

## Context

The bot needs something to walk, in tests, in the end-to-end check and in the recorded demo.
Real exam sites carry their own terms and their questions belong to them.

## Decision

The repository ships a small static site (`packages/bot/src/exam_bot/sample_site`) with two
invented exams (Python basics, HTTP basics). Its pages behave like a practice exam: one question at
a time, a "Check answer" button that reveals which options are right, a score at the end. All
text was written for this repository. The site is served by `exam_bot.sample_server` on 127.0.0.1.

## Consequences

- Tests, the demo GIF and the Docker image work offline and are reproducible.
- No third-party content or credentials are in the repository.
- The sample adapter is tied to this page's markup (`data-state`, ids); that is intended, an
  adapter is the one place that is allowed to know its site.

## Alternatives considered

- **Recorded HTTP fixtures of a real site:** brittle, and they would copy someone else's content.
- **A mocking library for the browser:** would not exercise the browser path at all.
