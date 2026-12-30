# Prometheus 0.9 · Transferencia contextual

El motor aprende marcos y composiciones en SQLite. El usuario puede revisar
cada salto y corregir una predicción sin penalizar otras operaciones.
El motor de conversación con reglas manuales sigue bajo --legacy.

## Reflexión experimental sobre operaciones

Con `--dialogue --reflective`, el regulador puede comparar evocación y exploración a partir de transiciones observadas. Usa `/mente` para ver la última decisión y `/operaciones` para reconstruir propuestas y resultados del contexto. El modo habitual conserva su política. El [informe](REFLECTION.md) explica el [protocolo](PROTOCOL_REFLECTION.md), los límites de transferencia y el coste de la búsqueda.

## Autorrepresentación y control de segundo orden

En diálogo, `/operaciones` muestra lo que el motor ha aprendido de su actividad.
Desde la terminal, `--operations` recupera esos datos de la base y contexto
seleccionados. La API equivalente es `Regulation(engine).inspect()` en
`micro_cognitive_engine.metacognition`.

- `operations` agrupa cada operación por objetivo y efecto. Incluye rasgos
  compartidos, coste medio y referencias a los episodios.
- `macros` muestra secuencias de dos pasos. Se necesitan al menos dos casos
  en que el segundo paso tuvo éxito tras el primero. Para probar una secuencia
  se conserva lo que esos casos comparten sobre el paso anterior y el estado
  actual. Los fallos compatibles también cuentan al estimar su utilidad.
- `criteria` recoge cambios propuestos y escritos en el criterio de selección,
  sus resultados y si siguen activos, se revisaron o se retiraron. En `/mente`,
  `last.intervention` incluye la acción original, la lectura interna, la
  propuesta, su aplicación y el trabajo adicional de la elección.
- `work` cuenta trabajo del segundo orden en la instancia actual. No se
  acumula entre sesiones.

El primer paso ya se ejecutó y tuvo una consecuencia observable. Solo cuando
llega otro evento de la misma familia se considera el segundo paso. Una decisión
pendiente entre ambos impide asociarlos. La lectura interna refleja el progreso,
si el resultado contrariaba la expectativa mayoritaria y si superó el coste
previsto. Cuando la secuencia sugiere una alternativa, se calcula una propuesta
con el selector habitual. Se escribe el criterio local y se vuelve a seleccionar
con las expectativas guardadas. No se ejecuta ninguna operación fuera de las
permitidas para ese evento. La escritura afecta a esa selección y solo vuelve
a tener efecto si la evidencia vuelve a justificarla.

El objetivo sigue siendo una familia definida por el motor (consulta,
iniciativa o consolidación). Las secuencias se aprenden entre operaciones ya
disponibles. No se crean funciones ejecutables ni fines independientes. Las
tablas m11 conservan hasta 64 pares y 64 criterios por contexto y familia.
Los episodios anteriores a esta actualización siguen disponibles para el primer
orden. No se reconstruyen secuencias antiguas sin registro de su continuidad.

### Prueba de intervención

Con `--dialogue --freeze-criteria` se siguen registrando episodios y calculando
propuestas. Se bloquea la escritura de criterios y su efecto en la decisión.
Para comparar desde el mismo estado usa copias de la base. El evaluador crea
copias en memoria y no usa la base del usuario.

```powershell
py -3.12 -m micro_cognitive_engine.examples.evaluate_second_order
```

En el ensayo sintético se equilibran dos posibles resultados del primer paso
y se repite el diseño diez veces cambiando el orden de las etiquetas. Son
variantes de la misma tarea, no veinte dominios independientes. En cada par,
el primer orden ve los mismos datos y ambas acciones cuestan una unidad. La
condición con lectura intercambiada usa la señal real de la otra variante.
Con la escritura bloqueada se obtiene la misma propuesta que con ella activa.

| Condición | Intacto | Escritura bloqueada | Lecturas intercambiadas |
|---|---:|---:|---:|
| El resultado anterior identifica la continuación útil | 20/20 | 10/20 | 0/20 |
| Ambas continuaciones son válidas | 20/20 | 20/20 | 20/20 |

