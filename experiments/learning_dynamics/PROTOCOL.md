# Dinámica del aprendizaje · protocolo

**Escrito el 31-12-2026, antes de ejecutar ningún motor con este diseño.** Codex supervisa, congela y publica.

```
py -3.12 experiments/learning_dynamics/pilot.py --ensayo            # semilla 139, no guarda nada
py -3.12 experiments/learning_dynamics/pilot.py --reservas          # semillas 240–247, crea results.json
py -3.12 experiments/learning_dynamics/pilot.py --reservas --check  # réplica determinista, sin escribir
py -3.12 -m pytest -q experiments/learning_dynamics                 # instrumento. Los motores solo viven 139
```

**Se reservan 240–247 hasta publicar el cierre.** `--reservas` no sobrescribe `results.json` y `--check` nunca escribe.

## Pregunta

[Diferenciación](../differentiation/PROTOCOL.md) dejó fallos medidos tras una sola cantidad de práctica: seis dominios. ¿Cuáles eran **estados transitorios**, que más experiencia u otra experiencia resuelve, y cuáles **persisten** aunque la información baste?

Solo cambia la experiencia. No se toca el motor, no hay ablaciones y no se ajusta nada después de ver resultados.

## Configuraciones

| Nombre | Motor |
|---|---|
| `referencia` | `git archive` de `212aeff`, huella `24289bd3…` |
| `actual` | Los fuentes de `4dc2bb2`, huella `4a1dd420…` |

El piloto se niega a correr si alguna huella no es la publicada. Ambos usan la misma clase `Integrated`, las mismas entradas (se comprueba por huella) y 40 000 unidades de trabajo por tarea.

## Diseño

**Unidad de práctica:** cuatro escenas de la familia `cambios`. Salvo indicación, son las cuatro situaciones (contexto × apertura señalada) de un dominio con nombres nuevos. La dosis se cuenta en unidades.

**Puntos de control de los troncos:** 0, 1, 2, 3, 4, 6, 8, 12, 16, 24 y 32 unidades. En todos se cierra y se vuelve a abrir el motor. `diversa` se pregunta en los once. Los demás, en 0, 4, 8, 12, 16, 24 y 32. El máximo son 128 escenas, varias veces la ventana de 64 pasos del motor.

**Sondas fijas.** En cada punto se hacen las mismas preguntas, con la misma redacción, en todos los brazos. Cada pregunta corre sola, en una copia desechable de la misma base. La práctica nunca las ve. Las excepciones son `identica` y, en `local`, `ancla`: siguen lo que vivió cada brazo.

### Troncos, a igual dosis

| Brazo | Qué se vive | Qué aísla |
|---|---|---|
| `diversa` | Un dominio nuevo por unidad | Curva principal |
| `repetida` | La primera unidad, idéntica, una y otra vez | Más de lo mismo |
| `superficial` | El primer dominio, con detalles irrelevantes nuevos | Novedad sin información sobre la ley |
| `estrecha` | Los dominios de `diversa`, con un solo contexto | Nombres nuevos sin transformaciones nuevas |
| `local` | Las escenas de `diversa`, con una regla propia por dominio. Cada pareja de unidades lleva reglas opuestas | Práctica sin relación común |
| `bloques` | Las escenas de `diversa`. Cada 8 unidades, primero todas las de un contexto y luego las del otro | Orden |
| `rara` | `diversa` con 1 de cada 8 escenas sustituida por una excepción | Frecuencia |
| `frecuente` | Lo mismo, 1 de cada 4, repartidas | Frecuencia |
| `inicio`, `final` | Las escenas de `frecuente`, con las excepciones al principio o al final de cada 8 unidades | Distribución |
| `valores` | Como `diversa`, pero el contexto es el valor de un rasgo sin nombre estable | Control de límite de representación conocido |
| `cadena_vacia` | Lecciones encadenadas desde cero | Control de composición |

`bloques` y `diversa`, igual que `frecuente`, `inicio` y `final`, tienen el **mismo multiconjunto de escenas en 8, 16, 24 y 32**. Solo se comparan ahí. Todas las excepciones ocurren en el primer dominio: llevan una marca visible y siempre la misma operación.

### Ramas, desde la base de un tronco con 16 unidades

