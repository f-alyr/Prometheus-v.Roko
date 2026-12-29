# Prometheus MCE 0.2 · Memoria y rutas

Implementación experimental inspirada en el MC 0.4, §§11, 17, 23, 24 y 45.
La base de partida es e28ed61. El archivo histórico de junio descrito en
§48 no estaba en el proyecto. Los experimentos de esta versión son nuevos.

## Experimento local

Desde PowerShell, tras instalar el paquete, usa una base nueva para que
el primer ensayo tenga identificador 1.

```powershell
'Luna es una gata. Gata es un felino. Felino es un animal.' | Set-Content -Encoding utf8 fauna.txt
py -3.12 -m micro_cognitive_engine --db fauna.sqlite --learn fauna.txt --source atlas
py -3.12 -m micro_cognitive_engine --db fauna.sqlite --predict Luna animal
py -3.12 -m micro_cognitive_engine --db fauna.sqlite --resolve 1 si
py -3.12 -m micro_cognitive_engine --db fauna.sqlite --trials
py -3.12 -m micro_cognitive_engine --db fauna.sqlite --ask "¿Luna es un animal?"
py -3.12 -m micro_cognitive_engine --db fauna.sqlite --retract atlas
```

## Contrato y límites

- Escribe una clasificación por oración, con la forma «A es un B»,
  «A es una B» o su negación explícita. Cada término admite hasta seis
  palabras. Se normalizan mayúsculas y espacios. Evita subordinadas y
  textos ambiguos. Los cortes de fragmento pueden dividir un hecho.
  El índice se alimenta de nuevas ingestas. Para documentos de 0.1,
  crea otra base e ingiere los originales. El resto del motor conserva
  su flujo anterior y puede responder desde el archivo de texto.
- Solo se encadenan clasificaciones afirmativas. Las negaciones directas
  pueden bloquear rutas. La exploración en anchura conserva una ruta por
  signo y visita una vez cada nodo. Es una heurística local, sin resolución
  lógica global. La falta de ruta dentro de la profundidad permitida
  significa «sin evidencia». El presupuesto cuenta filas candidatas,
  con una fila extra de detección por consulta SQL. No limita CPU o julios.
- --depth 3 y --budget 64 son los valores iniciales. --focus favorece una
  categoría entre alternativas del mismo nivel, sin reforzarla.
  La caché en memoria guarda hasta 128 búsquedas con revisión, términos,
  límites y foco. Una mutación por la API invalida resultados anteriores.
  Es memoización exacta. No aprende programas o secuencias generales.
- --retract elimina las afirmaciones de la fuente del grafo. Conserva
  fragmentos, resultados históricos y correcciones. No sirve para borrar
  datos personales. Usa nombres de fuente distintos. Las citas repetidas
  idénticas tras normalización aportan un solo voto por arista.
- --predict guarda la predicción previa. --ask consulta sin entrenar.
  --resolve ID si, no o ausente cierra el ensayo una sola vez. Cada par
  tiene dos contadores de retroalimentación. Al resolver, ambos se
  multiplican por --rho (0 a 1, por defecto 1) y se añade el crédito
  al signo observado. Ausente solo aplica el descuento. El reloj avanza
  por resolución del par. Los votos documentales permanecen mientras
  exista la fuente. W = (1 + positivos)/(2 + positivos + negativos)
  ordena aristas. No es una probabilidad calibrada. Corregir una ruta
  compuesta puede inhibir la conclusión sin castigar todas sus premisas.
- --regulate activa la abstención si hay al menos cuatro ensayos evaluables
  de igual longitud y (1 + errores)/(2 + casos) supera 0,5 en los últimos
  ocho. Se evalúa la hipótesis original incluso al abstenerse si el usuario
  aporta el resultado. Puede mezclar dominios. Desactivado por defecto.
  Las trazas en SQLite contienen texto y crecen con los ensayos.

## Evaluación reproducible

```powershell
py -3.12 -m pytest -q
py -3.12 -m micro_cognitive_engine.examples.evaluate_routes
```

Un ensayo local con 16 grafos sintéticos de idéntica estructura y seis
preguntas por grafo produjo estos resultados. Se excluyó la ingesta.

| Modo | Estados correctos | Filas de hechos inspeccionadas | CPU media por pregunta |
|---|---:|---:|---:|
| Un paso | 64/96 | 208 | 19,53 µs |
| Tres pasos | 96/96 | 272 | 22,79 µs |
| Tres pasos, repetición en caché | 96/96 | 0 | 6,51 µs |

La caché sigue leyendo la revisión y el historial. El tiempo depende del
equipo. El pico de tracemalloc cubre asignaciones Python durante un lote,
sin incluir todo SQLite. Falta medir energía física y evaluar lenguaje
libre con corpus independientes. La inversión sintética de resultados
comprueba reversibilidad. Queda por contrastar el diagnóstico con controles
externos fuera de muestra y medir transferencia entre tareas.