Al invertir qué continuación era útil, el criterio se aplicó dos veces sin
éxito. Desde la tercera decisión hasta la octava dejó de intervenir y se
eligió la alternativa correcta. El coste de cálculo se mide aparte.

En cinco ritmos de enseñanza con el motor real y datos sintéticos, las
decisiones de sueño con progreso pasaron de 127 a 128 sobre 180. Cuatro ritmos
quedaron iguales. En el quinto se evitó una espera al pedir el modelo.
El coste lógico de las operaciones fue 38 870 en ambos casos. La capa de
segundo orden añadió 1 942 unidades con escritura habilitada. Esto muestra un
efecto limitado y no demuestra ahorro energético ni mejora general del diálogo.


## Aprendizaje sobre la actividad del motor

En `--dialogue`, `/mente` muestra la última decisión, sus alternativas, los
rasgos compartidos con episodios anteriores, el reparto de atención y el
historial. `/ruta` sigue mostrando la evidencia de la respuesta.
Para consultar los resultados retenidos al volver a abrir la misma base, usa
`--history` con el mismo `--db` y `--context`. La última competencia completa
solo se conserva en la sesión. El historial persiste en tablas SQLite propias.

### Qué aprende

El regulador recibe señales booleanas de actividad, por ejemplo si faltaba una
premisa, si un salto quedó inhibido o si se agotó el presupuesto. Busca rasgos
comunes a los episodios de cada operación y calcula el progreso y el coste que
cabría esperar. Se reutiliza la atención del motor para ponderar esas
regularidades y para comparar operaciones. La repetición sin progreso en un
mismo estado reduce temporalmente la activación de esa operación. El coste
desempata a favor de alternativas con una tasa de éxito observada igual o
mejor. No hay garantía de encontrar una alternativa que nunca se ha probado.

| Decisión | Cómo se observa el resultado |
|---|---|
| Evocar o explorar | La recuperación directa se comprueba contra hechos guardados. Una hipótesis por sí sola no demuestra éxito. Una exploración elegida y registrada puede recibir crédito mediante `/resultado` en ese turno. |
| Preguntar o esperar | Una respuesta válida resuelve la pregunta aunque refute la predicción. `/omitir` indica que la oferta no fue útil. Si espera, se comprueba después si apareció la evidencia o siguió abierta la pregunta. Cerrar el diálogo no cuenta como rechazo. |
| Consolidar o aplazar | Si llega otra observación, aplazar permitió agrupar trabajo. Si llega una consulta que necesita el modelo, consolidar antes evitó esa espera. El aprendizaje se produce al observar el siguiente evento. |

Se programaron las alternativas disponibles, las señales, los criterios de
progreso y los límites. La preferencia entre las alternativas cambia con los
resultados. En frío se priorizan evocar, preguntar y aplazar. Las aclaraciones
necesarias para una pregunta directa, la consolidación atómica de una respuesta
y las órdenes explícitas conservan prioridad. `/iniciativa` solicita la pregunta
incluso cuando el motor habría esperado. Con premisas temporales se hace la
búsqueda completa para detectar contradicciones. Si la evocación no basta, la
exploración usa el presupuesto restante y puede agotarlo antes que una búsqueda
directa. La última recuperación inequívoca se puede reutilizar en memoria
mientras no cambien la revisión, el contexto ni la pregunta.

El historial conserva hasta 64 episodios y 64 decisiones sin resolver por
familia y contexto. Para estimar el resultado se usan como máximo los cuatro
últimos episodios por estado y operación. Las tablas internas del diálogo
guardan señales y resultados, sin el texto de las preguntas. Las decisiones
pendientes de la sesión no se reanudan automáticamente al cerrar el proceso.
Los datos de enseñanza siguen en sus tablas originales.

En Python, `Regulator` está en `micro_cognitive_engine.regulator`.
Llama a `after_lesson()` una vez después de cada nueva observación libre,
comprueba `require_model()` antes de `ask(...)` y consulta `history()`.
La API de consulta directa `AssociativeEngine.ask` conserva su comportamiento
sin entrenamiento del regulador.

### Comparación reproducible

