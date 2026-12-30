# ¿Se generaliza un procedimiento como un objeto perceptivo?

**Respuesta parcial.** La misma comparación asociativa predijo pasos concretos y patrones de repetición sin nombres. Aprender una familia compatible ayudó en un dominio nuevo. El contraste de partida explica casi toda la generalización dentro del dominio. La prefijación permitió reutilizar resultados con menos trabajo, pero la política de sueño no justificó su coste.

[Auditoría histórica](AUDIT.md) · [Protocolo](PROTOCOL.md) · [Control entre resoluciones](VALIDATION.md) · [Código](pilot.py) · [Pruebas](test_recurrence.py) · [Datos por semilla](results.json)

## Alcance de la prueba

Congelación 3496394, sobre 569d4e1. Ocho semillas reservadas, 60–67. El agente predice antes de observar cada operación, incluido el final. En el paso siguiente recibe el prefijo real, aunque se haya equivocado. Una tarea correcta exige acertar todos los pasos bajo esa condición. Las escenas inéditas tienen una combinación nueva de rasgos. La transferencia estricta cambia además los identificadores y las reglas locales. Los procedimientos son sintéticos, con dos formas de repetición y un paso variable. No se midió ejecución autónoma ni conversación.

El control usa la abstracción selectiva sin poda. La comparación estable usa el predictor del núcleo dentro del mismo instrumento de secuencias. La fila completa reúne prefijación, latencia, sueño regulado y descripción por roles. Las filas de una sola intervención se comparan con el control. El JSON incluye también la eliminación individual de cada intervención del brazo completo.

## Resultados

Medias por semilla con referencias. Familia invierte la relación contextual a mitad del flujo. En retorno decide primero A, luego C y de nuevo A. Tarea y variación se miden una vez transcurridas las primeras 16 tareas de cada fase. Variación usa precisión equilibrada. Excepción mide el paso infrecuente desde la tarea 16. Coste, aperturas y archivo cubren las 256 tareas de familia. El tamaño es la suma de copias SQLite con episodios, objetos y procedencias.

| Brazo | Tarea familia | Variación | Excepción | Tarea retorno | Aperturas/tarea | Coste lógico | Bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Estable | 65,9 % | 73,6 % | 10,5 % | 76,8 % | 0 | 3 703 322 | 1 709 568 |
| Control sin poda | 90,8 % | 91,5 % | 94,3 % | 97,3 % | 0,221 | 1 506 630 | 2 065 920 |
| Prefijación sola | 92,0 % | 92,6 % | 94,3 % | 97,4 % | 0,182 | 481 941 | 1 988 096 |
| Latencia sola | 90,9 % | 91,7 % | 93,9 % | 97,7 % | 0,205 | 1 230 798 | 2 087 936 |
| Sueño solo | 91,5 % | 92,2 % | 94,3 % | 97,3 % | 0,194 | 2 508 443 | 2 088 960 |
| Roles solos | 90,6 % | 91,5 % | 92,3 % | 97,1 % | 0,221 | 1 516 456 | 2 087 424 |
| Completa | 91,4 % | 92,2 % | 92,3 % | 97,6 % | 0,176 | 2 029 510 | 2 072 576 |
| Completa sin sueño | 91,8 % | 92,6 % | 92,3 % | 97,6 % | 0,168 | 410 886 | 1 980 928 |
| Dormir siempre | 91,5 % | 92,3 % | 92,3 % | 97,6 % | 0,172 | 3 318 893 | 2 073 600 |

### Generalización, excepciones y retorno

G, C y X superaron sus criterios. En escenas inéditas de familia el brazo completo acertó el 91,0 %, el control el 90,3 % y el estable el 64,3 %. La ventaja de la combinación sobre el control en tareas completas fue de 0,6 puntos en familia y 0,3 en retorno. No alcanzó los tres puntos exigidos por A. Ninguna intervención aislada superó ese umbral en las dos tareas.

La variación ante el distractor habitual y el valor decisivo adverso se acertó en el 96,0 % frente al 94,6 % del control. En las 16 tareas inmediatamente posteriores a la inversión, el brazo completo quedó por debajo del control (83,5 % frente a 90,6 %). Tras volver A, obtuvo 75,7 % frente a 74,9 %. La excepción depende de un rasgo exterior y no demuestra detección de excepciones enterradas en referencias. La latencia sola conservó capacidad y abarató ambos flujos. No mejoró el retorno inicial sobre el control.

### Transferencia y resolución

