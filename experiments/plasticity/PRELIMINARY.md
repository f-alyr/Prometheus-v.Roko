# Plasticidad combinatoria · Depuración

**El instrumento funciona, pero recomiendo no congelarlo todavía.** Con el presupuesto principal casi no puede detectar un efecto de λ, así que las reservas darían un resultado nulo previsible. Solo se usó la semilla **104**, que no es evidencia. Las reservas 120–127 no se han ejecutado y no existe `results.json`.

[Protocolo](PROTOCOL.md) · [Auditoría](AUDIT.md) · [Código](pilot.py) · [Pruebas](test_plasticity.py) · [Datos de 104](ensayo_104.json) · [Sensibilidad](sensitivity.py)

## 1. Bloqueo: falta de sensibilidad

| Observación con 8 expansiones | Dato |
|---|---:|
| Búsquedas en que λ=0,5 recorre algo distinto que B | 6 de 216 (2,8 %) |
| Búsquedas en que λ=0 recorre algo distinto que B | 42 de 216 |
| Síntesis resueltas por B, C o D, con cualquier λ | 0 de 72 |
| Síntesis resueltas por el azar | 5 % |

**El criterio 2 no podía cumplirse aquí.** Si solo cambia el 2,8 % de los recorridos, la diferencia entre C y B no puede llegar a 5 puntos.

**Causas.**

1. **El producto penaliza la longitud.** Los primeros enlaces periféricos tienen valores parecidos y cada enlace añadido reduce la prioridad. La búsqueda agota casi todos los vecinos de `S` antes de llegar a `h→q`. La síntesis necesitó al menos 10 expansiones con λ=1 y 12 con λ<1.
2. **El contexto actúa donde no se llega.** En `h` modifica algún enlace periférico en 213 de 216 consultas. En `S`, solo en 58 de 216. En el resto `p = w`, y entonces λ no cambia nada.

**Más presupuesto no lo arregla.** Con 16 expansiones, B y C resuelven las 36 síntesis de densidad 2 o casi todas. Con densidad 8, B resuelve 1 de 36 y C ninguna. Se pasa de suelo a techo sin zona intermedia.

### Decisión para Codex

| Opción | Consecuencia |
|---|---|
| **a.** Congelar así | Mide esta fórmula con este presupuesto. Nulo previsible, que no refuta la hipótesis sobre síntesis |
| **b.** Ordenar por la **media geométrica** de `A` en la ruta | Quita la penalización por longitud en B, C, D y F por igual. Exige cambiar el §3 y repetir 104 |
| **c.** Presupuesto principal de 16 | No recomendada, por lo anterior |

**Recomiendo b.** No la he probado, para no elegir el diseño según a quién favorece. Conviene decidirla por su motivo y aceptar lo que salga en 104, sin probar más variantes.

## 2. Resultados en 104

Proporción principal con fuente y 8 expansiones. Son 72 problemas por relación.

| Condición | Global | Afín | Neutro | Adverso | Falsas | Coste de búsqueda |
|---|---:|---:|---:|---:|---:|---:|
| A | 0 % | 0 % | 0 % | 0 % | 0 % | 0 |
| B | 44,4 % | 65,3 % | 37,5 % | 30,6 % | 0 % | 2549 |
| C 0,5 | 44,4 % | 65,3 % | 37,5 % | 30,6 % | 0 % | 2549 |
| C 0 | 44,0 % | 66,7 % | 37,5 % | 27,8 % | 0 % | 2549 |
| D 0,5 | 44,4 % | 65,3 % | 37,5 % | 30,6 % | 0 % | 2549 |
| E | 43,3 % | 45,8 % | 42,0 % | 42,2 % | 0 % | 2543 |
| F | 44,4 % | 65,3 % | 37,5 % | 30,6 % | **20,1 %** | 2471 |
| Cₛ | 44,4 % | 65,3 % | 37,5 % | 30,6 % | 0 % | 3019 |

«Falsas» cuenta todos los problemas, con y sin fuente. El coste va en unidades lógicas por problema, sin el trabajo de A (58).

