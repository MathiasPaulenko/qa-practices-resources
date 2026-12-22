# Plantilla de Revisión y Aprobación de Casos de Prueba

### 1. Metadata de Revisión

| Campo | Valor |
|---|---|
| Proyecto / Módulo | [Checkout] |
| Sprint / Release | [Sprint 24] |
| Casos en revisión | [TC-101 … TC-112] |
| Autor | [Ana Gómez] |
| Peer reviewer | [Mei Wong] |
| Revisor técnico | [Luca Ferrero] |
| Aprobador | [QA Lead] |
| Fecha / ciclo de revisión | [AAAA-MM-DD / ciclo] |
| Herramienta de gestión | [Xray, TestRail] |

### 2. Checklist de Revisión

| # | Criterio | Pasa | Comentario |
|---|---|---|---|
| 1 | ID único vinculado a un requisito o story | [ ] | |
| 2 | Objetivo declarado en una oración | [ ] | |
| 3 | Precondiciones y entorno explícitos | [ ] | |
| 4 | Datos de prueba definidos y realistas | [ ] | |
| 5 | Pasos numerados y accionables, resultado verificable | [ ] | |
| 6 | Postcondiciones o cleanup documentados | [ ] | |
| 7 | Prioridad y tipo de prueba asignados | [ ] | |
| 8 | Escenarios negativos y de límite | [ ] | |
| 9 | Sin lenguaje vago como "se vea bien" | [ ] | |
| 10 | Sin duplicación de un caso existente | [ ] | |

### 3. Mapa de Trazabilidad

| Req | Caso(s) | Cobertura | Gap |
|---|---|---|---|
| REQ-001 | TC-101, TC-102 | Completa | — |
| REQ-002 | TC-103 | Parcial | Sin caso edge |
| REQ-003 | — | Ninguna | Sin caso de prueba |

### 4. Rúbrica de Calidad

| Criterio | Peso | Score 1 | Score 5 |
|---|---|---|---|
| Claridad | 25% | Pasos ambiguos | Cada paso verificable |
| Completitud | 25% | Secciones faltantes | Todo completo |
| Trazabilidad | 20% | Sin vínculo | Vínculo bidireccional |
| Ejecutabilidad | 20% | Necesita al autor | Lo ejecuta cualquiera |
| Cobertura | 10% | Solo happy path | Positivo, negativo, límite |

**Veredictos:** 4.5-5.0 Aprobado · 3.5-4.4 Aprobado con comentarios · 2.5-3.4 Revisar · <2.5 Rechazar.

### 5. Resumen de Scores

Los scores por criterio viven en la rúbrica de arriba; esta tabla recoge el resultado.

| Caso de prueba | Ponderado | Veredicto |
|---|---|---|
| TC-101 | | |

### 6. Flujo de Aprobación

| Etapa | Acción | Responsable |
|---|---|---|
| 1. Envío | El autor entrega el lote para revisar | Autor |
| 2. Revisión entre pares | El par corre checklist y rúbrica, registra feedback | Peer reviewer |
| 3. Revisión técnica | Exactitud, edge cases y entorno verificados | Revisor técnico |
| 4. Corrección | El autor corrige el feedback y reenvía | Autor |
| 5. Revisión final | El revisor confirma que los arreglos alcanzan | Peer reviewer |
| 6. Aprobación | Sign-off formal, casos liberados para ejecución | QA Lead |
| 7. Baseline | Los casos aprobados quedan versionados | QA Lead |

### 7. Registro de Sign-off

| Rol | Nombre | Decisión | Fecha |
|---|---|---|---|
| Autor | | Enviado | |
| Peer reviewer | | | |
| Revisor técnico | | | |
| QA Lead / Aprobador | | | |

### 8. Log de Feedback

Etiqueta cada hallazgo con una categoría — claridad, datos, estructura, cobertura o trazabilidad — más una severidad (alta, media o baja) y si sigue abierto o ya está resuelto.

| ID | Caso | Categoría | Sev. | Estado | Fix |
|---|---|---|---|---|---|
| FB-001 | | | | | |

