# Testing de Cifrado de Datos y Privacidad

Los controles de cifrado y privacidad de datos protegen la información sensible de accesos no autorizados. Usa este checklist para verificar el cumplimiento de cifrado y privacidad.

- [ ] Verifica que todos los datos en tránsito estén cifrados usando TLS 1.2 o superior con cipher suites fuertes.
- [ ] Confirma que los datos sensibles en reposo estén cifrados usando AES-256 o algoritmos fuertes equivalentes.
- [ ] Testea que las claves de cifrado se gestionen en un sistema de gestión de claves (KMS) seguro y se roten regularmente.
- [ ] Valida que las contraseñas se hasheen usando bcrypt, scrypt o Argon2 — nunca MD5 o SHA1.
- [ ] Confirma que los PII se enmascaren o anonimicen en logs, mensajes de error y entornos no productivos.
- [ ] Testea que las políticas de retención de datos se apliquen — los datos antiguos se purgan según requisitos de compliance.
- [ ] Verifica los derechos de los sujetos de datos bajo GDPR y CCPA — acceso, eliminación y portabilidad.
- [ ] Confirma que las conexiones a base de datos usen canales cifrados y las credenciales no estén hardcoded.
- [ ] Testea que los datos de backup estén cifrados y el acceso esté restringido a personal autorizado únicamente.
- [ ] Valida que los datos sensibles no se expongan en URLs, query strings o almacenamiento del lado del cliente.
