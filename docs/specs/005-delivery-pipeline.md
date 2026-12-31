# Spec 005: delivery pipeline

What the GitHub Actions workflows check and what they do and do not do. The workflows have not
been run on GitHub from this repository's history; the Terraform steps were run locally.

## CI (`ci.yml`)

| # | Behaviour | Where |
|---|---|---|
| 1 | **Given** a push to `main` or a pull request **When** CI starts **Then** `lint`, `test`, `e2e`, `terraform` and `docker` jobs run | `ci.yml` triggers |
| 2 | **Given** a newer run for the same ref **When** it starts **Then** the older run is cancelled | `concurrency` |
| 3 | **Given** any CI job **Then** the token has only `contents: read` and no secret is read | `permissions` |
| 4 | **Given** code that fails `ruff check`, `ruff format --check` or `mypy` **When** `lint` runs **Then** the job fails | `lint` |
| 5 | **Given** a failing test under `packages` **When** `test` runs **Then** the job fails | `test` |
| 6 | **Given** a broken page flow **When** `e2e` runs with Chromium **Then** the job fails | `e2e` |
| 7 | **Given** unformatted or invalid Terraform **When** `terraform` runs `fmt -check`, `init -backend=false` and `validate` **Then** the job fails | `terraform` |
| 8 | **Given** a bot `Dockerfile` that does not build **When** `docker` runs **Then** the job fails, and a good build is never pushed (`push: false`) | `docker` |

## Manual deploy (`deploy-api.yml`)

| # | Behaviour | Where |
|---|---|---|
| 9 | **Given** a push or a pull request **Then** the deploy workflow does not start | trigger is only `workflow_dispatch` |
| 10 | **Given** a manual run and an empty `AWS_DEPLOY_ROLE_ARN` **Then** the guard prints "not configured: nothing deployed", every later step is skipped and the job succeeds | `guard` step |
| 11 | **Given** a manual run and a configured role **Then** it assumes the role through OIDC (no stored keys), assembles the code directory, runs `sam build` and `sam deploy --no-confirm-changeset` for the input stack and region | later steps |
| 12 | **Given** the repository files **Then** they contain no account id, key or ARN | review |

## Manual image publish (`publish-bot-image.yml`)

| # | Behaviour | Where |
|---|---|---|
| 13 | **Given** a manual run and an empty `DOCKER_IMAGE` **Then** nothing is built or pushed and the job succeeds | `guard` step |
| 14 | **Given** a manual run and `DOCKER_IMAGE` set **Then** the image is pushed to `ghcr.io` with the built-in `GITHUB_TOKEN` | later steps |

## Not done

CI never deploys, never applies Terraform and never publishes an image.
