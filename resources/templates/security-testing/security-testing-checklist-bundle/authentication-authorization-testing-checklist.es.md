# Testing de Autenticación y Autorización

La autenticación y autorización son la primera línea de defensa de la seguridad de la aplicación. Para una guía más profunda, consulta [SAST vs DAST vs IAST explicado](/documentation/sast-vs-dast-vs-iast-explained/).

- [ ] Verifica que las políticas de contraseñas apliquen longitud mínima, complejidad y verificación contra bases de datos de breaches.
- [ ] Testea el bloqueo de cuenta después de intentos fallidos repetidos para prevenir ataques de fuerza bruta.
- [ ] Confirma que la autenticación multifactor (MFA) esté implementada y no pueda ser evadida.
- [ ] Valida que los session tokens se generen usando valores aleatorios criptográficamente seguros.
- [ ] Testea el control de acceso basado en roles (RBAC) para confirmar que los usuarios accedan solo a recursos autorizados.
- [ ] Verifica que la escalada de privilegios no sea posible modificando parámetros de request o tokens.
- [ ] Confirma que los flujos de reseteo de contraseña usen tokens de un solo uso con tiempo limitado enviados a canales verificados.
- [ ] Testea que la funcionalidad "remember me" no almacene credenciales en texto plano o cookies inseguras.
- [ ] Valida que los flujos de OAuth y OpenID Connect sigan la especificación y usen PKCE donde corresponda.
- [ ] Verifica que la eliminación o desactivación de cuenta revoque todas las sesiones activas y tokens inmediatamente.
