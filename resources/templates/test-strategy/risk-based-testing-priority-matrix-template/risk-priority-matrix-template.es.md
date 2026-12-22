# Matriz de Prioridad de Pruebas por Riesgo — Documento para Rellenar

### 1. Información del Documento

#### 1.1 Detalles del Documento

- **Título del Documento:** [Nombre del Proyecto, p. ej. QA Practices Web] Matriz de Prioridad de Pruebas por Riesgo
- **Versión del Documento:** [p. ej., 1.0]
- **Fecha:** [AAAA-MM-DD, p. ej. 2025-01-15]
- **Autor:** [Tu Nombre, p. ej. Ravi Iyer]
- **Revisores:** [Nombres de Revisores, p. ej. Rosa Martínez, Tomás Herrera]

#### 1.2 Historial del Documento

| Versión | Fecha | Autor | Cambios |
|---|---|---|---|
| 1.0 | [Fecha, p. ej. 2025-01-15] | [Nombre, p. ej. Laura Chen] | Versión inicial |

### 2. Marco de Puntuación de Riesgo

#### 2.1 Escala de Probabilidad

| Puntuación | Nivel | Definición | Indicadores |
|---|---|---|---|
| 5 | Muy Alta | Casi seguro que fallará | Funcionalidad nueva compleja, sin pruebas unitarias, integración sin probar, tecnología nueva |
| 4 | Alta | Probable que falle | Funcionalidad nueva con cierta complejidad, pruebas unitarias parciales, integración de terceros |
| 3 | Media | Podría fallar | Funcionalidad existente modificada, complejidad moderada, cierta cobertura de pruebas |
| 2 | Baja | Improbable que falle | Cambios menores en funcionalidad existente, buena cobertura, código bien conocido |
| 1 | Muy Baja | Casi seguro que no fallará | Sin cambios, funcionalidad estable, cobertura de pruebas exhaustiva |

#### 2.2 Escala de Impacto

| Puntuación | Nivel | Definición | Indicadores |
|---|---|---|---|
| 5 | Catastrófico | Pérdida de datos, brecha de seguridad, pérdida de ingresos, infracción legal o de cumplimiento | Procesamiento de pagos, datos de usuario, autenticación, cumplimiento regulatorio |
| 4 | Mayor | Funcionalidad central rota, impacto significativo en usuarios, sin solución alternativa | Pago, búsqueda, inicio de sesión, flujo principal del usuario |
| 3 | Moderado | Funcionalidad degradada, solución alternativa disponible, impacto moderado | Funcionalidades secundarias, flujos no críticos, informes |
| 2 | Menor | Inconveniente menor, solución alternativa fácil, impacto limitado | Problemas de UI, validación menor, notificaciones no críticas |
| 1 | Despreciable | Cosmético, sin impacto funcional, apenas perceptible | Estilos, tooltips, formato de texto |

#### 2.3 Cálculo de la Puntuación de Riesgo

> **Puntuación de Riesgo = Probabilidad x Impacto (rango: 1-25)**

#### 2.4 Mapeo de Nivel de Riesgo

| Puntuación | Nivel de Riesgo | Color | Acción |
|---|---|---|---|
| 20-25 | Crítico | Rojo | Pruebas profundas requeridas. Múltiples tipos de prueba. Regresión completa. |
| 12-19 | Alto | Naranja | Pruebas exhaustivas. Múltiples escenarios. Regresión incluida. |
| 6-11 | Medio | Amarillo | Pruebas estándar. Escenarios clave. Regresión selectiva. |
| 1-5 | Bajo | Verde | Pruebas ligeras. Solo smoke tests. Sin regresión necesaria. |

### 3. Matriz de Evaluación de Riesgo

#### 3.1 Evaluación de Riesgo por Funcionalidad

