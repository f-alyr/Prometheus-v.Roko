# Dinámica del aprendizaje · resultados

**Con más práctica variada, el motor adquiere la relación simple.** Pasa de 0,17 a 0,77 de acierto en dominios nuevos, mientras que la referencia termina en 0,23. En [diferenciación](../differentiation/PROTOCOL.md), con seis dominios, no alcanzó el nivel exigido.

**La adquisición no es estable en todas las semillas.** Todas alcanzan 0,75 en algún punto, pero solo 3 de 8 se mantienen después en 0,65 o más. La media lo oculta.

**Los contracasos no mejoran con ninguna dosis.** Son 0 aciertos en todos los puntos. Con 32 unidades, el motor tiene una lectura favorable a la respuesta correcta en 56 de 64 preguntas y repite siempre el caso recién vivido.

Se cumplen **7 de 18 criterios**. No hay veredicto único, como fijaba el protocolo.

- **Diseño:** [PROTOCOL.md](PROTOCOL.md), congelado en `b2b9931` antes de abrir las reservas.
- **Medidas y formato de los datos:** [INSTRUMENT.md](INSTRUMENT.md).
- **Datos:** [results.json](results.json) y [curvas.csv](curves/curvas.csv), con un valor por semilla.
- **Ejecución:** semillas 240–247, dos motores sin modificar (`4dc2bb2` y `212aeff`), mismas entradas y mismo presupuesto. No se ajustó nada después.

Una **unidad** son cuatro escenas. Salvo indicación, las cifras son medias de ocho semillas del motor actual. El azar entre cinco acciones es 0,20, y elegir siempre una de las dos aperturas da 0,50.

## Criterios

| Criterio | Obtenido | Se cumple |
|---|---|---|
| L1 Adquisición | 0,773 (mínimo 0,75). +0,602 sobre el inicio, +0,578 sobre `local` y +0,539 sobre la referencia | Sí, **cerca del límite** |
| L2 Dosis | +0,184 (se exigía +0,15), p = 0,035. Una semilla empeora | Sí |
| L3 Información nueva | `diversa` supera a `repetida` en +0,266 (16) y +0,203 (32), pero en 32 p = 0,063. `superficial` se aparta +0,266 de `repetida` (máximo 0,10) | **No** |
| L4 Transformaciones | Contexto no vivido: +0,547 sobre `estrecha`. Contexto vivido: −0,016 | Sí |
| L5 Frecuencia | `excepcion` 0,688 (mínimo 0,75) y +0,063 sobre `rara` (se exigía +0,15). La regla baja 0,141 (máximo 0,10) | **No** |
| L6 Distribución | `inicio`: excepción −0,203 y regla +0,160. `final`: excepción +0,086 y regla −0,176 (máximo ±0,10) | **No** |
| L7 Alternancia | Media de `bloques` −0,021, dentro del margen. El último contexto supera al otro en 0,355 (máximo 0,15) | **No** |
| L8 Contracasos | 0 de 32 en `contexto` y 0 de 32 en `transformacion` | **No**, previsto |
| L9 Renombrado | 0,797 y mismo papel en 0,922 de las parejas | Sí |
| L10 Retención | `estricta` −0,156 (máximo −0,10). `identica` −0,094 | **No** |
| L11 Revisión | Ley contraria 0,781 y retorno 0,789, ambos suficientes. Ahorro −0,051 (se exigía +0,15) | **No** |
| L12 Composición | 0,979, suficiente. Solo +0,063 sobre `cadena_local` y +0,083 sobre `cadena_vacia` (se exigía +0,15). Uso superior en 5 semillas (mínimo 6) | **No** |
| L13 Composición lejana | 0,125, igual que la referencia en cada semilla | **No**, previsto |
| L14 Representación | Colisiones: 0 en `diversa` y 1 en `valores`. `valores` se queda en 0,211 | Sí, previsto |
| L15 Coste | Resolver baja de 1889 a 1662. Trabajo total 1,317 veces la referencia (máximo 1,25) | **No** |
| L16 Transición | 0 de 8 semillas. Falsa alarma simulada 0,002 | **No** |
| L17 Traza | 0 fallos | Sí |
| L18 Integridad | 0 entradas distintas, 0 violaciones, 0 bases distintas | Sí |

## Evolución temporal

![Adquisición y generalización según la experiencia](curves/1_adquisicion.svg)

`diversa`, preguntas `estricta`:

