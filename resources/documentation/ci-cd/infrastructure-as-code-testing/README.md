# Infrastructure as Code (IaC) Testing — Runnable Examples

Runnable versions of the examples in the [Infrastructure as Code (IaC) Testing Guide](https://qapractices.com/documentation/infrastructure-as-code-testing/). These files are examples and CI fixtures, not a standalone Terraform module: copy them into the repository that owns your real module and backend configuration.

## Contents

| Path | What it does | Target version |
|---|---|---|
| `policy/security.rego` | OPA/Rego policy evaluated against `terraform show -json` output: denies world-open SSH and requires KMS encryption on the S3 encryption resource. | OPA 1.23.0 |
| `tests/s3_bucket.tftest.hcl` | Native `terraform test` suite: plan assertion on bucket name + apply assertion on KMS encryption. | Terraform 1.17.2 |
| `ci/iac-test.yml` | Three-job GitHub Actions gate: fmt/validate → Checkov scan with SARIF upload → plan artifact. | Terraform 1.17.2, Checkov 3.4.14 |
| `scripts/drift-check.sh` | Cron-ready drift check using `terraform plan -detailed-exitcode`. | Terraform 1.17.2 |
| `config/.tflint.hcl` | tflint rules: unused declarations, snake_case naming, deprecated syntax. | tflint 0.66.0 |

## Usage

```bash
# Requires terraform, opa, tflint, bash, and a real module directory
terraform init

# OPA policy check against a plan
terraform plan -out=tfplan
terraform show -json tfplan > plan.json
opa eval --data policy/ --input plan.json "data.terraform.analysis.deny"

# Native test suite (copy tests/s3_bucket.tftest.hcl under your module's tests/)
terraform test

# Drift check (schedule it — drift happens between deploys)
bash scripts/drift-check.sh /path/to/terraform-module
```

## Notes

- `terraform validate` checks syntax only — a world-open security group validates fine. The security and policy layers exist for what syntax can't see.
- `tests/s3_bucket.tftest.hcl` assumes your module exposes `aws_s3_bucket.main` and `aws_s3_bucket_server_side_encryption_configuration.main`; adjust those addresses before running `terraform test`.
- The `plan` job in `ci/iac-test.yml` cannot run as-is without a configured Terraform backend and cloud credentials. Wire authentication through your organization's OIDC or secrets pattern first.
- Integration tests create real resources and real bills; run them on merge or a schedule, not per-commit.
