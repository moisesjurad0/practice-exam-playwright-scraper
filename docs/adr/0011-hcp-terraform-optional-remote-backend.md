# 0011. HCP Terraform as an optional remote backend

Status: accepted

## Context

The original host was provisioned from a repository that, since late 2023, pointed at an HCP
Terraform workspace through a `cloud` block (see
[the evidence](../architecture/terraform-provisioning-evidence.md)). ADR-0010 chose no remote
backend in this repository and ADR-0009 keeps CI inert. A reader may still want remote state or
remote plans, and the old setup should be reproducible without being the default.

## Decision

- **No backend by default.** The committed Terraform declares none; state is local and
  `terraform init -backend=false` works with nothing configured.
- **HCP Terraform is opt-in through a file.** `backend.hcp.tf.example` holds an empty
  `terraform { cloud {} }` block. Renaming it to `backend.hcp.tf` enables the backend. The
  organization and workspace come from `TF_CLOUD_ORGANIZATION` and `TF_WORKSPACE`, so no
  organization or workspace name is committed. A committed empty block would force every user onto
  HCP Terraform, which is why the file is an example and not part of the configuration.
- **CI proves both shapes.** The `terraform` job validates with and without the opt-in file. It
  never runs `plan` or `apply`.
- **Optional plan workflow.** `terraform-plan.yml` (manual or on pull requests touching `infra/**`)
  runs `init` and `plan` only, and only when the variable `TF_PLAN_ENABLED` is `true`, the secret
  `TF_API_TOKEN` and the variables `TF_CLOUD_ORGANIZATION` and `TF_WORKSPACE` are set. Otherwise it
  succeeds with a notice and does nothing.
- **Separate manual apply.** `terraform-apply.yml` is `workflow_dispatch` only, needs the same
  configuration and a typed confirmation, and its apply job uses the `production` environment, where
  required reviewers give manual approval.
- **Cloud credentials stay in HCP Terraform.** With remote execution, the AWS credentials and the
  `image` variable live as workspace variables; GitHub holds only the HCP API token.

## Consequences

- Cloning the repository and running Terraform locally behaves exactly as before.
- Turning HCP Terraform on takes three things: the file, two variables, one token. Turning it off
  is deleting the file.
- Free-plan terms and limits change; the documented 500 managed resources and one remote
  concurrent run were read on 2026-12-27 and must be re-checked (the pricing page did not confirm a
  free plan when read). One host is far below that limit.
- The plan and apply workflows have not been run on GitHub from this repository, and no HCP Terraform
  organization was contacted while writing this. They were validated as YAML and the Terraform
  shapes with `terraform validate` on v1.5.6.
- Anyone who enables this accepts a third-party service holding the state, which can contain
  sensitive values.

## Alternatives considered

- **Local backend only:** the default, kept. It is the simplest and has no lock or sharing.
- **S3 backend with DynamoDB locking:** not used. It needs a bucket and a table created before the
  first run, which is more than one host justifies; it can be added as another example file later.
- **GitHub Actions only (apply on push, as the archived workflows did):** not used. Without a
  backend each run starts without state, and applying on every push is the opposite of ADR-0009.
- **HCP Terraform VCS-driven runs:** not used. Connecting the repository in HCP Terraform starts
  runs on push and leaves no trace in the repository, so it cannot be reviewed or kept inert here.
  This design uses the CLI-driven flow, where every run is started by a visible workflow or person.
- **An environment-variables-only setup with a committed empty block:** not used, for the reason
  given under Decision.
- **Not used at all here:** auto-apply on merge, stored AWS keys in GitHub, and any committed
  account id, token or organization name.
