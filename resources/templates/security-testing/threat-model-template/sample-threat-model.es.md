# Ejemplo Completado — Modelo de Amenazas de un Servicio de Pagos — Modelo de Amenazas de un Servicio de Pagos

### 1. Alcance y Metadata

| Campo | Valor |
|---|---|
| Sistema | `payment-service` — captura de tarjeta, integración con PSP, manejo de webhooks |
| Versión | Arquitectura 2026-02 (post-migración a cola) |
| Participantes | Ingeniero de seguridad, backend lead, QA lead |
| Fecha | 2026-02-18 |
| Próxima revisión | 2026-08-18 o ante cambio de arquitectura |

### 2. Inventario de Assets

| Asset | Sensibilidad | Notas |
|---|---|---|
| Datos de tarjeta (PAN) | Crítica | Nunca almacenados; tokenizados vía PSP |
| Credenciales API del PSP | Crítica | En gestor de secretos |
| Eventos de webhook | Alta | Fuente de verdad del estado de pago |
| Mapeo pedido/usuario | Media | PII — email, dirección |

### 3. Flujos de Datos y Límites de Confianza

| Flujo | Límite cruzado |
|---|---|
| Navegador → API de checkout | Internet pública → interno |
| API → PSP (tokenizar + cobrar) | Interno → tercero |
| PSP → handler de webhooks | Tercero → interno |
| Worker → Postgres | Interno → capa de datos |

### 4. Tabla de Amenazas STRIDE

| Componente | STRIDE | Amenaza | Probabilidad | Impacto | Riesgo | Mitigación | Estado |
|---|---|---|---|---|---|---|---|
| API de checkout | Spoofing | Token de sesión robado repite un pago | Media | Crítico | Alto | TTL corto de token, vinculación a dispositivo | Aceptada |
| Handler de webhooks | Spoofing | Webhook del PSP falsificado confirma un pago falso | Alta | Crítico | Crítico | Verificación de firma + ventana anti-replay | Aceptada |
| Formulario de tarjeta | Tampering | Inyección JS roba el PAN en el navegador | Media | Crítico | Alto | Campos hosteados por el PSP, CSP, SRI | Aceptada |
| Worker de pedidos | Repudiation | Disputas de "el pago nunca llegó" | Baja | Medio | Bajo | Log de eventos inmutable por pedido | Aceptada |
| Postgres | Info disclosure | Réplica de lectura expone PII | Baja | Alto | Medio | Cifrado en reposo, roles de mínimo privilegio | Aceptada |
| API de checkout | DoS | Bot de card-testing inunda intentos de cobro | Alta | Medio | Alto | Rate limit + CAPTCHA tras 3 fallos | Aceptada |
| Handler de webhooks | EoP | Payload manipulado dispara ruta admin de reembolso | Baja | Crítico | Medio | Validación de esquema del payload, sin rutas admin en el handler | Aceptada |

### 5. Plan de Mitigación

| Amenaza | Contramedida | Responsable | Estado |
|---|---|---|---|
| Webhook falsificado | Firma HMAC + ventana anti-replay de 5 min | Backend lead | Implementada |
| Robo de PAN | Migrar el formulario a campos hosteados por el PSP | Frontend lead | En curso |
| Inundación de card-testing | Rate limit 5 req/min/IP + CAPTCHA | Ingeniero de seguridad | Implementada |
| PII expuesta en réplica | Rotar a rol de lectura de mínimo privilegio | DBA | Planeada 2026-03 |

### 6. Sign-off

| Rol | Nombre | Decisión | Fecha |
|---|---|---|---|
| Ingeniero de seguridad | S. Okafor | Aprobado | 2026-02-18 |
| Backend lead | L. Ferrero | Aprobado | 2026-02-18 |
| QA lead | A. Ruiz | Aprobado — casos de prueba derivados de la tabla | 2026-02-19 |

