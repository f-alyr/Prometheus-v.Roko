# Integración cognitiva · resultados

El motor integrado completa 470 de 640 tareas autónomas y el estable, 241. Lo hace con casi el mismo trabajo total y mejora en las ocho semillas. Se cumplen los cinco criterios congelados y los tres más estrictos.

Tres límites condicionan esa lectura:

- **La mejora está en los procedimientos.** En las rutas, donde actúan las metas, ambos completan las mismas tareas. El integrado acierta menos al primer intento y gasta 2,4 veces el trabajo del estable.
- **Ninguno muestra haber aprendido la condición interior ni la excepción.** El integrado sigue mejor la secuencia y suele resolver la variación probando.
- **No se sabe qué causa la mejora.** El integrado recibe también un estado plano más limpio, y esta comparación no separa ese efecto del de las ocho capacidades.

Medición única del 30-12-2026 con las semillas reservadas 160–167, según [PROTOCOL.md](PROTOCOL.md). Las huellas de ambos motores se comprobaron antes de abrirlas y coinciden con las congeladas en `6c61546`. Datos completos en `results.json`. Codex reprodujo las 16 vidas con `--reservas --check` y obtuvo resultados idénticos en los campos comparados. Verificó los recuentos de las 1280 tareas autónomas desde los registros de ejecución. Las 477 pruebas de esta rama pasaron antes y después de medir.

## Criterios

| Criterio | Exigido | Obtenido | Se cumple |
|---|---|---|---|
| M · Mejora | Media ≥ +0,05 y 7 de 8 semillas | +0,358 y 8 de 8 | Sí |
| C · Conservación | Ninguna fase pierde más de 0,05 de media. Diálogo sin pérdidas | Peor fase, 0,000. Diálogo, 88 de 88 en ambos | Sí |
| K · Coste por tarea resuelta | ≤ 1,5 veces el estable | 0,507 | Sí |
| U · Uso | Cada capacidad en 6 de 8 semillas | Las ocho, en 8 de 8 | Sí |
| I · Integridad | Ninguna violación y mismas entradas | 0 violaciones, 0 entradas distintas | Sí |

Ocho diferencias positivas de ocho equivalen a p = 0,004 en la prueba de signos unilateral.

**Criterios más estrictos**, fijados también antes de medir:

| Criterio | Obtenido | Se cumple |
|---|---|---|
| Mejora de al menos diez puntos | +35,8 de media. La menor, +21,3 | Sí |
| Coste por solución no superior al estable | Entre 0,391 y 0,738 según la semilla | Sí |
| Ninguna pérdida en el primer intento de las excepciones | 0 de 48 el estable, 2 de 52 el integrado | Sí, pero **no informa**: el estable está en cero y no se podía perder nada |

Cumplirlos todos no implica recomendar la integración, como fija el protocolo.

## Resultados por semilla

| Semilla | Estable | Integrado | Diferencia, puntos | Coste por solución, razón |
|---|---:|---:|---:|---:|
| 160 | 32 de 80 | 63 de 80 | +38,8 | 0,475 |
| 161 | 36 | 53 | +21,3 | 0,738 |
| 162 | 23 | 59 | +45,0 | 0,391 |
| 163 | 27 | 59 | +40,0 | 0,461 |
| 164 | 23 | 55 | +40,0 | 0,428 |
| 165 | 34 | 61 | +33,8 | 0,597 |
| 166 | 31 | 58 | +33,8 | 0,529 |
| 167 | 35 | 62 | +33,8 | 0,585 |
| **Total** | **241 de 640 (37,7 %)** | **470 de 640 (73,4 %)** | **+35,8** | **0,507** |

## Resultados por fase

| Fase | Estable | Integrado | Semillas a favor / igual / en contra |
|---|---:|---:|---:|
| `autonoma_A` | 41 de 128 | 95 de 128 | 8 / 0 / 0 |
| `cambio_A` | 30 de 96 | 69 de 96 | 6 / 1 / 1 |
| `retorno_A` | 22 de 96 | 70 de 96 | 8 / 0 / 0 |
| `autonoma_B`, misma forma | 22 de 80 | 65 de 80 | 8 / 0 / 0 |
| `autonoma_C`, forma ajena | 20 de 80 | 63 de 80 | 8 / 0 / 0 |
| `autonoma_R` | 64 de 64 | 64 de 64 | 0 / 8 / 0 |
| `cambio_R` | 40 de 48 | 40 de 48 | 0 / 8 / 0 |
| `retencion_A` | 2 de 48 | 4 de 48 | 3 / 3 / 2 |

