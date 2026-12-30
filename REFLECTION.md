# Prometheus · Reflexión sobre operaciones y estados instrumentales

**Resultado.** La composición permite elegir y alcanzar estados que nunca recibieron premio. La utilidad del estado depende de la experiencia. El operador que construye y compara posibilidades es explícito. El ensayo deja abierta la emergencia espontánea del propio operador y no demuestra transferencia entre dominios sin correspondencias.

[Protocolo](PROTOCOL_REFLECTION.md) inicial en ef218aa. Congelación del motor, generador, pruebas y control adicional de informante en 2ba5b84. Desarrollo con 0–19, evaluación con 91000–91039 después de congelar. Se usó el mismo evaluador con el motor 707a5df y con la extensión. Todos los agregados comunes de la referencia coinciden con el brazo ordinario. Los [resúmenes original](results/reflection/original-summary.json) y [nuevo](results/reflection/reflection-summary.json) incluyen la huella del módulo cargado. Los archivos [original](results/reflection/original.json.gz) y [nuevo](results/reflection/reflection.json.gz) conservan los ensayos por semilla y paso.

## Qué se programó y qué aprendió

- La pregunta interna es una relación abierta entre familia, señales, operaciones admisibles y progreso. El usuario del API ofrece operaciones y comunica el resultado. La tarea superior y los rasgos booleanos vienen dados. El motor no conoce el generador. Dos resultados consecutivos coincidentes para un mismo estado y operación permiten reconocer una regularidad por la función de fuerza previa. La contradicción corta la serie. Un resultado fallido sin sucesor o sin cambio inhibe el enlace.
- Se añadió una lectura sucesora explícita al aprendizaje de operaciones. Cada enlace, coste y frecuencia se adquiere mediante episodios. No se infiere causalidad de la proximidad de turnos. El módulo de trayectorias compone hacia atrás desde progreso. Cada composición puede tomar otra composición como parte. El orden diseñado favorece el producto de frecuencias, menor suma de costes, soporte y finalmente orden de etiquetas. Se reutilizan fuerza y atención competitiva. Las frecuencias multiplicadas son una estimación heurística, sin calibración probabilística.
- La composición reconstruye caminos completos nunca enseñados como tales. Si gana uno indirecto se adopta su primer sucesor como meta temporal y se elige la primera operación. El contenido concreto de la meta depende de los enlaces aprendidos. La conversión en intención y la autorización para actuar son explícitas y están acopladas. Tras la acción se contrasta el sucesor y se vuelve a decidir. No hay una pila de planes persistentes.
- Máximo de 64 transiciones por contexto y familia, cuatro continuaciones por estado, ocho pasos, 4360 unidades de reflexión por decisión, una intención vigente por familia y cuatro trazas recientes. Se excluyen ciclos. Se reutiliza la última pregunta idéntica con idéntica evidencia. Cambiar de familia aísla la consulta. Una nueva decisión de la misma familia sustituye la intención pendiente. No hay caducidad por reloj. La memoria finita puede olvidar evidencia.
- Las observaciones lingüísticas siguen en el motor asociativo. Las lecturas internas, las predicciones de primer y segundo orden, las simulaciones y el resultado comunicado se inspeccionan por separado. El llamador es responsable de aportar datos reales a learn. El simulador no llama a learn. Una hipótesis lingüística requiere resolución externa para acreditar su acierto. El registro no autentica al llamador ni garantiza que una observación sea verdadera.

## Evaluación reservada

Cada dominio sintético cambia las etiquetas y la asignación de operaciones. Se enseñan enlaces aislados en orden aleatorio, dos veces cada uno. Las rutas principales requieren de dos a cuatro pasos. Una decisión correcta permite progresar sin regresar al estado de partida. El éxito exige llegar efectivamente en ocho acciones como máximo. Los ensayos repetidos dentro de una semilla comparten memoria.

| Condición | 707a5df | Reflexión habilitada |
|---|---:|---:|
| A · Composición | 11/40 | 40/40 |
| A · Con opción de abstenerse | 9/40 | 40/40 |
| A · Directo | 40/40 | 40/40 |
| A · Sin ruta | 0/40 | 0/40 |
| A · Señal inicial desconocida | 9/40 | 26/40 |
| A · Informante simulado | 40/40 | 40/40 |
| B · Directo bloqueado | 5/40 | 40/40 |
| B · Directo caro | 40/40 | 40/40 |
| C · Evidencia local completa | 10/40 | 40/40 |
| C · Falta un estado | 5/40 | 6/40 |
| D · Sin cambios | 90/240 | 240/240 |
| D · Cambio de transición | 45/240 | 200/240 |
| D · Cambio terminal | 45/240 | 200/240 |
| D · Desplazamiento | 22/40 | 40/40 |
| E · Refutación sin alternativa | 0/240 | 0/240 |
| F · Copias equivalentes | 15/40 | 40/40 |

