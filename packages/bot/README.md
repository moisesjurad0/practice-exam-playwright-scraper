# exam-bot

A bot that **learns** a practice exam. It takes attempts, reads the site's grade feedback, remembers what it learned in an answer store, and uses it on the next attempt until the score is perfect.

```text
CLI / bot API -> plugins (registry by name) -> LearnExam
                    LearnExam -> PlayAttempt -> ExamSite (port)        -> sample site (Playwright) | simulated site
                                             -> AnsweringPolicy (port)  -> KnowledgeFirst | GuessOnly
                    LearnExam -> AnswerStore (port)                     -> memory | JSON file | Questions API
```

## The learning use case

`LearnExam(site, store, policy, max_attempts=5)` loads the exam's `ExamKnowledge`, then repeats:

1. `PlayAttempt` opens an attempt on the site and answers every question with the policy.
2. `Attempt.grade(feedback)` turns the site's verdicts into `Fact`s and a `Score` (a fully correct question also marks its unchosen options wrong).
3. `ExamKnowledge.learn(facts)` returns only the facts that changed; `AnswerStore.save` stores just those.
4. It stops on a perfect score or at `max_attempts`, and returns a `LearningReport`.

`KnowledgeFirst` uses known-correct options, drops known-wrong ones and guesses among the rest, so every attempt with doubts adds at least one verdict. A second run on a learned exam scores 100% on attempt 1 and stores nothing.

## Layout

| Module | Role |
| --- | --- |
| `domain/` | `Attempt` and `ExamKnowledge` aggregates, `Score`, `Fact`, `ExamQuestion`, `Selection`, `GradedQuestion`, and the answering policies and guessers. No browser, HTTP or framework imports. |
| `application/ports.py` | `ExamSite`, `AttemptSession` and `AnswerStore`: the seams. |
| `application/learn.py` | `PlayAttempt`, `LearnExam`, `LearningReport`. |
| `adapters/` | `configured_site.py` (Playwright, driven by a site file) with `site_config.py` (the validated file), `simulated_site.py` (pure Python), `memory_store.py`, `file_store.py`, `http_store.py` (anti-corruption layer to the Questions API). Adapters never import each other. |
| `plugins.py` | `SITES`, `STORES`, `STRATEGIES`, `GUESSERS` registries, `Settings`, and `learn_exam_from`, the composition root. |
| `testing/contracts.py` | Contract suites: `ExamSiteContract`, `AnswerStoreContract`, `AnsweringPolicyContract`. |
| `api.py` | `GET /ok`, `POST /run/{exam}` with a busy check per exam, and `GET /run/{exam}` for what the last run did (status, one entry per attempt, whether it was mastered). |
| `cli.py` | `exam-bot run` and `exam-bot serve`. |
| `sample_site/`, `sample_server.py`, `sample.py` | The invented sample site (static HTML and JS), its local server, and the connector built for it from `sample_site/site.toml`. |

## Plug points

`ExamSite`, `AnswerStore` and `AnsweringPolicy` are chosen by name:

| Flag | Choices |
| --- | --- |
| `--site` | `simulated`, `sample` |
| `--store` | `memory`, `file` (`--store-path`), `http` (`--api-url`, `QUESTIONS_API_KEY`). Defaults can come from the environment: `EXAM_BOT_STORE`, `EXAM_BOT_API_URL` (a flag wins). This is how the container on the EC2 host is configured. |
| `--strategy` | `learning`, `guess-only` |
| `--guesser` | `first`, `random` (`--seed`) |

To add one: write the adapter, subclass the matching contract suite in `exam_bot.testing.contracts` and make it pass, then add one line to the registry in `plugins.py`. Details: [docs/architecture/plugging.md](../../docs/architecture/plugging.md) and [ADR-0014](../../docs/adr/0014-plugins-by-name-registry.md). Only automate sites whose terms allow it.

## Run it

```bash
uv sync --all-packages
uv run exam-bot run --exam 1 --site simulated                  # no browser: 40% then 100%
uv run exam-bot run --exam 1 --site simulated --strategy guess-only --attempts 2   # no learning
uv run playwright install chromium                              # or set EXAM_BOT_BROWSER_CHANNEL=chrome
uv run exam-bot run --exam 1 --serve-sample                     # real browser, invented sample site
uv run exam-bot run --exam 1 --serve-sample --headed --slow-mo 400   # watch it work
```

To keep the answers in the Questions API: `--store http --api-url http://127.0.0.1:8000` (start it with `uv run uvicorn exam_api.entrypoints.local:app --port 8000`). `exam-bot serve` starts the bot's own HTTP API.

## Tests

```bash
EXAM_BOT_BROWSER_CHANNEL=chrome uv run pytest packages/bot     # browser tests use installed Chrome
uv run pytest packages/bot -m "not browser"                      # no browser needed
uv run lint-imports                                              # dependency rule, 7 contracts
```

CI builds `packages/bot/Dockerfile`, starts it and runs the sample exam inside it. The image is not published.