`py -3.12 -m micro_cognitive_engine.examples.evaluate_regulation` compara 350
consultas en cinco mundos sintéticos. Se obtuvieron las mismas respuestas,
estados y lagunas, sin agotamientos. Solo 100 consultas sin premisas temporales
activaron la elección de estrategia. El contador de búsqueda pasó de 44 195 a
41 825 unidades. La regulación añadió 2 290 unidades de primer orden y 290
de segundo orden, para 44 405 en total.
El resultado depende de la frecuencia de las repeticiones. En las 50 consultas
de recuperación sin repetición, la regulación añadió más trabajo del que ahorró.
Estos contadores no incluyen todos los costes de SQLite, CPU o memoria y no
miden consumo eléctrico.

En `tests/test_regulator.py`, la prueba de cambio de ritmo alterna cuatro datos
individuales, seis lotes de cuatro y siete datos individuales. Tras cada dato
individual o lote se solicita el modelo. La preferencia cambia en ambas
direcciones sin enseñar una secuencia de acciones.


## Iniciativa y transferencia entre dominios

Desde la raíz del repositorio, con el paquete instalado, se puede probar en
una sesión temporal. El ejemplo no toca la base de datos de trabajo.

```powershell
py -3.12 -m micro_cognitive_engine --db ":memory:" --learn examples/iniciativa.txt --dialogue
```

### Responder en contexto

Prometheus inicia el diálogo con «¿qué instrumento aprende mirta?». Prueba
«El oboe» y luego «¿Qué instrumento aprende Mirta?». El motor recupera la
observación completa. Para probar la transferencia, introduce estos turnos
sin ejecutar comandos entre ellos.

```text
Celia estudia con la maestra Luisa.
La maestra Luisa enseña a tocar el arpa.
¿Qué instrumento aprende Celia?
```

La respuesta sobre Celia lleva la marca de hipótesis. En otra sesión, responde
a la pregunta inicial con «Mirta aprende a tocar el piano.» para refutar la
analogía. La lección no contiene la respuesta de Mirta. Para conservar lo
aprendido, sustituye `:memory:` por una ruta de SQLite.

Mientras haya una pregunta pendiente, se comprueba si el valor breve ocupa una
posición compatible en las operaciones de la memoria. Puede incluir parte del
marco aprendido. La predicción del motor no se consulta para completar el dato.
Un valor nuevo requiere la oración completa, con el sujeto y el marco adecuados.
Los límites de longitud se infieren de los valores conocidos para las expresiones
de varias palabras. Esto puede descartar nombres compuestos válidos o confundir
una enumeración desconocida con un solo nombre. No hay interpretación general
del lenguaje libre.

Una respuesta no identificada deja abierta la pregunta. Usa `/omitir` para
abandonarla sin guardar nada, o `/ruta` para inspeccionar la última decisión.
Una pregunta nueva cambia el foco. Si hace falta una premisa, el motor puede
pedirla y retomar la consulta inicial una vez por respuesta. El contexto
temporal de `--given` no se incorpora a la memoria.

### Cuándo se consolida

En diálogo, el ciclo comprueba al inicio si hay evidencia sin procesar.
Cuando la respuesta completa una relación todavía abierta, almacena solo la
observación con fuente `cycle` y consolida dentro de la misma transacción.
Si no alcanza el presupuesto, revierte la escritura. Después puede plantear
otra pregunta. El regulador decide si las observaciones libres se
agrupan o se consolidan de inmediato. El ciclo de respuesta mantiene su
garantía de consolidación antes de aceptar una respuesta.

La API expone `Cycle(engine)`. `start()` busca una pregunta, `focus(answer)`
adopta una pregunta de la consulta actual y `reply(text)` devuelve un estado,
la observación y el resultado del sueño. `pending` contiene la siguiente
pregunta, si existe. El foco es temporal y las observaciones persisten en SQLite.

Durante el sueño, las relaciones de cada composición y de parejas anidadas se
sustituyen por posiciones. Las repeticiones de una misma relación conservan su
posición. El umbral de asociación existente exige al menos dos grupos de
operaciones con relaciones y registros independientes. El esquema resultante es
una metarrepresentación limitada a estas formas. Se puede revisar en
`--inspect`, bajo `schemas` y `transfers`. Si `schemas_ready` es falso, el
presupuesto de sueño no alcanzó. Las memorias anteriores se amplían al dormir.

