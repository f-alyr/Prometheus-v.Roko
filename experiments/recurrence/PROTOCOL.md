# Recurrencia de la formación de objetos sobre procedimientos · protocolo previo

Base `569d4e1`, rama `experiment/resolucion-referencial`. Núcleo y pilotos anteriores intactos. Auditoría en [AUDIT.md](AUDIT.md). Los criterios se escribieron antes de la primera ejecución. Semillas 60–67 reservadas. Solo se usa la 102, para depurar.

```
py -3.12 experiments/recurrence/pilot.py            # mide y guarda results.json
py -3.12 experiments/recurrence/pilot.py --check    # repite y compara sin escribir (ignora tiempos)
py -3.12 experiments/recurrence/pilot.py --ensayo   # semilla 102, no guarda nada
py -3.12 -m pytest -q experiments/recurrence        # instrumento, solo semilla 102
```

## Pregunta

¿Pueden la generalización procedimental, las heurísticas y la autorregulación surgir de aplicar de nuevo los mecanismos que forman objetos perceptivos, sin un motor superior?

## Qué recibe el motor

Una escena (rasgos exteriores y cuatro regiones, como en `retention`) y las operaciones ejecutadas, una a una. **Antes de ver cada operación la predice**, incluido el final. Después observa la real. Nunca recibe familia, tipo de paso, rasgo decisivo, excepción, fase ni cambio de dominio.

Mundo: cinco pasos con dos operaciones que se repiten, una **variación** que depende de un rasgo interior y una **excepción** (1 de cada 8 tareas) que sustituye el resto. Un distractor muestra su valor habitual el 90 % de las veces.

| Flujo | Tareas | Qué prueba |
|---|---|---|
| `familia` | 256 | El contexto decide qué rasgo importa. A mitad se invierten los papeles, sin aviso |
| `retorno` | 96 + 80 + 80 | Decide A, luego C, luego A |
| `estricta` | 128 + 128 | Todos los nombres y leyes nuevos. Se conserva la forma de repetición |
| `estricta_ajena` | 128 + 128 | Mismo destino, fuente con otra forma |
| `estricta_ingenua` | 128 | Mismo destino, sin fuente |

## Mecanismo

Una sola operación, `guess`: entre lo que siguió a la última operación, preguntar por contraste cuál toca. Se aplica con el mismo código a pasos **con nombres** y a pasos descritos solo por **qué se repite**.

| Pieza | Qué añade |
|---|---|
| **Control** | `Keep("sin_sueno")` de `retention`, sin modificar: contraste, apertura y anotación selectiva |
| **P** provisional | Tras acertar, fija un objeto usable en vigilia: condiciones, operación, procedencia, últimos cuatro resultados y **frontera** (valores ya vistos en aciertos). Solo responde dentro de su frontera y si es fiable |
| **L** latencia | No compara lo habitual que nunca ha servido tras esa operación. Se calcula en cada respuesta. El desuso no cambia ningún contador. Una duda o un error lo vuelve a mirar |
| **S** sueño | Por cada operación, parte de lo común y busca diferencias solo donde lo común falla. Sustituye objetos si no falla más que ellos. Lo sustituido se conserva inactivo |
| **R** relacional | Si los nombres no bastan, la misma pregunta sobre la forma sin nombres |

**Cuándo dormir.** Al acabar cada tarea, `Regulation` elige `defer` o `sleep` con señales propias (error, duda, trabajo sobre su media). Cada decisión se acredita **una vez, con la tarea siguiente y ninguna otra**: progreso si se predice entera, coste con el sueño incluido. Lo simulado al dormir no acredita nada.

**Programado:** el contraste y su umbral, la numeración por orden de aparición, los dos pasos previos visibles, el criterio de fiabilidad (0,75) y las cuatro últimas pruebas heredados, las tres señales, probar una vez cada acción en un estado nuevo. **Aprendido:** condiciones, excepciones, objetos, qué queda latente y cuándo dormir.