| ID | Funcionalidad | Probabilidad (1-5) | Impacto (1-5) | Puntuación | Nivel de Riesgo | Prioridad | Notas |
|---|---|---|---|---|---|---|---|
| F-001 | Autenticación de usuario y SSO | 4 | 5 | 20 | Crítico | P1 | Nueva integración SSO, alto impacto |
| F-002 | Procesamiento de pagos | 5 | 5 | 25 | Crítico | P1 | Nueva pasarela de pago, alta complejidad |
| F-003 | Catálogo de productos y búsqueda | 3 | 4 | 12 | Alto | P2 | Algoritmo de búsqueda modificado |
| F-004 | Carrito de compras | 2 | 4 | 8 | Medio | P3 | Cambios menores, código estable |
| F-005 | Gestión de pedidos | 3 | 3 | 9 | Medio | P3 | Flujo de estados actualizado |
| F-006 | Notificaciones por email | 2 | 2 | 4 | Bajo | P4 | Solo cambios de plantilla |
| F-007 | Panel de administración | 3 | 3 | 9 | Medio | P3 | Nuevo módulo de informes |
| F-008 | Perfil de usuario | 1 | 2 | 2 | Bajo | P4 | Sin cambios en esta versión |
| F-009 | Limitación de tasa de la API | 4 | 3 | 12 | Alto | P2 | Nueva lógica de limitación |
| F-010 | Cumplimiento de accesibilidad | 3 | 4 | 12 | Alto | P2 | Auditoría WCAG 2.2 AA requerida |

#### 3.2 Visualización de la Matriz de Riesgo

|  | Impacto 1 | Impacto 2 | Impacto 3 | Impacto 4 | Impacto 5 |
|---|---|---|---|---|---|
| **Probabilidad 5** | Bajo (5) | Medio (10) | Alto (15) | Alto (20) | Crítico (25) |
| **Probabilidad 4** | Bajo (4) | Medio (8) | Medio (12) | Alto (16) | Crítico (20) |
| **Probabilidad 3** | Bajo (3) | Bajo (6) | Medio (9) | Alto (12) | Alto (15) |
| **Probabilidad 2** | Bajo (2) | Bajo (4) | Medio (6) | Medio (8) | Alto (10) |
| **Probabilidad 1** | Bajo (1) | Bajo (2) | Bajo (3) | Bajo (4) | Medio (5) |

#### 3.3 Resumen de Distribución de Riesgo

| Nivel de Riesgo | Conteo | Porcentaje | Esfuerzo de Pruebas Recomendado |
|---|---|---|---|
| Crítico | [N, p. ej. 2] | [%, p. ej. 20%] | 40% del tiempo de pruebas |
| Alto | [N, p. ej. 3] | [%, p. ej. 30%] | 30% del tiempo de pruebas |
| Medio | [N, p. ej. 3] | [%, p. ej. 30%] | 20% del tiempo de pruebas |
| Bajo | [N, p. ej. 2] | [%, p. ej. 20%] | 10% del tiempo de pruebas |
| **Total** | **[N, p. ej. 10]** | **100%** | **100%** |

### 4. Estrategia de Pruebas por Nivel de Riesgo

#### 4.1 Riesgo Crítico (Puntuación 20-25)

**Profundidad de Pruebas:** Profunda
> **Tipos de Prueba Requeridos:**

- Pruebas funcionales (todos los escenarios, positivos y negativos)
- Pruebas de seguridad (pruebas de penetración, análisis de vulnerabilidades)
- Pruebas de rendimiento (carga, estrés, picos)
- Pruebas de regresión (suite completa)
- Pruebas de integración (todos los puntos de integración)
- Pruebas de API (todos los endpoints)
- Pruebas de accesibilidad (WCAG 2.2 AA)

**Objetivo de Casos:** [N, p. ej. 15] por funcionalidad
**Requisito de Automatización:** 90% automatizado
**Requisito de Revisión:** Revisión por pares + revisión del líder de QA

#### 4.2 Riesgo Alto (Puntuación 12-19)

**Profundidad de Pruebas:** Exhaustiva
> **Tipos de Prueba Requeridos:**

- Pruebas funcionales (escenarios clave, positivos y negativos)
- Pruebas de seguridad (análisis de vulnerabilidades)
- Pruebas de rendimiento (carga)
- Pruebas de regresión (áreas afectadas)
- Pruebas de integración (puntos de integración críticos)
- Pruebas de API (endpoints clave)