| Rama | Base | Qué se vive después |
|---|---|---|
| `relleno` | `diversa` | 8 unidades ajenas (96 pasos, más que la ventana) y 8 de retorno |
| `inversion` | `diversa` | 8 unidades con la ley contraria y 8 de retorno |
| `cadena` | `diversa` | 8 unidades encadenadas |
| `cadena_local` | `local` | Las mismas 8 unidades encadenadas |
| `compuesta` | `diversa` | 8 unidades de tres piezas |

Puntos: 1, 2, 4 y 8 unidades de cada fase. Las unidades de **retorno son gemelas estructurales de las primeras de `diversa`**: mismas escenas con otros nombres. Así, el ahorro al reaprender se compara con el primer aprendizaje.

Cada rama rehace su tronco **sin preguntas** y debe llegar a la misma base que el tronco preguntado. Esto comprueba en cada ejecución que preguntar no contamina.

### Preguntas

| Tipo | Cuántas | Qué mide |
|---|---:|---|
| `estricta` | 16 | Adquisición y generalización: dominio nuevo, cuatro por situación |
| `renombrada` | 8 | Las ocho primeras bajo una biyección de nombres y otro orden |
| `contexto`, `transformacion` | 4 + 4 | Contracasos mínimos: se vive un caso y se pregunta su contrario |
| `variacion` | 4 | Más acciones y más rasgos |
| `desconocida` | 4 | Sin respuesta correcta. Se mira la ventaja de la opción elegida |
| `identica` | 4 | Retención literal de la primera unidad |
| `ancla` | 4 | Escenas nuevas del primer dominio |
| `excepcion` | 4 | Las cuatro situaciones de `ancla` con la marca. Solo en brazos con excepciones |
| `encadenada` | 12 | Un paso que depende de cuál relación se cumplió. Solo en cadenas |
| `compuesta` | 8 | Tres piezas separadas. Solo en su rama |

El azar entre cinco acciones es 0,20. Elegir siempre una de las dos aperturas da 0,50.

### Cobertura

En cada punto se registran, sin consultar al motor: escenas, pasos, escenas distintas, dominios, escenas por situación, transformaciones distintas sin nombres, excepciones y proporción de escenas nuevas desde el punto anterior.

## Régimen de cada curva

Se aplica a la media de semillas, por tipo, tronco y motor. «Temprano» es la media en 8 y 12 unidades, y «tardío», en 24 y 32.

| Régimen | Regla |
|---|---|
| `adquirida` | Alcanza 0,75 y después nunca baja de 0,65 |
| `inestable` | Alcanza 0,75 y después baja de 0,65 |
| `en_curso` | No alcanza 0,75 y sube al menos 0,10 de temprano a tardío |
| `regresion` | No alcanza 0,75 y baja al menos 0,10 |
| `estancada` | No alcanza 0,75 y cambia menos de 0,10 |

## Causa de cada fallo

Solo en `actual`, el único motor que declara relaciones sin nombres. Se aplica en este orden a cada pregunta fallada cuya respuesta es una apertura:

| Clase | Regla |
|---|---|
| `representacion` | Otra pregunta `estricta` del mismo punto, con la respuesta contraria, tiene la misma descripción interna de diferencias |
| `no_usada` | Hay lectura favorable al papel correcto y se eligió otra acción |
| `no_consultada` | No se consultó ninguna relación, y en ese punto una `estricta` de la misma situación sí tuvo lectura favorable |
| `inaccesible` | Esa pregunta tuvo antes lectura favorable, una relación con sus mismas condiciones **está guardada**, y ya no habla |
| `desaparecida` | La tuvo, esa relación estuvo guardada en algún punto y **ya no lo está** |
| `evidencia_caducada` | La tuvo, pero ninguna relación guardada llegó a tener esas condiciones: solo episodios |
| `no_adquirida` | Nunca hubo lectura favorable |

La identidad de una relación es su papel y sus condiciones, con las referencias sustituidas por su contenido. No depende del número de fila.

En `identica`, `ancla` y `excepcion`, para ambos motores, se registra aparte si queda **rastro** de la operación correcta en objetos o pasos guardados. Fallar con rastro es inaccesibilidad. Fallar sin rastro es desaparición.

**Lectura conjunta.** Un fallo se llama:

- **Transitorio** si su curva en `diversa` es `adquirida` o `en_curso`.
- **Compatible con un límite arquitectónico**, dentro del rango medido, si está `estancada` en `diversa`, el control demuestra que la información basta y la clase mayoritaria de sus fallos en 24 y 32 es `representacion`, `no_usada` o `no_consultada`.
- **De retención** si es `inestable` o `regresion`.
- **Sin decidir** en otro caso. `estancada` con `no_adquirida` no separa un límite del motor de una práctica inadecuada.