**A y B.** El informante perfecto simulado costaba 30. La referencia consultó en los 40 casos y el brazo intacto resolvió los 40 internamente. No hubo contacto con servicios o personas. En el control sin ruta hubo 17 abstenciones correctas en 40 casos. Sin plan aún puede actuar la política previa. Con señal desconocida el primer paso depende de esa política y después pueden reaparecer señales conocidas. En cada condición B hubo 80 adopciones de meta intermedia, todas ejecutadas, alcanzadas y seguidas de éxito. Son eventos, no conceptos distintos. En B caro, el coste del entorno bajó de 1200 a 233.

**C.** Con y sin enseñanza fuente se obtuvieron exactamente 40/40 con evidencia local y 6/40 al retirar un estado. No hay ventaja atribuible a la fuente. Los estados se enlazan por igualdad exacta. Falta investigar cómo reconocer equivalencias relacionales sin un diccionario impuesto.

**D y E.** En ambos cambios con alternativa se falló la primera ronda y se abandonó la vía inválida en la siguiente en las 40 semillas. Las cinco rondas restantes tuvieron éxito. Cambiar de familia no trasladó el plan. En E las 40 predicciones iniciales incluían un enlace falso. Veinte consultas por mundo conservaron la base, las repeticiones no recompusieron rutas y las elecciones sin resultado no dieron crédito. La contradicción retiró la ruta, aunque la política ordinaria pudo reintentar el enlace inválido (58 ejecuciones en 40 mundos). Inhibir la simulación no garantiza abstención.

**F.** Bloquear la lectura, la composición o la adopción de metas dejó 15/40 en cada brazo. Intercambiar señales dio 0/40. Sin adopción se conservó la misma ruta propuesta en 120/120 decisiones aisladas y se ejecutó la política ordinaria. Esto prueba el efecto de permitir actuar sobre el plan. No aísla una ventaja de representar explícitamente la meta frente a ejecutar la misma ruta sin nombrarla.

## G · Economía

| Acumulado por política principal | Original | Intacta |
|---|---:|---:|
| Éxitos en 1440 ensayos | 386 | 1032 |
| Decisiones correctas / errores / abstenciones | 1106 / 1485 / 136 | 3023 / 610 / 115 |
| Coste del entorno | 7207 | 7089 |
| Primer orden | 186121 | 262157 |
| Segundo orden | 27734 | 37408 |
| Trabajo reflexivo | 0 | 315897 |

Se registraron 3748 consultas internas y 10106 construcciones de ruta, con profundidad máxima 7. De 2128 metas adoptadas y usadas se alcanzaron 2069, se descartaron 59 y 1919 se alcanzaron en ensayos exitosos. El cómputo interno medido subió de 213855 a 615462 unidades, unas 1,61 soluciones adicionales por mil unidades extra. En A directo se gastaron 1710 unidades reflexivas sin ganar aciertos. Los totales ponderan más las condiciones de seis rondas y excluyen enseñanza y diagnósticos. Los contadores no cubren toda la E/S, serialización o CPU. No se midieron julios ni se demostró ahorro energético.

## Diálogo y reproducción

Desde el padre del paquete, ejecutar `python -m micro_cognitive_engine --dialogue --reflective`. Una entrada con signo de interrogación activa la consulta. Usar `/mente` para la última decisión, `/ruta` para evidencia lingüística y `/operaciones` o `--operations` para el registro. En reflections, question conserva lectura y contexto, selected y alternatives anidan composition y provenance, inhibited explica exclusiones, base_action y chosen_action permiten comparar políticas, goal identifica el sucesor y status y outcome muestran la revisión. Los identificadores pueden sobrevivir a los episodios originales por el límite de retención.

En diálogo opcional se elige entre reflexionar y continuar mediante el regulador previo, según recuperación y coste. Si la evocación queda inconclusa y hay presupuesto, se registra esa lectura antes de explorar. La alternativa de exploración ya existía. Las pruebas controladas muestran que la misma selección puede aprender preferencias por preguntar, dormir o abstenerse cuando se ofrecen y se da retroalimentación. Esas cinco opciones no compiten juntas en el diálogo. A–G fuerzan las intervenciones y no validan la eficiencia de la elección autónoma ni la fluidez conversacional.

Desde la raíz del repositorio en PowerShell, con Python 3.12 y pytest disponibles, para repetir con el generador congelado y el motor anterior en otro directorio:

```powershell
git checkout 2ba5b84 --detach
$base = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
git worktree add --detach "$base/micro_cognitive_engine" 707a5df
$env:PYTHONPATH = $base
py -3.12 examples/evaluate_reflection.py --baseline --held-out --output original.json
$env:PYTHONPATH = (Resolve-Path ..).Path
py -3.12 -m pytest -q
py -3.12 examples/evaluate_reflection.py --held-out --output reflection.json
```

Omitir `--held-out` para desarrollo. Los 382 controles incluyen las 336 pruebas anteriores. Las conclusiones se limitan al comportamiento funcional observado.