**Objetivo de Casos:** [N, p. ej. 8] por funcionalidad
**Requisito de Automatización:** 70% automatizado
**Requisito de Revisión:** Revisión por pares

#### 4.3 Riesgo Medio (Puntuación 6-11)

**Profundidad de Pruebas:** Estándar
> **Tipos de Prueba Requeridos:**

- Pruebas funcionales (escenarios positivos clave)
- Pruebas de regresión selectivas
- Pruebas de integración (si aplica)

**Objetivo de Casos:** [N, p. ej. 4] por funcionalidad
**Requisito de Automatización:** 50% automatizado
**Requisito de Revisión:** Autorrevisión

#### 4.4 Riesgo Bajo (Puntuación 1-5)

**Profundidad de Pruebas:** Ligera
> **Tipos de Prueba Requeridos:**

- Smoke tests
- Verificación visual

**Objetivo de Casos:** [N, p. ej. 1] por funcionalidad
**Requisito de Automatización:** Opcional
**Requisito de Revisión:** Ninguno

### 5. Mitigación y Monitoreo de Riesgo

#### 5.1 Plan de Mitigación de Riesgo

| ID | Funcionalidad | Riesgo | Acción de Mitigación | Responsable | Fecha Límite | Estado |
|---|---|---|---|---|---|---|
| F-002 | Procesamiento de pagos | Nueva integración de pasarela | Pruebas de integración tempranas, pruebas en el entorno del proveedor | [Nombre, p. ej. Kwame Asante] | [Fecha, p. ej. 2025-01-15] | En curso |
| F-001 | Autenticación y SSO | Nuevo proveedor SSO | Revisión de seguridad antes de probar, prueba de penetración | [Nombre, p. ej. Grace Oduya] | [Fecha, p. ej. 2025-01-15] | Sin iniciar |
| F-009 | Limitación de tasa de la API | Nueva lógica | Prueba de carga con tráfico esperado y de pico | [Nombre, p. ej. Yuki Tanaka] | [Fecha, p. ej. 2025-01-15] | Sin iniciar |
| F-010 | Accesibilidad | Cumplimiento WCAG 2.2 AA | Auditoría externa de accesibilidad | [Nombre, p. ej. Sarah Johnson] | [Fecha, p. ej. 2025-01-15] | Programada |

#### 5.2 Monitoreo de Riesgo

| ID | Funcionalidad | Riesgo Inicial | Riesgo Actual | Tendencia | Razón del Cambio |
|---|---|---|---|---|---|
| F-002 | Procesamiento de pagos | Crítico (25) | Alto (20) | Descendente | Las pruebas en el entorno del proveedor pasaron; probabilidad reducida |
| F-003 | Búsqueda del catálogo | Alto (12) | Alto (12) | Estable | Sin cambios |
| F-005 | Gestión de pedidos | Medio (9) | Alto (12) | Al alza | Requisitos nuevos añadidos, mayor complejidad |

#### 5.3 Criterios de Escalación

| Disparador | Acción | Escalar A |
|---|---|---|
| Una funcionalidad crítica falla las pruebas | Detener la versión, corregir de inmediato | Líder de QA + Project Manager |
| La puntuación de riesgo sube 2+ niveles | Reevaluar la estrategia de pruebas | Líder de QA |
| Nueva funcionalidad de alto riesgo identificada a mitad de ciclo | Añadirla al alcance de las pruebas | Líder de QA + Product Owner |
| Acción de mitigación atrasada | Escalar el retraso | Project Manager |

### 6. Aprobación

#### 6.1 Firmas

| Rol | Nombre | Firma | Fecha |
|---|---|---|---|
| Líder de QA | [Nombre, p. ej. Dimitri Sokolov] | ________________ | [Fecha, p. ej. 2025-01-15] |
| Project Manager | [Nombre, p. ej. Aisha Hassan] | ________________ | [Fecha, p. ej. 2025-01-15] |
| Product Owner | [Nombre, p. ej. Björn Andersson] | ________________ | [Fecha, p. ej. 2025-01-15] |
| Líder de Desarrollo | [Nombre, p. ej. Kenji Mori] | ________________ | [Fecha, p. ej. 2025-01-15] |
