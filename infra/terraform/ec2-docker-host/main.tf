provider "aws" {
  region = var.region

  # Credentials come from the default chain (environment, shared profile,
  # SSO or an instance role). They are never passed as Terraform variables.
  default_tags {
    tags = merge(
      {
        Project   = "practice-exam-playwright-scraper"
        ManagedBy = "terraform"
      },
      var.tags,
    )
  }
}

# Latest Amazon Linux 2023 AMI (x86_64), resolved at plan time.
data "aws_ssm_parameter" "al2023_ami" {
  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"
}

# The default VPC keeps this example small; a real deployment would pass its own subnet.
data "aws_vpc" "default" {
  default = true
}

locals {
  ssh_enabled = var.ssh_public_key_path != ""
}

resource "aws_key_pair" "ssh" {
  count = local.ssh_enabled ? 1 : 0

  key_name_prefix = "${var.name}-"
  public_key      = file(var.ssh_public_key_path)
}

data "cloudinit_config" "host" {
  gzip          = false
  base64_encode = false

  part {
    content_type = "text/cloud-config"
    filename     = "cloud.conf"
    content = yamlencode({
      write_files = [
        {
          path    = "/home/ec2-user/docker-compose.yml"
          content = templatefile("${path.module}/cloudinit_config/docker-compose.yml.tftpl", { image = var.image })
        },
        {
          path    = "/home/ec2-user/.env"
          content = "${join("\n", [for k, v in var.container_env : "${k}=${v}"])}\n"
        },
      ]
    })
  }

  part {
    content_type = "text/x-shellscript"
    filename     = "user-data.sh"
    content      = templatefile("${path.module}/cloudinit_config/user-data.sh.tftpl", { compose_version = var.compose_version })
  }
}

resource "aws_security_group" "host" {
  name_prefix = "${var.name}-"
  description = "Closed by default: ingress only from the CIDRs given in variables"
  vpc_id      = data.aws_vpc.default.id

  tags = {
    Name = var.name
  }

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_vpc_security_group_ingress_rule" "http" {
  for_each = toset(var.allowed_http_cidrs)

  security_group_id = aws_security_group.host.id
  description       = "HTTP from ${each.value}"
  cidr_ipv4         = each.value
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
}

resource "aws_vpc_security_group_ingress_rule" "ssh" {
  for_each = toset(var.allowed_ssh_cidr)

  security_group_id = aws_security_group.host.id
  description       = "SSH from ${each.value}"
  cidr_ipv4         = each.value
  ip_protocol       = "tcp"
  from_port         = 22
  to_port           = 22
}

# Outbound HTTPS and DNS only: enough to pull packages and the container image.
resource "aws_vpc_security_group_egress_rule" "https" {
  security_group_id = aws_security_group.host.id
  description       = "HTTPS out"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}

resource "aws_vpc_security_group_egress_rule" "dns_udp" {
  security_group_id = aws_security_group.host.id
  description       = "DNS out"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "udp"
  from_port         = 53
  to_port           = 53
}

resource "aws_instance" "host" {
  ami                    = data.aws_ssm_parameter.al2023_ami.value
  instance_type          = var.instance_type
  key_name               = local.ssh_enabled ? aws_key_pair.ssh[0].key_name : null
  vpc_security_group_ids = [aws_security_group.host.id]
  user_data              = data.cloudinit_config.host.rendered

  # Replace the instance when user data changes instead of silently ignoring it.
  user_data_replace_on_change = true

  metadata_options {
    http_tokens                 = "required" # IMDSv2 only
    http_endpoint               = "enabled"
    http_put_response_hop_limit = 1
  }

  root_block_device {
    volume_type = "gp3"
    volume_size = var.root_volume_size_gb
    encrypted   = true
  }

  tags = {
    Name = var.name
  }
}
