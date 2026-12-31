terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
    cloudinit = {
      source  = "hashicorp/cloudinit"
      version = "~> 2.3"
    }
  }

  # No remote backend on purpose: state stays local (see ADR-0010). HCP Terraform is an
  # opt-in through backend.hcp.tf.example (see ADR-0011).
}