Al faltar una conclusión ordinaria, una operación local con un ejemplo
completo y sin contraejemplo puede aprovechar ese esquema. El resultado es una
hipótesis con procedencia. Una estructura muy general puede producir analogías
erróneas. La prueba de una analogía sigue dependiendo de observaciones nuevas.
La lógica de comparación está programada. Los marcos lingüísticos y los
ejemplos que sustentan las operaciones proceden de la enseñanza.

En diálogo, una consolidación nueva puede abrir una pregunta. `/iniciativa`
permite repetir la búsqueda. Fuera del diálogo, `--initiative` devuelve JSON.
La API `engine.initiative()` examina la memoria consolidada del contexto
seleccionado sin escribir en ella. No hay un proceso autónomo en segundo plano.
`engine.ask(...)` puede adjuntar una pregunta sobre una premisa ausente o un
caso que distinga hipótesis rivales. La traza queda en `answer.question` y
`answer.provenance`. La opción `--no-jumps` desactiva la transferencia.

### Controles reproducibles

`py -3.12 -m micro_cognitive_engine.examples.compare_initiative` genera 50
variantes por condición con etiquetas aleatorias, tanto en modo manual como
con el ciclo automático. Este último recibe primero un fragmento desconocido
que debe ignorar, y luego una respuesta breve compatible o una refutación
completa. Con dos dominios fuente y
una cadena local conectada, el motor preguntó por el dato previsto y aplicó
la relación a otro ejemplo tras confirmación en 50/50 casos. Cuando se cambió
solo la respuesta externa, las mismas 50 predicciones iniciales fueron erróneas
y las 50 transferencias se retiraron tras consolidar la contradicción.
Con una sola fuente o una cadena desconectada no inició preguntas en 100/100
controles. Estas variantes evalúan un patrón estructural concreto.


## Atención y recuperación con --record

La [auditoría del prototipo](HISTORY_MCE.md) distingue el respaldo original de
la primera versión en Git. Se recuperó su función de combinación de señales
`_smooth_score`. Aquí opera sobre nodos aprendidos. La selección competitiva
y el registro persistente de activación son nuevos.

Si la búsqueda se abstiene, un salto inhibido que aún alcanza el umbral
neutro puede recuperar acceso. La pregunta y las observaciones activan nodos
y sus vecinos a un paso. La misma función de atención selecciona hasta cuatro
focos y arbitra entre saltos. Cada política acumula activación multiplicada
por su cuota relativa al líder. Tras una primera inhibición se compara
`peso × (1 + 0,045 × activación acumulada)` con su umbral local. La capacidad,
la temperatura de 0,25 y la ganancia de 0,045 son parámetros experimentales.

Se ensaya una sola política por consulta, dentro del presupuesto restante.
El diálogo muestra una pregunta exploratoria y el identificador del ensayo.
La API conserva `hypothesis` e indica `reconsidered` en el salto.
Un ensayo exploratorio pendiente bloquea otro para la misma política.
Solo un resultado observado puede cambiar la confianza. Sin --record o
con --acceptance explícito no hay reconsideración automática.

## Familiaridad y sueño

Cuando compiten saltos inhibidos, el motor sigue los pasos dirigidos que
reconoce en la escena y en la memoria. Puede desplegar una operación ausente
en sus componentes aprendidos. Por defecto examina hasta cinco pasos y el
máximo es nueve (profundidad de consulta más uno). Un ciclo, una observación
reutilizada o dos destinos incompatibles detienen esa ruta.

La señal de cada recorrido parcial es la proporción reconocida. La función
existente de combinación de señales reúne coincidencias distintas sin sumar
otra vez el mismo prefijo. Una coincidencia completa satura la señal.
La familiaridad modula la atención entre candidatos inhibidos. No valida una
respuesta, no resuelve conflictos y no modifica la confianza. La traza muestra
`familiarity` en cada salto y foco. Un cero también puede indicar ausencia de
competencia.

