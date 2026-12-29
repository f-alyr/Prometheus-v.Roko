# Prometheus 0.4 · Aprendizaje desde frases españolas

La extensión aprende sin etiquetas de relación, lista de verbos, modelos
descargados ni conexión durante la ejecución. La segmentación gramatical
está programada. La correspondencia entre verbos y secuencias de dos
operaciones se induce a partir de ejemplos durante la consulta.
El alcance es español declarativo sencillo. La interpretación de prosa
abierta sigue siendo experimental.

## Sesión reproducible

En PowerShell, tras instalar el paquete, usa una base nueva.

```powershell
@'
La llave activa la cerradura. La cerradura libera la puerta. La llave abre la puerta.
La tarjeta activa el lector. El lector libera la barrera. La tarjeta abre la barrera.
El pulso activa el circuito. El circuito libera la señal. El sensor libera la alarma.
'@ | Set-Content -Encoding utf8 escenas.txt

py -3.12 -m micro_cognitive_engine --db mundo.sqlite --learn escenas.txt
py -3.12 -m micro_cognitive_engine --db mundo.sqlite --ask "¿Qué abre el pulso?"
py -3.12 -m micro_cognitive_engine --db mundo.sqlite --forecast pulso abre
py -3.12 -m micro_cognitive_engine --db mundo.sqlite --forecast pulso abre --assume pulso activa sensor
'El pulso abre la señal.' | Set-Content -Encoding utf8 desenlace.txt
py -3.12 -m micro_cognitive_engine --db mundo.sqlite --learn desenlace.txt
py -3.12 -m micro_cognitive_engine --db mundo.sqlite --ask "¿Qué abre el pulso?"
```

Se espera una hipótesis «señal», una simulación «alarma» y finalmente una
observación «señal». La simulación solo sustituye una relación en una
copia transitoria. La pregunta ordinaria no entrena. --forecast registra
una hipótesis pendiente y reutiliza su ID si se repite. Una frase posterior
sobre ese par permite puntuarla al final de la ingesta. Se revisan hasta
64 pares distintos del documento por ingesta. También se puede puntuar
una vez mediante --feedback ID RESPUESTA. Los resultados son comparaciones
con el texto aportado y no verificaciones de verdad externa.

## Alcance y relación con el MC de trabajo

- **Lenguaje y asociación**. Se leen oraciones separadas por punto o punto
  y coma con sujeto, verbo y objeto. Se admite «Ana trupa a Luis», negación
  simple con «no» y, con artículos, grupos nominales de hasta tres palabras.
  Se conservan las formas verbales y los acentos. Evita pronombres, ironía,
  frases condicionales, pasivas y subordinadas. La heurística puede
  confundir función gramatical y significado. No hay lematización.
  Los documentos anteriores a 0.4 necesitan reingesta en una base nueva
  para probar este índice. La clasificación y los procedimientos de 0.3
  conservan sus interfaces.
- **Abstracción (§12)**. --hierarchy agrupa objetos que comparten pares
  de relación y destino. Repite la agrupación dentro de cada grupo
  descartando rasgos heredados. Se conserva un grupo si nm > n + m para
  n miembros y m rasgos. El criterio cuenta enlaces, no bytes. Ejemplo
  con tres o más objetos que consumen agua y necesitan luz, y un subgrupo
  de tres que también produce fruto y genera semillas. --depth limita
  los niveles, de 1 a 8. No se reescribe el archivo de evidencia.
- **Proyección (§§10,14,22)**. Dos sujetos distintos con intermediarios
  y resultados diversos deben respaldar la misma composición. Se reserva
  el sujeto consultado. Se descartan rutas con contraejemplos observados,
  valores ambiguos o ciclos locales. La regla es una hipótesis funcional
  local, sin inferencia causal. El orden de las preguntas no crea hechos.
  --budget limita filas y expansiones, no el tiempo físico.
- **Anticipación del error (§§13,23,24)**. Antes de buscar una ruta,
  --forecast consulta hasta ocho resultados anteriores del verbo y estima
  (1 + errores)/(2 + casos). --max-risk permite abstenerse antes de
  expandir el grafo. El valor inicial 0,5 es un prior. Los casos sin
  resultado no se cuentan como fallos. La estimación mezcla dominios y
  requiere calibración independiente. --ask --regulate mantiene el acceso
  directo y usa 0,5 como umbral para buscar hipótesis.
- **Consolidación y olvido (§§11,12)**. --retire 10 muestra observaciones
  positivas aisladas de al menos diez lotes de ingesta con relaciones.
  --retire 10 --apply las retira solo del índice lingüístico. Las consultas
  no avanzan ese reloj. Las observaciones corroboradas y las relaciones
  con otros sujetos se conservan. Los patrones se recalculan. --retract
  FUENTE afecta a los índices, no borra el archivo, ensayos ni correcciones.
  La tabla de testigos conserva demostraciones de otras fuentes.
- **Coste (§30)**. La búsqueda usa índices SQLite por sujeto y verbo.
  Los ensayos y documentos guardan texto en claro. La memoria persistente
  puede crecer y la retirada del índice no reduce automáticamente el archivo.

## Reproducción y energía

```powershell
py -3.12 -m pytest -q
py -3.12 -m micro_cognitive_engine.examples.evaluate_language --log tiempos.json
```

El control usa 32 grafos de la misma forma con identificadores y verbos
renombrados. Cada grafo tiene un positivo reservado y una alteración
adversa. La consulta literal encontró 0/32 respuestas reservadas. La
composición acertó 32/32 y se abstuvo en 32/32 alteraciones. Estas
variantes sintéticas no estiman precisión sobre lenguaje libre.

El ensayo de coste emplea 30 bases SQLite temporales y 1000 consultas por
base. Cada ingesta contiene ocho frases. Se excluyen inicio de Python,
creación y cierre de la base. Los relojes de CPU se agregan por fase.
Para medir energía registra en paralelo la potencia completa del equipo
con un medidor sincronizado. Usa las mismas condiciones para estimar los
vatios de reposo. Crea un CSV con columnas unix_s,watts, muestras ordenadas
y cobertura de todos los intervalos. Ejemplo con 8 W solo como ilustración.

```powershell
py -3.12 -m micro_cognitive_engine.examples.evaluate_language --log tiempos.json --meter potencia.csv --idle 8
```

La integración trapezoidal interpola los extremos y resta el reposo.
Se rechazan intervalos incompletos, saltos superiores a un quinto de la
duración de la fase y energía neta no positiva. Se necesita alta frecuencia
para ingestas cortas. Las salidas son julios por ingesta y por consulta
correcta. La prueba de integración emplea una señal artificial. No se
dispone de un resultado físico de energía para esta versión.
