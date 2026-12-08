# Native terraform test suite — run with Terraform 1.17.2 (`terraform test`)
# Expects a module exposing aws_s3_bucket.main and
# aws_s3_bucket_server_side_encryption_configuration.main
run "valid_bucket_name" {
  command = plan
  assert {
    condition     = aws_s3_bucket.main.bucket == "my-app-data-bucket"
    error_message = "S3 bucket name does not match expected value"
  }
}

run "bucket_is_encrypted" {
  command = apply
  assert {
    condition     = aws_s3_bucket_server_side_encryption_configuration.main.rule[0].apply_server_side_encryption_by_default[0].sse_algorithm == "aws:kms"
    error_message = "S3 bucket encryption must use aws:kms"
  }
}
