# Fase C · Depuración

**En la semilla 107, soltar la influencia histórica no añade flexibilidad al cristal (+0,003) y el azar sobre ese mismo cristal supera a C5 en 11 puntos.** Cristalizar sí ayuda (+0,097), pero a 8 expansiones se resuelve menos de lo ya sabido. Es un ensayo con una sola semilla, no evidencia. Las reservas 150–157 no se han ejecutado y no existe `results.json`.

[Protocolo](PROTOCOL.md) · [Auditoría](AUDIT.md) · [Código](pilot.py) · [Pruebas](test_selective_ignorance.py) · [Datos de 107](ensayo_107.json)

## 1. Resultados en 107

24 vidas con el otro dominio y 24 gemelas. 8 expansiones, salvo la columna «Con 16».

| Condición | Flexibilidad | Con 16 | Conservación | Persistencia | Economía | Falsas | Fallo aislado | Unidades por consulta |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C1 completa | 24,6 % | 41,7 % | 75,7 % | 41,7 % | 0 % | 21,4 % | 77,1 % | 4354 |
| C2 prefijación | 25,4 % | 42,4 % | 75,7 % | 41,7 % | 0 % | 21,4 % | 77,1 % | 6457 |
| C3 latencia | 24,3 % | 41,0 % | 77,1 % | 42,7 % | 0 % | 21,9 % | 79,2 % | 3801 |
| C4 cristal | 34,4 % | 70,5 % | 57,0 % | 1,0 % | 24,0 % | 2,2 % | 46,9 % | 1698 |
| **C5 cristal liberado** | **34,7 %** | 68,1 % | 59,7 % | 0 % | 41,7 % | 1,0 % | 45,8 % | 1674 |
| C6 azar sobre el cristal | **46,0 %** | 72,9 % | 85,8 % | 1,0 % | 53,4 % | 1,0 % | 43,6 % | 1839 |
| `C1s` completa liberada | 30,9 % | 55,9 % | 52,8 % | 1,0 % | 37,5 % | 2,5 % | 39,6 % | 4270 |
| `C6c` azar sobre la completa | 40,5 % | 62,4 % | 82,0 % | 17,8 % | 53,1 % | 8,6 % | 50,6 % | 4642 |
| `C5a` cristal en anchura | 59,6 % | 70,0 % | 98,6 % | 0,5 % | 81,2 % | 0,8 % | 49,0 % | 2018 |
| `C1a` completa en anchura | 57,0 % | 60,4 % | 94,4 % | 18,8 % | 93,8 % | 8,3 % | 47,9 % | 4912 |

Metas resueltas con 8 expansiones:

| | Vigente | Rara | Corta | Irrelevante | Ajena | Obsoleta | Parcial | Recompuesta |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C1 | 100 % | 27 % | 98 % | 0 % | 4 % | 8 % | 22 % | 0 % |
| C4 | 42 % | 29 % | 38 % | 58 % | 17 % | 26 % | 50 % | 12 % |
| C5 | 42 % | 38 % | 29 % | 71 % | 21 % | 38 % | 47 % | 0 % |
| C6 | 82 % | 75 % | 65 % | 64 % | 68 % | 70 % | 7 % | 2 % |
| `C5a` | 100 % | 96 % | 79 % | 83 % | 100 % | 92 % | 0 % | 0 % |

## 2. Qué sugieren

- **Cristalizar reduce la persistencia.** C1 acepta la ruta obsoleta en el 41,7 % de las preguntas y C4 en el 1,0 %. Soltar no puede mejorar mucho más.
- **Esa mejora tiene un coste.** Ante un fallo aislado en un mundo que no ha cambiado, C4 resuelve 30 puntos menos que C1. Con 16 expansiones la diferencia baja a 4 para C4 y 15 para C5: buena parte es orden de búsqueda.
- **Persistir menos no equivale a adaptarse.** Tras 6 fallos, C1 resuelve el 31 %, C4 el 41 % y C5 el 44 %. En el resto, las memorias cristalizadas se abstienen.
- **La historia también orienta bien.** `vigente` y `corta` caen del 98–100 % al 29–42 % en C4 y C5.
- **La transferencia positiva es casi nula.** Solo C4 aprovecha el otro dominio (+0,125). C5 no aporta nada, y ese dominio le resta 5 puntos en sus propias metas.
- **Crecer sin diversidad.** Entre `pequeno` y `grande_redundante`, C1 pierde 7 puntos y C5 gana 3. Con una sola semilla no permite concluir.

### La regla neutral decide el resultado

Hay más de una forma de «no preferir». La principal, `1/n`, se fijó antes de ver datos y castiga los nodos con muchas salidas. Aquí `m` es uno de ellos y lleva a tres metas. **[I]** Eso explicaría que C5 quede por debajo del azar.

