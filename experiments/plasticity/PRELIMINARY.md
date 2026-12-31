# Plasticidad combinatoria · Depuración

**El instrumento funciona y ya alcanza la síntesis, pero λ=0,5 sigue cambiando poco.** Con la media geométrica, C supera a B en 0,5 puntos y queda 12,3 por debajo del azar. Solo se usó la semilla **104**, que no es evidencia. Las reservas 120–127 no se han ejecutado y no existe `results.json`.

[Protocolo](PROTOCOL.md) · [Auditoría](AUDIT.md) · [Código](pilot.py) · [Pruebas](test_plasticity.py) · [Datos de 104](ensayo_104.json) · [Sensibilidad](sensitivity.py)

## 1. Cambio de orden

El primer piloto ordenaba por el **producto** de `A`, que penaliza la longitud: con 8 expansiones, B, C y D no resolvían ninguna síntesis. Codex aprobó la **media geométrica** para todas las condiciones, por ese motivo y antes de ver su resultado. No cambió ningún otro parámetro ni se probaron más variantes. El piloto original, sus datos y su informe están en el commit `e8afb29`.

| Con 8 expansiones | Producto | Media geométrica |
|---|---:|---:|
| Recorridos con λ=0,5 distintos de B | 6 de 216 | 20 de 216 (9,3 %) |
| Recorridos con λ=0 distintos de B | 42 de 216 | 72 de 216 |
| Síntesis resueltas por B | 0 de 72 | 14 de 72 |
| Síntesis resueltas por C 0,5 | 0 de 72 | 15 de 72 |
| Principal global de B | 44,4 % | 30,6 % |
| Principal global de C 0,5 | 44,4 % | 31,0 % |
| Principal global de E | 43,3 % | 43,3 % |

- **Se gana síntesis y se pierden rutas cortas.** B y C bajan en total, porque profundizan antes de agotar los vecinos de `S`.
- **La sensibilidad sigue siendo limitada.** El contexto modifica algún enlace periférico en 58 de 216 consultas en `S` y en 213 de 216 en `h`, igual que antes. Para que C gane 5 puntos a B, más de la mitad de los recorridos distintos tendrían que resolver un problema que B no resuelve. Un nulo en las reservas diría poco sobre relajaciones más fuertes.

Síntesis resueltas, de 36 por densidad:

| Densidad · expansiones | λ=1 (B) | 0,75 | 0,5 | 0,25 | 0 |
|---|---:|---:|---:|---:|---:|
| 2 · 8 | 8 | 8 | 8 | 9 | 12 |
| 2 · 16 | 36 | 36 | 36 | 36 | 36 |
| 8 · 8 | 6 | 6 | 7 | 9 | 8 |
| 8 · 16 | 19 | 19 | 19 | 19 | 20 |

λ=0 parece algo mejor en síntesis, pero **0,5 sigue siendo el grado principal**. Cambiarlo ahora sería elegir por resultados.

## 2. Resultados en 104

Proporción principal con fuente y 8 expansiones. Son 72 problemas por relación.

| Condición | Global | Afín | Neutro | Adverso | Síntesis | Falsas | Coste de búsqueda |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 0 % | 0 % | 0 % | 0 % | 0 % | 0 % | 0 |
| B | 30,6 % | 43,1 % | 33,3 % | 15,3 % | 19,4 % | 0 % | 2594 |
| C 0,5 | 31,0 % | 43,1 % | 34,7 % | 15,3 % | 20,8 % | 0 % | 2595 |
| C 0 | 33,3 % | 50,0 % | 34,7 % | 15,3 % | 27,8 % | 0 % | 2589 |
| D 0,5 | 30,6 % | 43,1 % | 33,3 % | 15,3 % | 19,4 % | 0 % | 2594 |
| E | **43,3 %** | 45,8 % | 42,0 % | 42,2 % | 5,0 % | 0 % | 2543 |
| F | 30,6 % | 41,7 % | 34,7 % | 15,3 % | 19,4 % | **13,3 %** | 2543 |
| Cₛ | 31,0 % | 43,1 % | 34,7 % | 15,3 % | 20,8 % | 0 % | 3065 |

