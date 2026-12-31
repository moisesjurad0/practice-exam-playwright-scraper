# 0009. CI only, with manual and inert deploys

Status: accepted

## Context

The repository is a showcase. It must prove on every change that the code is sound, but it must
not own an AWS account, hold credentials or spend money on its own. A deploy workflow that works
only after someone configures a cloud account should still be visible and reviewable.

## Decision

- **CI never deploys.** `ci.yml` runs on pushes to `main` and on pull requests with
  `contents: read`, uses no secrets and has a concurrency group. It lints, tests, runs the
  end-to-end test, validates the Terraform (`fmt`, `init -backend=false`, `validate`) and builds
  the bot image without pushing it.
- **Deploys are manual.** `deploy-api.yml` and `publish-bot-image.yml` start only from
  `workflow_dispatch`.
- **Cloud access is OIDC, not keys.** The deploy workflow asks `aws-actions/configure-aws-credentials`
  to assume the role named by the repository variable `AWS_DEPLOY_ROLE_ARN`. No ARN, account id or
  key is written in the repository.
- **Inert until configured.** The first step of each manual job checks its repository variable
  (`AWS_DEPLOY_ROLE_ARN`, `DOCKER_IMAGE`). If it is empty the job prints "not configured: nothing
  deployed" and exits successfully, and every later step is conditional on it.
- Inputs reach shell steps through `env:`, never interpolated into the script text.

## Consequences

- A fork or a fresh clone runs CI with no setup, and clicking "Run workflow" on a deploy does
  nothing harmful.
- Turning a deploy on is two explicit acts: create the IAM role and set the variable.
- The deploy path is reviewed but never exercised from this repository, so it can rot unnoticed;
  the CI checks cover the code and the Terraform, not the deploy steps themselves.

## Alternatives considered

- **Auto-deploy on push to `main`:** not used. It makes every merge a production change and needs
  live credentials in a showcase repo.
- **Long-lived access keys as secrets:** not used. They leak and never expire; OIDC gives
  short-lived credentials bound to the repository.
- **Self-hosted runners:** not used. They add a machine to run and secure for no benefit here.
