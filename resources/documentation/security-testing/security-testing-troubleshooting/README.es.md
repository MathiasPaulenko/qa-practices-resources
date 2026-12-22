# Troubleshooting de Security Testing — Kit Companion

Configuraciones ejecutables de la [Guía de Troubleshooting de Security Testing](https://qapractices.com/es/documentation/security-testing-troubleshooting/) en QAPractices.com. Cada archivo corresponde a un problema de la guía.

## Archivos

| Archivo | Qué hace |
| --- | --- |
| `semgrep-rules.yml` | Regla personalizada de Semgrep 1.x que marca inyección SQL por concatenación de strings en Java, con una excepción `pattern-not` para inputs que pasan por un sanitizer. Muestra cómo afinar falsos positivos sin deshabilitar reglas. |
| `.pre-commit-config.yaml` | Hook de pre-commit con GitLeaks v8.18.0 para detectar secretos antes de que entren al historial de git. |
| `access-control.spec.ts` | Spec de Playwright 1.x que verifica un 403 cuando el usuario A pide la cuenta del usuario B — la verificación de autorización a nivel de objeto que detecta IDOR. |

## Requisitos

- Semgrep 1.x (`pip install semgrep` o `brew install semgrep`) para `semgrep-rules.yml`
- pre-commit 3.x y GitLeaks v8.18+ para `.pre-commit-config.yaml`
- Node 18+ con `@playwright/test` 1.x para `access-control.spec.ts`

## Uso

```bash
# 1. Ejecuta la regla Semgrep ajustada contra tus fuentes Java
semgrep --config semgrep-rules.yml src/

# 2. Instala el hook de secret scanning y pruébalo en todos los archivos
pre-commit install
pre-commit run --all-files

# 3. Ejecuta la spec de control de acceso contra un entorno de staging
npx playwright test access-control.spec.ts
```

Ajusta el helper `login` de `access-control.spec.ts` a tu flujo de autenticación real — el fixture devuelve tokens de ejemplo.
