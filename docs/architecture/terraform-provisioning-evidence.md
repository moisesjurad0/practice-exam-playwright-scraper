# How was the original EC2 host provisioned? Evidence

Question: was the EC2 instance created with HCP Terraform (formerly Terraform Cloud) or with
GitHub Actions on commits? Checked on 2026-12-27 against the original Terraform repository
(read-only, `git -C <repo>`; values of keys, tokens and personal data are not reproduced).

## What the source repository contains

| Fact | Command | Key output |
|---|---|---|
| `main.tf` has a `cloud` block | `sed -n 1,9p main.tf` | `terraform { cloud { organization = "moisesjurad0"` / `workspaces { name = "scraper-quiz01-BOT-API" } } }` |
| It was added late | `git log -G'cloud\s*\{' -- main.tf` | one commit only: `f637f2d 2023-11-21 switch AMI to reduce cost` (it adds the block and also swaps the AMI/instance type for a cheaper one) |
| `versions.tf` pins no backend | `cat versions.tf` | only `required_providers { aws = "~> 3.0" }`; no `cloud`, no `backend` |
| Workflows existed earlier | `git log --name-status -- '.github/workflows/*' '_archived_.github/*'` | added in `9e710e0 2023-09-04 workspaces`; edited on 2023-09-04 and 2023-09-07; renamed to `_archived_.github/` in `e769e8f 2023-11-21 archived github actions workflows` |
| Workflows ran Terraform on push | `git show 33c3871:.github/workflows/terraform-apply.yml` | `on: push: branches: [main]`; steps `terraform init`, `terraform plan -no-color`, `terraform apply -auto-approve` |
| Workflows had no cloud credentials | `grep 'secrets\.\|TF_'` over every version | only `TF_VAR_some_variable: ${{ secrets.SOME_VARIABLE }}` (first apply version and the destroy workflow); no AWS key, no `TF_API_TOKEN`, no `cli_config_credentials_token` |
| Provider credentials were Terraform variables | `grep -E '^variable' variables.tf`, provider block in `main.tf` | variable names: `access_key`, `secret_access_key`, `ssh_file`, `container_env`, `example_variable` |
| Local variables file | `sed -E 's/=.*/= <redacted>/' terraform.tfvars` | names only: `aws_access_key`, `aws_secret_key`, `aws_region` (git-ignored through `*.tfvars`) |
| README is a manual runbook | `README.md` | create a key pair, get AWS keys, "write the access_key and secret_key", `terraform apply`, `terraform output public_ip`, then `ssh -i ... ec2-user@<ip>`; it never mentions GitHub Actions or HCP Terraform |
| `t1/`, `t2/` | `grep -nE 'backend\|cloud\|organization' t1 t2` | no backend, no `cloud` block (side experiments) |
| Branch `dev` | `git show origin/dev:main.tf` | also carries the `cloud` block |
| History starts | `git log --reverse` | `35c5cef 2023-09-04 Initial commit` |

## Timeline

| Date | Event |
|---|---|
| 2023-09-04 | repository created; apply and destroy workflows added; Docker on the host works |
| 2023-09-06/07 | `working`: EC2 plus Docker through cloud-init; apply workflow edited |
| 2023-10-08 | `stable`: host with a compose file |
| 2023-11-21 | `cloud` block added; workflows archived the same day; cheaper instance type |

## Conclusion

Proven:

- From 2023-11-21 the configuration is wired to an HCP Terraform workspace through a `cloud` block
  (organization `moisesjurad0`, workspace `scraper-quiz01-BOT-API`). From then on, state and runs
  belong to HCP Terraform, not to GitHub Actions.
- The GitHub Actions workflows were archived in the same period, so they were not the mechanism
  after that date.
- Before the `cloud` block, the workflows declared no backend and no cloud credentials in the
  repository, so by themselves they could not keep durable state across runs.

Inferred (no trace in the repository):

- Whether HCP Terraform runs were triggered by a VCS connection (a push starts a run in the
  workspace) or by `terraform apply` typed locally after `terraform login`. A VCS-driven run leaves
  no file in the repository, and the README describes a manual local flow. Both are consistent with
  the files.
- Whether the earlier (September to November 2023) instance was created by the workflows or by a
  local apply. The README flow is more likely, but this is not proven.
- Where the AWS credentials lived in HCP Terraform (workspace variables are the usual place); the
  repository does not show it.

Not verifiable from the files: the HCP Terraform run history, the workspace's VCS settings and
which account owned the instance. They exist only in the HCP Terraform UI.

## What this repository does about it

Nothing from the old repository is reused as configuration. Here HCP Terraform is an optional
remote backend and nothing runs by default: see
[ADR-0011](../adr/0011-hcp-terraform-optional-remote-backend.md) and
[spec 006](../specs/006-terraform-provisioning.md).

## HCP Terraform wording checked

Checked 2026-12-27. Only text actually read is quoted; the rest is marked unverified.

- Naming: the current docs say "HCP Terraform"
  ([cloud block settings](https://developer.hashicorp.com/terraform/cli/cloud/settings):
  "Specifies the name of an HCP Terraform organization to connect to."). The pricing page shows
  "IBM HCP Terraform". That "Terraform Cloud" is the former name is not stated on the pages read.
- `cloud` block, `TF_CLOUD_ORGANIZATION`, `TF_WORKSPACE`
  ([terraform block reference](https://developer.hashicorp.com/terraform/language/block/terraform)):
  "Terraform reads this variable when `organization` is omitted from the `cloud` block"; "HCP
  Terraform will not create a new workspace from this variable; the workspace must exist in the
  specified organization"; and when configuring only through environment variables "you must still
  add an empty `cloud` block in your configuration file."
- Free plan ([subscription plans](https://developer.hashicorp.com/terraform/cloud-docs/overview)):
  "Free organizations are limited to 500 managed resources." The comparison table lists concurrent
  runs for Free as "1 remote, 1 agent".
- The [pricing page](https://www.hashicorp.com/products/terraform/pricing), as read, did not
  describe a free plan: it listed Essentials, Standard and Premium "starting at" per-resource
  monthly prices and a "$500 HCP trial credit". Whether the free tier is still offered there is not
  verified from that page. Other limits (users, runs per month) were not found and are not stated.
  Re-check before depending on any of this.

## Resumen en español

- El repositorio original tiene un bloque `cloud` (organización `moisesjurad0`, workspace `scraper-quiz01-BOT-API`) desde el 2023-11-21.
- Los workflows de GitHub Actions se archivaron ese mismo día; antes no declaraban credenciales de nube ni backend.
- Está probado que, desde esa fecha, el estado y las ejecuciones son de HCP Terraform (antes Terraform Cloud), no de Actions.
- Es una inferencia si los runs se lanzaron por conexión VCS o con `terraform apply` local: ninguno deja rastro en el repositorio.
- Aquí HCP Terraform es solo un backend remoto opcional (archivo `.example` y variables de entorno); por defecto el estado es local.
- La documentación indica un límite de 500 recursos para el plan gratuito; la página de precios no lo confirma, revísalo antes de depender de él.