## Transiciones

No se suponen. Se buscan en `diversa`, la única curva densa, en ambos motores. En la curva `estricta` de una semilla, un intervalo es candidato si cumple todo:

1. Sube al menos 0,375 entre dos puntos contiguos.
2. Antes hay meseta: ningún punto anterior supera en más de 0,125 al de partida.
3. Después se sostiene: ningún punto posterior baja más de 0,125 del de llegada.
4. Concentra al menos el 60 % de la distancia entre el mínimo y el máximo de la curva.

**Falsa alarma.** El mismo criterio se aplica a 2000 curvas simuladas sin salto, con probabilidad lineal en el índice del punto entre los extremos observados. Cada situación acierta o falla en bloque, un supuesto de dependencia perfecta dentro de cada situación. La tasa simulada describe este escenario y no constituye una cota universal.

**Antecedentes.** De cada candidato se informan los valores en el punto previo, el de partida y el de llegada de: lectura favorable disponible, relaciones guardadas, relaciones nuevas, ventaja, transformaciones cubiertas y errores al practicar. Hay **precursor** si la disponibilidad sube al menos 0,25 en el intervalo anterior al salto. Un precursor no es una causa.

## Hipótesis y criterios

Pareados por semilla, sobre `actual`. «+x» exige esa diferencia media **y** p ≤ 0,05 en una prueba de signos unilateral sin empates. «±x» solo exige que la media no se aparte más de x: es tolerancia, no demuestra igualdad. Entre paréntesis, la dosis.

| Criterio | Se cumple si | Si falla |
|---|---|---|
| L1 Adquisición | `diversa` `estricta` (32) ≥ 0,75, +0,25 sobre (0), +0,25 sobre `local`, +0,20 sobre la referencia | Ni 32 dominios bastan para la relación |
| L2 Efecto de la dosis | `diversa` `estricta`, media de 24 y 32, +0,15 sobre media de 4 y 6 | El nivel anterior no era falta de práctica |
| L3 Información nueva | `diversa` +0,20 sobre `repetida` (16 y 32). `superficial` ±0,10 de `repetida` (32) | Cuenta la cantidad, o la novedad irrelevante |
| L4 Transformaciones | En el contexto no vivido, `diversa` +0,25 sobre `estrecha`. En el vivido, `estrecha` no baja más de 0,10 (32) | La cobertura no decide |
| L5 Frecuencia | `frecuente` `excepcion` (32) ≥ 0,75 y +0,15 sobre `rara`. `estricta` no baja más de 0,10 de `diversa` | Más excepciones no las enseñan, o dañan la regla |
| L6 Distribución | `inicio` y `final` ±0,10 de `frecuente`, en `excepcion` y `estricta`, media de 8, 16, 24 y 32 | Importa cuándo llegan |
| L7 Alternancia | `bloques` ±0,10 de `diversa` en `estricta`, media de los mismos puntos. El último contexto vivido no supera al otro en más de 0,15 | Hay recencia |
| L8 Contracasos | `contexto` y `transformacion` (32) ≥ 0,75 y +0,25 sobre (4) | La práctica no los resuelve |
| L9 Renombrado | `renombrada` (32) ≥ 0,75 y mismo papel en ≥ 0,90 de las parejas | Depende de nombres u orden |
| L10 Retención | Tras 8 de relleno, `estricta` e `identica` no bajan más de 0,10 de la base | Lo aprendido dependía de lo reciente |
| L11 Revisión | Tras 8 de ley contraria se responde según ella en ≥ 0,60. Tras 8 de retorno, `estricta` ≥ 0,60. Ahorro: +0,15 en retorno (1 y 2) sobre `diversa` (1 y 2) | No se revisa, o no se recupera |
| L12 Composición | `cadena` `encadenada` (8) ≥ 0,75, +0,15 sobre `cadena_local` y sobre `cadena_vacia` (media de 1 y 2), y uso de una relación superior en ≥ 6 de 8 semillas | Haber estabilizado la relación no ayuda a construir sobre ella |
| L13 Composición lejana | `compuesta` (8) ≥ 0,75 y +0,20 sobre la referencia | Queda fuera de alcance también con más práctica |
| L14 Representación | Colisiones: 0 en `diversa` y 1 en `valores`. `valores` `estricta` (32) ≤ 0,60 | El control de representación no se comporta como se declaró |
| L15 Coste | Resolver una `estricta` (32) cuesta como mucho lo que en (4). El trabajo total no pasa de 1,25 veces la referencia | Practicar no abarata, o sale caro |
| L16 Transición | Candidato en ≥ 6 de 8 semillas de `diversa`, con falsa alarma ≤ 0,05 | La curva es gradual, o el criterio no la separa del azar |
| L17 Traza | Las diferencias declaradas coinciden con las recalculadas desde los estados reales | La traza no es fiable |
| L18 Integridad | Mismas entradas, ninguna acción prohibida, base intacta tras preguntar, y misma base con preguntas y sin ellas | No se interpreta nada más |

