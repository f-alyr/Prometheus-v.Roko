# Prometheus 0.6 · Unidades, relaciones y foco conversacional

La extensión parte de los episodios activos de 0.5. Explora hipótesis
relacionales sin registrar las respuestas como hechos. Se mantiene el
motor anterior para clasificación, observaciones y procedimientos.

## Probar la conversación

Desde el directorio padre del paquete o después de instalarlo, ejecuta

```powershell
py -3.12 -m micro_cognitive_engine --db prueba.sqlite --dialogue
```

En una memoria nueva, escribe una línea por turno. Cada observación es
un episodio. Las dos primeras presentan usos diferentes de la misma palabra
sin nombres de contexto asignados por el usuario.

```text
Orquesta y música. La trompa produce notas.
Selva y elefante. La trompa produce chorros.
En el bosque. El pájaro produce sonidos.
La orquesta prepara el concierto.
Háblame de la trompa
En la orquesta.
¿Y en la selva?
¿Por qué?
Hablemos de un concierto
¿Qué produce la trompa?
/salir
```

El motor solicita una pista, recupera «notas», cambia a «chorros» y
muestra el episodio al pedir una explicación. La pista «concierto»
puede recuperar la lectura musical a través de «orquesta». El foco
dura una sesión. «Otro tema» lo limpia. Usa datos de prueba porque las
declaraciones se guardan en texto claro. Termina las preguntas con ?.
La interpretación de turnos cortos se apoya en reglas españolas.

## Examinar las hipótesis

```powershell
py -3.12 -m micro_cognitive_engine --db prueba.sqlite --discover
py -3.12 -m micro_cognitive_engine --db prueba.sqlite --recall trompa --cue selva
py -3.12 -m micro_cognitive_engine.examples.evaluate_discovery
```

--compose SUJETO RELACION busca una conclusión indirecta. --segment
ENTRENAMIENTO PRUEBA recibe dos cadenas sin espacios y devuelve una lista
de segmentos. Este último experimento es independiente del diálogo.

- **Unidades (§§3,12)**. Se proponen secuencias recurrentes con vecinos
  variables a ambos lados y ahorro positivo de símbolos, contando una
  entrada de diccionario por candidato. Es una estimación individual.
  No implica ahorro global de memoria. En el experimento de caracteres
  se minimiza el número de segmentos de prueba con programación dinámica.
- **Relaciones (§§5,14)**. Se buscan marcos interiores de hasta cinco
  palabras con variación a ambos lados. El orden de los extremos se
  conserva. Las copias de una misma frase no añaden diversidad. Se
  buscan composiciones funcionales de dos pasos excluyendo el sujeto de
  prueba. Una coincidencia textual puede ser accidental. Los controles
  de negación y contradicción son locales e incompletos.
- **Atención (§§8,10,22)**. Se puntúan pistas del episodio y, sin
  coincidencia directa, vecinos a un salto. Los empates producen una
  solicitud de aclaración. No hay identificación fiable de hablantes,
  resolución general de pronombres ni conocimiento externo.
- **Coste (§30)**. El mapa se construye a demanda y se reutiliza hasta
  que cambie la evidencia o el presupuesto. Una escritura relevante
  exige reconstruirlo en la próxima consulta. --budget 64 admite hasta
  64 episodios y 4096 caracteres en conjunto. El máximo es 1024 unidades.
  Ante desbordamiento no se usa un corpus parcial. Las preguntas directas
  conservan la ruta anterior. Los comandos de exploración usan el mapa
  en memoria y no entrenan el grafo de hechos.

## Controles

En cinco semillas con doce unidades sintéticas de longitud 3–7, 160
unidades de entrenamiento y 60 de prueba por semilla, la media de F1
sobre fronteras fue 0,980. Al barajar los caracteres de entrenamiento fue
0,301. Las unidades ya pertenecían al vocabulario de entrenamiento.
En otro control se ocultaron 12 relaciones finales de 24 cadenas.
La composición acertó 12 y produjo cero respuestas para 12 inversiones.
Se mide CPU con el mapa caliente y pico de asignaciones Python al
construirlo. No son mediciones de julios, consumo total del proceso ni
precisión conversacional en español abierto.