T se cumplió en las ocho semillas. Primeras ocho tareas del mismo destino, con respuestas reales tras cada paso.

| Historia del brazo completo | Pasos correctos | Solo operaciones repetidas | Todo el destino |
|---|---:|---:|---:|
| Patrón compatible | 81,3 % | 100 % | 96,6 % |
| Sin fuente | 72,3 % | 81,0 % | 96,0 % |
| Patrón diferente | 68,1 % | 65,4 % | 95,8 % |

Sin roles, con fuente compatible, el acierto inicial fue 70,5 %. Los roles solos igualaron el 81,3 %. La ventaja se concentra en reconocer qué operación vuelve a aparecer. La fuente incompatible perjudicó el inicio. No se transfirieron las condiciones ni los nombres de las excepciones. La numeración por primera aparición fue programada.

I se cumplió para estas tareas. La brecha explícita/referencia del brazo completo fue de 2,0 puntos en tareas de familia y 0,4 en retorno. En variación fue de 2,1 y 0,4. Ambas formas conservaron capacidad frente a su propio control. El brazo opaco obtuvo 49,4 % y 50,7 % en variación frente a 92,2 % y 98,5 % con referencias recuperables. Es evidencia funcional acotada a estas dos estructuras. Los identificadores recuperables también agrupan contenidos iguales, a diferencia de los opacos.

### Vigilia, latencia y sueño

- **Adquisición y prefijación.** Se conserva la experiencia real. La prefijación crea objetos provisionales con condiciones, procedencia, fiabilidad reciente y límites observados. En familia, por sí sola permitió unas 1317 respuestas directas por corrida con 3,5 fallos de media y redujo el coste un 68,0 % frente al control. En retorno la reducción fue del 67,1 %.
- **Latencia.** Solo cambia la vista activa. El desuso no resta fuerza ni borra datos. La utilidad acumulada se actualiza a partir de respuestas observadas. El simulador presenta contextos y oportunidades de retorno. No se aisló una reactivación causal por cada relación.
- **Sueño.** Cada decisión con seguimiento recibe el resultado de la siguiente tarea exactamente una vez. En familia hubo 134,6 sueños por corrida y 127,6 elecciones de dormir acreditadas fuera de exploración. El sueño consumió 1 433 248 unidades de las 2 029 510 totales. Dormir selectivamente costó menos que dormir siempre, pero 4,94 veces lo que costó no dormir en familia y 3,58 veces en retorno. Fallaron S y K. El control de acceso prioriza el éxito y usa el coste para desempatar. Aunque el crédito ya no se solapa, acertar tras dormir no demuestra un beneficio causado por el sueño.
- **Almacenamiento.** Falló B. El sueño compara una continuación común con variantes condicionales y conserva también las versiones inactivas. El archivo completo de familia mantuvo 43,4 objetos, 21,5 activos y 2897 procedencias de media. Las secuencias originales permanecieron almacenadas. El contador de compresiones registra desactivaciones, no bytes liberados. Se evitó parte del cálculo repetido sin demostrar compresión física por sueño. Los costes son contadores lógicos y excluyen energía, E/S e índices auxiliares en RAM.

## Atribución y continuidad

El mecanismo reutilizado es el contraste del MCE aplicado a la pregunta por la siguiente operación en dos representaciones. Se programaron la extracción del prefijo, el cambio de representación, los criterios para proponer, consultar y consolidar objetos y el crédito por tarea. La experiencia determinó continuaciones, condiciones y excepciones concretas, apoyos recientes y preferencias de sueño. El resultado compatible con una heurística es la ventaja inicial al reconocer repeticiones. No se demostró que el motor descubra el código de roles o el criterio de consolidación, ni que una única operación origine todas las capacidades. Para autorregularse empleó además el regulador existente.

Prioridad si se retoma: contrastar la prefijación sola con el control sin poda en procedimientos con estructuras y longitudes inéditas. Separar el ahorro por consultar un objeto del atribuible a aprender una condición correcta. Mantener la consolidación experimental fuera del núcleo.

Desde la raíz con Python 3.12 y pytest:

```powershell
py -3.12 experiments/recurrence/pilot.py --check
py -3.12 -m pytest -q tests experiments
```

Sin `--check` se regenera el JSON. La comprobación omite tiempos y exige el mismo entorno SQLite para los tamaños.

Verificación final. La segunda ejecución coincidió con las métricas guardadas. Pasaron 456 pruebas (392 de regresión y 64 experimentales).
