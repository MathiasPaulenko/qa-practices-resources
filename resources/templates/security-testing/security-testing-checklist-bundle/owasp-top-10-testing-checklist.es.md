# Checklist del OWASP Top 10

El OWASP Top 10 representa los riesgos de seguridad más críticos en aplicaciones web. Usa este checklist para verificar que tu aplicación esté protegida contra cada categoría. Para una guía más profunda, consulta la [guía de testing OWASP Top 10](/es/documentation/owasp-top-10-testing-guide-2025/).

- [ ] Verifica la protección contra broken access control — confirma que los usuarios no puedan acceder a recursos fuera de su nivel de permisos.
- [ ] Testea fallos criptográficos — asegúrate de que los datos sensibles estén cifrados en tránsito y en reposo con algoritmos fuertes.
- [ ] Verifica vulnerabilidades de inyección (SQL, NoSQL, LDAP, OS command) en todas las entradas de usuario.
- [ ] Valida que los patrones de diseño inseguro sean identificados y mitigados con threat modeling.
- [ ] Confirma que la misconfiguración de seguridad esté resuelta — credenciales por defecto deshabilitadas, mensajes de error sanitizados, headers configurados.
- [ ] Testea componentes vulnerables y desactualizados — escanea dependencias por CVEs conocidos y actualiza regularmente.
- [ ] Verifica fallos de identificación y autenticación — testea contraseñas débiles, credential stuffing y bypass de MFA.
- [ ] Verifica fallos de integridad de software y datos — confirma la seguridad del pipeline de CI/CD y las actualizaciones de software firmadas.
- [ ] Testea fallos de logging y monitoreo de seguridad — confirma que los eventos de seguridad se registren y disparen alertas.
- [ ] Valida protecciones contra server-side request forgery (SSRF) en toda funcionalidad que fetchee URLs.