| Unidades | 0 | 1 | 2 | 3 | 4 | 6 | 8 | 12 | 16 | 24 | 32 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Referencia, acierto | 0,17 | 0,27 | 0,17 | 0,17 | 0,17 | 0,17 | 0,21 | 0,22 | 0,17 | 0,17 | 0,23 |
| Actual, acierto | 0,17 | 0,27 | 0,22 | 0,52 | 0,54 | 0,69 | **0,85** | 0,70 | 0,84 | 0,82 | 0,77 |
| Lectura favorable disponible | 0 | 0 | 0,06 | 0,41 | 0,47 | 0,69 | 0,73 | 0,73 | 0,81 | 0,89 | 0,84 |
| Relaciones con diferencias | 0 | 0 | 0 | 1,0 | 1,3 | 2,3 | 2,6 | 2,8 | 2,8 | 3,1 | 3,3 |

- **La mejora se concentra entre 2 y 8 unidades.** Después la media oscila sin subir.
- **Hay retrocesos individuales.** Entre 8 y 12 unidades, cinco semillas pierden 0,25 o más. La 242 pasa de 1,00 en 16 a 0,31 en 32. Al final, 6 de 8 están en 0,75 o más.
- **Cambia el tipo de fallo.** Con 4 unidades predomina `no_adquirida` (0,34 de las preguntas). En 24 y 32 predomina `no_usada` (0,15), es decir, había lectura favorable y se eligió otra acción.

| Preguntas en `diversa` | Régimen | Lectura del protocolo |
|---|---|---|
| `estricta`, `renombrada`, `variacion` | Adquirida | Transitorio |
| `contexto`, `transformacion` | Estancada en 0 | Compatible con un límite arquitectónico, en el rango medido |

El régimen se calcula sobre la media: «adquirida» no describe a cada semilla.

## Transiciones y antecedentes

**Ninguna semilla del motor experimental cumple el criterio de transición, aunque hay subidas pronunciadas.** Siete de ocho semillas tienen al menos un intervalo con una subida de 0,375 o más. Son ocho intervalos, y ninguno cumple a la vez meseta previa, sostenimiento y concentración.

- **Antecedentes, análisis posterior.** En 6 de esos 8 intervalos, la lectura favorable aumenta en el mismo intervalo que el acierto. Solo en 2 había subido al menos 0,25 en el anterior. Con estos puntos no se puede establecer qué ocurre primero.
- **Único candidato: la referencia,** semilla 246, de 0 a 0,50 entre 24 y 32. No indica que adquiera la relación: ese 0,50 va con otro 0,50 en la apertura equivocada, lo que daría elegir siempre la misma.
- **Resolución limitada.** Son 16 preguntas por punto, en cuatro situaciones cuyas respuestas no son independientes.

## Repetición e información nueva

| Con 32 unidades | Escenas distintas | Dominios | Transformaciones | `estricta` | Lectura favorable | Errores al practicar |
|---|---:|---:|---:|---:|---:|---:|
| `diversa` | 128 | 32 | 4 | 0,77 | 0,84 | 620 |
| `superficial` | 127 | 1 | 4 | **0,84** | 0,81 | 800 |
| `repetida` | 4 | 1 | 4 | 0,57 | 0,38 | 62 |
| `estrecha` | 128 | 32 | 2 | 0,49 | 0,50 | 309 |
| `local` | 128 | 32 | 8 | 0,20 | 0,03 | 1348 |

Las tres primeras columnas son de la semilla 240. Los errores suman las ocho semillas.

- **La repetición literal se estanca** en 0,57 desde las 12 unidades, ya sin errores al practicar.
- **No hicieron falta dominios nuevos.** Bastó un solo dominio con detalles irrelevantes cambiantes, contra lo que suponía L3. No está aislado qué parte de esa variación importa.
- **Cubrir las cuatro transformaciones no basta,** porque `repetida` también las vive. Sin las del otro contexto, `estrecha` se queda ahí en 0,17, su nivel inicial, y alcanza 0,81 en el vivido.
- **Sin ley común, en el rango evaluado,** `local` no mejora.

## Excepciones y recencia

![Regla y excepciones según frecuencia y distribución](curves/2_excepciones.svg)

**No se observa discriminación entre regla y excepción.** Con 32 unidades, ninguno de los cuatro brazos con excepciones acierta ambas en una misma situación.

- **Acertar la excepción no demuestra haberla separado.** En `frecuente` acierta 0,688, y la referencia, 0,719. En las escenas normales de ese mismo dominio (`ancla`) acierta 0,06, y en 0,91 elige una acción que no es ninguna apertura.
- **Importa lo último vivido.** Medias de 8, 16, 24 y 32 unidades, donde los tres brazos han visto las mismas escenas:

