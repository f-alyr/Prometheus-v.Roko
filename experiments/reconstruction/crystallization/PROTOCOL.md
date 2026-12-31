# Protocolo B · Cristalización reconstructiva

**Congelado por Codex antes de abrir las reservas.** Reservas **140–147** sin ejecutar. Depuración solo con **106**. Piezas y riesgos en [AUDIT.md](AUDIT.md).

## 1. Pregunta

¿Puede Prometheus identificar, solo con su experiencia, qué debe conservar para reconstruir trayectorias funcionalmente equivalentes, ocupando menos bytes?

No se exige repetir el recorrido histórico. Una ruta es equivalente si las leyes del mundo la validan para esa meta y esas señales. Si no hay ruta válida, lo equivalente es abstenerse.

## 2. Separación entre identificar y evaluar

| Etapa | Proceso | Ve | No ve |
|---|---|---|---|
| 1. Vida y selección | Primero | Experiencias, con sus señales y resultados | Leyes, preguntas, tipos |
| 2. Memorias íntegras (B1–B3) | Segundo | Ruta de su archivo y preguntas opacas | Mundo, condición, otras memorias |
| 3. Memorias reducidas | Tercero, **con los archivos íntegros ya borrados** | Ruta de su archivo y preguntas opacas | Lo mismo, y el original |
| 4. Juicio | Principal | Todo | — |

El evaluador genera las preguntas con otro generador aleatorio. Los archivos tienen nombres opacos.

## 3. Mundo

Recorrido, contraste, vetos y PLR de `plasticity` y `recurrence`, **importados sin modificar**. Mundo nuevo con las mismas piezas.

| Requisito | Cómo aparece |
|---|---|
| Recurrente | `S→d1→d2`, ocho veces |
| Redundante | Señales de ruido, repeticiones y tramos ya contenidos en otras experiencias |
| Dependencia indispensable | `h→q→G` es la única fuente de la síntesis. `S→v→V` solo se vivió entera |
| Relación poco frecuente | `S→v→V`, dos veces |
| Excepción poco frecuente | `r→K` falla cuando una señal cambia. Tres fallos |
| Dependencia contextual | `q→G` y `p1→G` dependen cada uno de una señal |
| Varias reconstrucciones | `d2` por `d1` o por `m`; `G` por `q` o por `p1` |
| Prohibición | `m→G` termina en veto |
| Irreconstruible | `U` inconexo y la copia `mutilada` |
| Conocimiento distribuido | `S→p→h` y `h→q→G` nunca se viven juntos |
| Cambio | Tras la recarga, `d1→d2` deja de funcionar |

Las relaciones *afín*, *neutra* y *adversa* cambian la frecuencia de lo útil frente a los distractores. En *adversa*, lo útil es lo menos frecuente.

## 4. Identificación de anclas

**Ensayo de omisión**, con el recorrido y el contraste actuales.

1. La memoria completa ensaya sus propias experiencias: hasta 4 por trayectoria y desenlace, las más recientes. Anota cuáles reconstruye **autónomamente**, desde el inicio y la meta, y qué fallos no da por válidos.
2. Excluye temporalmente un grupo de elementos y repite los ensayos afectados. Si todo se mantiene, el grupo queda propuesto para eliminarse. Si algo se pierde, divide el grupo por la mitad y prueba cada parte.
3. Orden: primero señales por trayectoria, después experiencias, de la trayectoria más larga a la más corta.

No recibe etiquetas de ancla, frecuencia ni leyes. **Programado:** el procedimiento, el orden y el criterio. **Adquirido:** qué se conserva.

Solo ensaya metas vividas. La síntesis no se ensaya, así que su conservación es un resultado y no un requisito.

## 5. Condiciones

| | Condición | Almacena |
|---|---|---|
| B1 | Memoria completa | Todas las experiencias |
| B2 | Prefijación | B1 y los objetos. Primero vigilia y después búsqueda |
| B3 | Latencia reversible | B1 y las fuerzas |
| B4 | Poda por frecuencia | Lo más recurrente |
| **B5** | **Cristalización por anclas** | Lo que el ensayo de omisión no pudo quitar |
| B6 | Eliminación aleatoria | Azar. Media de 3 sorteos |
| B7 | Cuota por trayectoria | Lo más reciente de cada trayectoria y desenlace, por turnos y sin señales. Control secundario |
| — | `mutilada` | B5 sin la fuente de la síntesis. Control de abstención |

B4 y B6 eliminan los mismos tipos de elemento que B5. **B4, B6 y B7 nunca bajan de los bytes lógicos de B5**, así que cualquier desajuste los favorece. El ajuste es sobre bytes lógicos. El archivo redondea a páginas.

## 6. De la exclusión al borrado

1. Exclusión temporal en memoria, sin tocar el archivo.
2. Copia del archivo, `DELETE` y `UPDATE`, y `VACUUM`.
3. Recarga en otro proceso. La huella de lo recargado debe coincidir con la de la exclusión temporal.

