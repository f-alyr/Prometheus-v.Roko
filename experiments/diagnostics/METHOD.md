# Diagnóstico de la integración · método

Escrito el 30-12-2026, antes de ejecutar el instrumento. Parte de `0339d46` y de [los resultados publicados](../integration/README.md). Solo se diagnostica: no hay cambios en el motor, soluciones, variantes ni ablaciones.

## Instrumento

`diagnose.py` repite una vez las 16 vidas publicadas (semillas 160–167, dos motores). Reutiliza sin copiarlos `pilot.live`, `pilot.perform`, `world.py` y `adapter.py`.

- **Observadores externos.** Envuelven en memoria, dentro del proceso de cada vida, `perform`, `decide`, `observe`, `reflect` y `deficit`. Devuelven lo mismo que recibieron.
- **Lectura aparte.** Leen SQLite con otra conexión `mode=ro`, que no pasa por el contador de instrucciones del motor.
- **Equivalencia.** Cada vida debe ser idéntica a la de `results.json`, salvo tiempos y rutas. Deben coincidir además las huellas de motores e instrumento. Si algo difiere, no se guarda nada.
- **Recuento.** Decisiones, errores, primeros intentos y trabajo se vuelven a sumar desde los observadores y se contrastan con cada tarea publicada.
- **Depuración.** Solo con la semilla 108, que ya era de desarrollo.

La verdad del mundo (ley, condición, excepción) la usa solo el evaluador.

## Hipótesis y qué las contradiría

| | Hipótesis | Medida | La contradice |
|---|---|---|---|
| 1a | El primer dominio se pierde por la ventana de 64 | Cada episodio borrado: tabla, regla y fase que lo desplaza | Evidencia de A presente al empezar `retencion_A`, o borrada por otra regla |
| 1b | Se perdió algo que se sabía | Dominio previo de cada condición | Condiciones que nunca se dominaron |
| 1c | Algo de A sigue guardado, pero no se puede usar | Objetos y tareas de A guardados, y su procedencia viva | Ningún resto de A en la base |
| 2a | La variación falla por falta de contraste disponible | Acierto según la evidencia conservada | Mismo acierto con contraste y sin él |
| 2b | Hay contraste, pero no se abre la región o no alcanza el umbral | Apertura, camino y ganancia del rasgo decisivo frente a `log(1+candidatos)` | Rasgo decisivo casi siempre en el camino |
| 2c | La excepción pierde ante la operación frecuente, sin que se mire el rasgo | Acción elegida, historial de la frecuente, vetos | Excepción vetoada o rasgo raro en el camino |
| 3 | `representacion` reúne causas distintas | Cascada de abajo | Una sola causa en casi todos los errores |
| 4a | En rutas, el sobrecoste viene de la capa y no de los reintentos | Trabajo por etapa y tipo de intento | Sobrecoste concentrado en reintentos |
| 4b | Los errores iniciales aparecen al combinar lecturas, no en la reflexión | Qué proponía la reflexión y qué lo superó | Reflexión sin ruta o con otra propuesta |

## Definiciones

**Borrado.** Al superar 64 filas, el motor borra primero las repeticiones sustituidas (más de 4 en el mismo estado exacto) y después las más antiguas. Se anota cuál de las dos reglas actuó.

**Condición.** La clave del evaluador: dominio, posición, ley en la variación y motivo.

**Dominada.** Las dos últimas veces que se llegó a esa condición de forma autónoma, el primer intento fue correcto. Mide conducta, no comprensión.

**Reencuentro.** Primera llegada a cada condición dentro de una fase. Evita contar lo reaprendido en la propia fase.

**Disponible, accesible, usado.**

| Nivel | Criterio |
|---|---|
| Disponible | Hay en la base un éxito de la acción correcta en esa condición |
| Accesible | Ese éxito entra en las filas que el motor lee al decidir. En el contraste: misma acción y misma operación anterior |
| Usado | La acción correcta tiene la mejor lectura |

**Contraste de la variación.** Sobre las filas conservadas:

| Nivel | Criterio |
|---|---|
| Ninguno | Ningún éxito de la variante correcta en esta condición |
| Solo éxito | Lo hay, sin fracaso informativo |
| Contraste | Además, un fracaso de la otra variante en esta condición, o de la correcta en la opuesta |

**Cascada de errores.** Cada decisión errónea recibe la primera causa que se cumpla:

| Causa | Criterio | Señala |
|---|---|---|
| `veto` | Toda acción correcta estaba vetada | Selección |
| `sin_lectura` | La correcta no tiene tasa: nada que leer | Ausencia |
| `no_ejecutada` | Su lectura era mayor que la de la elegida | Selección o ejecución |
| `empate` | Lecturas iguales, decide el orden o el coste | Selección |
| `solo_fracasos` | La lectura de la correcta tiene tasa 0 | Alcance |
| `mezcla` | Tasa entre 0 y 1: éxitos y fracasos sin separar | Representación |
| `rival` | Tasa 1 y aun así la elegida la supera | Comparación |

Se cruza con la etiqueta original, el tipo de paso y la fase. Se anota aparte si la acción elegida **ya había sido rechazada** en esa misma posición de la tarea.

**Coste.** Trabajo lógico declarado, tomado antes y después de cada decisión y observación. Se reparte por etapa y por primer intento correcto, primer intento erróneo y reintento.

## Límites previstos

- Es observacional. Localiza dónde se pierde la respuesta correcta, pero no demuestra que cambiar esa etapa la recuperase.
- La cascada es ordenada: una decisión puede cumplir varias causas y solo cuenta la primera.
- Son las mismas vidas ya publicadas. Explica esos resultados y no los replica en otros mundos.
- El motor estable no declara etapas internas ni posición. Algunas medidas solo existen para el integrado.

## Ajustes tras depurar con 108

Hechos antes de abrir 160–167. No cambian hipótesis ni definiciones. Añaden:

- El motivo del veto cuando recae sobre la acción correcta (`state` o `condition`) y la última decisión de cada tarea fallida.
- La regla que decide un empate: menor coste u orden.
- Si la evidencia leída de la acción elegida incluye esta condición (`propia`) o solo otras (`ajena`).
- Filas y candidatos al medir la ganancia de la variación.
