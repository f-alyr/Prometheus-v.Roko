# Retención aprendida y poda reversible · protocolo previo

Base `f6fbd42`, estable `4c813a2`, rama `experiment/resolucion-referencial`. Núcleo y pilotos anteriores intactos. Auditoría en [AUDIT.md](AUDIT.md). **Este documento, `pilot.py` y los tests se congelan en git antes de medir.** Semillas 40–47 reservadas para la medición. Solo se usa la 101, para depurar.

```
py -3.12 experiments/retention/pilot.py            # mide y guarda results.json
py -3.12 experiments/retention/pilot.py --check    # repite y compara sin escribir (ignora tiempo y tamaño del archivo)
py -3.12 experiments/retention/pilot.py --ensayo   # semilla 101, no guarda nada
py -3.12 -m pytest -q experiments/retention        # instrumento, solo semilla 101
```

## Pregunta

¿Puede el motor aprender qué relaciones conservar y de cuáles prescindir, sin perder capacidad, a partir de sus propias consecuencias?

## Mecanismo

La base es `sin_arbitro` de `f6fbd42`: siempre pertinencia por contraste. `retencion` añade cuatro cosas, iguales para cualquier objeto (rasgo exterior, región referida o relación interior):

1. **Conservar.** Si abrir una región corrige la respuesta, las relaciones usadas quedan anotadas en las referencias nuevas. Después se leen sin abrir.
2. **Inhibir.** Durante el sueño se propone prescindir de lo que menos ha servido. Antes se ensaya con sus **testigos**: los últimos usos (máximo cuatro) en que se acertó con ella contra la respuesta por defecto. Si alguno todavía la necesita, se conserva, por raro que sea.
3. **Reactivar.** Ante una duda o tras un error, el mismo contraste mira también lo inhibido. Lo que destaca compite de nuevo, solo en esa respuesta. Se restaura si corrige la respuesta.
4. **Dormir.** Tras cada uso, `Regulation` (familia `sleep`) elige entre `defer` y `sleep` con tres señales propias: error, duda y trabajo por encima de su media.

**Consecuencias.** La respuesta sin ampliar y la ampliada se dan antes del resultado, y el resultado observado juzga ambas. Una decisión de dormir se acredita ocho usos después: progresa si se acierta al menos tanto como en los ocho anteriores, y su coste incluye el sueño. Los ensayos del sueño solo proponen. No se guardan como episodios ni acreditan nada.

**Poda.** Solo inhibe el acceso. No se borra ningún episodio ni referencia, así que **no hay ahorro físico**: el registro propio ocupa espacio adicional.

## Qué se aprende y qué se programa

| | |
|---|---|
| **Aprendido** | Qué relaciones se conservan, se inhiben o se restauran. En qué estados propios conviene dormir |
| **Programado** | El contraste y su umbral, los criterios de «ayudó» y «corrigió», cuatro testigos, cuatro candidatos por sueño, el horizonte de ocho usos, las tres señales, cuándo mirar lo inhibido y probar una vez cada acción en un estado nuevo |
| **No recibe** | Verdad previa, rasgo decisivo, señal rara, fase ni instante del cambio |

Aprende **preferencias** dentro de criterios escritos por nosotros. Ningún resultado de este piloto puede leerse como descubrimiento de criterios.

## Brazos

Todos leen los mismos episodios (máximo 64), responden antes del resultado y tienen el mismo límite por respuesta (4360). Un sueño puede gastar cuatro veces eso, y se cobra.

| Brazo | Qué es |
|---|---|
| `estable` | Núcleo: fuerza asociativa |
| `contextual` | `f6fbd42`, con árbitro |
| `sin_arbitro` | Base |
| `retencion` | Propuesta completa, en `explicita`, `referencia` y `opaca` |
| `sin_abstraccion` | No anota relaciones interiores |
| `sin_sueno` | No duerme, luego no inhibe. Es la **abstracción aprendida sin poda** |
| `sueno_fijo` | Duerme cada 16 usos. Control con horario |
| `sin_expansion` | No abre referencias |
| `sin_reactivacion` | Lo inhibido no vuelve |
| `sin_proteccion` | Inhibe sin consultar testigos |
| `sin_consecuencia` | Conserva y restaura sin esperar al resultado |