## Brazos

`estable` (operador del núcleo), `control`, cada pieza sola (`provisional`, `latencia`, `sueno`, `relacional`), `completa`, `completa` sin cada pieza y `sueno_siempre`. Todos en `referencia`. `control` y `completa` también en `explicita`, y `completa` en `opaca`. En los flujos estrictos: `control`, `relacional`, `completa` y `sin_relacional` en `referencia`, y `completa` en `explicita`.

## Medidas

- **`tarea`** (principal): tareas predichas enteras. **`inedita`**: igual, en escenas nunca vistas.
- **`variacion`**: precisión equilibrada en el paso variable. **`critico`**: ese paso cuando el distractor engaña.
- **`excepcion`**: acierto del paso excepcional. **`comun`**: resto de pasos.
- **`tras_cambio`** y **`vuelta`**: `variacion` en las 16 tareas tras la inversión o el retorno. Las demás medidas excluyen las 16 primeras de cada fase.
- **`inmediata`**: pasos acertados en las 8 primeras tareas del dominio nuevo.
- **`objeto_en`**: parte de cada tipo de paso que responde un objeto formado, sin contraste.
- **Coste** en unidades lógicas: enseñanza, contenido, lógica, registro propio, control y sueño. **Bytes** del archivo SQLite real, con procedencias.

## Criterios

«Supera»: diferencia media indicada y signo positivo en 7 de 8 semillas. «Conserva»: pérdida media ≤ margen, y ≤ el doble en 7 de 8. Cada uno se juzga por separado, en `familia` y `retorno` salvo indicación.

| | Exige a `completa` | Si no se cumple |
|---|---|---|
| **G** Generaliza | Supera a `estable` en 0,10 en `inedita` | No hay estructura procedimental más allá de la frecuencia |
| **A** Añade | Supera a `control` en 0,03 en `tarea` | La recurrencia no mejora lo que ya hacía el contraste |
| **C** Conserva | Frente a `control`: `tarea` y `variacion` (0,03), en **ambas** resoluciones | Hay deterioro |
| **X** Excepción | Conserva `excepcion` (0,05) y `vuelta` (0,05) frente a `control` | Lo raro o lo latente se pierde |
| **T** Transferencia | En `inmediata`, supera en 0,05 a no tener fuente, a la fuente ajena y a `sin_relacional` | No transfiere estructura |
| **S** Sueño | Elegido sin exploración en 7 de 8 semillas. Conserva `tarea` (0,03) con menos coste que `sin_sueno` y que `sueno_siempre` | No se paga, o no hace falta aprender cuándo |
| **K** Coste | Menos coste total que `control` y conserva `tarea` | No se amortiza |
| **B** Bytes | Archivo no mayor que el de `control` | No hay compresión física |

**Piezas:** cada una sola frente a `control`, y `completa` frente a quitarla: «aporta» si supera en 0,03, «abarata» si cuesta menos y conserva. Un ahorro de coste no se llamará compresión si B no abre.

## Lectura decidida de antemano

- **Emerge** la generalización procedimental solo si abren G y C. Si A cierra, el mérito es del contraste que ya existía, no de la recurrencia.
- **Heurísticas:** solo si abre T. La ventaja se limita entonces a formas de repetición.
- **Autorregulación:** solo si abre S. `Regulation` es un mecanismo distinto del contraste, así que ni siquiera S probaría un origen común.
- Una medición y una comprobación. Después no se ajusta nada.
- Límite: 240 s y 4 procesos.

## Ensayo previo (semilla 102)

Criterios y márgenes no han cambiado desde antes de la primera ejecución. El instrumento sí se corrigió, **después de ver resultados**, en dos rondas:

