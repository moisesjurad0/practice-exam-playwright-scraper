# Reading guide

[Leer en español](README.es.md)

This is a practice project: a bot that **learns** a practice exam. It takes an attempt, reads the
grade feedback, stores what it learned through a small HTTP API, and does better on the next
attempt. Everything runs locally; nothing is deployed. This guide is for someone with about ten
minutes.

The sample exam site is invented. The shipped adapters and the data they serve contain no text
from a real exam or website.

## Start here (10 minutes)

First, 30 seconds: open [`docs/media/demo.gif`](../media/demo.gif). Attempt 1 scores 40%, the
answers it learned are stored in the API, attempt 2 scores 100%.

Then read these files, in this order:

| # | File | What it shows |
|---|---|---|
| 1 | [`bot/application/ports.py`](../../packages/bot/src/exam_bot/application/ports.py) | The seams: `ExamSite`, `AttemptSession`, `AnswerStore`. Everything depends on these, not on a site or a database. |
| 2 | [`bot/application/learn.py`](../../packages/bot/src/exam_bot/application/learn.py) | `PlayAttempt` and `LearnExam`: the whole learning loop in under 100 lines. |
| 3 | [`bot/domain/knowledge.py`](../../packages/bot/src/exam_bot/domain/knowledge.py) and [`attempt.py`](../../packages/bot/src/exam_bot/domain/attempt.py) | The two aggregates and their invariants: where "learning" is actually decided. |
| 4 | [`bot/domain/policy.py`](../../packages/bot/src/exam_bot/domain/policy.py) | `KnowledgeFirst` against `GuessOnly`: use what is known, eliminate what is wrong, guess the rest. |
| 5 | [`bot/plugins.py`](../../packages/bot/src/exam_bot/plugins.py) | The registry: site, store and strategy chosen by name; also the composition root. |
| 6 | [`bot/adapters/http_store.py`](../../packages/bot/src/exam_bot/adapters/http_store.py) | The anti-corruption layer between the bot's facts and the API's flat records. |
| 7 | [`api/application/`](../../packages/api/src/exam_api/application) (`write/`, `read/`) | The two sides of the API, each with its own port and handlers. |
| 8 | [`.importlinter`](../../.importlinter) and [`tests/architecture`](../../tests/architecture) | The dependency rule, enforced by a test that also proves it bites. |

Then, for the reasons: the [architecture overview](../architecture/README.md), the
[decision log](../architecture/decision-log.md), [plugging](../architecture/plugging.md) and the
[traceability](../architecture/traceability.md) from spec rows to tests. The end-to-end test
[`tests/e2e/test_the_bot_learns_the_sample_exam.py`](../../tests/e2e/test_the_bot_learns_the_sample_exam.py)
runs the real bot in a real browser against the API on `127.0.0.1`.

## The path of one request

### (a) A learning run: from the command line to a stored fact

```bash
uv run uvicorn exam_api.entrypoints.local:app --port 8000      # the API, in memory
uv run exam-bot run --exam 1 --site simulated --store http --api-url http://127.0.0.1:8000
```

```mermaid
sequenceDiagram
    participant CLI as cli.main
    participant L as LearnExam
    participant P as PlayAttempt
    participant S as site session
    participant A as Attempt
    participant K as ExamKnowledge
    participant H as HttpAnswerStore
    participant API as API write handler
    CLI->>L: learn(ExamNumber(1))
    L->>H: load(exam), see (b)
    loop until perfect or max_attempts
        L->>P: play(exam, number, knowledge)
        P->>S: next_question / answer, per question
        S-->>P: feedback on grade()
        P->>A: start, answer each, grade(feedback)
        A-->>P: AttemptGraded (score, facts)
        P-->>L: AttemptGraded
        L->>K: learn(facts)
        K-->>L: only the facts that changed
        L->>H: save(exam, changes)
        H->>API: PUT /api/v1/questions/batch
    end
```