| Criterio | En 104 | Dato |
|---|---|---|
| 1. Mejora a la vigilia | Sí | +44,4 puntos. A no conoce la meta |
| 2. No es solo explorar más | **No** | 0 global y 0 en neutro |
| 3. Localizar es más eficiente | **No** | Misma capacidad y coste 1,00 veces |
| 4. El contraste protege | Sí | Validez del 100 %. F añade 20,1 puntos de falsas |
| 5. Supera al azar | **No** | +1,1 global y −4,5 en neutro |
| 6. Conserva | Sí | Memoria y *suficiente* iguales. Suite aprobada |
| Control del instrumento | Sí | 0 rutas con veto y 0 síntesis sin fuente |

- **Seguir la fuerza depende del entorno.** Frente al azar, C gana 19,5 puntos en *afín* y pierde 11,6 en *adverso*. B hace lo mismo.
- **Transferencia.** Un dominio previo no cambia ninguna condición. Es lo esperado.
- **Coste.** El 95 % de la búsqueda es calcular `p`, que λ=0 y E no necesitarían. Adquirir la memoria cuesta 11 918 unidades por problema. Cada problema resuelto por C cuesta 6705 en consulta y 37 350 con la adquisición.

## 3. Aclaraciones que hay que congelar

El protocolo no las fijaba. Se decidieron por su motivo y no se ajustaron después de ver resultados.

| Punto | Decisión |
|---|---|
| Ámbito de las trayectorias | Cada una, útil o distractora, usa un ámbito sorteado entre `c1` y `c3`. Solo la dominante ocurre en `c0`. Así el ámbito no delata cuál sirve |
| Éxitos y fallos condicionados | 4 parejas que solo difieren en la señal causal |
| Fin de episodio | `fin`, `fallo` o `VETO`, como última operación observada |
| Frecuencia de `u→U` | La de los enlaces útiles |
| Inicio del episodio | Se da como situación. La PLR predice lo que sigue |
| Alcanzar la meta | Al expandir el nodo anterior. La meta no necesita su propia expansión |
| Señales del contraste | Solo las seis actuales, sin operaciones anteriores. `p` sí incluye las anteriores, como la PLR |
| Paso a medias | Si excede las unidades, no produce resultado y se cobra el límite |
| Azar | Elige de manera uniforme entre los nodos abiertos |
| F | Tampoco contrasta la ruta de A |
| Coste del criterio 3 | Búsqueda y contraste, sin A ni adquisición, con fuente |
| Población del criterio 4 | Todos los problemas, con y sin fuente |
| Transferencia | *Neutro*, densidad 2 y con fuente. El dominio previo tiene la misma estructura y otras etiquetas |

Los presupuestos de 4, 8 y 16 son cortes del mismo recorrido. Las lecturas repetidas se guardan en caché para ahorrar tiempo, pero **se cobran siempre**.

## 4. Corrección durante la depuración

Los sorteos de E diferían entre los dos brazos de transferencia y añadían ruido. Ahora son los mismos. No cambió ningún otro resultado.

## 5. Verificación

- **Pruebas:** 16 nuevas y las 471 anteriores aprobadas. Cubren los siete puntos del §12 y bloquean las reservas.
- **Reproducción:** `--ensayo --check` coincide, sin comparar tiempos ni bytes.
- **Tiempo:** 5,7 s con 4 procesos. Las ocho reservas tardarían cerca de 45 s, dentro de los 360 s. No hace falta reducir réplicas.
- **Memoria:** 339 KB de SQLite por mundo.

```powershell
py -3.12 -m pytest experiments/plasticity
py -3.12 experiments/plasticity/pilot.py --ensayo --check
py -3.12 experiments/plasticity/sensitivity.py
```

Sin argumentos, el piloto no ejecuta nada. Las reservas exigen `--reservas`. Después, `--check` las repite y compara.

## 6. Programado y adquirido

- **Programado:** recorrido, producto de prioridades, λ, zona de D, regla de veto, umbrales del contraste y presupuesto.
- **Adquirido:** enlaces, frecuencias, pertinencia, condiciones de fallo y qué enlaces están vetados.