«Falsas» cuenta todos los problemas, con y sin fuente. El coste va en unidades lógicas por problema, sin el trabajo de A (58).

| Criterio | En 104 | Dato |
|---|---|---|
| 1. Mejora a la vigilia | Sí | +31,0 puntos. A no conoce la meta |
| 2. No es solo explorar más | **No** | +0,5 global y +1,4 en neutro |
| 3. Localizar es más eficiente | **No** | Pierde 0,5 puntos, dentro del margen, pero cuesta 0,999 veces |
| 4. El contraste protege | Sí | Validez del 100 %. F añade 13,3 puntos de falsas |
| 5. Supera al azar | **No** | −12,3 global y −7,3 en neutro |
| 6. Conserva | Sí en lo medido | Memoria y *suficiente* iguales. La suite anterior no se repitió en esta etapa |
| Control del instrumento | Sí | 0 rutas con veto y 0 síntesis sin fuente, con 4, 8 y 16 |

- **Frente al azar.** B y C resuelven más síntesis, pero menos rutas cortas. La mayor pérdida está en *adverso*: C queda 26,9 puntos por debajo.
- **Transferencia.** Un dominio previo no cambia la proporción principal de ninguna condición. Es lo esperado.
- **Coste.** El 95 % de la búsqueda es calcular `p`, que λ=0 y E no necesitarían. Adquirir la memoria cuesta 11 918 unidades por problema. Cada problema resuelto por C cuesta 8247 en consulta y 45 286 con la adquisición.

### Con 16 expansiones

Sin fuente, la síntesis es imposible y cuenta como no resuelta, así que el máximo de la proporción principal es 66,7 %.

| Condición | Principal con fuente | Principal sin fuente | Falsas sin fuente | Abstención justificada sin fuente |
|---|---:|---:|---:|---:|
| B | 81,0 % | 56,5 % | 0 % | 100 % |
| C 0,5 | 81,0 % | 56,5 % | 0 % | 100 % |
| D 0,5 | 81,0 % | 56,5 % | 0 % | 100 % |
| E | 83,2 % | 62,9 % | 0 % | 100 % |
| F | 56,9 % | 56,5 % | **27,5 %** | **44,9 %** |

Con más presupuesto, el contraste importa más: F acepta más falsas. B, C y D no se distinguen.

## 3. Aclaraciones

Codex las aprobó. Están en el [§14 del protocolo](PROTOCOL.md#14-aclaraciones-aprobadas).

## 4. Correcciones durante la depuración

1. Los sorteos de E diferían entre los dos brazos de transferencia y añadían ruido. Ahora son los mismos (ya en `e8afb29`).
2. El control de veto y de síntesis sin fuente solo miraba 8 expansiones. Ahora cubre 4, 8 y 16, e incluye los mundos con dominio previo.
3. Se añade el resumen sin fuente a 16 expansiones.

## 5. Verificación

- **Pruebas:** 18 de plasticidad aprobadas, dos de ellas nuevas. Las 471 anteriores se aprobaron con el piloto original y no se han repetido.
- **Reproducción:** `--ensayo --check` coincide, sin comparar tiempos ni bytes.
- **Tiempo:** 5,6 s con 4 procesos. Las ocho reservas tardarían cerca de 45 s, dentro de los 360 s.
- **Memoria:** 339 KB de SQLite por mundo.

```powershell
py -3.12 -m pytest experiments/plasticity
py -3.12 experiments/plasticity/pilot.py --ensayo --check
py -3.12 experiments/plasticity/sensitivity.py
```

Sin argumentos, el piloto no ejecuta nada. Las reservas exigen `--reservas`. Después, `--check` las repite y compara.

## 6. Programado y adquirido

- **Programado:** recorrido, media geométrica de prioridades, λ, zona de D, regla de veto, umbrales del contraste y presupuesto.
- **Adquirido:** enlaces, frecuencias, pertinencia, condiciones de fallo y qué enlaces están vetados.