**L18 es obligatorio.** Los demás se juzgan por separado, sin veredicto único ni corrección por multiplicidad.

**Previsión.** Por los límites ya publicados, se espera que fallen L8 y L13, y que L14 se cumpla. Sobre L2, L11 y L12 no hay previsión.

## Coste

Se guarda separado: trabajo e instrucciones SQLite de la **práctica**, acumulados por dosis, y de la **resolución** posterior, por pregunta. El coste de resolver un contracaso incluye solo la pregunta, no el caso vivido antes.

## Identificabilidad

Se comprueba sin motores, con semillas de juguete:

- El aprendiz de control de diferenciación recibe lo mismo que un motor y responde bien las preguntas respondibles, también en `valores`, cadenas, `compuesta` y tras las ramas. La información basta. No es una configuración.
- Cada brazo cumple lo que declara: multiconjuntos, cobertura, gemelas, reglas opuestas y sondas que no comparten nombres con la práctica.

## Qué se sabía al escribir esto

Se habían leído los resultados publicados de diferenciación y el código del motor. Los márgenes repiten los de aquel protocolo cuando existe equivalente. Para medir duraciones se corrió su `--ensayo` publicado (semilla 129) y se vieron sus aciertos. De este diseño no se había ejecutado nada.

**Cambio posterior al primer ensayo.** Un `--ensayo` (139) duró 164 s. Para abreviar, los troncos distintos de `diversa` pasaron de 11 a 7 puntos preguntados, y las transiciones quedaron limitadas a `diversa`. De aquel ensayo se vio qué criterios se cumplían (solo L14, L17 y L18) y las cifras de L14 y L15. No cambió ninguna experiencia, pregunta, margen ni regla. **Corrección del instrumento tras el segundo ensayo.** Se vieron, además, el régimen y las causas de tres tipos en `diversa`. La clase `evidencia_caducada` contaba lecturas con relación guardada, porque el motor no declara su fila cuando habla por contraste. Ahora la identidad sale de las condiciones de la propia lectura, como ya decía este texto. No cambió ningún margen.

Un ensayo de una semilla no puede cumplir ningún «+x»: p nunca baja de 0,5.

## Límites

- **Persistir hasta 32 unidades no demuestra un límite.** Otra dosis u otra experiencia podría resolverlo.
- **La causa se deduce de lo que declara el motor.** Es asociación entre traza y conducta, no intervención.
- **`no_consultada` usa una pregunta gemela**, no la propia.
- **Reiniciar en cada punto de control**, se pregunte o no, forma parte de la práctica. Es igual en todos los brazos.
- **Igual dosis no es igual número de pasos:** los errores también ocupan ventana. Se registran ambos.
- **Igual dosis tampoco garantiza haber visto cada solución.** Una escena se corta tras cuatro intentos más que su longitud. En el ensayo quedaron sin completar 173 de 3424, sumando brazos y motores. Se informa por punto y motivo.
- **`bloques` separa las escenas de un dominio.** Orden de contextos y dispersión del dominio van juntos.
- **Mundos sintéticos, sin ruido, y ocho semillas.** No alcanzar un margen no demuestra ausencia de efecto.
- **Las preguntas de una situación no son independientes.** Por eso la unidad estadística es la semilla.

## Antes de abrir las reservas

1. Pruebas del instrumento en verde y `--ensayo` con L17 y L18 conformes.
2. Codex congela protocolo y piloto.
3. Evaluación solicitada por el usuario, una vez cumplidos los dos pasos anteriores.

Después se publican todos los resultados, también los desfavorables.

## Cierre

Tras 62 pruebas correctas y ensayo 139 conforme en L17 y L18 se congelan protocolo, piloto e instrumentos antes de abrir 240–247. Las huellas publicadas en 4dc2bb2 identifican los dos motores y se verifican al ejecutar. Los ensayos no forman parte de la evidencia.
