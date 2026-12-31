# Constitución categórica · resultados

**La hipótesis no queda respaldada, ni en su forma fuerte ni en la débil.** El motor forma relaciones, las reencuentra en operaciones nuevas y las revisa. Pero no las lleva a otros nombres, no construye relaciones de relaciones y no aprende antes de forma demostrable.

- **Forma fuerte** (independencia de los nombres; exige S1, S3 y S7): fallan los tres. Con nombres nuevos no se formó **ninguna** relación y el motor se comportó exactamente igual que la referencia.
- **Forma débil** (independencia de la operación; exige L1, L2 y L3): solo se cumple L1.
- **En la vida completa** el efecto es casi nulo: 536 tareas de 640, frente a 537 de la referencia, con un 1,9 % más de trabajo por tarea resuelta.

Ejecución primaria del 31-12-2026 con las semillas 200–207, según [PROTOCOL.md](PROTOCOL.md), congelado en `3e2cff3`. La huella del motor coincide con la congelada. Datos en `results.json`. No se ajustó nada después. Codex replicó las 16 vidas y 64 sondas. Coincidió toda la parte determinista. Pasaron 547 pruebas con py -3.12 -m pytest -q tests experiments.

## Criterios

Se cumplen 11 de 22. «Ref.» es `212aeff`. «Local» es el mismo motor con fuentes que no comparten relación.

| Criterio | Obtenido | Se cumple |
|---|---|---|
| S1 Constitución | `estricta` 0,234 (15 de 64). Vacío 0,188. Local, idéntico | **No** |
| S2 Transferencia | +0,000 sobre ref. | **No** |
| S3 Contracaso | 0 de 32, igual que ref. | **No** |
| S4 Permanencia | 0,203. Pierde 0,031, pero no había nada que conservar | **No** |
| S5 Revisión | 0,266 tras el cambio y 0,250 tras el retorno. Se exigía 0,60 | **No** |
| S6 Residuo conductual | `identica` 8 de 8, `excepcion` 7 de 16. Ambas igual que ref. | **No** |
| S7 Recursión | `compuesta` 2 de 32, igual que ref. y local | **No** |
| L1 Formación | 8 de 8 semillas | Sí |
| L2 Ahorro | +0,035 sobre ref. y local (p = 0,25). Se exigía +0,10 | **No** |
| L3 Recursión | Ningún uso de nivel superior a 1. Aciertos: +0,076 sobre ref. (p = 0,125) y +0,104 sobre local (p = 0,5) | **No** |
| L4 Revisión | 9 refutaciones y 3 latencias en `cambio`. Aciertos: −0,047 en `cambio` y +0,117 en `retorno` | Sí, **al límite** (−0,05) |
| L5 Residuo reconstruible | 5536 observaciones de relaciones visibles auditadas, 0 fallos | Sí |
| S8 Integridad | 0 violaciones, 0 entradas distintas | Sí |
| V1 Conservación | Una tarea menos en total. Peor fase, −0,010. Diálogo intacto | **No** |
| V2 Precisión | −0,001 | Sí |
| V3 Transferencia | 0,000 en `autonoma_B` y `autonoma_C` | Sí |
| V4 Coste por tarea resuelta | Trabajo 1,019, SQLite 1,011, base 1,019 | Sí |
| V5 Excepciones | 4 de 56 en ambos | **No** |
| V6 Vetos erróneos | 1 en ambos | Sí |
| V7 Capacidades | Las ocho, en 8 de 8 | Sí |
| V8 Integridad | 0 violaciones | Sí |
| V9 Alcance | Sin cambios en constantes ni sueño. `m13_relation` dentro del tope | Sí |

## Las seis preguntas

1. **Constitución sin etiquetas.** Parcial. En las dos historias de `lugares` se formaron 36 referencias a rasgos relevantes. La regla de constitución estaba programada. La aparición de una referencia no demuestra por sí sola una categoría entre dominios.
2. **Reconocimiento bajo transformaciones.** Con nombres de rasgos estables la regularidad reapareció en 25 lugares nuevos durante las fuentes relacionales frente a 1 con las locales. Cambiar los nombres rompe el reconocimiento.
3. **Variación, excepción y desconocimiento.** Hubo 1640 observaciones reconocidas y 3896 aproximadas. La novedad se registra, pero no se acreditó que Prometheus distinga conductualmente desconocimiento y excepción. Falló 9 de 16 excepciones dirigidas y 52 de 56 en las vidas. Una aproximación no equivale a reconocer que se ignora algo.
4. **Nuevas unidades de operación.** Las referencias participaron en decisiones. Las 36 observadas en las sondas fueron de primer nivel. La reentrada en el contraste se comprobó, la constitución autónoma de relaciones de relaciones quedó pendiente.
5. **Transferencia estructural.** Bajo renombrado completo ambos motores acertaron 15 de 64. La mejora local de 3,52 puntos no cubre los 10 exigidos.
6. **Economía y reconstrucción.** La traza conserva las diferencias auditadas. Eso no garantiza que orienten la elección ni que se reconstruya cada episodio. No se demostró un recorrido menor con discriminación conservada. El trabajo por tarea resuelta aumentó un 1,9 %.