El archivo íntegro no cambia durante la selección, y se comprueba con su resumen criptográfico.

**Medidas de tamaño:** bytes lógicos (contenido e identificadores), bytes del archivo tras el borrado, bytes tras `VACUUM` y bytes con zlib. Todas las condiciones usan el mismo esquema mínimo y páginas de 512 bytes. Quitar tablas vacías del motor **no** se cuenta como compresión.

## 7. Evaluación

Rutas completas, sin pasos intermedios proporcionados. Límite principal de **16 expansiones**, que agotan la frontera de este mundo: se mide si queda el contenido, no en qué orden se encuentra. También se informa 8, donde manda el orden.

- **Principal:** proporción resuelta en *habitual*, *conocida*, *rara*, *síntesis*, *alternativa* y *múltiple*.
- **Excepción:** media entre resolver `K` cuando procede y abstenerse cuando no.
- **Transferencia:** las mismas metas en otro ámbito, y una meta nueva que une un fragmento vivido **después** de la recarga con conocimiento conservado.
- **Cambio:** tras seis fallos nuevos de `d1→d2`, alcanzar `d2` por la otra vía. Aparte, aceptar la ruta obsoleta.
- **Reconstrucción:** rutas válidas que ninguna experiencia almacenada contiene entera, y trayectorias largas que ya no se almacenan.
- **Coste:** adquisición, identificación, escritura, consulta y acumulado con 10, 100, 1000 y 10 000 consultas.

## 8. Criterios

Diferencias emparejadas por semilla. «Supera» exige el margen medio y signo positivo en 7 de 8. «Conserva» exige una pérdida media dentro del margen y no mayor del doble en 7 de 8.

| | Criterio | Condición |
|---|---|---|
| 0 | Hay algo que conservar | B1 resuelve ≥ 0,70 en la principal |
| 1 | Compresión | B5/B1 ≤ 0,50 en bytes lógicos y ≤ 0,60 en archivo tras `VACUUM`, en todas las semillas |
| 2 | Conserva la competencia | B5 conserva B1 con margen 0,05 |
| 3 | La selección importa | B5 supera a B6 en 0,10 |
| 4 | No es solo frecuencia | B5 supera a B4 en 0,10 |
| 5 | Conserva excepciones | B5 conserva B1 con margen 0,05 |
| 6 | Se abstiene | Falsas de B5 ≤ falsas de B1 + 0,02 y `mutilada` se abstiene ≥ 0,95 en síntesis |
| 7 | Transfiere | B5 conserva B1 con margen 0,05 en ámbito y en fragmento nuevo |
| 8 | Se recupera del cambio | B5 conserva B1 con margen 0,05 |
| 9 | Reconstruye | Suelta ≥ 0,50 de las trayectorias largas **y** cumple 2 |
| 10 | Se amortiza | Coste acumulado de B5 < B1 con 1000 consultas por memoria |

**Control del instrumento.** Archivo íntegro sin cambios, huellas iguales, consultas que no modifican la memoria, controles no menores que B5, ventana de 64 respetada y ninguna síntesis en `mutilada`. Si falla, no se interpreta el resto.

## 9. Lecturas fijadas de antemano

| Resultado | Conclusión |
|---|---|
| 1, 2, 3 y 4 | Identifica anclas suficientes para su competencia |
| 1 y 2 sin 3 | La memoria era tan redundante que cualquier recorte sirve |
| 2 sin 9 | Compresión por eliminación de redundancia, no reconstrucción |
| 2 sin 8 | Conserva lo que sabe y pierde alternativas |
| 2 sin 10 | Ahorra espacio, no trabajo |
| La razón con zlib es mucho peor que la lógica | Parte de la reducción es redundancia del formato, no de lo aprendido |
| B7 iguala a B5 | El ensayo de omisión no aporta sobre una cuota sencilla |
| Falla 2 | La hipótesis de anclas no queda respaldada en este entorno |

## 10. Tamaño y ejecución

5 réplicas × 3 relaciones × 8 semillas = 120 mundos, con 10 memorias cada uno. Unos 45 s previstos con 4 procesos y límite de 360 s.

```powershell
py -3.12 experiments/reconstruction/crystallization/pilot.py --ensayo [--check]
py -3.12 experiments/reconstruction/crystallization/pilot.py --reservas          # solo con orden de Codex
py -3.12 experiments/reconstruction/crystallization/pilot.py --reservas --check
```

`--reservas` se niega a sobrescribir `results.json`.

## 11. Límites

- El criterio de suficiencia está programado: conservar lo que ya se sabía reconstruir.
- Mundos pequeños, leyes deterministas y una sola clase de excepción.
- La reducción depende de la redundancia del mundo, que elige el evaluador. La cifra no se puede generalizar.
- Hay seis señales binarias, así que una escena de evaluación puede coincidir con una vivida. Lo no vivido es la síntesis, el cambio y el fragmento nuevo.
- C queda fuera: aquí no se mide si soltar el recorrido reduce la rigidez.