## Flujos

`anterior`, `fuerza`, `estricta` y `estricta_ingenua` son los de `f6fbd42`, sin cambios. Las ablaciones se ejecutan en `fuerza` y `retorno`.

`retorno` es nuevo: decide el rasgo A (usos 0–95), después C (96–175) y otra vez A (176–255). Hay un distractor con valor habitual el 90 % de las veces y una **señal rara** (1 de cada 8 usos) que siempre anula la validez. «Asentada» son los últimos 40 usos de cada fase.

## Criterios

Escritos antes de cualquier ejecución. Cada uno se juzga por separado. «Supera» exige la diferencia media indicada y signo positivo en 7 de 8 semillas. «Conserva» exige una pérdida media ≤ margen, y ≤ el doble en 7 de 8. Medida principal: precisión en `anterior`, equilibrada asentada en `fuerza` y equilibrada en `retorno`.

| Criterio | Exige a `retencion` | Se refuta si |
|---|---|---|
| **C** Capacidad | Conserva (0,03) frente a `sin_arbitro` en los tres flujos y en ambas formas | Prescindir cuesta aciertos |
| **P** Prescinde | ≤ 0,80 de los elementos activos por episodio de su base, en `fuerza` y `retorno`, ambas formas | Apenas inhibe |
| **A** Abstracción | En `fuerza`, supera en 0,03 a `sin_abstraccion` y a la base | Anotar relaciones no aporta |
| **I** Resoluciones | `explicita` y `referencia` difieren ≤ 0,05, aciertan juntas ≥ 0,80 donde la opaca falla, y supera a la opaca en 0,10 | La ventaja depende de la resolución |
| **S** Sueño | En `fuerza` y `retorno`, menos coste que `sin_sueno` y conserva (0,03). En `retorno`, sueños elegidos sin exploración en 7 de 8 semillas, y conserva (0,03) con menos coste que `sueno_fijo` | Dormir no se paga, o un horario basta |
| **R** Raras | Conserva (0,05) el acierto en señal rara frente a `sin_sueno`, y supera en 0,05 a `sin_proteccion` | Se pierden, o la protección sobra |
| **V** Reactivación | En la fase 3 supera en 0,05 a `sin_reactivacion`. Recuperación útil tras el cambio en 7 de 8 semillas, y más útil que dañina | Lo inhibido vuelve sin servir |
| **T** Transferencia estricta | La experiencia previa mejora en 0,05 a la versión ingenua | — |
| **E** Coste | Menos coste total y conserva (0,03) frente a la base y a `f6fbd42`, en los tres flujos | El aprendizaje no se amortiza |

- **Pieza que aporta:** quitarla baja 0,03 la medida principal en `fuerza` o `retorno`.
- **Reactivación no es recuperación.** `encendidos` cuenta accesos a lo inhibido. `restaura` cuenta cambios de estado. `recuperacion_util` exige que lo inhibido se use, que la respuesta anterior fuera errónea y que la nueva acierte. `recuperacion_danina` es el caso contrario.
- **Coste:** registro, contenido, lógica, control, retención y sueño, incluidas inspección y expansión. Son unidades lógicas, no energía.
- **Memoria:** elementos activos y guardados, episodios, nodos, filas, páginas SQLite y tamaño del archivo real, cada 64 usos (el archivo, al final).

## Lectura decidida de antemano

