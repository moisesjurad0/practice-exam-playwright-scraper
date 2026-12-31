# Changelog

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [SemVer](https://semver.org/).

## [Unreleased]

### Fixed

- The bot image installs `libatomic1`, which the Playwright driver needs on the slim base image. CI now starts the built image and runs the sample exam inside it.

### Added

- `scripts/record_video.py` records the complete run on the sample exam with Playwright's video recording (both attempts, slowed down, page zoom 2 for 1520 x 1280 sharp frames) and joins it into `master.webm` and `master.mp4`; `scripts/build_gif.py` builds the README GIF from that video and an editable cut list (`docs/showcase/cutlist.toml`), with cards whose numbers come from the recorded run. `BrowserOptions` gained `record_video_dir` (`EXAM_BOT_RECORD_VIDEO_DIR`) and `page_zoom` (`EXAM_BOT_PAGE_ZOOM`); the recording is finished before the browser closes. See `docs/showcase/re-editing-the-gif.md`.
- Configurable site connector: `--site configured --site-config FILE` drives a practice-exam site in a real browser from a validated TOML file (address, selectors, start steps, next and finish buttons, a finish confirmation, how the results page marks each option). Mistakes in the file are reported with the dotted key before any browser starts; a selector that matches nothing is reported with its key, selector and timeout. The file must state `permission_confirmed = true`: the user is responsible for having permission to automate the site (ADR-0016, spec 009, `docs/architecture/configured-site.md`).
- `SiteError`, reported by `exam-bot run` as `error: ...` with exit code 1, also for an exam the site does not have.
- The sample site has an optional `?flow=guided` mode (two start screens and a finish confirmation) used by the tests.
- `GET /run/{exam}` on the bot API: the status of the last run (idle, running, finished, failed), one entry per attempt and whether the exam was mastered. A failure shows no detail.
- `EXAM_BOT_STORE` and `EXAM_BOT_API_URL` give `--store` and `--api-url` their defaults, so a container can be configured by environment; a flag still wins.
- `tests/infra/test_host_wiring.py` keeps the Dockerfile, the compose template, `main.tf` and the examples agreeing.
- `docs/showcase/end-to-end-video.md`: a plan for an end-to-end video (shot list, what must not be visible, prerequisites, cost, destroy and verify) and the gaps that stop the chain today. Documentation only; nothing was run in a cloud.
- `site-configs/` is git-ignored so a configuration for a real site cannot be committed by accident.

### Changed

- The README GIF is now derived from the real recording (1280 px wide, one palette, no staged screenshots) and `scripts/record_demo.py` is removed.
- The compose template now publishes host port 80 to the container's port 8080 (it published 80:80 while the bot listens on 8080). The `container_env` example uses the settings the bot actually reads instead of `QUIZ_API_ENDPOINT`, and the example instance type is `t3a.small`.
- The sample site is now one configuration of the connector (`sample_site/site.toml`); `--site sample` behaves as before. `SampleSiteAdapter` is replaced by `exam_bot.sample.sample_site_adapter`.

## [0.2.0] - 2026-12-27

The bot now learns: it takes attempts, reads the grade feedback and does better on the next one.

### Added

- Learning use case: `LearnExam` repeats `PlayAttempt` until the score is perfect or the attempt limit is reached, and stores only the facts that were new.
- Sample site with graded feedback, plus a pure-Python `SimulatedSite` that needs no browser.
- Tactical DDD domain in the bot: `Attempt` and `ExamKnowledge` aggregates, value objects, the `AttemptGraded` event, and the `KnowledgeFirst` and `GuessOnly` policies (ADR-0012, ADR-0015).
- Plug points `ExamSite`, `AnswerStore` and `AnsweringPolicy`, chosen by name through a registry (`--site`, `--store`, `--strategy`, `--guesser`), with file and in-memory stores and contract suites for each point (ADR-0014).
- Explicit command and query sides in the API, with an import-linter rule (`uv run lint-imports`) enforced by a test that also proves each contract bites (ADR-0013, spec 007).
- Optional HCP Terraform remote backend, with plan and apply workflows that are inert until configured (ADR-0011).
- Architecture notes, specs 003 and 008, traceability from spec rows to tests, and a refreshed reading guide.
- New demo GIF: attempt 1 at 40%, answers stored in the API, attempt 2 at 100%.

### Changed

- The project is renamed `practice-exam-playwright-scraper`.
- `exam-bot run` prints one line per attempt and exits 0 when the exam is mastered.
- ADR-0007 is superseded in part by ADR-0012 (the DDD aggregates row).

### Removed

- The collect-only `CollectExam` use case, the `SiteAdapter` and `QuestionStore` ports and their modules, replaced by the learning use case and the ports above.

## [0.1.0] - 2026-12-27

First public shape of the project, gathered from earlier separate repositories and rewritten.

### Added

- `exam-api`: hexagonal Questions API with separate command and query handlers, DynamoDB and in-memory adapters, Lambda entry point, SAM template (pay-per-request table, no account ids).
- `exam-bot`: `SiteAdapter` and `QuestionStore` ports, `CollectExam` use case, Playwright adapter for an invented sample exam site, HTTP and in-memory stores, CLI and HTTP API with a per-exam busy check.
- End-to-end test: the bot collects the sample exam in a real browser into the API.
- Terraform for an EC2 Docker host that is closed by default, with a locked provider set.
- GitHub Actions CI (lint, types, tests, e2e, Terraform checks, Docker build) and manual, inert deploy workflows.
- ADRs 0001-0010, specs 001-005, reading guide (English and Spanish), demo GIF and its recorder.

### Changed

- Python 3.14, FastAPI and Pydantic v2, current boto3, moto and Playwright, all pinned by `uv.lock`; one `pyproject.toml` per package in a uv workspace.
- Scans follow DynamoDB pagination instead of returning only the first page.
- CORS is closed by default and configured with `CORS_ORIGINS`.

### Fixed

- `search/query_eq` with only the key fields no longer fails.
- Starting a second exam while another runs no longer returns HTTP 500.

### Removed

- Generated API client, unused dependencies (numpy, simplejson, requests), commented-out code, access keys in Terraform variables, wide-open security group defaults.
