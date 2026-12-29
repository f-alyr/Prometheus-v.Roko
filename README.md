# Prometheus 0.8.1 · Trayectorias asociativas

El punto de entrada predeterminado y la API AssociativeEngine usan un
núcleo separado de las reglas lingüísticas de 0.7. El modelo empieza
sin vocabulario. En esta versión experimental se pierde parte de la
conversación inmediata de 0.7. El objetivo es medir cuánto puede
aprender de ejemplos, sin recurrir a respuestas programadas por tema.

## Enseñar en una memoria nueva

En la raíz del repositorio con Python 3.12, instala el paquete una vez.

```powershell
py -3.12 -m pip install -e ".[dev]"
py -3.12 -m micro_cognitive_engine --db taller.sqlite --learn examples/ensenanza.txt --dialogue
```

En el diálogo, escribe una línea por turno.

```text
Iris activa Sensor.
Sensor libera Portal.
¿Qué abre Iris?
/sueño
¿Qué abre Iris?
/ruta
/salir
```

Antes de consolidar se espera unknown. Después se espera hypothesis con
«iris abre portal». La traza debe contener las observaciones de activación
y liberación. El ejemplo enseña una convención local que podría ser falsa
en otros dominios. Las seis lecciones están en [el archivo de enseñanza](examples/ensenanza.txt).
Para enseñar otra relación escribe pares con la forma «pregunta => respuesta».
Usa frases completas que repitan el término consultado y al menos dos pares
con sujetos y resultados diferentes. Las preguntas se identifican con ? o ¿.

Para probar sin guardar los datos de prueba usa otra base vacía.

```powershell
py -3.12 -m micro_cognitive_engine --db ensayo.sqlite --learn examples/ensenanza.txt --sleep --ask "¿Qué abre Iris?" --given "Iris activa Sensor."
```

El campo gaps debe incluir «qué libera sensor». Repite con otro argumento
--given "Sensor libera Portal." para proporcionar la premisa solo durante
esa consulta. --inspect muestra las reglas, referencias y operaciones.
--context separa memorias dentro de SQLite. --retract FUENTE retira las
experiencias de esa fuente. Una nueva experiencia o una retirada invalida
el modelo consolidado del contexto. Ejecuta /sueño o --sleep para
reconstruirlo. No hay sueño en segundo plano. Los ejemplos se almacenan
en texto normalizado sin cifrado. Haz copias antes de retirar fuentes.

## Qué se programa y qué se aprende

- Los operadores programados segmentan palabras, comparan posiciones,
  construyen marcos de dos huecos, buscan caminos, aplican límites y
  distinguen observaciones, hipótesis y conflictos. No hay catálogo
  lingüístico de personas, parentescos, verbos ni respuestas de prueba.
- La inducción inicial requiere ejemplos alineados y huecos de una palabra.
  La aplicación admite hasta cuatro palabras por hueco si el ajuste es
  unívoco. Las frases sin pregunta sirven como evidencia cuando encajan
  en un marco aprendido. No hay interpretación general de la negación,
  el tiempo, las intenciones o los pronombres.
- El sueño reconstruye aristas y busca dos caminos que unen los mismos
  extremos. Una composición requiere diversidad de orígenes, intermedios
  y destinos y se descarta ante contraejemplos funcionales. Las pruebas
  conservan referencias. Las hipótesis no se escriben como hechos.
- La metarrepresentación experimental registra qué operaciones compuestas
  han participado en otras, en qué posición y con qué testigos. La búsqueda
  utiliza ese registro como guarda recursiva. No equivale a una teoría
  general de conceptos emergentes. El objetivo es poner a prueba las ideas
  de los §§5, 11, 12, 14, 17, 23, 29 y 30 del MC.
- La consulta conserva rutas y propone preguntas para huecos. La utilidad
  de esas preguntas depende de que exista evidencia para completarlas.
  El presupuesto cuenta trabajo lógico, incluido un cargo por cada 256
  bytes del modelo. No representa tiempo real ni energía. Se conserva
  un modelo en caché y un segundo sueño sin novedades tiene coste lógico
  cero. El tamaño del corpus y la RAM disponible siguen siendo limitantes.

## Evaluación reproducible

```powershell
py -3.12 -m pytest -q
py -3.12 -m micro_cognitive_engine.examples.evaluate_associative
```

[Protocolo previo](PROTOCOL_08.md). El corte bd413e2 fija el generador y
el primer núcleo. En 9dca5c0 se corrigió un falso conflicto al coincidir
las respuestas de dos marcos. Se reutilizan las mismas pruebas, por lo
que el segundo resultado es una repetición.

| Condición | Aciertos sobre 100 cadenas completas | Recuperadas tras pedir la premisa |
|---|---:|---:|
| Memoria literal antes de dormir | 0 | 0 |
| Sueño | 100 | 100 |
| Destinos permutados | 0 | 0 |
| Transferencia apagada | 0 | 0 |
| Preguntas apagadas | 100 | 0 |
| Unión sin demostraciones, con guarda | 0 | 0 |
| Misma unión sin guarda | 100 | 100 |

En cada condición se omitió además una premisa en 100 consultas. Todas
se abstuvieron. El evaluador responde con el dato exacto si el motor pide
el enlace ausente. Se usan cinco semillas y una misma topología sintética.
En vigilia solo se permite memoria literal. La comparación mide el efecto
de ejecutar la inducción, sin probar que el sueño sea mejor que la misma
inducción en línea. La guarda perdió cobertura en todas las uniones nuevas.
Falta contrastar su utilidad con uniones engañosas y con lenguaje libre.
No hay una medición de julios.

## Compatibilidad

La interfaz anterior sigue disponible con --legacy. Sus reglas manuales
y tablas permanecen aparte. No hay migración automática porque los hechos
de 0.7 pudieron ser generados por reglas específicas. La antigua API
MicroCognitiveEngine continúa apuntando al motor de referencia.
En las instrucciones antiguas añade --legacy después del módulo.

```powershell
py -3.12 -m micro_cognitive_engine --legacy --dialogue
```

[Documentación histórica de 0.7](LEGACY.md)