El sueño conserva secuencias recurrentes con continuaciones alternativas.
Exige dos recorridos de la memoria enseñada que no compartan nodos ni registros.
El recuento es conservador y depende del orden si los recorridos se solapan.
Para limitar el trabajo se expanden hasta cuatro secuencias por primer paso y
longitud. Las hipótesis exploratorias no alimentan el índice. Una base anterior
sigue siendo legible. Ejecuta el sueño para generar el índice. Si devuelve
`paths_ready=false`, la memoria básica se ha consolidado y se puede repetir
el sueño con un presupuesto mayor.

### Pruebas de continuidad

`py -3.12 -m micro_cognitive_engine.examples.compare_depth` intercambia la
continuación de dos rutas con igual apoyo. Con diez semillas y ambos sentidos
de intercambio, la versión 700f445 eligió la rama correspondiente en 10/20
casos para cada longitud (3, 4 y 5 pasos). La nueva versión la eligió en
20/20 para cada longitud. Al desconectar el último paso, ambas dieron 10/20.
Se evalúa el orden de exploración en datos sintéticos.

### Medición de batería en Windows

`py -3.12 -m micro_cognitive_engine.examples.battery_windows` alterna tres
ventanas de referencia con dos de carga. Cada una tiene ocho segundos de
adaptación y treinta de medición. Cada ciclo crea memoria temporal, enseña
16 ejemplos, consolida y prueba dos proyecciones. El script integra lecturas
de descarga del equipo completo. La diferencia con ventanas contiguas incluye
la actividad de otras aplicaciones y el retardo del sensor. Si se aproxima a
cero o cambia de signo, no se puede atribuir un consumo al proceso.

### Referencia de dos pasos (700f445)

Desde la raíz, con el paquete instalado, ejecuta
`py -3.12 -m micro_cognitive_engine.examples.compare_paths`.
Se intercambia cuál de dos proyecciones igualmente apoyadas tiene la
continuación observada, con 25 semillas y dos órdenes de presentación.
Ambas conducen a la misma respuesta. Se mide qué ruta se explora primero.

| Variante | bc504ba | Con familiaridad |
|---|---|---|
| Continuación conectada | 50/100 | 100/100 |
| Continuación desconectada (control) | 50/100 | 50/100 |
| Coste máximo del ensayo en unidades internas | 97 | 105 |

En el control se cuenta la ruta que habría coincidido si el tramo estuviera
conectado. El evaluador contextual general mantuvo los aciertos, errores y
abstenciones de bc504ba, incluidos 30 errores de 100 en el entorno adverso
adaptativo con rho=1. La preferencia observada no implica mayor precisión.

## Experimento guiado

Desde la raíz del repositorio en PowerShell, con Python 3.12 y una base nueva

```powershell
py -3.12 -m pip install -e ".[dev]"
py -3.12 -m micro_cognitive_engine --db aula.sqlite --learn examples/aula09.txt --sleep --ask "¿Quién responde por el lienzo?" --given "El lienzo descansa en el cofre Azul." --given "El cofre Azul lo custodia Clara."
```

Se espera la hipótesis «por el lienzo responde clara». Repite sin la segunda
premisa para inspeccionar los huecos. Las cadenas de custodia, cauces y
aprendizaje son convenciones pedagógicas locales. No son reglas universales.
[Ejemplos del aula](examples/aula09.txt) · [Otros ejercicios](examples/pedagogia09.txt).

También se pueden presentar ejemplos como preguntas seguidas de respuestas
en un archivo. En --dialogue usa «pregunta => respuesta», /sueño, /ruta y
/resultado seguido del texto correcto cuando exista un ensayo registrado.
--record activa el registro. --inspect permite revisar la memoria.
--scene añade una etiqueta opcional dentro de --context. Ambos se guardan
en claro. --no-jumps desactiva saltos y --acceptance fija un umbral.
Usa --resolve ID "resultado" con el mismo --db y --context para corregir
un ensayo una sola vez. Solo se registra una hipótesis si la prueba sustenta
una única política de salto. No se asigna crédito ambiguo.

## Auditoría y decisiones

A. En 0.8.1 el contexto de consulta ya modificaba las aristas disponibles.
La guarda de unión exigía demostraciones conjuntas. La política por escena
del borrador 0.9 introdujo interferencia al aumentar el umbral de todos los
saltos de una escena por un único fallo. Se conserva el modo strict=True
para contrastar la guarda antigua. No se importan operadores de 0.7.

