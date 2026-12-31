# 0002. One repository, a uv workspace, one `pyproject.toml` per part

Status: accepted

## Context

The project used to live in several repositories (API, bot, Terraform, a container recipe),
each with its own pins and its own copy of the shared contract (the shape of a stored answer).
They drifted: different Python versions, old pinned dependencies, no single way to run all tests.

## Decision

- One repository. A root `pyproject.toml` declares a **uv workspace** over `packages/*` and holds
  the shared tool configuration (ruff, mypy, pytest) and the development dependencies.
- `packages/api` (`exam-api`) and `packages/bot` (`exam-bot`) each have their own
  `pyproject.toml`, so each can be built, installed and deployed alone (the Lambda bundle only
  needs `exam-api`; the Docker image only needs `exam-bot`).
- One `uv.lock` pins every dependency for the whole workspace. CI installs with `--locked`.
- Python 3.14, declared in `.python-version` and in `requires-python`.
- Terraform lives under `infra/`, not in a Python package.

## Consequences

- One command installs and tests everything (`uv sync --all-packages`, `uv run pytest`).
- The two packages share a wire contract but not code: the bot builds the JSON the API accepts
  and the end-to-end test is what keeps them in step.
- `--import-mode=importlib` is set so both packages can have tests with the same file name.

## Alternatives considered

- **Several repositories**: what it was before; rejected for the drift described above.
- **One package with two entry points**: rejected, the Lambda bundle would carry Playwright.
- **pip + requirements files**: no lock with hashes of the whole graph and no workspace; the
  Lambda `requirements-lambda.txt` is exported from the lock instead.
- **Poetry or Hatch workspaces**: fine tools; uv was chosen for speed and one lock.