- **Procedimientos:** de 137 a 366 de 528. **Rutas:** 104 de 112 en ambos. La única tarea de ruta fallada es la misma en las ocho semillas y en los dos motores: la cuarta de `cambio_R`.
- **Retención:** ninguno conserva el primer dominio al final de la vida.

**Tres primeras tareas tras cada cambio.** Tareas completas:

| | `cambio_A` | `retorno_A` | `autonoma_B` | `autonoma_C` | `cambio_R` |
|---|---:|---:|---:|---:|---:|
| Estable | 33 % | 8 % | 21 % | 8 % | 100 % |
| Integrado | 67 % | 71 % | 96 % | 79 % | 100 % |

El integrado empeora en este tramo en las semillas 160 y 164 de `cambio_A` y en la 167 de `retorno_A`.

## De dónde sale la mejora

Acierto en el **primer intento** de cada posición alcanzada:

| Paso | Lo decide | Estable | Integrado |
|---|---|---:|---:|
| Común | Los pasos previos | 1351 de 2044 (66,1 %) | 1980 de 2191 (90,4 %) |
| Variación | El detalle interior | 148 de 509 (29,1 %) | 193 de 502 (38,4 %) |
| Excepción | Un rasgo visible | 0 de 48 | 2 de 52 |
| Bloqueo | Un rasgo visible | 0 de 16 | 0 de 16 |
| Tramo de ruta | El nodo actual | 208 de 224 (92,9 %) | 194 de 224 (86,6 %) |
| Sin solución | El nodo actual | 32 de 32 | 32 de 32 |

- **Pasos comunes.** Aquí está el avance principal. Basta con seguir la secuencia.
- **Variación.** Mejora nueve puntos, pero sigue por debajo del 50 % que daría elegir al azar entre las dos variantes. Ocurre en todas las fases.
- **Los intentos sobrantes cuentan mucho.** Cada tarea admite cuatro. De los 366 procedimientos que completa el integrado, 122 no tienen ningún error. En el estable son 13 de 137.
- **Excepciones.** El integrado completa 10 de 56 tareas excepcionales y el estable, ninguna. Solo dos de sus decisiones acertaron a la primera.
- **Bloqueos.** El integrado completa 11 de 16 y el estable, 8. Siempre tras algún rechazo.
- **Cambio de ley.** Como ninguno muestra haber aprendido la condición, mantener el nivel en `cambio_A` no prueba que el integrado detecte la inversión.

**Regresión en rutas.** Con las mismas tareas completas, el integrado baja de 120 a 109 aciertos de 120 en `autonoma_R` y de 88 a 85 de 104 en `cambio_R`. El criterio C no lo detecta porque solo cuenta tareas completas.

## Las tres insuficiencias

El evaluador clasifica cada decisión errónea. El diagnóstico es descriptivo y nunca llega al motor.

| Insuficiencia | Estable | Integrado | Por cada 100 decisiones |
|---|---:|---:|---:|
| Información, nunca observada | 144 | 140 | 2,7 → 3,1 |
| Información, olvidada | 618 | 431 | 11,8 → 9,5 |
| Representación | 1844 | 947 | 35,1 → 20,9 |
| Operación | 88 | 114 | 1,7 → 2,5 |
| **Total de errores** | **2694 de 5252** | **1632 de 4528** | **51,3 → 36,0** |

- **Información.** De los 431 olvidos del integrado, 357 están en `retorno_A` y `retencion_A`. La evidencia existió y ya no está en la ventana de 64 episodios, que comparten todos los dominios. La falta de observación se concentra tras la inversión de `cambio_A`, con 71 de 140.
- **Representación.** Se reduce casi a la mitad, pero sigue siendo la principal: 58 % de los errores del integrado. El episodio está guardado y la predicción no pone delante la acción correcta.
- **Operación.** Es la menor y **aumenta**. La predicción prefería la acción correcta y se ejecutó otra. Los datos no dicen si se debe a la restricción común o a la selección.

