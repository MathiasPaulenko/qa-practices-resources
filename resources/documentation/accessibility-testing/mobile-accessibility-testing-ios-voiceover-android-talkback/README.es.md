# Accesibilidad Móvil: Guiones de VoiceOver y TalkBack

Repositorio companion de la guía de QAPractices
[Accesibilidad Móvil: Guiones de VoiceOver y TalkBack](https://qapractices.com/es/documentation/mobile-accessibility-testing-ios-voiceover-android-talkback/)
([English version](https://qapractices.com/documentation/mobile-accessibility-testing-ios-voiceover-android-talkback/)).

El companion tiene tres piezas separadas: ejemplos nativos de automatización, un registro estructurado de pasadas y los datos medidos de la frontera de automatización del playground. Aquí no se fabrican mediciones físicas de VoiceOver o TalkBack; las filas del CSV son ejemplos de formato con veredicto `not-run` hasta que una pasada real las complete.

## Estructura

```text
ios-xctest/             Ejemplos de auditoría XCTest y de utterances de VoiceOver
android-compose/        Ejemplo de accessibility checks en Compose
pass-log/               Plantilla CSV, JSON Schema y validador stdlib
automation-boundary/    script de medición con Playwright + axe-core y resultados
```

## XCTest en iOS

`ios-xctest/AccessibilityAuditUITests.swift` muestra dos capas distintas:

- `performAccessibilityAudit` para auditorías automáticas de pantalla. Apple lo documenta para destinos de prueba con iOS 17.0+.
- `XCUIVoiceOverService` para controlar VoiceOver y afirmar los utterances devueltos. Apple lo lista para destinos de prueba con iOS 27.0+.

Añade el archivo a un UI testing bundle y adapta los accessibility identifiers y utterances esperados a tu app. El test adjunta el transcript al resultado XCTest. El ejemplo del servicio de VoiceOver no sustituye una pasada en dispositivo físico; es un oráculo de regresión para sistemas soportados.

## Compose en Android

`android-compose/AccessibilityChecksTest.kt` usa el artefacto de pruebas de accesibilidad de Compose. Añade esta dependencia al source set de tests Android:

```kotlin
androidTestImplementation("androidx.compose.ui:ui-test-junit4-accessibility:1.13.1")
```

Ejecuta en dispositivo real o emulador con API 34+. La clase lleva `@SdkSuppress(minSdkVersion = 34)`. No trates la salida de Robolectric como evidencia: la referencia de API de Android dice que estas comprobaciones no están soportadas ahí.

## Registro de pasadas

`pass-log/screen-reader-pass-template.csv` está normalizado a propósito: una fila por paso del journey y plataforma. Así el dispositivo, el sistema operativo, la versión del lector de pantalla, el build, el coste y la evidencia quedan claros cuando TalkBack se comporta distinto entre dispositivos Android.

Valida la plantilla o un registro completado con Python 3.11+:

```bash
python pass-log/validate_pass_log.py pass-log/screen-reader-pass-template.csv
python pass-log/validate_pass_log.py --self-test
```

El validador usa solo la biblioteca estándar de Python. `--self-test` es el control negativo: crea una fila `pass` incompleta en un archivo temporal y falla si el validador la acepta.

## Medición de la frontera de automatización

El script de medición escanea los 18 escenarios `/playground/a11y/*` en modo broken y fixed con axe-core 4.13.0, una vez con las reglas por defecto y otra con la regla `target-size`, deshabilitada por defecto, activada explícitamente.

```bash
cd automation-boundary
npm install
npm run measure

# Contra un build local de qapractices-web en lugar de producción:
BASE_URL=http://127.0.0.1:4173 npm run measure
```

El script reescribe `axe-playground-results.json` y `.csv`. Sale con error cuando una regla axe declarada deja de discriminar broken/fixed, cuando el escaneo explícito de `target-size` pierde esa discriminación o cuando el modo fixed conserva violaciones inesperadas. Esos son los puntos de sabotaje para una verificación independiente.

`npm run probe` ejecuta la medición complementaria de pasada observable sobre los cinco ejercicios enlazados por la guía. Usa el árbol de accesibilidad de Chromium mediante CDP para nombres, estado inválido, descripciones y roles de live region, pulsaciones reales de Tab para el orden de foco y geometría CSS para target size. Reescribe `observable-pass-results.json` y `.csv`, y sale con error si alguna pareja broken/fixed deja de exponer su diferencia documentada:

```bash
BASE_URL=http://127.0.0.1:4173 npm run probe
```

Los resultados versionados se produjeron el 2026-12-26 contra un build local de producción de qapractices-web. Miden ejercicios web WCAG. No son simulaciones de VoiceOver o TalkBack y no deben leerse como datos de cobertura móvil nativa.

## Referencias de versión

| Pieza | Versión verificada o requisito |
|---|---|
| axe-core | 4.13.0 |
| Playwright | 1.66.1 |
| Compose accessibility tests | `ui-test-junit4-accessibility` 1.13.1 |
| Runtime Android para checks Compose | API 34+; no Robolectric |
| Auditoría XCTest | Destino de prueba con iOS 17.0+ |
| XCUIVoiceOverService | Destino de prueba con iOS 27.0+; Xcode 16.3+ |
| Validador del pass-log | Python 3.11+ |
