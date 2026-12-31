# 0010. Terraform host: defaults closed

Status: accepted

## Context

`infra/terraform/ec2-docker-host` was a rough example: SSH, HTTP and HTTPS open to the world,
access keys passed as variables, a pinned AMI id and a security-group attachment resource. It
should be safe to read, copy and validate, even though nobody applies it from this repository.

## Decision

- **Closed by default.** There is no ingress unless `allowed_http_cidrs` or `allowed_ssh_cidr`
  lists a range; both default to an empty list and refuse `0.0.0.0/0`. Egress is limited to HTTPS
  and DNS. The instance uses `vpc_security_group_ids`.
- **No SSH key by default.** `ssh_public_key_path` is optional; without it, no key pair exists.
- **Latest AMI through SSM.** A `data "aws_ssm_parameter"` resolves the current Amazon Linux 2023
  image instead of a pinned id that ages.
- **Hardened instance.** IMDSv2 required, encrypted gp3 root volume, default tags.
- **Credentials from the default chain.** No access keys as variables.
- **Pinned toolchain.** `versions.tf` fixes `required_version` and provider major versions
  (`aws ~> 6.0`, `cloudinit ~> 2.3`); `.terraform.lock.hcl` is committed.
- **No remote backend in the repository.** State is local; whoever applies chooses where it lives.
- **Never applied from CI.** CI only runs `fmt`, `init -backend=false` and `validate`.

## Consequences

- Nothing is reachable after an apply until the operator opens a range on purpose.
- The AMI can change between plans; `user_data_replace_on_change` makes changes to boot
  configuration replace the instance instead of being ignored.
- Cloud-init user data is not a secret store, so `container_env` is for plain settings only.

## Alternatives considered

- **A Terraform Cloud workspace:** not used. It ties the example to an account and a remote
  service that a reader cannot reach.
- **A modules-registry abstraction (VPC or EC2 modules):** not used. Four resources are clearer
  written out than hidden behind a module.
- **Kubernetes or ECS:** not used. One container on one host is the point of this example, and a
  cluster would dwarf it.