- Solo se dirá que aprende a prescindir **sin perder capacidad** si abren C y P. Si además abre E, que compensa.
- Si S cierra por `elegido`, el sueño habrá sido exploración y no autorregulación.
- Si `sin_consecuencia` iguala a `retencion`, las consecuencias no explican la mejora.
- T cerrado es lo esperable: las leyes nuevas son independientes y solo puede transferirse cuándo dormir.
- Una medición y una comprobación. Después no se ajusta nada. Un error del instrumento se documenta y exige semillas nuevas.
- Límite de 360 s y 4 procesos. Si se supera, se interrumpe sin guardar.

## Ensayo previo (semilla 101)

Los criterios y márgenes no han cambiado desde antes de la primera ejecución. El mecanismo se corrigió dos veces, porque inhibía casi todo:

1. Un testigo se daba por caducado si fallaba sin compañía que también estaba inhibida. Ahora solo caduca si falla con todo a la vista.
2. Contaban como testigos los aciertos que también da la respuesta por defecto. Ahora no.

También se quitaron las ablaciones de `anterior`, que ningún criterio usaba. Después de la segunda corrección no se ajustó nada, aunque el resultado sigue siendo desfavorable. Vista con una sola semilla, que no es evidencia:

- **Abren** P, I y V. **No abren** C, A, S, R, T ni E.
- Quedan activos entre el 8 y el 13 % de los elementos de la base. En `fuerza` eso cuesta unos 9–10 puntos.
- El sueño aprendido duerme demasiado (118 sueños elegidos en `retorno`) y sale más caro que no dormir y que el horario fijo.
- La señal rara baja 0,37 frente a `sin_sueno`, y `sin_proteccion` la acierta más. Al inhibirlo casi todo, ese brazo duda y mira lo inhibido casi siempre.

**La expectativa es un resultado negativo** en capacidad, sueño y señales raras. La medición decide.

## Límites

- `sin_reactivacion` acaba sin nada que mirar y responde por defecto. Superarla demuestra que la vuelta es necesaria, no que recupere todo. Conviene leer `fase3` también frente a `sin_sueno`.
- Los ocho usos que juzgan un sueño se solapan con los de otras decisiones, así que el crédito es impreciso.
- Los testigos solo cubren aciertos contra la mayoría. No detectan que inhibir vuelva segura una respuesta equivocada.
- Lo anotado cuenta como elemento activo pero no figura en el episodio. Por eso `sin_sueno` puede tener más activos que guardados.
- El registro repite una predicción común a todos los brazos de una forma y pesa mucho en el total. Las razones de coste salen por ello más cerca de 1.
- La señal rara es un rasgo exterior visible. No se prueba una señal rara dentro de una región.
- Trayectorias sintéticas, dos respuestas y ocho semillas. No se calculan intervalos de confianza.
- Tiempo previsto de la medición: alrededor de 95 s, extrapolado de los 46 s de proceso de la semilla 101.

## Revisión de integración previa a la congelación

Se conserva el umbral de R. La medida primaria `rara` restringe los casos desde el uso 56 a aquellos en los que invertir solo la señal infrecuente cambiaría el desenlace. Se informa también `rara_presente` con todas las apariciones desde ese uso, como en el ensayo de desarrollo. El agente no recibe el indicador de necesidad. Las cifras de desarrollo preceden a esta separación.

La copia de rasgos para anotaciones se cobra como lectura adicional en retención. Los testigos desplazados se marcan inactivos en SQLite y siguen ocupando espacio. La ventana de episodios del motor original sigue siendo finita. La inhibición no elimina episodios ni referencias. Los elementos activos son los visibles en una consulta ordinaria antes de una recuperación, no bytes liberados. En el flujo de retorno se separa el acierto temprano tras la vuelta de A del acierto asentado. Reactivaciones útiles y dañinas describen cambios entre la predicción inicial y la final, que puede incluir expansión adicional. El control sin reactivación contrasta su contribución.

El límite de reloj se amplió de 240 a 360 segundos antes de la congelación por la variación de tiempos en el ensayo de integración (52 s en un subconjunto de pruebas). Sin ampliar semillas, usos, presupuesto lógico ni procesos.