Por tipo de paso, los errores comunes bajan de 1211 a 432 y los de variación, de 1171 a 856. La variación reúne así el 52 % de los errores del integrado. Los de excepción casi no cambian, de 187 a 189, y los de tramo suben de 64 a 92. No se guardó el cruce entre tipo de paso e insuficiencia.

## Aporte de las ocho capacidades

Decisiones autónomas ejecutadas del integrado: 4528. `used` es un **aporte trazable declarado por el motor, no una causa**.

| Capacidad | `used` | De todas las decisiones | De las que la consultaron | Rango por vida |
|---|---:|---:|---:|---:|
| Contraste | 4129 | 91,2 % | 93,3 % | 499–538 |
| Reflexión | 1465 | 32,4 % | 32,4 % | 153–207 |
| Prefijación | 933 | 20,6 % | 21,1 % | 94–142 |
| Modulación | 534 | 11,8 % | 12,1 % | 37–106 |
| Objetivos | 132 | 2,9 % | 97,1 % | 16–17 |
| Referencias | 89 | 2,0 % | 2,1 % | 6–23 |
| Resolución | 60 | 1,3 % | 3,3 % | 3–17 |
| Generalización | 35 | 0,8 % | 1,0 % | 3–7 |

- **U se cumple con frecuencias muy desiguales.** Referencias, resolución y generalización se consultan mucho y aportan poco. Una mejora de 229 tareas no permite atribuirles mérito.
- **Contraste** cuenta también cuando solo restringe alguna acción. Su frecuencia no equivale a decisiones cambiadas.
- **Reflexión** aporta en 1349 decisiones de procedimientos y 116 de rutas. En el estable aporta en 248, todas en rutas.
- **Generalización** aporta 23 veces en `autonoma_B`, 8 en `autonoma_C` y 4 en rutas. La mejora es igual en B y en C, +53,8 puntos, así que no hay indicio de que dependa de compartir forma.

### Metas

| | Estable | Integrado |
|---|---:|---:|
| Adoptadas | 144 | 144 |
| Alcanzadas | 136 | 136 |
| Reevaluadas al decidir | 0 | 136, todas sostenidas |
| Con peso en la acción elegida | 0 | 132 |

El ciclo de adopción, acción, observación y reevaluación funciona, y la meta vigente recibe peso en la decisión siguiente. Las metas aparecen en 104 tareas, todas de rutas, y **no aportan ninguna tarea completa más**. El estable ya resolvía esas rutas sin volver a consultar la meta vigente. En un empate de tasa y coste entre rutas para la misma acción, la continuación vigente se registra primero. Ese desempate puede afectar la etiqueta de origen y no altera la acción. El recuento de peso no demuestra causalidad.

Las ocho metas no alcanzadas son de `cambio_R`, una por semilla. No hubo ninguna reevaluación `refuted` ni `missed`: retirar una meta al reevaluarla queda sin ejercitar en estas vidas.

## Coste

Suma de las ocho vidas, con enseñanza incluida:

| Medida | Estable | Integrado | Razón |
|---|---:|---:|---:|
| Trabajo lógico total | 4 675 769 | 4 759 015 | 1,02 |
| Trabajo por tarea resuelta, media de vidas | 20 049 | 10 166 | 0,51 |
| Trabajo por decisión autónoma | 868 | 1010 | 1,16 |
| Miles de instrucciones SQLite | 93 846 | 130 634 | 1,39 |
| Tiempo de proceso, segundos | 42,9 | 48,5 | 1,13 |
| Base SQLite por vida | 381 kB | 570 kB | 1,50 |
| Máximo trabajo en una tarea | 13 243 | 15 611 | 1,18 |

El menor coste por solución viene de **resolver más tareas**, no de gastar menos. Por solución, las instrucciones SQLite quedan en 0,71 veces las del estable.

| Reparto del trabajo | Estable | Integrado | Razón |
|---|---:|---:|---:|
| Procedimientos autónomos | 4 486 514 | 4 400 767 | 0,98 |
| Rutas autónomas | 71 175 | 174 167 | 2,45 |
| Enseñanza | 96 336 | 151 713 | 1,57 |
| Diálogo | 21 744 | 32 368 | 1,49 |

