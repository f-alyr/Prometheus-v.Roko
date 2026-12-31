# Fase B · Cristalización reconstructiva

**El motor identificó, solo con su experiencia, qué conservar para resolver todo lo evaluado con el 14,6 % de los bytes lógicos. No se amortiza con 1000 consultas: encontrar las anclas cuesta más de lo que ahorran.**

Se cumplen los criterios 0 a 9 y el control del instrumento. **Falla el 10.** La hipótesis queda respaldada en este entorno en cuanto a contenido y competencia, pero no en coste al horizonte fijado.

Reservas 140–147, ejecutadas una vez con el protocolo y el código congelados en `52fd028`: 120 mundos y 1200 memorias. Codex reprodujo la medición en 37,89 s con resultados coincidentes.

[Protocolo](PROTOCOL.md) · [Auditoría](AUDIT.md) · [Depuración](PRELIMINARY.md) · [Código](pilot.py) · [Pruebas](test_crystallization.py) · [Datos](results.json)

## 1. Criterios

| | Criterio | Exigido | Obtenido | |
|---|---|---|---|---|
| 0 | B1 tiene competencia | ≥ 0,70 | 0,999 | Cumple |
| 1 | Compresión lógica, peor semilla | ≤ 0,50 | 0,147 | Cumple |
| 1 | Compresión de archivo, peor semilla | ≤ 0,60 | 0,190 | Cumple |
| 2 | B5 conserva la competencia de B1 | Margen 0,05 | +0,001 | Cumple |
| 3 | B5 supera al azar (B6) | +0,10 y 7 de 8 | +0,706 y 8 de 8 | Cumple |
| 4 | B5 supera a la frecuencia (B4) | +0,10 y 7 de 8 | +0,824 y 8 de 8 | Cumple |
| 5 | Conserva excepciones | Margen 0,05 | +0,004 | Cumple |
| 6 | Falsas de B5 frente a B1 | ≤ +0,02 | −0,0003 | Cumple |
| 6 | `mutilada` se abstiene en síntesis | ≥ 0,95 | 1,00 | Cumple |
| 7 | Transfiere: otro ámbito y fragmento nuevo | Margen 0,05 | +0,001 y +0,004 | Cumple |
| 8 | Se recupera del cambio | Margen 0,05 | +0,075 | Cumple |
| 9 | Suelta trayectorias largas y cumple 2 | ≥ 0,50 | 0,833 | Cumple |
| 10 | Coste con 1000 consultas, B5/B1 | < 1 | **1,04** | **Falla** |
| — | Control del instrumento, seis comprobaciones | Todas | Todas | Cumple |

El criterio 10 falla en las ocho semillas, con razones entre 1,01 y 1,05.

## 2. Resultados por condición

Límite de 16 expansiones, salvo la columna «Con 8». «Principal» reúne las seis clases de meta resolubles.

| Condición | Principal | Con 8 | Síntesis | Rara | Excepción | Falsas | Otro ámbito | Fragmento nuevo | Cambio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 completa | 99,9 % | 48,0 % | 100 % | 100 % | 99,6 % | 0,03 % | 99,9 % | 99,6 % | 92,5 % |
| B2 prefijación | 99,9 % | 54,2 % | 100 % | 100 % | 99,6 % | 0,03 % | 99,9 % | 99,6 % | 92,5 % |
| B3 latencia | 99,9 % | 48,1 % | 100 % | 100 % | 99,6 % | 0,03 % | 99,9 % | 99,6 % | 92,5 % |
| B4 frecuencia | 17,6 % | 17,6 % | 0 % | 0 % | 50,0 % | 0,4 % | 17,6 % | 4,2 % | 20,0 % |
| **B5 anclas** | **100 %** | 56,5 % | 100 % | 100 % | 100 % | 0 % | 100 % | 100 % | 100 % |
| B6 azar | 29,4 % | 24,5 % | 12,4 % | 25,3 % | 50,1 % | 4,4 % | 29,5 % | 17,2 % | 71,7 % |
| B7 cuota | 38,3 % | 24,7 % | 15,0 % | 71,7 % | 50,0 % | 5,5 % | 38,3 % | 10,0 % | 100 % |
| `mutilada` | 83,3 % | 51,7 % | **0 %** | 100 % | 100 % | 0 % | 83,3 % | 100 % | 100 % |

Tamaño y coste medios por memoria:

| Condición | Experiencias | Señales | Bytes lógicos | Archivo | zlib | Unidades por consulta | Coste con 1000, frente a B1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| B1 | 69,9 | 419,2 | 13 242 | 18 940 | 727 | 3076 | 1,00 |
| B2 | 69,9 | 419,2 | 22 923 | 32 102 | 727 * | 4598 | 1,49 |
| B3 | 69,9 | 419,2 | 13 588 | 20 433 | 727 * | 2947 | 0,96 |
| B4 | 35,0 | 8,1 | 1949 | 3584 | 242 | 521 | 0,18 |
| **B5** | 36,1 | 12,1 | **1929** | **3584** | 344 | 1277 | **1,04** |
| B6 | 36,0 | 5,6 | 1943 | 3584 | 325 | 1459 | 0,48 |
| B7 | 39,5 | 0 | 1959 | 3584 | 307 | 1793 | 0,59 |
| `mutilada` | 30,1 | 8,1 | 1565 | 3072 | 299 | 1215 | 1,02 |