1. `cli.main` builds `Settings` and `plugins.learn_exam_from` turns them into a `LearnExam`
   (site, store and policy picked from the registries).
2. `LearnExam.__call__` loads the knowledge, then loops up to `max_attempts` (5 by default).
3. `PlayAttempt` opens an attempt on the site and, for each question, asks the policy
   (`choose(question, knowledge)`) and answers. Then `session.grade()` returns the site's feedback.
4. `Attempt.grade` checks every question was answered, then makes a `Fact` per verdict. If a
   question was fully correct, every option not chosen is also a wrong fact (inference).
5. `ExamKnowledge.learn` keeps the new verdict per `(question, option)` and returns only what
   changed. If nothing changed, nothing is saved.
6. `HttpAnswerStore.save` maps facts to API records and does `PUT /api/v1/questions/batch`. A
   network error or status 400+ becomes a `StoreError`.
7. In the API, `routes.put_items` validates the body (`AnswerIn`, `422` on a bad item), then
   `CommandHandlers.put_answers` calls `AnswerWriter.put_many`. It holds only the write port.
8. The key is `(question text, answer text)`, so saving the same fact twice overwrites.

### (b) A read request: loading what is known

1. `LearnExam` starts with `store.load(exam)`.
2. `HttpAnswerStore.load` sends `POST /api/v1/questions/search/contains` with `{"exam_number": 1}`.
3. `routes.search_contains` builds `AnswerCriteria`, calls `QueryHandlers.search_contains`, which
   calls `AnswerReader.search(criteria, TextMatch.CONTAINS)`. It holds only the read port.
4. The adapter filters (memory) or scans with a `FilterExpression` that follows every page
   (DynamoDB). The response is `{"Items": [...], "Count": n}`.
5. `load` turns each item back into a `Fact` and returns an `ExamKnowledge`.

[Spec 002](../specs/002-search-answers.md) lists each search rule with its test.

## What each part shows

| Part | What it demonstrates | Where to look |
|---|---|---|
| Learning loop | A use case that is small, bounded and testable without a browser | `application/learn.py`, `packages/bot/tests/application` |
| Tactical DDD | Aggregates only where an invariant needs a home; one returned event; no framework | `domain/`, [tactical-ddd](../architecture/tactical-ddd.md), ADR-0012 |
| Anti-corruption layer | Two models (facts, flat records) meeting in one adapter | `adapters/http_store.py`, [context map](../architecture/context-map.md) |
| Explicit CQRS | Separate write and read packages with their own ports; they never import each other | `application/write`, `application/read`, ADR-0003, ADR-0013 |
| Plug points | Site, store and strategy swapped by name, no code change | `plugins.py`, [plugging](../architecture/plugging.md), ADR-0014 |
| Contract suites | A new adapter proves itself by passing a shared suite; the suite is tested to fail on a bad adapter | `testing/contracts.py`, `packages/bot/tests/test_contracts_bite.py` |
| Dependency rule | import-linter contracts run inside pytest, with scratch packages proving each contract bites | `.importlinter`, `tests/architecture`, spec 007 |
| Configurable site connector | One Playwright adapter that knows how an exam is taken and nothing about any site: addresses, selectors and steps come from a validated TOML file; the sample site is one such file | `adapters/configured_site.py`, `adapters/site_config.py`, `sample_site/site.toml`, [configured-site](../architecture/configured-site.md), ADR-0016 |
| Invented sample site | A test target you own, with graded feedback, instead of someone else's site | `sample_site/`, `sample_server.py`, ADR-0008 |
| Traceability | Spec rows tied to tests | [traceability](../architecture/traceability.md), `docs/specs` |
| Delivery | CI that never deploys; manual deploys and an optional Terraform plan that do nothing until configured | `.github/workflows/`, ADR-0009, ADR-0011 |

## Likely interview questions