La capa de integración consume 2 759 178 unidades, el 58 % del total. Se compensa porque la elección de primer orden baja de 3 728 532 a 1 176 527. Esa bajada es compatible con tomar menos decisiones y recibir seis rasgos menos en procedimientos, otra ventaja que puede venir de la forma de la entrada.

## Limitaciones

- **Forma de la entrada.** La información es igual, pero el estado plano del integrado tiene 6 rasgos en procedimientos y el del estable, 12. El avance en pasos comunes, donde el detalle no hace falta, es compatible con ese efecto. No hay ablaciones que lo separen.
- **Rutas sin margen.** El estable ya completa 104 de 112. Las metas y la composición no podían mostrar una mejora apreciable en tareas.
- **Protecciones sin ejercitar.** No hubo desistimientos por veto de todas las opciones, cortes por presupuesto, excesos ni acciones prohibidas. Los cierres justificados del entorno (24 y 27) se contabilizan como tareas completas. Son distintos de un desistimiento del motor. Estas vidas no evalúan ese desistimiento, `discard` ni el corte.
- **Olvido no del todo comparable.** En el integrado, un episodio cuenta como conservado si está en `m10_episode` o en `m13_step`. El estable solo tiene la primera tabla.
- **Diálogo.** Son 11 preguntas por vida y ambos aciertan todas. Muestra conservación, no mejora.
- **Mundo sintético.** Ocho semillas, un solo generador y regiones declaradas por el entorno. No prueba segmentación autónoma ni uso real.
- **Trabajo lógico.** Lo declara cada motor. El tiempo se midió con cuatro procesos simultáneos y es orientativo.

## Qué queda establecido

| Afirmación | Estado |
|---|---|
| El conjunto completa más tareas que el estable en este mundo | Apoyada, 8 de 8 semillas |
| Conserva tareas por fase, diálogo e integridad | Apoyada, con menos acierto inicial en rutas |
| Cuesta menos por tarea resuelta | Apoyada en trabajo lógico. Ocupa un 50 % más en disco |
| La meta vigente interviene en decisiones posteriores | Apoyada en la traza, sin beneficio medido en tareas |
| Aprende condiciones interiores o excepciones | No mostrada |
| Retiene el primer dominio al final de la vida | No: 4 de 48 |
| Alguna capacidad concreta causa la mejora | No evaluada |

**Recomendación de revisión.** Conservar la opción experimental en la rama. Antes de decidir sobre Main, revisar por qué se pierde el dominio inicial, por qué cuesta discriminar la excepción y por qué empeora el primer intento en rutas. Sin cambios posteriores a la medición.

## Reproducción

Desde la raíz del repositorio, con Python 3.12. Se midió con 3.12.1 en Windows y las 16 vidas tardaron 31 segundos.

```
py -3.12 experiments/integration/pilot.py --reservas --check
```

Repite las 16 vidas y compara los campos reproducibles, excluyendo tiempos y rutas temporales, sin sobrescribir los datos. Se necesita el historial Git que contiene 4c813a2. `--reservas` sin `--check` se niega a sobrescribir `results.json`. El motor integrado se copia del árbol de trabajo, así que el árbol debe conservar los fuentes de `6c61546`.

| Elemento | SHA-256 |
|---|---|
| Estable `4c813a2` | `5dfd145c0e0f59dfe12520eb61aa8fca509623dd4c1ba00442135c6c62a056b5` |
| Integrado `d39e3c5` | `b20b941cec1d98afc3a1428a4107f9abb7d315fc24d43c1a91dae8a5e95ae393` |
| `pilot.py` | `1ca081346b89568dac9d1df0fd9ed4408d12f1728c29113f78fe95c3ee74465f` |
| `world.py` | `8be38633cffb725d6ceaacfb7bb27b720065af36eb406ebc96f2d6da00de281c` |
| `adapter.py` | `b4e50bc97188084029ebd1763ade82a872cc9dcd3d5383a0a59ca8212b977833` |
| `results.json` | `25ddbd79176b6f02241ade210976533e4b5fc24c00c4ba70b30e57b35de82908` |

[PRELIMINARY.md](PRELIMINARY.md) describe la depuración con la semilla 108 y no forma parte de estos resultados.