\* Solo las experiencias, sin los objetos ni las fuerzas.

## 3. Qué muestran

- **Importa qué se conserva.** B4, B6 y B7 ocupan al menos lo mismo que B5 y resuelven entre el 18 % y el 38 %. B5 supera también a la cuota sencilla: +0,617, 8 de 8.
- **Necesidad no es frecuencia.** B5 conserva el 81 % de las experiencias poco frecuentes y el 35 % de las demás. La poda por frecuencia pierde toda la síntesis y la meta rara.
- **Conserva las condiciones.** Las tres señales que rigen leyes quedan siempre representadas. El 99,2 % de los pares trayectoria-señal conservados corresponde a una ley de esa trayectoria. Es un diagnóstico posterior del evaluador: el motor no lo recibe.
- **Recompone rutas.** El 83 % de las trayectorias largas ya no se almacena entero. El 83 % de las rutas válidas de B5 une varias experiencias, frente al 50 % en B1.
- **No inventa.** Sin la fuente de la síntesis, `mutilada` se abstiene siempre.
- **El borrado es físico.** Tras `DELETE`, el archivo sigue en 18 940 bytes. Solo baja a 3584 con `VACUUM`. Las memorias reducidas responden cuando los archivos íntegros ya no existen.

El resultado se mantiene cuando lo útil es lo menos frecuente. Tasa principal por relación:

| Relación | B1 | B4 | B5 | B6 | B7 |
|---|---:|---:|---:|---:|---:|
| Afín | 100 % | 17,9 % | 100 % | 30,3 % | 40,8 % |
| Neutra | 100 % | 18,3 % | 100 % | 29,7 % | 40,0 % |
| Adversa | 99,8 % | 16,7 % | 100 % | 28,2 % | 34,2 % |

## 4. Matices que limitan la lectura

**La compresión del contenido es menor que la cifra principal.** Con zlib, la razón B5/B1 pasa de 0,146 a **0,474**: buena parte de la reducción es redundancia del formato. Además, B1 con zlib (727 bytes) ocupa menos que B5 sin comprimir (1929), aunque así no se puede consultar directamente.

**La identificación domina el coste.** Requiere 1,92 millones de unidades por memoria, unas 53 veces la adquisición. Cada consulta baja un 58 %, así que el equilibrio llega hacia las **1069 consultas**.

| Coste acumulado frente a B1 | 10 | 100 | 1000 | 10 000 |
|---|---:|---:|---:|---:|
| B5 | 29,56 | 6,07 | 1,04 | 0,48 |

El ahorro a 10 000 es una proyección con el coste medio por consulta y una memoria que no vuelve a cristalizarse.

**La ventaja en el cambio no estaba prevista como mejora.** B1 acepta la ruta obsoleta en el 7,5 % de los casos y B5 en ninguno. El criterio solo exigía no perder. Es compatible con una menor inercia del historial, pero aquí no se aísla la causa: la cuota B7 también alcanza el 100 %.

## 5. Límites

- **Efecto techo.** B1 y B5 rozan el 100 %. Se detectan pérdidas, no mejoras de competencia.
- **Se eliminan repeticiones, recorridos y señales, no relaciones.** Cada enlace distinto se vivió como meta propia y el ensayo lo protege. No se ha probado que las anclas permitan prescindir de relaciones derivables.
- **El procedimiento está programado:** el ensayo de omisión, su orden, las mitades y el criterio de suficiencia. Lo adquirido es qué se conserva.
- **La cifra de compresión depende de la redundancia del mundo**, que elige el evaluador. No se puede generalizar.
- Mundos pequeños, leyes deterministas y una sola clase de excepción. El cristal no tiene holgura ante el ruido, que no se ha medido.
- Con 8 expansiones, B5 baja al 56,5 %: ahí manda el orden de búsqueda.
- No se mide si soltar el recorrido reduce la rigidez. Eso corresponde a la fase C.

## 6. Respuestas parciales al informe

| Pregunta | Respuesta | Clasificación |
|---|---|---|
| 4. ¿Identifica anclas sin conocerlas? | Sí, mediante un ensayo programado | Respaldada en este entorno |
| 5. ¿Reconstruye trayectorias equivalentes? | Sí, de forma autónoma | Respaldada en este entorno |
| 6. ¿Hay compresión física real? | Sí. Cerca de la mitad si se descuenta el formato con zlib | Respaldada, con ese matiz |
| 7. ¿Conserva excepciones y transferencia? | Sí, en una clase de excepción y dos pruebas de transferencia | Respaldada en este entorno |
| ¿Compensa el coste? | No con 1000 consultas | No respaldada a ese horizonte |

## 7. Reproducción

```powershell
py -3.12 -m pytest -q experiments/reconstruction/crystallization
py -3.12 experiments/reconstruction/crystallization/pilot.py --reservas --check
```

La medición tardó 37,5 s con 4 procesos, dentro del límite de 360 s. `--check` repite todo y compara los resultados sin los tiempos. Tras la reproducción pasaron las 522 pruebas.