| Brazo | Excepción | Regla en dominios nuevos |
|---|---:|---:|
| `inicio` (excepciones primero) | 0,477 | 0,734 |
| `frecuente` (repartidas) | 0,680 | 0,574 |
| `final` (excepciones después) | 0,766 | 0,398 |

![Orden de los contextos y discriminación](curves/3_orden.svg)

**También hay recencia entre contextos.** En `bloques`, el último contexto vivido acierta 0,98 y el otro 0,62. La media total casi no cambia respecto a `diversa`, así que por sí sola ocultaría el efecto.

## Representación, acceso y pérdida

![Memoria y uso de las representaciones](curves/4_memoria.svg)

| Situación | Qué se observa |
|---|---|
| **No representado** | En `valores`, preguntas con respuestas contrarias tienen la misma descripción interna. Todos los fallos tardíos son de esta clase |
| **Disponible y no usado** | Contracasos: 56 de 64 con lectura favorable, 0 aciertos. En `estricta` con 32 unidades, 108 de 128 con lectura favorable y 89 aciertos entre ellas |
| **Guardado y sin hablar** | En `final`, 0,35 de las preguntas `estricta` fallan así en 24 y 32, con un número de relaciones guardadas similar al de `diversa` (3,5 y 3,2). Con 32 unidades, cuando la lectura habla, acierta 44 de 44 |
| **Relación perdida** | Solo en `compuesta`, entre 4 y 8 unidades: las ocho semillas pierden de 1 a 3 relaciones |
| **Recuerdo literal perdido** | En `diversa` con 32 unidades, 0,28 de las preguntas `identica` fallan sin rastro de la operación. En la referencia, 0,72 |

**Falta de información.** Según las comprobaciones de identificabilidad del protocolo, la información basta para las preguntas respondibles, también en `valores`. Solo `desconocida` carece de respuesta. Eso no garantiza que cada historia concreta mostrara todas las soluciones: véanse las escenas cortadas.

Estas clases describen la traza y la conducta. No prueban por qué falla cada pregunta.

## Interferencia y retorno

![Interferencia, inversión de la ley y recuperación](curves/5_recuperacion.svg)

Acierto en `estricta` según la ley original. La base, con 16 unidades, es 0,836.

| Unidades de la fase | 1 | 2 | 4 | 8 |
|---|---:|---:|---:|---:|
| Primer aprendizaje, como comparación | 0,27 | 0,22 | 0,54 | 0,85 |
| Relleno ajeno | 0,72 | 0,71 | 0,77 | 0,68 |
| Retorno tras relleno | 0,63 | **0,48** | 0,82 | 0,76 |
| Ley contraria | 0,27 | 0,22 | 0,16 | 0,11 |
| Retorno tras ley contraria | 0,16 | 0,22 | 0,68 | 0,79 |

- **Relleno.** Cinco semillas bajan y ninguna sube. Siguen guardadas las mismas relaciones. El punto más bajo no llega con lo ajeno, sino con las dos primeras unidades del retorno.
- **Ley contraria.** El motor se adapta: con 8 unidades responde según ella en 0,78. Las relaciones guardadas pasan de 2,8 a 5,4 sin perder ninguna.
- **Recupera el nivel, pero sin ahorro en el tramo fijado.** Con 1 y 2 unidades no supera al primer aprendizaje. Con 4 la diferencia es +0,14 y con 8, −0,06. Son comparaciones posteriores y no cambian L11.

## Transferencia y recursión

**Transferencia.** La relación pasa a dominios con todos los nombres nuevos (0,80) y a escenas con más acciones y rasgos (0,75). No resuelve los contracasos.

![Composición y recursión sobre lo estabilizado](curves/6_recursion.svg)

| `encadenada`, unidades | 1 | 2 | 4 | 8 |
|---|---:|---:|---:|---:|
| `cadena` (base `diversa`) | 0,77 | 0,96 | 0,91 | 0,98 |
| `cadena_local` | 0,75 | 0,85 | 0,94 | 0,96 |
| `cadena_vacia` | 0,71 | 0,85 | 0,91 | 0,98 |
| Referencia en `cadena` | 0,75 | 0,63 | 0,50 | 0,50 |

- **Hay uso de relaciones sobre relaciones.** En las preguntas de `cadena` hubo 52 usos, todos correctos, en 5 de 8 semillas. En `cadena_local` y `cadena_vacia`, ninguno.
- **No se demuestra que haga falta.** Sin base previa se llega al mismo nivel, y las tres semillas sin uso superior terminan en 1,00.
- **La composición de tres piezas no se demuestra.** En el motor experimental, 156 de las 256 escenas de esa práctica se cortaron sin completarse.

## Coste

![Costes de practicar y de resolver](curves/7_costes.svg)