## Recorrido

**`lugares`**, respuestas correctas sobre copias desechables:

| Momento | Ref. | Actual, relacional | Actual, local |
|---|---:|---:|---:|
| `destino_5` | 77 de 128 | 85 | 77 |
| `destino_10` | 122 de 128 | 123 | 122 |
| `recursion` | 110 de 144 | 121 | 106 |
| `cambio` | 116 de 128 | 110 | 112 |
| `retorno` | 81 de 128 | 96 | 96 |

- **`destino_5`:** 8 de los 9 aciertos netos de L2 vienen de la semilla 205. En `destino_10` casi no quedaba margen.
- **`retorno`:** la historia local mejora lo mismo. La ganancia **no** puede atribuirse a la relación compartida por las fuentes.
- **`cambio`:** toda la pérdida está en la semilla 207, que baja de 16 a 10.

**`nombres`**, aciertos en `estricta` sobre 64, iguales en ambos motores:

| Vacío | Medio | Constitución | Composición | Interferencia | Cambio | Retorno |
|---:|---:|---:|---:|---:|---:|---:|
| 12 | 14 | 15 | 33 | 13 | 17 | 16 |

El azar entre cinco acciones daría unas 13. El 33 no es constitución: también aparece en la referencia y con la historia local. Tras esas lecciones el motor elige siempre una de las dos aperturas, pero ignora la marca (33 aciertos y 31 errores).

## Uso real

| En `lugares` | Relacional | Local |
|---|---:|---:|
| Relaciones formadas | 13 | 23 |
| Decisiones con alguna visible | 1684 | 1759 |
| Decisiones con alguna **usada** | 460 (27 %) | 101 (6 %) |
| Usos con acción correcta | 424 de 460 | 77 de 103 |
| Confirmadas / refutadas / exceptuadas al vivir | 124 / 27 / 4 | 14 / 20 / 6 |
| Latencias / recuperaciones | 4 / 3 | 3 / 0 |

**Usar no es cambiar la respuesta.** Comparadas con la misma pregunta en la referencia:

- **Relacional:** en 306 preguntas se usó una relación. En 271 la acción fue la misma. En las otras 35 hubo 27 aciertos nuevos y 8 perdidos.
- **Local:** 63 preguntas con uso, y las 63 con la misma acción.

Tampoco es prueba causal: los dos motores llegan a cada pregunta con recorridos distintos.

**En la vida** solo se formó una relación en 4 de las 8 semillas (202, 204, 206 y 207). `results.json` no guarda allí su contenido ni sus usos.

## Trabajo

| Medida | Ref. | Actual | Diferencia |
|---|---:|---:|---:|
| Vida, total | 4 386 633 | 4 459 261 | +1,7 % |
| `nombres`, curso, ambas historias | 2 429 273 | 2 432 642 | +0,1 % |
| `lugares` relacional, curso | 1 294 314 | 1 344 303 | +3,9 % |
| `lugares` relacional, preguntas | 919 760 | 945 864 | +2,8 % |
| `lugares` local, curso | 1 295 485 | 1 527 886 | **+17,9 %** |
| `lugares` local, preguntas | 920 416 | 1 107 119 | **+20,3 %** |

- **Sin regularidad común, las relaciones salen caras:** se ven a menudo, se usan poco y no cambian ninguna respuesta en las preguntas donde se usan.
- **Aprender y decidir no están separados.** El motor acumula `work.constitution`, pero el piloto no lo exporta. El curso mezcla ambos. Las preguntas de `lugares` son sobre todo decisión: solo aprenden de la apertura impuesta.
- **Presupuesto:** ninguna tarea de la vida se cortó. El máximo fue 17 346 de 40 000.

## Falsos positivos y excepciones

- **Contenido:** ninguna relación nombra un rasgo ajeno a todas las leyes.
- **Aplicación:** el problema es usarlas donde no rigen. Falla la acción en 36 de 460 usos con la historia relacional y en 26 de 103 con la local. En la local, al vivir, hay más refutaciones que confirmaciones.
- **Aproximaciones:** 72 de 74 usos con residuo acertaron en la relacional y 18 de 22 en la local.
- **Excepciones:** no hay mejora, ni en la sonda (7 de 16) ni en la vida (4 de 56). Tras `composicion`, `excepcion` cae a 0 de 16 e `identica` a 1 de 8, también en la referencia.

## Precisión y conservación en la vida

- **Primeros intentos:** 2772 de 3288, frente a 2775. Rutas idénticas: 240 bien y 16 mal en ambos.
- **Tareas:** solo cambian dos semillas, ambas en `retorno_A`. La 202 gana una y la 204 pierde dos. V1 no admite ninguna pérdida en el total, así que falla.
- **Retención del primer dominio:** igual en las ocho semillas.