En anchura, `C5a` supera al azar en 13,5 puntos. **No la presento como éxito de la hipótesis:**

- La elegí como diagnóstico **después** de ver el fallo de C5.
- Favorece las rutas de dos enlaces, que son mayoría en este mundo. En `parcial` y `recompuesta`, más largas, resuelve 0 %.
- Casi no necesita el cristal: `C1a` queda a 2,6 puntos. Lo que añade cristalizar es menos persistencia (0,5 % frente a 18,8 %) y consultas más baratas.

### El cristal de B pierde relaciones en esta frontera

B solo protege lo que la memoria completa reconstruye con 16 expansiones. En B eso agotaba la frontera; aquí no.

| Corpus | Ensayos que la memoria completa no supera | Relaciones perdidas | Sin la fuente propia de `recompuesta` |
|---|---:|---:|---:|
| `pequeno` | 2,9 | 21 % | 33 % |
| `mediano` | 3,8 | 20 % | 83 % |
| `grande_redundante` | 1,9 | 22 % | 33 % |
| `grande_diverso` | 7,5 | 18 % | 83 % |

- **Se pierden todos los vetos**, junto con el enlace prohibido. No se propone una ruta vetada, porque el enlace ya no se conoce. Si volviera a aprenderse, la prohibición no estaría.
- Por eso el control de vetos es informativo en las memorias completas y casi vacío en el cristal.
- El resultado de B sigue siendo válido en su mundo, pero **no se extiende sin más a fronteras mayores**.

## 3. Criterios en 107

Con una semilla no se puede juzgar la regla de 7 de 8.

| Criterio | Valor | ¿Alcanza el margen? |
|---|---:|---|
| 0. Hay margen | 0,246 | Sí |
| 1. Cristalizar flexibiliza | +0,097 | Sí |
| 2. **Soltar añade** | +0,003 | **No** |
| 3. Supera conservar todo | +0,101 | Sí, por una milésima |
| 4. Conserva lo sabido | −0,160 | **No** |
| 5. Menos persistencia | +0,417 | Sí |
| 6. **No es azar** | −0,113 | **No** |
| 7. Transfiere: conserva, aporta y no perjudica | 0, 0 y +0,051 | **No** |
| 8. Sin más errores | −0,204 | Sí |
| 9. Más corto | +0,417 | Sí, en parte por construcción |
| 10. Crecer no rigidiza | +0,097 | Sí |
| 11. Se amortiza con 1000 consultas | 1,42 | **No**: hacia las 1689 |
| Control del instrumento | — | Sí |

Con las lecturas fijadas, «1 y 3 sin 2»: la flexibilidad viene de cristalizar y soltar no aporta.

## 4. Cambios durante la depuración

Todos con 107. **El mundo, los corpus, la C5 principal y los márgenes no han cambiado desde la primera ejecución.**

1. **Criterio 7 más estricto.** C1 vale 0 en transferencia positiva, así que «conservarla» se cumplía en vacío. Ahora C5 debe aportar además 0,05.
2. **Diagnósticos añadidos tras ver el primer resultado:** `C5a`, `C1a`, relaciones y vetos perdidos, y fallo aislado con 16 expansiones.
3. **Lecturas añadidas** para `C5a` y para distinguir abstenerse de adaptarse.

## 5. Límites

- El motor no decide cuándo soltar. Es una intervención del evaluador en todas las preguntas.
- En C4 y C5 se mezclan dos efectos: menos repeticiones y relaciones perdidas. `C1s` y `C1a` evitan el segundo.
- `recompuesta` queda cerca de 0 en todas con 8 expansiones. Su lectura principal es débil.
- C6 promedia 8 sorteos por pregunta. Las demás condiciones son deterministas.

## 6. Decisiones para Codex

- **Congelar C5 tal como está.** Lo recomiendo, aunque es probable que fallen 2, 4, 6, 7 y 11. Cambiar ahora a la anchura sería elegir la regla por su resultado.
- **`C5a` como contraste secundario.** Si interesa, puede fijarse antes de abrir las reservas un criterio propio, siempre rotulado como hipótesis surgida en la depuración.
- **Pérdida de relaciones.** Recomiendo mantenerla y publicarla como límite de B. Reducir el mundo para evitarla cambiaría el experimento tras ver los datos.

## 7. Verificación

- **Pruebas:** 14 nuevas aprobadas en 1,4 s. La suite previa no se repitió, por encargo.
- **Reproducción:** `--ensayo --check` coincide, sin comparar tiempos.
- **Tiempo:** 19,7 s por semilla con 4 procesos. Unos 160 s previstos para las reservas, dentro de los 360 s.

```powershell
py -3.12 -m pytest -q experiments/reconstruction/selective_ignorance
py -3.12 experiments/reconstruction/selective_ignorance/pilot.py --ensayo --check
```