B. Durante el sueño se conservan objetos con pasos, soporte y episodios,
planes de composición, proyecciones e índices. No se escriben las hipótesis
como experiencias. Los planes inéditos combinan operaciones que coinciden
en el marco intermedio. Su soporte n es el mínimo entre los dos tramos.
El puente entre nodos requiere al menos dos rasgos comunes compatibles.
Las proyecciones requieren coincidencias funcionales sin contraejemplo
observado. La fuerza es (1+n)/(2+n), multiplicada por la cobertura de
rasgos para puentes. Es un estimador experimental, no una probabilidad
calibrada. Una política se identifica por escena, objetivo, tipo de salto
y operaciones implicadas o conjunto de rasgos activos.

La regla de aceptación usa λ = 0,5 + 0,45 × (1 − W), donde W es el peso
suavizado de resultados de esa política. Parte de 0,725. Los coeficientes
son decisiones de implementación. El descuento rho se aplica al resolver.
threshold(scene) es un resumen diagnóstico; cada decisión devuelve el
umbral local exacto. Un registro antiguo sin atribución no se puntúa.
Este λ de aceptación es una extensión del criterio regulable del §24,
distinto de la ganancia del campo (§8) y del reparto de crédito (§11).
El sueño es determinista y explícito. Falta probar exploración espontánea,
variación de λ durante el sueño y lenguaje libre.

C. El aula se mantiene separada del motor. Los marcos aún requieren
ejemplos alineados. La enseñanza no demuestra adquisición gramatical
general ni fluidez conversacional. Las memorias 0.8 deben ejecutar de
nuevo --sleep para construir los índices.

D. Controles reproducibles

```powershell
py -3.12 -m pytest -q
py -3.12 -m micro_cognitive_engine.examples.evaluate_contextual
```

Comparación del modo adaptativo con rho=1 en las semillas 90417 a 90421.
Cada celda muestra aciertos / errores / abstenciones en 100 consultas.
Las exploraciones cuentan como predicciones, incluso cuando se presentan como preguntas.

| Entorno | 0.9 (1a7f736) | Con atención |
|---|---|---|
| Favorable | 50/0/50 | 50/0/50 |
| Adverso | 0/10/90 | 0/30/70 |
| Favorable a adverso | 25/25/50 | 25/25/50 |
| Adverso a favorable | 0/10/90 | 25/15/60 |

La recuperación aumenta los errores si persiste el contexto adverso.
La búsqueda indexada coincidió con la lineal en las 300 consultas.
En la cadena de tres relaciones de tests/test_attention.py, una consulta
ordinaria costó 59 unidades en ambas versiones. Tras un error, la abstención
registrada pasó de 53 a 69 y el reintento costó 81. Son unidades del contador
interno, sin equivalencia demostrada con energía.

### Referencia histórica de 1a7f736

Cinco semillas, 20 pruebas por condición. Con sueño y saltos, 100/100
uniones y 100/100 puentes sintéticos correctos, 100/100 abstenciones ante
señuelos. Sin saltos el motor se abstuvo en los dos primeros grupos.
Con rho=1, aciertos / errores / abstenciones por cada 100 casos

| Escenario | Fijo | Adaptativo | Reexaminar cada cuarta abstención |
|---|---|---|---|
| Favorable | 50/0/50 | 50/0/50 | 85/0/15 |
| Adverso | 0/50/50 | 0/10/90 | 0/30/70 |
| Favorable a adverso | 25/25/50 | 25/25/50 | 35/35/30 |
| Adverso a favorable | 25/25/50 | 0/10/90 | 10/20/70 |

El reexamen baja el umbral a cero en una consulta adicional. Tiene mayor
coste y solo se usa en el evaluador. La búsqueda indexada y lineal dieron
iguales respuestas en 300 consultas. Disminuyó el coste lógico, sin ventaja
uniforme de CPU. No se midieron julios. Los resultados sintéticos no
permiten extrapolar precisión a una conversación humana.

[Guía anterior y límites del protocolo 0.8](VERSION_08.md)
