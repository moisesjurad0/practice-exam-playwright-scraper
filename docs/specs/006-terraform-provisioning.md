# Spec 006: Terraform provisioning and the optional HCP Terraform backend

What the Terraform example and its workflows do by default and when opted in. Validated locally
with Terraform v1.5.6 (`fmt -check`, `init -backend=false`, `validate`) and a YAML parse of the
workflows; the workflows and any remote run have not been executed. See
[ADR-0011](../adr/0011-hcp-terraform-optional-remote-backend.md).

| # | Behaviour | Where |
|---|---|---|
| 1 | **Given** a fresh clone **When** `terraform init -backend=false` and `validate` run **Then** they pass and no backend is configured | `ci.yml` `terraform` job |
| 2 | **Given** `backend.hcp.tf.example` copied to `backend.hcp.tf` **When** `init -backend=false` and `validate` run **Then** they pass | `ci.yml` `terraform` job |
| 3 | **Given** `backend.hcp.tf` is present and `TF_CLOUD_ORGANIZATION` or `TF_WORKSPACE` is missing **When** `terraform init` runs **Then** it fails instead of picking a default | `backend.hcp.tf.example` |
| 4 | **Given** no `backend.hcp.tf` **When** you run `terraform init` **Then** state stays local | `versions.tf` |
| 5 | **Given** the repository files **Then** they contain no organization name, workspace name, account id or token | review |
| 6 | **Given** a pull request touching `infra/**` or a manual run **When** `TF_PLAN_ENABLED` is not `true` **Then** `terraform-plan.yml` prints "not configured" and succeeds with every other step skipped | `guard` step |
| 7 | **Given** `TF_API_TOKEN` or the organization or workspace variable is empty **When** the plan workflow runs **Then** it is the same green no-op | `guard` step |
| 8 | **Given** everything is configured **When** the plan workflow runs **Then** it enables the backend file, runs `init` and `plan`, and never `apply` | `plan` job |
| 9 | **Given** a push or a pull request **Then** `terraform-apply.yml` does not start | trigger is only `workflow_dispatch` |
| 10 | **Given** a manual apply that is not configured or whose confirmation is not `apply` **Then** the `guard` job succeeds with a notice and the `apply` job is skipped, so no approval is requested | `guard` job, `needs` condition |
| 11 | **Given** a configured and confirmed apply **When** the `apply` job is reached **Then** it waits for approval of the `production` environment before `terraform apply` | `environment: production` |
| 12 | **Given** any of these workflows **Then** the token has only `contents: read` and no AWS key is stored in GitHub | `permissions`, review |
| 13 | **Given** the Dockerfile and the compose template **Then** the bot listens on the port the Dockerfile exposes, on every interface, and the host publishes port 80 to it | `tests/infra/test_host_wiring.py` (checked by tests, nothing is run) |
| 14 | **Given** `main.tf` and the compose template **Then** the security group can open the published port, and compose reads the file cloud-init writes | `tests/infra/test_host_wiring.py` |
| 15 | **Given** the `.env` example and the `container_env` example **Then** they name only settings the bot's CLI reads | `tests/infra/test_host_wiring.py` |

## Not done

CI never plans or applies. Nothing here contacts HCP Terraform or AWS unless a maintainer
configures the variables, the secret and the `production` environment.
