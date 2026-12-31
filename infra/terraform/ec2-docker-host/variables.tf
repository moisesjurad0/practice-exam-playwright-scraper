variable "region" {
  description = "AWS region where the host is created."
  type        = string
  default     = "us-east-1"

  validation {
    condition     = can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.region))
    error_message = "region must look like an AWS region name, for example us-east-1."
  }
}

variable "name" {
  description = "Name prefix used for the resources and the Name tag."
  type        = string
  default     = "quiz-bot-host"

  validation {
    condition     = can(regex("^[a-z0-9-]{3,32}$", var.name))
    error_message = "name must be 3-32 characters: lowercase letters, digits and hyphens."
  }
}

variable "instance_type" {
  description = "EC2 instance type. Must be an x86_64 type because the AMI is x86_64."
  type        = string
  default     = "t3a.nano"

  validation {
    condition     = can(regex("^[a-z0-9]+\\.[a-z0-9]+$", var.instance_type))
    error_message = "instance_type must look like t3a.nano."
  }
}

variable "image" {
  description = "Container image reference run by docker compose, for example ghcr.io/example/quiz-bot:1.0.0. Prefer an explicit tag or digest over latest."
  type        = string

  validation {
    condition     = length(var.image) > 0 && !can(regex("\\s", var.image))
    error_message = "image must be a non-empty reference without spaces."
  }
}

variable "container_env" {
  description = "Plain environment variables written to /home/ec2-user/.env. EC2 user data is readable by anyone allowed to describe the instance, so never put secrets here."
  type        = map(string)
  default     = {}
}

variable "compose_version" {
  description = "Docker Compose plugin release downloaded at first boot (pinned, never 'latest')."
  type        = string
  default     = "v2.29.7"

  validation {
    condition     = can(regex("^v[0-9]+\\.[0-9]+\\.[0-9]+$", var.compose_version))
    error_message = "compose_version must look like v2.29.7."
  }
}

variable "allowed_http_cidrs" {
  description = "CIDR blocks allowed to reach port 80. Empty (default) means no HTTP ingress at all."
  type        = list(string)
  default     = []

  validation {
    condition     = alltrue([for c in var.allowed_http_cidrs : can(cidrhost(c, 0))])
    error_message = "Every entry of allowed_http_cidrs must be a valid CIDR block."
  }

  validation {
    condition     = !contains(var.allowed_http_cidrs, "0.0.0.0/0")
    error_message = "0.0.0.0/0 is refused on purpose; list the specific ranges that need access."
  }
}

variable "allowed_ssh_cidr" {
  description = "CIDR blocks allowed to reach port 22. Empty (default) means no SSH ingress at all."
  type        = list(string)
  default     = []

  validation {
    condition     = alltrue([for c in var.allowed_ssh_cidr : can(cidrhost(c, 0))])
    error_message = "Every entry of allowed_ssh_cidr must be a valid CIDR block."
  }

  validation {
    condition     = !contains(var.allowed_ssh_cidr, "0.0.0.0/0")
    error_message = "0.0.0.0/0 is refused on purpose; list the specific ranges that need access."
  }
}

variable "ssh_public_key_path" {
  description = "Optional path to an SSH public key file to import as a key pair. Empty (default) creates no key pair; use SSM Session Manager or EC2 Instance Connect instead."
  type        = string
  default     = ""
}

variable "root_volume_size_gb" {
  description = "Size of the encrypted gp3 root volume in GiB."
  type        = number
  default     = 8

  validation {
    condition     = var.root_volume_size_gb >= 8 && var.root_volume_size_gb <= 100
    error_message = "root_volume_size_gb must be between 8 and 100."
  }
}

variable "tags" {
  description = "Extra tags merged into the default tags of every resource."
  type        = map(string)
  default     = {}
}
