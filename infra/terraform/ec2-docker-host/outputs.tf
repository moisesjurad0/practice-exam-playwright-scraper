output "instance_id" {
  description = "ID of the EC2 instance."
  value       = aws_instance.host.id
}

output "public_ip" {
  description = "Public IPv4 address of the instance (empty if the subnet does not assign one)."
  value       = aws_instance.host.public_ip
}

output "security_group_id" {
  description = "ID of the security group attached to the instance."
  value       = aws_security_group.host.id
}

output "ami_id" {
  description = "AMI resolved from the SSM parameter at plan time."
  value       = aws_instance.host.ami
}
