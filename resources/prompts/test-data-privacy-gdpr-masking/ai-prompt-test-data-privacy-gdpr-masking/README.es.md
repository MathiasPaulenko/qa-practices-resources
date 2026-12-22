# Prompt de IA: Reglas de Enmascaramiento de Datos bajo GDPR

Recursos complementarios para [Prompt de IA: Reglas de Enmascaramiento de Datos bajo GDPR](https://qapractices.com/es/prompts/ai-prompt-test-data-privacy-gdpr-masking/).

## Contenido

- `masking-rules.sql` — enmascaramiento determinístico para `customers`, `orders`, `payments` en PostgreSQL 16, listo para un DAG de Airflow o un dbt post-hook.
- `verify-integrity.sql` — chequeos de integridad referencial y de re-identificación; todas las queries deben devolver 0 antes de que QA toque la copia.

## Uso

1. Ejecuta `masking-rules.sql` dentro de una transacción sobre la copia de QA.
2. Ejecuta `verify-integrity.sql` — los tres chequeos deben devolver 0.
3. Mantén cualquier vault de tokens/mapeo fuera del entorno de test.