**Why tactical DDD now, and what did it supersede?**
The first bot only collected flat records, so there was no state that could be wrong and ADR-0007
said no aggregates. Learning adds rules a record cannot carry: a question is answered once, a
graded attempt is closed, an option is never both correct and wrong, saving twice must not
duplicate. `Attempt` and `ExamKnowledge` hold those. ADR-0012 supersedes only ADR-0007's
"DDD aggregates" row (and the domain-events half of its event row); the other rows still stand.
The API stays plain on purpose: its records have no invariants worth an aggregate.

**How is learning bounded, and why does it terminate?**
`LearnExam` stops on a perfect score or at `max_attempts`. Beyond that, `KnowledgeFirst` only
guesses among options not yet judged, and any attempt with doubts judges at least one more, so an
exam is mastered in at most as many attempts as its largest number of options. The honest limit:
this assumes truthful feedback and a stable question text.

**Why a registry by name and not entry points?**
Three plug points and a handful of adapters do not justify dynamic discovery. A dict is greppable,
typed and testable, and a new adapter is one line plus a contract suite (ADR-0014). Entry points
would be the next step if third parties had to add adapters without touching this repository.

**How does idempotent storage work?**
Two layers. `ExamKnowledge.learn` returns only facts that changed, so a learned exam produces no
`save`. And the API key is `(question, option)`, so a repeated write overwrites. Together, running
the bot twice stores nothing the second time (`test_a_second_run_knows_the_exam_and_stores_nothing_new`).

**How do you prove the dependency rule?**
`.importlinter` declares seven contracts (layers, independence of the write and read sides, no
frameworks in the core, the bot never imports the API). A pytest test runs them on the real code,
and others build a scratch package, add one forbidden import and expect the build to fail naming
that contract. So the rule is checked, and the check is checked. `uv run lint-imports` runs it.

**How would you add a second site?**
If it is a normal practice exam (start, questions with options, next and finish, a results page
that marks each option), write a TOML file for `--site configured`: no code, and the connector
rejects a file with a missing or misspelled key before any browser starts (ADR-0016). If it is
not that shape, write a class with `open_attempt(exam)` returning a session (`next_question`,
`answer`, `grade`), subclass `ExamSiteContract` and make it pass, then add one line to `SITES`.
Either way the use case, policy and stores do not change. Only sites whose terms allow automated
access should be configured, and the person who configures one is responsible for having permission;
this repository ships no configuration for any real site and no way to hide the bot.

**Why light CQRS with explicit sides, and not a bus?**
Eight operations, one object graph. Two ports make it impossible for a read handler to write and
cost almost nothing; a mediator would add indirection. ADR-0013 makes the sides explicit (separate
packages) and the rule test keeps them apart. The honest limit: today it is discipline more than need.

**Why Playwright?**
The sample page builds its content with JavaScript and shows feedback only after grading, so plain
HTTP requests are not enough. The cost is speed and a browser dependency, which is why the
simulated site exists: the learning logic is tested without one.

**What would you do about authentication?**
Today there is none, and I say so everywhere. First an API key on API Gateway, then a JWT
authorizer. `HttpAnswerStore` already sends `x-api-key` when `QUESTIONS_API_KEY` is set; the API
ignores it.

**What would you improve next?**
Authentication, then run the manual deploy workflows for real, then a key or index
designed for the queries people make (searches are scans today).

## Known limits and what I would do next

- **No authentication or authorisation** on any API route. Next: API key, then an authorizer.
- **Nothing is deployed.** The SAM template passes `sam validate --lint`; Terraform was validated,
  never applied. The optional HCP Terraform plan runs only when configured; apply is manual.
- **The manual deploy, publish and Terraform workflows have never run.** CI runs, and builds and starts the bot image.
- **Searches are scans**, and `PUT /batch` is not atomic: a failure midway can leave part written.
- **One real-browser site shipped**, invented. The connector can describe others, but no configuration for a real site is here, and the user must have permission. Learning trusts the site's feedback.
- **Practice scale only.** No load tests, no metrics, no production use.
- **Python 3.14 is required** (`requires-python` in the root `pyproject.toml`).
