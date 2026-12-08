# OPA policy evaluated against `terraform show -json tfplan > plan.json`
# Syntax verified for OPA 1.23.0 (`if` and `contains` are mandatory in v1).
# Usage: opa eval --data policy/ --input plan.json "data.terraform.analysis.deny"
package terraform.analysis

import rego.v1
import input as tfplan

# Deny any security group rule that opens SSH to the world
deny contains msg if {
  resource := tfplan.resource_changes[_]
  resource.type == "aws_security_group_rule"
  resource.change.after.cidr_blocks[_] == "0.0.0.0/0"
  resource.change.after.from_port <= 22
  resource.change.after.to_port >= 22
  msg := sprintf("Security group %v allows SSH from anywhere", [resource.address])
}

# Example organization rule: S3 encryption must use KMS, not AES256
deny contains msg if {
  resource := tfplan.resource_changes[_]
  resource.type == "aws_s3_bucket_server_side_encryption_configuration"
  rule := resource.change.after.rule[_]
  encryption := rule.apply_server_side_encryption_by_default[_]
  encryption.sse_algorithm != "aws:kms"
  msg := sprintf("S3 encryption %v must use aws:kms", [resource.address])
}
