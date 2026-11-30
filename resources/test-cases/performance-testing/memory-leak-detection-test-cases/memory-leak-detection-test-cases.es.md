# Casos de Prueba de Fugas de Memoria

## Visión General

Una vez pasé dos días persiguiendo una fuga en un servicio de Node.js. El culpable era una clausura (`closure`) dentro de un `setInterval` que retenía una referencia a un caché de 50 MB. Para cuando lo encontré, el contenedor se reiniciaba cada tres horas.

Lo peligroso es la forma del fallo: ninguna solicitud individual se rompe. La memoria sube, las respuestas se van haciendo más lentas y, al final, el sistema operativo mata el proceso. Por eso estos casos se convirtieron en la lista de verificación que ejecuto antes de cualquier entrega donde la memoria pueda ser un problema.

Cada uno cubre un lugar concreto donde se esconde una fuga: una ruta del frontend, un controlador del backend, un temporizador, un listener de eventos del DOM o una aplicación móvil que vuelve de segundo plano. Los casos usan Chrome DevTools, `process.memoryUsage()`, `heapdump`, Valgrind y Xcode Instruments. Cada caso tiene precondiciones, datos de prueba, pasos y un resultado esperado que le puedo mostrar a un desarrollador.

![Flujo de detección de fugas de memoria: establecer una línea base, aplicar carga, capturar el heap, comparar y analizar, aislar la causa raíz, corregir y verificar en CI](/assets/images/diagrams/memory-leak-detection-flow.svg)

Para una cobertura más amplia de rendimiento, consultá la [Guía de pruebas de rendimiento](/es/documentation/performance-testing-guide) y la [Guía de pruebas de carga con k6](/es/documentation/load-testing-with-k6).

## Cuándo Usar

Uso esta suite cuando un cambio puede mantener objetos vivos más tiempo del que deberían. En la práctica, los disparadores son bastante poco glamorosos:

- **Entregas importantes:** una funcionalidad nueva, una actualización de dependencia o un cambio de framework es la forma más rápida de introducir una fuga.
- **Después de actualizar dependencias:** una versión nueva puede retener objetos que la vieja liberaba. Una vez tracé una fuga a una actualización de parche de una librería de registro.
- **Durante pruebas de resistencia:** si un servicio corre 24 horas, espero que su gráfico de memoria se mantenga plano. Una subida lenta es la firma de una fuga.
- **Validación post-incidente:** después de un incidente relacionado con memoria, vuelvo a correr el caso exacto que lo reprodujo antes de dar la corrección por terminada.
- **Prevención de regresión:** verificaciones automáticas de memoria en CI frenan fugas antes de que lleguen a producción.
- **Entregas de apps móviles:** iOS y Android terminan apps que cruzan los límites de memoria del sistema; una ejecución de 10 minutos en dispositivo real nos salvó más de una vez.

## Casos de Prueba

Yo fijo el entorno de ejecución antes de confiar en una comparación de memoria. Los scripts del companion usan Node.js 20+ y Playwright 1.48+; las filas de carga y análisis nativo citan k6 v1.8.3 y Valgrind 3.28.0. Una actualización de V8 o del compilador puede mover el heap por sí sola, así que no comparo capturas entre versiones descontroladas.

### Casos de Borde y Valores Límite

La mayoría de las ejecuciones funcionales terminan demasiado rápido para exponer estos extremos. Mantengo esta lista corta junto a la suite porque suele ser la que obliga a una fuga a hacerse visible.

| Escenario | Entrada | Tipo de Límite | Resultado Esperado | Nota de Automatización | Prioridad |
|---|---|---|---|---|---|
| Forzar la recolección de basura antes de la captura | `global.gc()` o la opción `--expose-gc` | Condición de línea base del GC | La captura refleja objetos retenidos, no basura transitoria | Node.js 20+ / --expose-gc | Alta |
| Ejecutar la carga de trabajo con cero iteraciones | 0 acciones repetidas | Límite inferior | La línea base se captura sin crecimiento | Línea base manual o automatizada | Media |
| Ejecutar la carga de trabajo en la capacidad máxima declarada | 1,000 iteraciones o pico de VUs | Límite superior | El crecimiento de memoria se mantiene bajo el umbral (ej. < 10%) | k6 v1.8.3 / Playwright 1.48+ | Alta |
| Captura después de ciclos de montaje/desmontaje | 100 ciclos de montaje/desmontaje | Límite de ciclo de vida | La cantidad de listeners y nodos DOM vuelve a la línea base | Playwright 1.48+ | Alta |
| Comparación del heap entre versiones de librería | Versión vieja vs nueva | Límite de versión | La nueva versión no retiene objetos extra bajo la misma carga | Comparación manual | Media |