## Por qué falla

Lo marcado como *inferencia* sale de leer el código y no se midió.

- **S1, S2, S4, S5 y S7: no hay nada que transferir.** `_common` compara condiciones por su **nombre**, y solo nombra un rasgo interior o una conjunción idéntica. En `nombres` cambian regiones y operaciones, y la marca es un rasgo visible suelto, que se excluye a propósito. Por eso hubo 0 relaciones. La auditoría ya lo advertía.
- **S3: domina lo recién vivido.** En las 352 preguntas de `contracaso`, contando todas las etapas y ambas historias, el motor repitió la respuesta del caso anterior y no atendió al cambio de marca. Es un fallo heredado.
- **L3: no se forman conjunciones.** Harían falta dos objetos fiables, en lugares distintos, con dos condiciones iguales. Además, un rasgo interior común se nombra antes que la conjunción. *Inferencia:* 12 tareas por dominio no bastan para superar el precio del contraste. Los objetos no se guardan en `results.json`, así que no se puede comprobar.
- **L3: acertar no implica constituir.** Mirar solo el rasgo principal da 15 de 18. La referencia llega a 17 o 18 en tres semillas sin nombrar relación alguna.
- **L4, semilla 207: la relación estorbó.** En `cambio`, 5 de los 6 aciertos perdidos usaron la relación antigua, que seguía reconocida y sin quedar latente pese a 4 refutaciones acumuladas.
- **V5:** el diseño no toca la agrupación por operación previa, que ya limitaba las excepciones.

## Límites

- **L1 prueba menos de lo que parece.** Para el motor, un lugar es (operación previa, operación). Las dos respuestas opuestas de **un mismo dominio** ya son dos lugares y bastan para formar una relación. Así se explican las 14 formadas en las fuentes locales, donde ningún rasgo se comparte entre dominios. La evidencia entre dominios es la recurrencia (25 frente a 1), no la formación.
- **`fieles` solo cuenta el rasgo principal.** Un 0 en la historia local no significa relaciones falsas.
- **Ocho semillas y mundos sintéticos sin ruido.** No alcanzar un margen no demuestra ausencia de efecto. Las ganancias de L3 apuntan a favor, pero solo se mueven tres semillas frente a la referencia.
- **Sin corrección por multiplicidad** ni ablaciones: las diferencias no identifican una causa.
- **L5 audita la traza,** con la frontera que declara el propio motor. No prueba que el residuo influya en la conducta.

## Programado, adquirido y emergente

| | Qué |
|---|---|
| **Programado** | Qué puede nombrarse, cuándo se forma, acceso limitado a 4, reconocimiento y aproximación, latencia, niveles y topes. También el contraste y los objetos previos |
| **Adquirido por experiencia** | Qué rasgo nombra cada relación, su valor, los lugares donde reaparece, su frontera, sus excepciones y su respaldo |
| **Emergente** | Nada que permita hablar de categorías. No aparecieron niveles superiores, independencia de los nombres ni usos que no estuvieran previstos en las reglas |

Lo más cercano a una categoría es una **distinción con nombre propio, compartida por varias operaciones de una misma escena**.

## Reproducción

En la raíz del repositorio con historial completo, usar la segunda orden en la rama publicada. La primera corresponde al cierre 3e2cff3 antes de guardar resultados.

```
py -3.12 experiments/category_constitution/pilot.py --reservas          # lo ejecutado aquí, una vez. Exige que no exista results.json
py -3.12 experiments/category_constitution/pilot.py --reservas --check  # réplica verificada por Codex
```

| Pieza | SHA-256 |
|---|---|
| Motor actual | `039b1d2f03e382e6958919f69fc88ce08ef4e3cb4e7ac610598f783b7109ebac` |
| Referencia `212aeff` | `24289bd35070c01d3c75face053eff89b83c90c60dd7f121e503e8b8e3d53fde` |
| `pilot.py` | `1f54b8cf9f706c676b31977383a54f96dd699e9822801842856adcab6fd03f36` |
| `PROTOCOL.md` | `4e692825ea1eeaae3907d97c53946568c5b0c982ad94d379bb36f329c1672cef` |
| `results.json` | `abda94fb9823a2b482d5ce5317f5c79b2daa3e7ceb651f23a0a413a452888ba9` |

La última huella identifica este archivo, no una repetición: incluye tiempos de reloj, que `--check` ignora.

Los criterios, el recorrido, los sucesos y el coste están en `criterios` y `resumen`. Para clasificar respuestas y contenidos se reconstruyeron en memoria las escenas con las clases `Probe` y `Places` del piloto, **sin ejecutar ningún motor**. Los emparejamientos salen de `sondas`. Ese análisis es posterior a los resultados y no forma parte del protocolo.
