# Prometheus 0.7 · Memoria de conversación

Este prototipo en español extrae afirmaciones sencillas y conserva su
procedencia en SQLite. La interpretación combina reglas escritas en
Python, construcciones aprendidas y consultas por entidad y relación.
No hay entrenamiento de redes ni comunicación externa durante la ejecución.

## Conversar

Desde la carpeta que contiene el paquete, o tras instalarlo, ejecuta

```powershell
py -3.12 -m micro_cognitive_engine --db prueba07.sqlite --dialogue
```

Usa una memoria nueva e introduce una línea por turno.

```text
Mara es la hermana de Teo.
Mara vive en León porque trabaja cerca.
¿Dónde vive la hermana de Teo?
¿Por qué?
Rectifico: Mara vive en Puebla.
¿Dónde vive Mara?
¿Dónde trabaja Mara?
En Atlas.
¿Qué sabes de Mara?
/salir
```

La explicación reúne los dos episodios y la razón declarada. La
rectificación sustituye la residencia vigente. Al faltar el trabajo,
el diálogo solicita un dato y admite una respuesta breve con «En».
Al cerrar se pierde el foco de conversación. Los recuerdos persisten.

## Texto extenso y privacidad

```powershell
py -3.12 -m micro_cognitive_engine --db prueba07.sqlite --read relatos.txt --source relatos
py -3.12 -m micro_cognitive_engine --db prueba07.sqlite --ask "¿Dónde vive Mara?"
py -3.12 -m micro_cognitive_engine --db prueba07.sqlite --episodes --budget 8
py -3.12 -m micro_cognitive_engine --db prueba07.sqlite --index-history --budget 64
```

--read acepta UTF-8 y procesa líneas de hasta 8192 caracteres en lotes de
32 fragmentos. Cada línea es independiente. Los lotes ya confirmados se
conservan si una línea posterior falla. Esta vía alimenta los índices de
lenguaje y recuerdos. Usa --learn para el recorrido completo de operadores.
Las frases cortadas entre fragmentos pueden quedar sin analizar.
--index-history recupera episodios activos anteriores a esta versión por
lotes. Repite hasta que el contador llegue a cero. --context separa bases.

El texto y las correcciones quedan en claro, a veces normalizados al
resolver pronombres. --retract desactiva fuentes en los índices, sin
borrado seguro del archivo. Evita datos sensibles. Una corrección conversacional
afecta al índice de diálogo. Los experimentos antiguos de clasificación,
simulación y descubrimiento pueden seguir viendo versiones anteriores.

## Qué se está ensayando

- **Adquisición**. Lee hechos en bloques y consulta por sujeto y relación
  sin reconstruir todo el mapa. Sigue habiendo un vocabulario de partida.
- **Gramática**. Interpreta algunas coordinaciones, negaciones y causas.
  Dos pares como «Ana vive en Lima. Ana tiene su hogar en Lima.» y
  «Elsa vive en Cádiz. Elsa tiene su hogar en Cádiz.» permiten aprender
  una expresión alternativa para una tercera persona tras --rest.
- **Representación**. Distingue sujeto, relación, valor, signo, episodio
  y corrección. No fusiona identidades automáticamente.
- **Referencias**. Usa un foco reciente y pregunta si hay varios referentes.
  Cambios de tema abruptos, pronombres y elipsis siguen siendo frágiles.
- **Explicaciones**. Puede reconstruir relaciones familiares de dos pasos
  y citar motivos explícitos. Las respuestas se construyen con reglas.
- **Curiosidad**. Ante determinados huecos pregunta por el dato. Una
  declaración nueva no equivale a una corrección. Las discrepancias pueden
  requerir confirmación. Los filtros de citas e incertidumbre son heurísticos.
- **Evaluación**. Los casos de Claude son sintéticos. No se han probado
  conversaciones humanas independientes ni se ha medido energía física.

## Resultados y reproducción

```powershell
py -3.12 -m pytest -q
py -3.12 -m micro_cognitive_engine.examples.evaluate_conversation
py -3.12 -m micro_cognitive_engine.examples.measure_dialogue
```

El evaluador solo comprueba una palabra esperada y la ausencia de otra
en la última respuesta. Puede aprobar una frase poco útil. En las dos
series de desarrollo los primeros resultados fueron 2/8 y 2/8. Tras
revisión alcanzaron 8/8 y 6/8. La tercera serie, inédita para la versión
congelada en 9ada289, obtuvo 2/10. Tras corregir una respuesta con un
nombre desmentido, la repetición dio 3/10. Conservar las tres series
permite detectar regresiones. Ninguna constituye ya un examen inédito.

El ensayo de escala usa 5000 declaraciones de una estructura idéntica y
10000 preguntas directas por nombre. El tiempo de CPU excluye la ingesta.
El pico de tracemalloc solo abarca asignaciones de Python durante la
lectura. No mide SQLite completo, tamaño del archivo, latencia de una
conversación libre ni julios. Véase [protocolo de energía](LANGUAGE.md).
