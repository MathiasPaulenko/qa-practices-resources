# Plantilla de Informe de Pruebas OWASP — Companion

Archivos independientes para la [Plantilla de Informe de Pruebas OWASP](https://qapractices.com/es/templates/owasp-test-report-template/) de QAPractices.

## Contenido

- `owasp-test-report-template.md` — el informe en blanco y rellenable. Cópialo en tu wiki, repo o página de Confluence y reemplaza los placeholders entre corchetes.
- `sample-owasp-test-report.md` — el mismo informe completado para una evaluación ficticia de una API de e-commerce (SQLi, IDOR, misconfiguración, fallo de JWT). Úsalo como referencia del nivel de detalle esperado.

## Cómo usarlo

1. Exporta los resultados crudos de tu escáner (OWASP ZAP, Burp Suite, Nuclei) y deduplica los hallazgos por causa raíz.
2. Mapea cada hallazgo a su categoría del OWASP Top 10:2021 y califícalo con la puntuación base de CVSS 3.1 más el vector string completo.
3. Rellena las secciones detalladas para cada hallazgo de severidad Media o superior; mantén la evidencia reproducible y redacta credenciales o PII.
4. Haz seguimiento de los fixes en el Registro de Remediación y Re-test hasta cerrar cada hallazgo con un re-test documentado.