| Trabajo lógico | Referencia | Actual | Razón |
|---|---:|---:|---:|
| Práctica, todos los brazos | 35 225 381 | 43 492 183 | 1,23 |
| Resolución, todas las preguntas | 66 671 809 | 90 658 142 | 1,36 |
| **Total** | 101 897 190 | 134 150 325 | **1,32** |
| Práctica de `diversa` | 2 526 997 | 2 517 752 | 1,00 |
| Práctica de `local` | 2 256 912 | 4 220 255 | 1,87 |
| Práctica de `valores` | 2 409 365 | 4 191 012 | 1,74 |

- **En `diversa`, practicar cuesta más al principio y se iguala al final:** 1,53 veces la referencia con 4 unidades y 1,00 con 32, con 620 errores frente a 1654.
- **El mayor sobrecoste relativo de práctica está donde la relación no sirve,** en `local` y `valores`.
- **Resolver no se abarata de forma sostenida.** Una pregunta `estricta` cuesta 770 con 1 unidad, 1889 con 4 y entre 1633 y 1744 desde 8. Con 32 cuesta 1,20 veces la referencia.
- **SQLite:** 0,97 veces la referencia, sumando práctica y resolución.
- **Presupuesto:** ninguna tarea se detuvo por él. La pregunta más costosa usó 7935 de 40 000 unidades.

## Escenas cortadas

Una escena se corta al agotar sus intentos, y entonces no muestra su solución.

| Escenas sin completar | Referencia | Actual |
|---|---:|---:|
| Total, de 13 696 por motor | 802 (5,9 %) | 470 (3,4 %) |
| `diversa`, de 1024 | 56 | 10 |
| `superficial`, de 1024 | 74 | 46 |
| `inversion`, de 512 | 23 | 30 |
| `compuesta`, de 256 | 156 | 156 |

Por tanto, **igual dosis no significa igual información recibida**. En `diversa` afecta poco al motor actual. En `compuesta` impide atribuir L13 solo al motor.

## Límites e incertidumbre

- **Ocho semillas, mundos sintéticos y sin ruido.** No alcanzar un margen no demuestra ausencia de efecto. L1 supera el suyo por 0,023, y L3 en 32 unidades no llega a p ≤ 0,05.
- **18 criterios sin corrección por multiplicidad.**
- **«±x» es una tolerancia sobre la media,** no una prueba de igualdad.
- **No hay ablaciones.** Lectura disponible, relación guardada y acierto se asocian, pero ninguna se manipuló.
- **Persistir hasta 32 unidades no demuestra un límite.** Otra dosis u otra experiencia podría resolverlo.
- **La referencia no declara relaciones sin nombres,** así que sus fallos no admiten la misma clasificación.
- **`bloques` también separa las escenas de un mismo dominio.** Su recencia no se debe necesariamente solo al contexto.
- **Son posteriores a los datos** el recuento de semillas estables, los antecedentes de las subidas y las comparaciones de retorno con 4 y 8 unidades.

## Reproducción

Desde la raíz del repositorio, con historial completo:

```
py -3.12 experiments/learning_dynamics/pilot.py --reservas --check  # repite ambos motores, sin escribir
py -3.12 experiments/learning_dynamics/curves.py --check            # comprueba figuras y CSV, sin motores
```

Se recalcularon criterios, regímenes, transiciones y resumen desde `corridas`, y coinciden con lo publicado. `curves.py --check` respondió «Idéntico». Codex repitió las 272 ejecuciones de ambos motores con --check y obtuvo «Idéntico». Pasaron las 62 pruebas del instrumento. No se modificaron las dinámicas cognitivas ni se ajustó el piloto tras abrir las reservas.

| Pieza | SHA-256 |
|---|---|
| Motor actual, `4dc2bb2` | `4a1dd420940466f6bbcf9d9a7df88838b7866709fc611ce7a3c1e9ebc26fd37a` |
| Referencia, `212aeff` | `24289bd35070c01d3c75face053eff89b83c90c60dd7f121e503e8b8e3d53fde` |
| `pilot.py` | `628e843b5ee942adb4652d7afb05b5c98b06ecef66000a359d60599088e86c5b` |
| `PROTOCOL.md`, con saltos de línea normalizados | `a2aed3abf8ba915f36326bfbb690fe3c00ef57664f2400a6f1a361cd8c664134` |
| `results.json` | `62b42753c3809e5cf673676575e78a03c20eafdaf0bacda045f6c844418809ea` |
| `curves/curvas.csv` | `8473cf1878126659961f05904a515449af285482d09fcb2493ded579ac1a5847` |
