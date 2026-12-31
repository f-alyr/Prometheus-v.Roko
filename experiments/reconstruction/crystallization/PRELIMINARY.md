# Fase B · Depuración

**En la semilla 106, el cristal conserva toda la competencia medida con el 14,5 % de los bytes lógicos, pero encontrarlo cuesta más de lo que ahorra en 1000 consultas.** Es un ensayo con una sola semilla, no evidencia. Las reservas 140–147 no se han ejecutado y no existe `results.json`.

[Protocolo](PROTOCOL.md) · [Auditoría](AUDIT.md) · [Código](pilot.py) · [Pruebas](test_crystallization.py) · [Datos de 106](ensayo_106.json)

## 1. Resultados en 106

15 mundos, 16 expansiones. «Principal» son las seis clases de meta resolubles.

| Condición | Principal | Síntesis | Rara | Excepción | Falsas | Fragmento nuevo | Cambio | Bytes lógicos | Archivo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 completa | 99,4 % | 100 % | 100 % | 96,7 % | 0,2 % | 100 % | 93,3 % | 13 278 | 18 978 |
| B2 prefijación | 99,4 % | 100 % | 100 % | 96,7 % | 0,2 % | 100 % | 93,3 % | 23 092 | 32 393 |
| B3 latencia | 99,4 % | 100 % | 100 % | 96,7 % | 0,2 % | 100 % | 93,3 % | 13 636 | 20 548 |
| B4 frecuencia | 16,7 % | 0 % | 0 % | 50,0 % | 0 % | 0 % | 13,3 % | 1 949 | 3 584 |
| **B5 anclas** | **100 %** | 100 % | 100 % | 100 % | 0 % | 100 % | 100 % | **1 930** | **3 584** |
| B6 azar | 34,4 % | 13,3 % | 33,3 % | 50,0 % | 5,9 % | 26,7 % | 73,3 % | 1 945 | 3 584 |
| B7 cuota | 36,7 % | 13,3 % | 93,3 % | 50,0 % | 2,7 % | 0 % | 100 % | 1 963 | 3 584 |
| `mutilada` | 83,3 % | **0 %** | 100 % | 100 % | 0 % | 100 % | 100 % | 1 562 | 3 072 |

- **Qué conserva.** De 70 experiencias quedan 36, y de 420 señales, 12. Todas las señales conservadas son las que rigen la ley de su trayectoria. El motor no recibe esa información: la calcula después el evaluador.
- **Necesidad no es frecuencia.** Queda el 80 % de las experiencias poco frecuentes y el 35 % de las demás.
- **Suelta recorridos.** El 83 % de las trayectorias largas ya no se almacenan enteras, y el 83 % de sus rutas válidas une varias experiencias. `S→v→V` se conserva entera, porque nunca se vivió por partes.
- **Sin la fuente, se abstiene.** `mutilada` no inventa la síntesis.
- **La cuota no basta.** Guarda enlaces y pierde las condiciones.

## 2. Dos matices importantes

**Gran parte de la reducción es del formato.** Con zlib, B1 baja a 724 bytes y B5 a 345. La razón pasa de 0,145 a 0,48. Además, **B1 comprimida con zlib ocupa menos que B5 sin comprimir**, aunque así no se puede consultar directamente. La cifra defendible sobre lo aprendido se acerca más a la mitad que al 85 %.

**La identificación domina el coste.** Son 2,02 millones de unidades por memoria, unas 57 veces la adquisición. Cada consulta baja de 3105 a 1276 unidades. Se amortiza hacia las **1103 consultas**.

| Coste acumulado frente a B1 | 10 | 100 | 1000 | 10 000 |
|---|---:|---:|---:|---:|
| B5 | 31,24 | 6,31 | 1,06 | 0,48 |

## 3. Criterios en 106

Con una semilla no se puede juzgar la regla de 7 de 8.

| Criterio | Valor | ¿Alcanza el margen? |
|---|---:|---|
| 0. Competencia de B1 | 0,994 | Sí |
| 1. Compresión lógica y de archivo | 0,145 y 0,189 | Sí |
| 2. Conserva | +0,006 | Sí |
| 3. Supera al azar | +0,656 | Sí |
| 4. Supera a la frecuencia | +0,833 | Sí |
| 5. Excepciones | +0,033 | Sí |
| 6. Falsas y `mutilada` | −0,002 y 1,00 | Sí |
| 7. Ámbito y fragmento nuevo | +0,006 y 0 | Sí |
| 8. Cambio | +0,067 | Sí |
| 9. Suelta y conserva | 0,833 y +0,006 | Sí |
| 10. Amortización con 1000 consultas | 1,06 | **No** |
| Control del instrumento | — | Sí |

## 4. Cambios durante la depuración

Todos con 106 y antes de congelar. **No se ha movido ningún margen**, tampoco el del criterio 10.

1. **Mundo más pequeño.** En el primer ensayo la frontera superaba las 16 expansiones y B1 nunca alcanzaba la meta rara: volvía a medirse el orden. B1 quedaba en 0,672 e incumplía el criterio 0. Quité ramas hasta que 16 expansiones agotan la frontera, también tras el fragmento nuevo. Una prueba lo comprueba.
2. **B7 sin señales.** Con ellas cabían muy pocas experiencias y era un control débil.
3. **Diagnóstico de señales y razón con zlib**, solo descriptivos.

## 5. Límites

- **Techo.** B1 y B5 rozan el 100 %, así que las pruebas de conservación detectan pérdidas, no mejoras. Los controles muestran que el mundo sí castiga una mala selección.
- **Todos los enlaces distintos se viven como meta propia** y el ensayo los protege. Se eliminan repeticiones, recorridos y señales de ruido, **no relaciones**. Que las anclas permitan prescindir de relaciones derivables no se ha probado.
- **El cristal no tiene holgura** ante el ruido. Ver [auditoría, §4](AUDIT.md).
- El criterio de suficiencia, el orden y las mitades están programados.

## 6. Decisiones para Codex

- **Criterio 1.** Recomiendo mantenerlo y citar siempre la razón con zlib. Convertirla en criterio ahora sería hacerlo tras ver el dato.
- **Criterio 10.** Es probable que falle en las reservas. Recomiendo no tocarlo.
- **Congelación.** Protocolo y código están listos para revisión.

## 7. Verificación

- **Pruebas:** 17 nuevas aprobadas en 1,8 s. La suite previa no se repitió, por encargo.
- **Reproducción:** `--ensayo --check` coincide, sin comparar tiempos.
- **Tiempo:** 5,3 s por semilla con 4 procesos. Unos 45 s previstos para las reservas.

```powershell
py -3.12 -m pytest -q experiments/reconstruction/crystallization
py -3.12 experiments/reconstruction/crystallization/pilot.py --ensayo --check
```
