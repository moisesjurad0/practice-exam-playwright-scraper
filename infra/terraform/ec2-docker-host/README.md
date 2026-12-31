# EC2 Docker host (Terraform)

A small, closed-by-default example of running the bot container on one EC2 instance. It is **never applied from this repository's CI**: CI only runs `terraform fmt -check`, `init -backend=false` and `validate` (see ADR-0009, ADR-0010 and ADR-0011).

## What it creates

- One EC2 instance on the latest Amazon Linux 2023 AMI (x86_64), resolved through the public SSM parameter at plan time.
- One security group with **no ingress** unless you list CIDR blocks; egress is limited to HTTPS and DNS.
- Optionally, an imported SSH key pair (only when `ssh_public_key_path` is set).
- Instance hardening: IMDSv2 required, encrypted gp3 root volume, default tags on everything.
- At first boot, cloud-init installs Docker, downloads a pinned Docker Compose plugin, writes `docker-compose.yml` and `.env`, and runs `docker compose up -d` with the image you pass in `image`.

It uses the account's default VPC to stay small. State is local by default; an optional HCP Terraform backend is described below.

```mermaid
flowchart LR
    TF["terraform apply (you, locally)"] --> EC2["EC2 instance"]
    TF --> SG["security group (closed by default)"]
    EC2 --> CI["cloud-init: Docker, compose plugin,<br/>docker compose up -d"]
    CI --> C["bot container (host :80 to container :8080)"]
```

## Variables

| Variable | Default | Notes |
|---|---|---|
| `image` | required | Container image reference, e.g. `ghcr.io/example/quiz-bot:0.1.0`. |
| `region` | `us-east-1` | Validated as an AWS region name. |
| `name` | `quiz-bot-host` | Name prefix and `Name` tag. |
| `instance_type` | `t3a.nano` | Must be x86_64. The container runs Chromium: 0.5 GiB is probably too small (an expectation, not a measurement); the example uses `t3a.small`. |
| `allowed_http_cidrs` | `[]` | Port 80 ingress; `0.0.0.0/0` is refused. |
| `allowed_ssh_cidr` | `[]` | Port 22 ingress; `0.0.0.0/0` is refused. |
| `ssh_public_key_path` | `""` | Empty means no key pair. |
| `container_env` | `{}` | Plain env vars written to `.env`. Not a secret store. The bot reads `EXAM_BOT_STORE` and `EXAM_BOT_API_URL` (where it keeps what it learns); see `terraform.tfvars.example`. |
| `compose_version` | `v2.29.7` | Pinned Compose plugin release. |
| `root_volume_size_gb` | `8` | 8 to 100. |
| `tags` | `{}` | Merged into the default tags. |

Copy `terraform.tfvars.example` to `terraform.tfvars` (git-ignored) and adjust. Credentials come from the default AWS credential chain (environment, profile or SSO); they are never Terraform variables.

## Running it yourself

```bash
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

Run this from your own machine with your own credentials. Review the plan first.

## Optional: HCP Terraform as the remote backend

HCP Terraform (formerly Terraform Cloud) is **off by default**: no backend is committed. To opt in:

1. Copy `backend.hcp.tf.example` to `backend.hcp.tf` (it holds an empty `cloud {}` block; the
   organization and workspace are not written in any file).
2. Create the workspace in HCP Terraform first (the `TF_WORKSPACE` variable does not create it) and
   put the AWS credentials and the `image` variable there as workspace variables.
3. Export `TF_CLOUD_ORGANIZATION` and `TF_WORKSPACE`, run `terraform login`, then `terraform init`.

To turn it off, delete `backend.hcp.tf`. CI validates the configuration both ways with
`init -backend=false`.

The optional workflows `terraform-plan.yml` (plan only) and `terraform-apply.yml` (manual, behind
the `production` environment) do nothing unless the repository variables `TF_PLAN_ENABLED`
(`true`), `TF_CLOUD_ORGANIZATION` and `TF_WORKSPACE` and the secret `TF_API_TOKEN` are set. See
[ADR-0011](../../../docs/adr/0011-hcp-terraform-optional-remote-backend.md),
[spec 006](../../../docs/specs/006-terraform-provisioning.md) and the
[evidence](../../../docs/architecture/terraform-provisioning-evidence.md). Free-plan limits change:
check HashiCorp's current plan page before relying on them.

## Cost caveat

This creates billable resources (an instance, a volume and a public IPv4 address) for as long as it exists. Check the current AWS pricing for your region and instance type before applying, and destroy it when you are done.

## Destroy

```bash
terraform destroy
```

## Validated here

`terraform fmt -check -recursive`, `terraform init -backend=false` and `terraform validate`, also with the optional `backend.hcp.tf` in place. It has not been planned or applied from this repository.
