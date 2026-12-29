# Checklist de Pruebas de Autenticación — Companion

Oráculos ejecutables de puerta de release para la [Checklist de Pruebas de Autenticación](https://qapractices.com/es/checklists/authentication-checklist).

## Qué es esto

Una spec de Playwright, ocho tests — un oráculo verificable por área de la checklist — ejecutados contra el [playground de QAPractices](https://qapractices.com/playground) en vivo y determinista por seed. La verificación del 2026-12-29 pasó 8/8 con Playwright 1.66.1 en unos 50 segundos.

| Oráculo | Área de la checklist | Escenario |
|---|---|---|
| Los errores de login son idénticos byte a byte para usuario desconocido y contraseña incorrecta | Login y acceso | `login-mfa/sign-in-flow` |
| Tres códigos OTP incorrectos vacían el contador de intentos y bloquean el factor | MFA y recuperación | `login-mfa/sign-in-flow` |
| Remember-me mueve la sesión de sessionStorage a localStorage | Sesión tras el login | `auth/remember-me` |
| Un reset completado mata la contraseña vieja, el token y todas las sesiones | Ciclo de vida de la contraseña | `auth/password-reset` |
| Un callback con estado ajeno se rechaza aunque lleve un código | OAuth, SSO y tokens | `auth/oauth-dance` |
| Las acciones de administrador están ausentes del DOM para roles menores — no ocultas | Superficie de ataque | `auth/roles` |
| Una sesión expirada vuelve al login con `returnTo` y se reanuda tras la reautenticación | Sesión tras el login | `auth/session-expiry` |
| Las credenciales correctas en una cuenta pendiente se rechazan hasta la confirmación | Ciclo de vida de la contraseña | `auth/registration` |

## Archivos

| Archivo | Contenido |
|---|---|
| `tests/release-gate.spec.ts` | La suite Playwright de ocho oráculos |
| `evidence/playwright-output.txt` | Salida capturada de la corrida canónica de verificación 8/8 |
| `capture/capture-lockout-video.spec.ts` | Script de grabación del vídeo de la secuencia de bloqueo publicado en la página del recurso |
| `capture/capture-remember-me-video.spec.ts` | Script de grabación del vídeo de la frontera de almacenamiento de remember-me |
| `capture/capture-roles-video.spec.ts` | Script de grabación del vídeo del contraste de ausencia en el DOM por rol |
| `playwright.capture.config.ts` | Configuración separada para la captura de vídeo — no forma parte de la corrida de verificación |

## Uso

```bash
npm install
npx playwright install chromium
npm test
```

La suite corre contra el playground en producción — sin servidor local, sin credenciales, sin bandeja de entrada. Cada escenario es determinista por seed de URL (`?seed=42`), así que una corrida en verde hoy significa las mismas aserciones mañana.

## Mecánicas medidas que conviene conocer

- **Los reintentos de OTP están limitados en ritmo antes de llegar al verificador.** Los envíos espaciados menos de 3000 ms reciben un rechazo estilo 429 y nunca consumen un intento — la suite espera 3100 ms entre códigos incorrectos porque la primera corrida de sondeo demostró que los bucles más rápidos no pueden disparar el bloqueo en absoluto. Un bloqueo sin ese limitador se puede fuerza-brutear en paralelo; este es el detalle que cita la página del recurso.
- El bloqueo es temporizado: tres intentos consumidos producen un estado de bloqueo de 30 segundos durante el cual los envíos se ignoran.
- La invalidación de sesión es perezosa en el lado de la víctima: la sesión anterior al reset no muere visiblemente — el espacio de trabajo lo descubre en la siguiente interacción, el mismo oráculo que un token de API rechazado en su siguiente llamada.

## Casos discriminables para verificación

La suite está construida para fallar cuando el comportamiento falla — estos son los casos que un verificador puede sabotear:

1. **La paridad de enumeración** compara los dos textos de error byte a byte; cualquier divergencia en el manejo de errores del escenario falla el test.
2. **La ausencia en el DOM** usa `toHaveCount(0)`, no comprobaciones de visibilidad; renderizar las acciones de administrador ocultas en vez de ausentes falla el test.
3. **La correlación de estado** inyecta state/nonce controlados por el atacante mediante `postMessage`; aceptarlos — o rechazar el flujo legítimo del popup — falla el test.
4. **El bloqueo** depende de que los intentos se consuman por código incorrecto; un escenario que deje de decrementar, o que cuente los reintentos limitados como intentos, falla el test.

## Evidencia canónica

`evidence/playwright-output.txt` es el registro canónico que cita el sitio. Reproducir la corrida escribe en la salida propia de Playwright en lugar de sobrescribirlo; refrescar el archivo canónico es una operación de mantenimiento, hecha deliberadamente.

Recurso del sitio: [qapractices.com/es/checklists/authentication-checklist](https://qapractices.com/es/checklists/authentication-checklist)