### TC-001: Capturar una imagen base del heap

Antes de probar una fuga, necesito una línea base limpia. Este caso fuerza un GC y guarda la captura del heap para que el resto de la suite tenga con qué comparar.

| ID | Escenario | Precondiciones | Datos de Prueba | Pasos | Resultado Esperado | Notas de Automatización | Prioridad |
|---|---|---|---|---|---|---|---|
| TC-001 | Capturar una imagen base del heap | Aplicación recién iniciada; sin sesiones activas | N/A | 1. Iniciar la aplicación en modo producción.<br>2. Abrir la pestaña Memory de DevTools o ejecutar `node --heapsnapshot-near-heap-limit=1`.<br>3. Forzar GC y capturar el heap.<br>4. Registrar el tamaño total del heap. | El tamaño del heap está dentro de la línea base documentada para el entorno. | Manual / Node.js 20+ | Alta |

### TC-002: Detectar acumulación de nodos DOM en una SPA

Las SPA pierden memoria cuando los componentes retienen referencias a nodos DOM después de desmontar. Este caso fuerza un bucle de transiciones de ruta y verifica que los nodos desconectados no se acumulen.

| ID | Escenario | Precondiciones | Datos de Prueba | Pasos | Resultado Esperado | Notas de Automatización | Prioridad |
|---|---|---|---|---|---|---|---|
| TC-002 | Detectar acumulación de nodos DOM desconectados | SPA con transiciones de ruta; DevTools abierto | 50 transiciones entre `/list` y `/detail` | 1. Tomar captura base en `/list`.<br>2. Navegar a `/detail` y volver 50 veces.<br>3. Forzar GC y tomar segunda captura.<br>4. Comparar tamaño del heap y nodos DOM desconectados. | La diferencia de heap es < 10% de la línea base. No se retienen nodos DOM desconectados. | Playwright 1.48+ | Alta |

### TC-003: Validar la estabilidad de memoria en una sesión larga

Una ejecución de cuatro horas revela fugas que una prueba de cinco minutos no detectaría. Este caso registra el tamaño del heap a intervalos y rechaza cualquier crecimiento mayor a 5 MB por hora.

| ID | Escenario | Precondiciones | Datos de Prueba | Pasos | Resultado Esperado | Notas de Automatización | Prioridad |
|---|---|---|---|---|---|---|---|
| TC-003 | Validar estabilidad de memoria por 4 horas | Usuario autenticado; tareas en segundo plano corriendo | Sesión realista con acciones cada 5 minutos | 1. Loguearse y registrar tamaño inicial del heap.<br>2. Realizar acciones cada 5 minutos por 4 horas.<br>3. Registrar tamaño final del heap y calcular tasa de crecimiento. | La tasa de crecimiento es < 5 MB/hora. Sin errores `OutOfMemory` en logs. | k6 v1.8.3 / Prueba de resistencia manual | Alta |

### TC-004: Verificar la limpieza de listeners al desmontar

Los listeners de eventos que no se limpian son una de las fugas más fáciles de arreglar y una de las más fáciles de pasar por alto. Este caso monta y desmonta un componente 100 veces.

| ID | Escenario | Precondiciones | Datos de Prueba | Pasos | Resultado Esperado | Notas de Automatización | Prioridad |
|---|---|---|---|---|---|---|---|
| TC-004 | Verificar limpieza de listeners de eventos | Componente con listeners de eventos; DevTools abierto | 100 ciclos de montaje y desmontaje | 1. Registrar cantidad de listeners de eventos activos en la línea base.<br>2. Montar y desmontar el componente 100 veces.<br>3. Forzar GC y comparar la cantidad. | La cantidad de listeners de eventos activos vuelve a la línea base después de desmontar. | Playwright 1.48+ | Alta |

### TC-005: Detectar crecimiento del heap del backend bajo carga

Las fugas del backend quedan ocultas hasta que hay carga. Este caso envía 1,000 solicitudes durante 30 minutos y mide `heapUsed` para probar que el servicio no retiene objetos mientras procesa tráfico.

