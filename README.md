# Prometheus 0.9 · Transferencia contextual

El motor aprende marcos y composiciones en SQLite. El usuario puede revisar
cada salto y corregir una predicción sin penalizar otras operaciones.
El motor de conversación con reglas manuales sigue bajo --legacy.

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

## Familiaridad entre trayectorias rivales

Cuando compiten varias políticas inhibidas, se compara el recorrido local con
los dos pasos ordenados de las composiciones aprendidas. El prefijo más largo
aporta una fracción de 0, 1/2 o 1. Esto permite reconocer el inicio aunque el
siguiente paso sea nuevo. La combinación de señales existente integra el
impulso contextual y ese mismo impulso ponderado por la fracción reconocida.
Solo afecta a la competencia por explorar. La traza muestra `familiarity` en
cada salto y foco. Un cero también puede indicar que no hubo competencia.

El sueño indexa las reglas por primer paso. Una memoria previa sin ese índice
puede consultar las reglas directamente hasta la próxima consolidación.
La comparación se limita a composiciones de dos pasos y no suma coincidencias
de varios caminos ni estima la veracidad de una conclusión.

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