1. El último error se guardaba por respuesta y no por operación, así que lo latente casi nunca volvía a mirarse. También se pasó de 128 a 256 tareas, las de `retention`.
2. La descripción de un paso omitía que no había operación anterior. Con una de las dos formas, el paso variable y el final eran indistinguibles **para todos los brazos**. Ahora el inicio también se ve. Además, `objeto_en` deja de contar objetos relacionales.

Ambas mejoraron las cifras de `completa`, y la segunda también las del control. Con una sola semilla, que no es evidencia:

- **Abren** G, C, X y T. **No abren** A, S, K ni B.
- **Lo que generaliza es el contraste que ya existía.** En `familia`, `tarea` es 0,65 en `estable`, 0,90 en `control` y 0,91 en `completa`. En `retorno`, `control` ya está en 0,99, sin margen para que A abra.
- **P sola** cuesta 0,41 y 0,36 veces el control, sin perder aciertos. Es la pieza más útil. **L sola** cuesta 0,85 y 0,82.
- **S** no mejora `tarea` más de 0,02 y multiplica el coste por 1,7–5,5. En `familia` elige dormir 189 veces en 256 tareas.
- **R** solo ayuda en las primeras tareas de un dominio nuevo (0,875 frente a 0,79). Con una fuente de otra forma, perjudica.
- **El archivo no se reduce** (1,00–1,04 veces el control).

**Expectativa:** generalización debida al contraste, ahorro de cálculo por los objetos provisionales, transferencia pequeña y sueño que no se paga.

## Límites

- `S` cierra aunque dormir se elija mucho: `Regulation` ordena primero por éxito y usa el coste para desempatar. Una tarea acertada tras dormir no prueba que dormir ayudara. `tras_dormir` y `tras_aplazar` son descriptivos.
- El sueño vuelve a contrastar una operación con cualquier experiencia nueva, aunque nada fallara. Parte de su coste se debe a esa decisión de diseño, que no se ajustó.
- La numeración por orden de aparición está programada. T solo puede mostrar transferencia de repeticiones, no de condiciones ni de excepciones.
- Dos formas posibles, según la paridad de la semilla. La fuente ajena siempre es la otra.
- Los candidatos salen de lo ya observado tras la misma operación. Una operación nueva no se puede nombrar.
- Cada operación se predice **conociendo las anteriores reales**. `tarea` es acertar todos los pasos así, no ejecutar el procedimiento entero sin realimentación.
- Los episodios completos se conservan siempre. Los objetos se añaden a ellos y no los sustituyen, por lo que B difícilmente puede abrir.
- «Conserva» frente a `control` no protege de un fallo común a ambos.
- Los bytes incluyen todas las procedencias y tablas del control. Dependen de la versión de SQLite, así que `--check` debe repetirse en el mismo entorno.
- Mundo sintético de cinco pasos y ocho semillas. No se calculan intervalos de confianza.
- Tiempo previsto: entre 75 y 125 s, a partir de 37 s de proceso por semilla.

## Integración antes de congelar

Se añadió la [condición de invariancia](VALIDATION.md) a los criterios automáticos. Se informa también la precisión inmediata restringida a pasos cuya operación ya apareció en la misma tarea. Se corrigió la frontera temporal del sueño después de la depuración. Una vez emitidas todas las predicciones, primero se registra la tarea completa y después se evalúa la decisión anterior y se toma la siguiente. Así el sueño tiene acceso al último episodio. El coste acreditado incluye la adquisición común. La última decisión se cobra en el coste acumulado, sin asignarle acierto futuro. Las cifras de depuración anteriores preceden a esta corrección.

La excepción se mide desde la tarea 16, incluyendo las transiciones posteriores. Variación, casos críticos, tareas inéditas, acierto de tareas completas y pasos comunes usan el tramo asentado de cada fase. Las aperturas y costes incluyen la corrida completa. El tamaño de archivo corresponde a las tablas persistidas del experimento y la evidencia, sin contar índices transitorios en RAM. El orden de aparición se calcula de forma explícita. Las equivalencias entre nombres de distintos dominios no se entregan al modelo.
