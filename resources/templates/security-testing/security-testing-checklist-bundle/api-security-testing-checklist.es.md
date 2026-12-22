# Testing de Seguridad de APIs

Las APIs son una superficie de ataque primaria en aplicaciones modernas. Para una guía más profunda, consulta las [mejores herramientas de security testing](/documentation/best-security-testing-tools/).

- [ ] Verifica que todos los endpoints de API requieran autenticación y verificación de autorización.
- [ ] Testea broken object level authorization (BOLA) — confirma que los usuarios no puedan acceder a datos de otros usuarios por ID.
- [ ] Valida que el rate limiting y throttling de la API se apliquen para prevenir abuso y DoS.
- [ ] Testea vulnerabilidades de mass assignment — confirma que los endpoints de API no acepten campos inesperados.
- [ ] Verifica la validación de entrada en todos los parámetros de API incluyendo query strings, headers y body fields.
- [ ] Confirma que las respuestas de la API no filtren datos sensibles o detalles de errores internos en producción.
- [ ] Testea improper asset management — identifica y asegura endpoints de API huérfanos o no documentados.
- [ ] Valida que los JWT tokens sean verificados por firma, expiración y claims de issuer.
- [ ] Testea la configuración de CORS para asegurar que solo orígenes autorizados puedan hacer requests cross-origin.
- [ ] Confirma que el versionado de API esté implementado y las versiones deprecadas se retiren según un cronograma.
