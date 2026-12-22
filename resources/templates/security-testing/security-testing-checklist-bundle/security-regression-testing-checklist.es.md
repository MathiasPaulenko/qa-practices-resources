# Testing de Regresión de Seguridad

El security regression testing asegura que los cambios de código nuevo no introduzcan vulnerabilidades o debiliten los controles de seguridad existentes. Usa este checklist para cada release.

- [ ] Verifica que los escaneos de SAST se ejecuten automáticamente en cada pull request y bloqueen merges en hallazgos críticos.
- [ ] Confirma que los escaneos de DAST se ejecuten contra el entorno de staging antes de cada release.
- [ ] Valida que el dependency scanning (SCA) se ejecute en CI y marque CVEs recién divulgados.
- [ ] Testea que los unit tests de seguridad (ej. validación de entrada, checks de auth) sean parte del suite automatizado.
- [ ] Confirma que el secrets scanning detecte y bloquee API keys, tokens y contraseñas commiteados.
- [ ] Verifica que el escaneo de imágenes de contenedor se ejecute antes del despliegue y bloquee en vulnerabilidades críticas.
- [ ] Testea que los security headers (CSP, HSTS, X-Frame-Options) sean verificados por tests automatizados.
- [ ] Confirma que la validez y expiración de certificados TLS se monitoreen y alerten.
- [ ] Valida que los resultados de security regression testing se rastreen y se haga seguimiento de tendencias en el tiempo.
- [ ] Testea que cada fix de seguridad incluya un regression test para prevenir la reintroducción de la vulnerabilidad.