| ID | Escenario | Precondiciones | Datos de Prueba | Pasos | Resultado Esperado | Notas de Automatización | Prioridad |
|---|---|---|---|---|---|---|---|
| TC-005 | Detectar crecimiento del heap en backend | Servicio API corriendo; generador de carga disponible | 1,000 solicitudes durante 30 minutos | 1. Registrar `heapUsed` base con `process.memoryUsage()`.<br>2. Enviar carga sostenida por 30 minutos.<br>3. Forzar GC y registrar `heapUsed` final. | El crecimiento del heap es < 20% de la línea base. Ninguna categoría de objetos crece > 50%. | k6 v1.8.3 + volcado de heap en Node.js 20+ | Alta |

### TC-006: Validar la recuperación de memoria en una aplicación móvil

Las aplicaciones móviles se cierran en segundo plano si la memoria no baja después de un flujo. Este caso verifica la recuperación después de volver a la pantalla de inicio.

| ID | Escenario | Precondiciones | Datos de Prueba | Pasos | Resultado Esperado | Notas de Automatización | Prioridad |
|---|---|---|---|---|---|---|---|
| TC-006 | Validar recuperación de memoria móvil | Dispositivo físico iOS o Android; aplicación instalada | 10 minutos de flujo típico de usuario | 1. Abrir la aplicación y registrar memoria base.<br>2. Completar un flujo típico.<br>3. Volver a la pantalla de inicio y esperar 60 segundos.<br>4. Registrar memoria final. | La memoria vuelve a un valor cercano a la línea base. El sistema operativo no cierra la aplicación. | Perfilado manual en dispositivo | Alta |

### TC-007: Aislar una fuga en una versión específica de librería

Cuando el único cambio es una actualización de dependencia, la fuga probablemente está ahí. Este caso corre la misma carga en dos versiones y compara los grafos de retención.

| ID | Escenario | Precondiciones | Datos de Prueba | Pasos | Resultado Esperado | Notas de Automatización | Prioridad |
|---|---|---|---|---|---|---|---|
| TC-007 | Aislar una fuga en una versión de librería | Dos builds de CI: versión vieja y nueva de la librería | Carga idéntica para ambas versiones | 1. Correr la misma carga en la versión vieja por 1 hora.<br>2. Capturar un volcado de heap.<br>3. Repetir en la versión nueva.<br>4. Comparar grafos de retención. | La versión nueva no retiene objetos extra de librería que la vieja libera. | Node.js 20+ `v8.writeHeapSnapshot()` / Valgrind 3.28.0 | Media |

### TC-008: Fallar el build de CI por regresión de memoria

El mejor momento para frenar una fuga es antes de integrar el cambio. Este caso falla el build cuando el crecimiento de memoria supera el 10% respecto al build verde anterior.

| ID | Escenario | Precondiciones | Datos de Prueba | Pasos | Resultado Esperado | Notas de Automatización | Prioridad |
|---|---|---|---|---|---|---|---|
| TC-008 | Fallar build de CI por regresión de memoria | Pipeline de CI puede correr navegador headless o pruebas de API | Línea base del build verde anterior | 1. Correr una carga estandarizada en CI.<br>2. Capturar `process.memoryUsage().heapUsed` o `performance.measureUserAgentSpecificMemory()`.<br>3. Comparar contra la línea base anterior.<br>4. Fallar si el crecimiento supera el 10%. | El build pasa cuando la memoria es estable; falla con mensaje descriptivo si supera el umbral. | GitHub Actions ubuntu-24.04 / Playwright 1.48+ | Alta |

## Mejores Prácticas

1. Forzar siempre la recolección de basura antes de tomar una captura del heap. De lo contrario medís objetos transitorios, no fugas reales.
2. Perfilar builds de producción, no builds de desarrollo con recarga en caliente y mapas de fuentes. Los builds de desarrollo inflan memoria y ocultan el patrón real.
3. Probar con datos similares a producción. Los conjuntos de datos pequeños esconden problemas de retención; cargo al menos 10,000 registros realistas antes de confiar en una captura.
4. Enfocarse en nodos DOM desconectados en SPAs y clausuras en servicios de larga duración. Esos dos patrones representan la mayoría de las fugas que encontré.
5. Monitorear RSS, memoria externa y heap en Node.js. Una fuga de búferes puede no mostrarse en el heap, pero sí en RSS.
6. Mantener una línea base conocida en el control de versiones y compararla en CI. Sin línea base estás adivinando.
7. Usar dispositivos reales o emuladores con versiones idénticas del SO para pruebas móviles. El manejo de memoria difiere entre versiones de Android y versiones de iOS.

