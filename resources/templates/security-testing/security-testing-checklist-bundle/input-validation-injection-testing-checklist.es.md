# Testing de Validación de Entrada e Inyección

Las vulnerabilidades de inyección siguen siendo uno de los vectores de ataque más comunes y peligrosos. Usa este checklist para verificar que todas las rutas de entrada estén validadas y sanitizadas.

- [ ] Verifica que todas las entradas de usuario sean validadas en el servidor, no solo en el cliente.
- [ ] Testea SQL injection en todas las queries de base de datos que incorporen entrada de usuario (campos de formulario, URL params, headers).
- [ ] Confirma que se usen queries parametrizadas o prepared statements para todas las interacciones con la base de datos.
- [ ] Testea cross-site scripting (XSS) — reflejado, almacenado y basado en DOM — en todos los vectores de entrada.
- [ ] Valida que se aplique output encoding para prevenir XSS en todo el contenido de usuario renderizado.
- [ ] Testea OS command injection en cualquier funcionalidad que ejecute comandos del sistema.
- [ ] Confirma que los ataques de XML external entity (XXE) estén prevenidos en todos los parsers XML.
- [ ] Testea LDAP injection en funcionalidades de autenticación o búsqueda que usen LDAP.
- [ ] Valida las restricciones de file upload — tipo de archivo, tamaño, validación de contenido y aislamiento de almacenamiento.
- [ ] Verifica que los ataques de path traversal estén prevenidos en toda funcionalidad de acceso a archivos.
