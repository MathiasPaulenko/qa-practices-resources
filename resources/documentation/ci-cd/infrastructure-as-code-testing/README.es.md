# Testing de Infrastructure as Code (IaC) — Ejemplos ejecutables

Versiones ejecutables de los ejemplos de la [Guía de testing de Infrastructure as Code](https://qapractices.com/es/documentation/infrastructure-as-code-testing/). Estos archivos son ejemplos y fixtures de CI, no un módulo Terraform independiente: copialos en el repositorio que contiene tu módulo real y la configuración del backend.

## Contenido

| Ruta | Qué hace | Versión objetivo |
|---|---|---|
| `policy/security.rego` | Política OPA/Rego evaluada contra la salida de `terraform show -json`: deniega SSH abierto al mundo y exige encriptación KMS en el recurso de encriptación S3. | OPA 1.23.0 |
| `tests/s3_bucket.tftest.hcl` | Suite nativa de `terraform test`: assertion de plan sobre el nombre del bucket + assertion de apply sobre encriptación KMS. | Terraform 1.17.2 |
| `ci/iac-test.yml` | Gate de GitHub Actions en tres jobs: fmt/validate → scan Checkov con subida SARIF → artefacto de plan. | Terraform 1.17.2, Checkov 3.4.14 |
| `scripts/drift-check.sh` | Chequeo de drift listo para cron usando `terraform plan -detailed-exitcode`. | Terraform 1.17.2 |
| `config/.tflint.hcl` | Reglas de tflint: declaraciones sin usar, naming snake_case, sintaxis deprecada. | tflint 0.66.0 |

## Uso

```bash
# Requiere terraform, opa, tflint, bash y un directorio de módulo real
terraform init

# Chequeo de política OPA contra un plan
terraform plan -out=tfplan
terraform show -json tfplan > plan.json
opa eval --data policy/ --input plan.json "data.terraform.analysis.deny"

# Suite nativa de tests (copiar tests/s3_bucket.tftest.hcl en tests/ dentro de tu módulo)
terraform test

# Chequeo de drift (programalo — el drift pasa entre deploys)
bash scripts/drift-check.sh /path/to/terraform-module
```

## Notas

- `terraform validate` solo chequea sintaxis — un security group abierto al mundo valida sin problema. Las capas de seguridad y políticas existen para lo que la sintaxis no puede ver.
- `tests/s3_bucket.tftest.hcl` asume que tu módulo expone `aws_s3_bucket.main` y `aws_s3_bucket_server_side_encryption_configuration.main`; ajustá esas direcciones antes de correr `terraform test`.
- El job `plan` de `ci/iac-test.yml` no puede correr tal cual sin un backend Terraform configurado y credenciales cloud. Conectá primero la autenticación con el patrón de OIDC o secrets de tu organización.
- Los tests de integración crean recursos reales y facturas reales; corrélos en merge o en un schedule, no por commit.
