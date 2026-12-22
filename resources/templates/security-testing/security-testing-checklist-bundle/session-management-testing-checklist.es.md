# Testing de Gestión de Sesiones

Las vulnerabilidades de gestión de sesiones permiten a los atacantes secuestrar o predecir sesiones de usuario. Usa este checklist para verificar que el manejo de sesiones sea seguro.

- [ ] Confirma que los session IDs se generen usando generadores de números aleatorios criptográficamente seguros.
- [ ] Verifica que los session IDs sean suficientemente largos (al menos 128 bits) para resistir adivinación por fuerza bruta.
- [ ] Testea que los session IDs se roten después del login y cambios de nivel de privilegios.
- [ ] Valida que los timeouts de sesión estén configurados y se apliquen después de inactividad (ej. 15-30 minutos).
- [ ] Confirma que el flag `HttpOnly` esté configurado en las cookies de sesión para prevenir acceso desde JavaScript.
- [ ] Verifica que el flag `Secure` esté configurado para que las cookies de sesión se transmitan solo por HTTPS.
- [ ] Testea que el atributo `SameSite` esté configurado para prevenir cross-site request forgery (CSRF).
- [ ] Valida la terminación de sesión en logout — confirma que la sesión se invalide en el servidor, no solo en el cliente.
- [ ] Testea session fixation verificando que el session ID cambie después de la autenticación.
- [ ] Confirma que los límites de sesiones concurrentes se apliquen para prevenir abuso por compartición de sesiones.
