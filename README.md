# practice-exam-playwright-scraper

[Español](README.es.md)

![python 3.14](https://img.shields.io/badge/python-3.14-blue)
![license MIT](https://img.shields.io/badge/license-MIT-green)
![ruff](https://img.shields.io/badge/lint-ruff-261230)
![mypy strict](https://img.shields.io/badge/types-mypy%20strict-2a6db2)
![tests 447 passed](https://img.shields.io/badge/tests-447%20passed-brightgreen)

A bot that **learns** a practice exam. It takes an attempt, reads the grade feedback, remembers what it learned in a small HTTP API, and uses that on the next attempt until the score is perfect. Python 3.14, tactical DDD, hexagonal architecture, explicit CQRS in the API, Playwright, FastAPI, AWS Lambda and DynamoDB (through SAM), Terraform, GitHub Actions.

![A bot takes a practice exam in a real browser, scores 40%, stores what the feedback taught it in an API, then scores 100% on attempt 2](docs/media/demo.gif)

*Attempt 1: 40%. The answers it learned are stored in the API. Attempt 2: 100%. Derived from one uncut Playwright recording of an invented sample exam; [how to re-edit it](docs/showcase/re-editing-the-gif.md).*

## How it learns

- **Guess.** With nothing known about a question, the answering policy picks with a `Guesser` (first option, or seeded random).
- **Read the grade.** The site grades the finished attempt and gives a verdict per chosen option.
- **Turn feedback into facts.** Each verdict becomes a `Fact` (this option is correct or wrong). A fully correct question also tells the bot that every option it did not choose is wrong.
- **Store only what is new.** `ExamKnowledge.learn` returns just the facts that changed, so saving is idempotent: running a learned exam again stores nothing.
- **Use it next time.** `KnowledgeFirst` picks known-correct options, eliminates known-wrong ones and guesses only among the rest. Repeat until the score is perfect or the attempt limit (`--attempts`, default 5) is reached. Every attempt with doubts adds at least one verdict, so it terminates.

```text
$ uv run exam-bot run --exam 1 --site simulated
attempt 1: 2/5 (40%) · 8 new answers stored
attempt 2: 5/5 (100%) · 6 new answers stored
mastered exam 1 in 2 attempts
```

## What is here

| Part | What it is | Where |
| --- | --- | --- |
| **Bot** | The learning use case (`LearnExam` over `PlayAttempt`), a tactical-DDD domain, three plug points and a registry that picks adapters by name. | [`packages/bot`](packages/bot) |
| **Questions API** | FastAPI with explicit write and read sides. Stores to DynamoDB or to memory. Runs on AWS Lambda (Mangum) or locally. | [`packages/api`](packages/api) |
| **Sample site** | An invented exam site that grades an attempt and shows feedback, served locally. A pure-Python simulated site needs no browser. | [`packages/bot/src/exam_bot/sample_site`](packages/bot/src/exam_bot/sample_site) |
| **Tests** | Unit, contract suites for each plug point, the dependency rule, and end-to-end tests with a real browser. | [`packages/*/tests`](packages), [`tests`](tests) |
| **Infrastructure** | Terraform for one EC2 Docker host, closed by default; SAM template for the API. | [`infra`](infra), [`packages/api/template.yaml`](packages/api/template.yaml) |
| **Pipelines** | CI (lint, types, tests, Terraform checks, Docker build and run); optional HCP Terraform plan; manual, inert deploys. | [`.github/workflows`](.github/workflows) |
| **Decisions** | 16 ADRs, 9 specs with traceability, and the architecture notes. | [`docs/adr`](docs/adr), [`docs/specs`](docs/specs), [`docs/architecture`](docs/architecture) |

New here? Read the [reading guide](docs/reading-guide/README.md): ten minutes, one request traced end to end, likely questions with short honest answers.

## Architecture

Two bounded contexts that never import each other's code. They meet over HTTP.

```mermaid
flowchart LR
    subgraph bot["Bot context (packages/bot)"]
        CLI["CLI / bot API"] --> REG["plugins.py<br/>registry by name"]
        REG --> UC["LearnExam"]
        UC --> PA["PlayAttempt"]
        PA --> SITE(["ExamSite (port)"])
        PA --> POL(["AnsweringPolicy (port)"])
        UC --> STORE(["AnswerStore (port)"])
        UC --> DOM["domain: Attempt, ExamKnowledge, Fact"]
        SITE --> SS["ConfiguredSiteAdapter<br/>Playwright + a site file"]
        SITE -.-> SIM["SimulatedSite"]
        STORE --> HS["HttpAnswerStore<br/>anti-corruption layer"]
        STORE -.-> MF["memory / file stores"]
    end
    SS -- drives --> EXAM[("invented sample<br/>exam site")]
    HS -- "POST /search/contains, PUT /batch" --> HTTP
    subgraph api["Questions API context (packages/api)"]
        HTTP["HTTP adapter<br/>FastAPI"] --> CMD["write side<br/>command handlers"]
        HTTP --> QRY["read side<br/>query handlers"]
        CMD --> W(["AnswerWriter (port)"])
        QRY --> R(["AnswerReader (port)"])
        W --> DDB[("DynamoDB")]
        R --> DDB
        W -.-> MEM[("in-memory store")]
        R -.-> MEM
    end
```

Rounded boxes are ports. The plug points are `ExamSite`, `AnswerStore` and `AnsweringPolicy`. Dashed lines are adapters used for local runs and tests. See the [context map](docs/architecture/context-map.md) and the [architecture overview](docs/architecture/README.md).

## Plug it

The site, the store and the strategy are chosen by name, from the command line or in code (`exam_bot.plugins`):

| Flag | Choices | Default |
| --- | --- | --- |
| `--site` | `simulated` (pure Python, no browser), `sample` (real browser on the invented sample site, needs `--site-url` or `--serve-sample`), `configured` (real browser on a site described by a TOML file, needs `--site-config`) | `sample` |
| `--store` | `memory`, `file` (`--store-path`), `http` (`--api-url`) | `memory` |
| `--strategy` | `learning`, `guess-only` (the bot without learning) | `learning` |
| `--guesser` | `first`, `random` (`--seed`) | `first` |

To add an adapter: write it, make it pass the matching contract suite in `exam_bot.testing.contracts`, add one line to the registry. How, step by step: [docs/architecture/plugging.md](docs/architecture/plugging.md).

A site that has the usual shape of a practice exam needs no adapter at all: `--site configured` drives it from a TOML file (addresses, selectors, start and finish steps, how the results page marks each option). The sample site is itself one such file. The keys are in [docs/architecture/configured-site.md](docs/architecture/configured-site.md) ([ADR-0016](docs/adr/0016-configurable-site-connector.md)). **You are responsible for having permission to automate any site you describe**; this repository ships no configuration for any real site.

## Try it

Needs [uv](https://docs.astral.sh/uv/). The first three commands need no browser.

```bash
uv sync --all-packages

# learn the simulated exam: 40% then 100%
uv run exam-bot run --exam 1 --site simulated

# the same without learning: it stays at 40% and never stores anything new
uv run exam-bot run --exam 1 --site simulated --strategy guess-only --attempts 2

# keep what it learned in a file between runs
uv run exam-bot run --exam 1 --site simulated --store file --store-path knowledge.json

# a real browser against the invented sample site (needs Chrome, or `uv run playwright install chromium`)
EXAM_BOT_BROWSER_CHANNEL=chrome uv run exam-bot run --exam 1 --serve-sample

# the same site, but described by a file (the connector reads addresses and selectors from it)
EXAM_BOT_BROWSER_CHANNEL=chrome uv run exam-bot run --exam 1 --serve-sample \
  --site configured --site-config packages/bot/src/exam_bot/sample_site/site.toml

# store the answers in a locally running API
uv run uvicorn exam_api.entrypoints.local:app --port 8000          # terminal 1
uv run exam-bot run --exam 1 --site simulated --store http --api-url http://127.0.0.1:8000   # terminal 2
curl http://127.0.0.1:8000/api/v1/questions/                        # the stored answer key
```

## Standards, and where to see them

| Practice | How it is applied here | Look at |
| --- | --- | --- |
| **DDD (tactical)** | Only where the domain holds invariants: `Attempt` and `ExamKnowledge` aggregates, value objects, a domain event, policies. Not applied to the API's plain records. | [tactical-ddd](docs/architecture/tactical-ddd.md), [ADR-0012](docs/adr/0012-tactical-ddd-where-the-learning-domain-holds-invariants.md) |
| **CQRS** | The API has explicit write and read sides with their own ports, and a test that they never import each other. | [ADR-0013](docs/adr/0013-explicit-command-and-query-sides-in-the-api.md), [`packages/api/src/exam_api/application`](packages/api/src/exam_api/application) |
| **Hexagonal** | Domain and application import no browser, HTTP or web framework; adapters implement ports. | [ADR-0001](docs/adr/0001-hexagonal-architecture.md), [ADR-0005](docs/adr/0005-site-adapter-port-in-the-bot.md) |
| **SDD** | One spec per feature in Given/When/Then, each row tied to a test. | [`docs/specs`](docs/specs), [traceability](docs/architecture/traceability.md) |
| **ADR** | Decisions with their cost, including patterns deliberately not used. | [`docs/adr`](docs/adr) |
| **TDD** | Behaviour changes were written test-first; contract suites make a new adapter prove itself. | [`packages/bot/src/exam_bot/testing`](packages/bot/src/exam_bot/testing), [spec 008](docs/specs/008-plug-points.md) |

## Quality gates

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy packages/api/src packages/api/tests packages/bot/src packages/bot/tests tests scripts/showcase_video
uv run lint-imports                                              # the dependency rule: 7 contracts
EXAM_BOT_BROWSER_CHANNEL=chrome uv run pytest packages tests -q  # 447 passed, about 5 minutes
uv run pytest packages tests -q -m "not browser"                 # 402 passed, 45 deselected, no browser
```

447 tests: 148 for the API (the same HTTP contract suite runs against the memory adapter and against DynamoDB through `moto`), 228 for the bot, 9 architecture, 13 end to end, 8 host wiring, 41 for the showcase scripts. The dependency rule is enforced by a test (`tests/architecture`) that also proves the rule bites: it adds one forbidden import to a scratch package and expects the build to fail. Dependencies are pinned in `uv.lock`.

## Honest limits

- This is a practice project. It is **not deployed** and has no production scale or traffic.
- The API has **no authentication**. The bot can send an `x-api-key` header; the API ignores it. Do not expose it.
- DynamoDB searches are scans: fine for a small table, wrong for a large one.
- CI runs on GitHub Actions and also builds the bot image, starts it and runs the sample exam inside it. The image is **not published**, and the manual deploy, publish and Terraform workflows **have not run**. Terraform was validated (`fmt`, `validate`), never applied.
- The only real-browser site shipped is an **invented sample site**. Another site is a configuration file for `--site configured` (or its own adapter), and only sites whose terms allow automated access should get one: you are responsible for having permission, and no configuration for a real site is part of this repository. The connector has no login, CAPTCHA, proxy or stealth features, on purpose.
- Learning assumes the site's feedback is truthful and that a question's text identifies it.

## Terraform

A plan for a 60 to 90 second end-to-end video (commit, HCP Terraform, AWS, the bot learning, destroy), with the gaps that stop that chain today and a cost estimate: [docs/showcase/end-to-end-video.md](docs/showcase/end-to-end-video.md). Nothing in it has been run in a cloud.

The remote backend is optional ([HCP Terraform](docs/adr/0011-hcp-terraform-optional-remote-backend.md)): state is local by default. The plan workflow runs only when its variables and token are configured, and `apply` is manual. See the [infra README](infra/terraform/ec2-docker-host/README.md).

## Repository layout

```text
packages/api/     exam-api: domain, application (write, read), adapters, entrypoints
packages/bot/     exam-bot: domain, application, adapters, plugins, testing contracts, CLI, sample site
tests/            architecture (dependency rule), e2e (bot + API)
infra/terraform/  EC2 Docker host
docs/             adr, specs, architecture, reading-guide, media
scripts/          record_video.py (uncut run -> video), build_gif.py (video + cut list -> GIF)
```

## License

[MIT](LICENSE). Changes are listed in the [CHANGELOG](CHANGELOG.md).
