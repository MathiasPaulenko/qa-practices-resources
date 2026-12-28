# Testing manual vs automatizado: companion del experimento de costes

Companion ejecutable de [Manual Testing vs Automated Testing: cuándo compensa automatizar](https://qapractices.com/es/documentation/manual-testing-vs-automated-testing/) en QAPractices.

Los ejemplos corren contra el playground de registro publicado y determinista. No hace falta levantar un servidor local ni crear una cuenta de prueba.

## Contenido

| Archivo | Propósito |
|---|---|
| `tests/registration.spec.js` | Tres checks Playwright verdes: éxito estable, endurecimiento ante errores de servidor deterministas y límite del oracle en layout roto |
| `shared/registration.mjs` | Entrada con seed, filler del formulario, lector de submit y helper de retry compartidos |
| `scripts/measure-execution.mjs` | Repite cinco ejecuciones manual-paced y diez automatizadas, y escribe `evidence/execution-measurement.json` |
| `scripts/measure-hardening.mjs` | Compara una ruta naive de un solo submit con un retry acotado para errores de servidor |
| `scripts/capture-layout-evidence.mjs` | Demuestra que el check funcional pasa en `problem=layout-broken` y captura la evidencia visual |
| `scripts/capture-video-evidence.mjs` | Graba la evidencia en movimiento embebida en la guía: la carrera manual-paced vs automatizada y la secuencia de retry ante errores de servidor, como clips mp4 con composites de keyframes |
| `data/break-even-inputs.json` | Inputs transparentes de las curvas de coste; separa valores medidos y supuestos etiquetados |
| `scripts/render-break-even.mjs` | Regenera los SVG de break-even para desktop y móvil más `evidence/break-even-scenarios.json` desde el JSON |
| `evidence/` | Manifests versionados con seed, viewport, versiones, hashes y ejecuciones crudas |
| `assets/` | Evidencia visual generada: gráfico break-even, captura WebP del layout roto, clips mp4 de la carrera y del retry con sus composites de keyframes |

## Uso

```bash
npm install
npx playwright install chromium
npm test
```

Para reproducir las mediciones:

```bash
npm run measure
npm run measure:hardening
npm run capture:layout
npm run capture:video
npm run render:break-even
```

Todos los scripts de medición y captura escriben por defecto en `runs/<timestamp>/` y dejan intacta la evidencia canónica versionada. Al terminar, cada script imprime una comparación de la corrida nueva contra los archivos canónicos — medianas y campos clave en los manifiestos JSON, identidad de bytes en los artefactos deterministas como los SVG. Esa comparación es el contrato de reproducibilidad: las cifras de la guía no son sagradas, son re-medibles, y cualquier deriva aparece en el diff. Sobrescribir la evidencia canónica es una operación de mantenimiento que exige el flag explícito `--write-canonical` (por ejemplo `node scripts/render-break-even.mjs --write-canonical`) y solo debería ocurrir cuando la nueva corrida pretende convertirse en la verdad publicada.

Los scripts de captura convierten capturas y vídeo grabado con `ffmpeg`, así que necesitan el binario `ffmpeg` en el PATH del sistema. Los scripts de medición y los tests solo necesitan Node.js y el navegador Chromium de Playwright. La captura de layout aborta sin escribir nada si el fenómeno layout-broken no se manifiesta: sin clase `.problem-layout-broken` o con overflow horizontal cero no hay nada que valga la pena evidenciar. La captura de vídeo aplica la misma regla a la evidencia en movimiento: si las ejecuciones de la carrera no pasan con la referencia esperada, o la secuencia de retry deja de ser `server-error`, `server-error`, `success`, el script aborta antes de escribir cualquier mp4. El clip del retry se graba con 1.000 ms de latencia de servidor simulada y una pausa fija de visualización tras cada respuesta para que una persona pueda percibir los estados — sin la pausa el banner de error vive solo unos milisegundos porque el retry reenvía de inmediato. Ambas desviaciones quedan registradas en `evidence/video-capture-manifest.json`, y las cifras de tiempo de la guía salen de los scripts de medición con latencia cero, nunca de los clips.


## Checks discriminables

La suite no es teatro que solo puede salir verde. El test de endurecimiento falla si la secuencia sembrada deja de ser `server-error`, `server-error`, `success`; el test de layout falla si desaparecen la clase layout-broken o el oracle funcional de éxito. Esos son los dos comportamientos que una verificación puede sabotear para comprobar que la suite detecta el cambio.

## Qué muestra la evidencia actual

Medido el 2026-12-27 con Playwright 1.66.1, Chromium 161.0.8219.4 y Node.js 26.13.1:

- Flujo estable, mediana solo de interacción: **15.545 ms** para la referencia manual-paced de límite inferior en 5 repeticiones sin errores; **2.178 ms** para la ejecución directa con Playwright en 10 repeticiones.
- Con `errorRate=50`, los tres primeros intentos sembrados son `server-error`, `server-error`, `success`. La ruta naive queda en rojo tras 2.202 ms; la ruta con retry acotado llega al éxito en 3.178 ms.
- Con `problem=layout-broken`, el oracle funcional sigue pasando con referencia `REG-7568A6E1` mientras la captura muestra 129 px de overflow horizontal y contenido del formulario visiblemente recortado.

El número manual-paced no es un estudio de tiempos humanos. Es un límite inferior repetible que teclea sin errores y excluye carga de página, reset del entorno, juicio exploratorio y reporte de resultados. Úsalo para entender la forma de la curva de coste y luego reemplaza los inputs de `data/break-even-inputs.json` con tiempos de tu propia suite.