## Errores Comunes

1. Confundir crecimiento intencional del caché con una fuga ilimitada. Un caché que se detiene en su límite está bien; uno que crece para siempre no.
2. Perfilar builds de desarrollo en lugar de producción. La recarga en caliente y los mapas de fuentes cambian el perfil de memoria por completo.
3. Ignorar clausuras y referencias de funciones retenidas en temporizadores o streams. Mi búsqueda de dos días en `setInterval` fue exactamente esto.
4. Perfilar solo el proceso principal en una arquitectura de microservicios. Los procesos worker y las colas en segundo plano también pierden memoria; no solo el proceso principal.
5. Tomar capturas sin forzar primero la recolección de basura. Terminás persiguiendo objetos que de todas formas se hubieran limpiado.
6. Depender solo de pruebas manuales y perder regresiones lentas. Las fugas que crecen 1 MB por hora son invisibles en una prueba manual de 5 minutos.

## Recursos Relacionados

- [Guía de pruebas de rendimiento](/es/documentation/performance-testing-guide)
- [Lista de verificación de pruebas de rendimiento](/es/checklists/performance-testing-checklist)
- [Pruebas de carga con k6](/es/documentation/load-testing-with-k6)
- [Casos de prueba de rendimiento y carga](/es/test-cases/performance-load-testing-test-cases)
- [Hub de pruebas de rendimiento](/es/topics/performance-testing)
- [Casos Imprimibles y Scripts de Ejemplo (Companion)](https://github.com/MathiasPaulenko/qa-practices-resources/tree/main/resources/test-cases/memory-leak-detection-test-cases)

## Preguntas Frecuentes

### ¿Cuál es la diferencia entre crecimiento de memoria y una fuga de memoria?

El crecimiento se detiene en el límite que configuraste. Un caché que llena 100 MB y se mantiene ahí es crecimiento. Una fuga sigue más allá del límite y no devuelve la memoria después de terminar el trabajo.

### ¿Debería perfilar en la máquina del desarrollador o en CI?

Ambas. El perfilado local sirve para encontrar rápido la causa raíz. El perfilado en CI detecta regresiones en cada build. Necesito ambos: local encuentra la fuga, CI se asegura de que no vuelva.

### ¿Qué herramientas usar para fugas de memoria en Node.js?

Mi conjunto habitual: `--expose-gc` para forzar GC, `heapdump` para capturas de heap, `clinic.js` para diagnósticos y `0x` para flame graphs. Si sospecho de un add-on nativo, cambio a Valgrind o AddressSanitizer.

### ¿Cuánto tiempo debería correr una prueba de fuga de memoria?

La duración debería coincidir con la sesión de producción que te importa. Para servicios de backend, 30 minutos a 4 horas es común; empiezo con 30 minutos y extiendo solo si veo deriva. Para aplicaciones móviles, 10–30 minutos de uso real suele ser suficiente porque el sistema operativo cierra la aplicación rápidamente cuando la memoria sube.

## Referencias

- [Chrome DevTools: Fix memory problems](https://developer.chrome.com/docs/devtools/memory-problems) — capturas de heap, allocation timelines y nodos DOM desconectados.
- [Node.js `process.memoryUsage()`](https://nodejs.org/api/process.html#processmemoryusage) — campos RSS, `heapTotal`, `heapUsed`, memoria externa y `arrayBuffers`.
- [Node.js `v8.writeHeapSnapshot()`](https://nodejs.org/api/v8.html#v8writeheapsnapshotfilename) — generación programática de capturas de heap.
- [Manual de Valgrind](https://valgrind.org/docs/manual/manual.html) — Memcheck para analizar fugas en código nativo y a nivel de sistema.
- [Notas de la versión k6 v1.8.3](https://github.com/grafana/k6/releases/tag/v1.8.3) — versión de generación de carga citada en las notas de automatización.
- [Notas de la versión Valgrind 3.28.0](https://valgrind.org/docs/manual/dist.news.html) — versión de análisis nativo citada en las notas de automatización.
