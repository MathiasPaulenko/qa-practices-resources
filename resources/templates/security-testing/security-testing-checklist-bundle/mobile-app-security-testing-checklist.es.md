# Testing de Seguridad de Apps Móviles

Las aplicaciones móviles enfrentan desafíos de seguridad únicos incluyendo almacenamiento en dispositivo, ingeniería inversa de código y comunicaciones inseguras. Usa este checklist para security testing de apps móviles.

- [ ] Verifica que los datos sensibles se almacenen en iOS Keychain o Android Keystore — no en preferencias en texto plano.
- [ ] Confirma que la app no registre información sensible en consola o servicios de crash reporting.
- [ ] Testea que el certificate pinning esté implementado para prevenir ataques man-in-the-middle.
- [ ] Valida que el binario de la app esté ofuscado y endurecido contra ingeniería inversa.
- [ ] Confirma que los deep links y custom URL schemes se validen y no puedan ser secuestrados.
- [ ] Testea que la app aplique detección de root/jailbreak y se niegue a ejecutarse en dispositivos comprometidos.
- [ ] Verifica que los componentes WebView no permitan inyección de JavaScript o carga de contenido inseguro.
- [ ] Confirma que los SDKs y librerías de terceros se escaneen por vulnerabilidades conocidas.
- [ ] Testea que la autenticación local (biometría, PIN) se aplique para acceder a features sensibles.
- [ ] Valida que la app se comunique solo con endpoints backend confiables por HTTPS.
