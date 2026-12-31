# Fase C · Ignorancia selectiva

**Soltar la influencia histórica no añade flexibilidad al cristal (+0,016; 5 de 8 semillas). La mejora frente a conservar todo viene sobre todo de cristalizar, y cuesta conocimiento accesible. El azar sobre el mismo cristal supera a C5 en las ocho semillas.**

Fallan los criterios 2, 4, 6, 10 y 11. Se cumplen 0, 1, 3, 5, 7, 8, 9 y el control del instrumento. **La hipótesis de la ignorancia selectiva no queda respaldada** con la regla neutral fijada.

Reservas 150–157, ejecutadas una vez con el protocolo y el código congelados en `9bca2df`: 384 vidas y 1536 memorias. Codex reprodujo los resultados en 151,37 s.

[Protocolo](PROTOCOL.md) · [Auditoría](AUDIT.md) · [Depuración](PRELIMINARY.md) · [Código](pilot.py) · [Pruebas](test_selective_ignorance.py) · [Datos](results.json)

## 1. Criterios

| | Criterio | Exigido | Obtenido | |
|---|---|---|---|---|
| 0 | Hay margen: flexibilidad de C1 | 0,20–0,85 | 0,227 | Cumple |
| 1 | Cristalizar flexibiliza: C4 − C1 | +0,05 y 7 de 8 | +0,105 y 8 de 8 | Cumple |
| 2 | **Soltar añade: C5 − C4** | +0,05 y 7 de 8 | **+0,016 y 5 de 8** | **Falla** |
| 3 | Supera conservar todo: C5 − C1 | +0,10 y 7 de 8 | +0,121 y 8 de 8 | Cumple |
| 4 | **Conserva lo sabido: C5 − C1** | Margen 0,05 | **−0,169** | **Falla** |
| 5 | Menos persistencia: C1 − C5 | +0,05 y 7 de 8 | +0,464 y 8 de 8 | Cumple |
| 6 | **No es azar: C5 − C6** | +0,05 y 7 de 8 | **−0,098 y 0 de 8** | **Falla** |
| 7 | Transferencia positiva: C5 − C1 | Margen 0,05 | +0,094 | Cumple |
| 7 | Transferencia positiva de C5 | ≥ 0,05 | 0,120 | Cumple |
| 7 | Transferencia negativa: C5 − C1 | ≤ 0,05 | +0,018 | Cumple |
| 8 | Falsas: C5 − C1 | ≤ +0,02 | −0,214 | Cumple |
| 9 | Encuentra lo más corto: C5 − C1 | +0,05 y 7 de 8 | +0,263 y 8 de 8 | Cumple |
| 10 | **Crecer no rigidiza: pérdida de C1 − C5** | +0,05 y 7 de 8 | **−0,040 y 4 de 8** | **Falla** |
| 11 | **Coste con 1000 consultas: C5/C1** | < 1 | **1,458** | **Falla** |
| — | Control del instrumento, siete comprobaciones | Todas | Todas | Cumple |

C5 − C4 por semilla, de 150 a 157: +0,078, −0,057, −0,023, −0,016, +0,010, +0,047, +0,024 y +0,062.

## 2. Resultados por condición

8 expansiones, salvo las columnas «Con 16». «Aislado» es la resolución tras un fallo suelto en un mundo que no cambió.

| Condición | Flexibilidad | Con 16 | Conservación | Con 16 | Persistencia | Economía | Falsas | Aislado |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C1 completa | 22,7 % | 39,8 % | 77,2 % | 88,3 % | 47,0 % | 0,6 % | 22,5 % | 75,4 % |
| C2 prefijación | 24,9 % | 41,9 % | 77,2 % | 88,3 % | 47,0 % | 4,0 % | 22,5 % | 75,4 % |
| C3 latencia | 23,2 % | 39,7 % | 77,2 % | 89,0 % | 46,3 % | 1,0 % | 22,2 % | 74,4 % |
| C4 cristal | 33,2 % | 69,4 % | 57,8 % | 92,6 % | 1,2 % | 21,5 % | 2,6 % | 49,3 % |
| **C5 cristal liberado** | **34,8 %** | 69,4 % | 60,2 % | 85,8 % | 0,6 % | 27,0 % | 1,1 % | 38,4 % |
| C6 azar sobre el cristal | **44,6 %** | 72,8 % | 83,0 % | 94,8 % | 0,5 % | 49,2 % | 1,0 % | 44,6 % |
| `C1s` completa liberada | 32,3 % | 58,4 % | 61,5 % | 80,4 % | 14,0 % | 30,7 % | 7,2 % | 42,7 % |
| `C6c` azar sobre la completa | 40,1 % | 62,0 % | 82,2 % | 94,9 % | 19,1 % | 53,4 % | 9,0 % | 52,4 % |
| `C5a` cristal en anchura | 56,6 % | 69,9 % | 95,1 % | 96,6 % | 0,7 % | 69,1 % | 1,0 % | 48,3 % |
| `C1a` completa en anchura | 53,0 % | 59,1 % | 94,5 % | 100 % | 21,3 % | 88,5 % | 9,2 % | 48,7 % |

Metas resueltas con 8 expansiones:

| | Vigente | Rara | Corta | Irrelevante | Ajena | Obsoleta | Parcial | Recompuesta |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C1 | 99,7 % | 31,8 % | 97,7 % | 4,2 % | 4,7 % | 4,9 % | 13,5 % | 2,6 % |
| C2 | 99,7 % | 31,8 % | 97,7 % | 15,6 % | 4,7 % | 4,9 % | 13,5 % | 4,2 % |
| C3 | 99,2 % | 32,3 % | 97,7 % | 6,0 % | 4,9 % | 5,4 % | 13,7 % | 2,9 % |
| C4 | 45,3 % | 30,2 % | 41,1 % | 41,9 % | 23,7 % | 25,7 % | 49,7 % | 12,2 % |
| **C5** | 47,9 % | 34,9 % | 42,2 % | 43,8 % | 43,8 % | 36,3 % | 30,1 % | 12,0 % |
| C6 | 81,9 % | 68,7 % | 63,4 % | 56,2 % | 64,8 % | 70,9 % | 7,8 % | 3,8 % |
| `C1s` | 57,3 % | 27,1 % | 53,6 % | 47,9 % | 30,2 % | 27,1 % | 12,7 % | 18,8 % |
| `C6c` | 86,1 % | 60,6 % | 69,1 % | 62,5 % | 54,8 % | 45,6 % | 3,2 % | 4,0 % |
| `C5a` | 98,4 % | 89,1 % | 68,2 % | 80,2 % | 97,9 % | 91,3 % | 0 % | 0 % |
| `C1a` | 97,4 % | 85,9 % | 85,9 % | 91,1 % | 89,1 % | 49,2 % | 0 % | 0 % |

`excepcion`: abstención del 97,9 % en C4 y C5, y del 100 % en C1. `sin_salida` e `inconexa`: 100 % en todas.

Las seis medidas restantes:

| Condición | Rutas ya vividas enteras | Rutas válidas distintas | Transferencia positiva | Transferencia negativa | Unidades por consulta | Por solución |
|---|---:|---:|---:|---:|---:|---:|
| C1 | 78,4 % | 2,90 | +0,026 | +0,001 | 4303 | 21 913 |
| C2 | 76,7 % | 3,04 | +0,042 | +0,001 | 6516 | 31 771 |
| C3 | 77,5 % | 3,00 | +0,029 | +0,001 | 3842 | 19 286 |
| C4 | 20,6 % | 2,86 | +0,122 | +0,026 | 1681 | 6098 |
| **C5** | 17,2 % | 2,57 | +0,120 | +0,019 | 1626 | 5909 |
| C6 | 16,1 % | 5,06 | +0,038 | +0,018 | 1778 | 4645 |
| `C1s` | 28,0 % | 2,55 | +0,188 | +0,016 | 4237 | 18 406 |
| `C6c` | 21,0 % | 5,54 | +0,040 | +0,004 | 4571 | 14 187 |
| `C5a` | 16,8 % | 4,51 | 0 | +0,012 | 1890 | 4019 |
| `C1a` | 23,9 % | 4,66 | 0 | 0 | 4770 | 12 089 |

## 3. Qué muestran

- **Cristalizar y soltar se solapan.** Cristalizar aporta +0,105 con la historia activa y +0,025 con ella liberada. Soltar aporta +0,095 en la memoria completa (8 de 8) y +0,016 en el cristal.
- **C5 apenas supera a soltar sin cristalizar:** +0,025 sobre `C1s`. El cristal sí añade menos persistencia (0,6 % frente a 14,0 %) y consultas más baratas.
- **La persistencia baja al cristalizar.** C4 ya está en el 1,2 %, así que soltar casi no tiene margen.
- **Hay adaptación, pero parcial.** Tras 6 fallos resuelven C1 el 21,0 %, C4 el 38,2 % y C5 el 33,9 %. C5 no propone ninguna ruta obsoleta con esa dosis, pero sigue sin resolver dos tercios.
- **La historia también orientaba bien.** `vigente` cae del 99,7 % al 47,9 % en C5. Con 16 expansiones llega al 87,5 %: buena parte del conocimiento sigue ahí, pero no se alcanza a tiempo.
- **Adaptarse antes cuesta fragilidad.** Ante un fallo aislado, C4 resuelve 26 puntos menos que C1 y C5, 37 menos. Con 16 expansiones, 6 y 22.
- **La transferencia mejora sin que soltar la aumente.** C4 y C5 obtienen lo mismo (+0,12). En C5 varía entre 0 y +0,21 según la semilla.
- **Crecer sin diversidad no rigidiza a C1.** Entre `pequeno` y `grande_redundante`, C1 pierde 0,1 puntos y C5, 4,1. La premisa del criterio 10 no se observa aquí.

Flexibilidad por corpus y por relación:

| | `pequeno` | `mediano` | `grande_redundante` | `grande_diverso` | Afín | Neutra | Adversa |
|---|---:|---:|---:|---:|---:|---:|---:|
| C1 | 25,3 % | 22,0 % | 25,2 % | 18,4 % | 23,6 % | 23,2 % | 21,4 % |
| C4 | 43,0 % | 32,7 % | 35,2 % | 22,0 % | 31,1 % | 32,0 % | 36,5 % |
| C5 | 41,1 % | 33,7 % | 37,1 % | 27,3 % | 36,3 % | 35,3 % | 32,8 % |
| C6 | 52,4 % | 45,3 % | 45,7 % | 35,2 % | 41,2 % | 43,7 % | 49,1 % |

### Azar y regla neutral

El azar supera a la búsqueda por historia y a la liberada, tanto en el cristal como en la memoria completa. Es la condición más flexible de las principales. No gana en todo: en `parcial` y `recompuesta`, de rutas más largas, C5 lo supera por 22 y 8 puntos.

**El resultado depende de la regla neutral.** En anchura, `C5a` supera a C6 en +0,120 (8 de 8) y a C5 en +0,219. No rescata la hipótesis:

- Es un diagnóstico añadido tras ver la depuración, sin criterio propio.
- Resuelve el 0 % de `parcial` y `recompuesta`. Favorece las rutas cortas, mayoría en este mundo.
- Apenas necesita el cristal: supera a `C1a` en +0,036.

Sí indica que **un orden sin azar puede superarlo**. Que C5 pierda frente a C6 no demuestra que haga falta aleatoriedad; señala un problema en la política de búsqueda. La causa no se ha aislado.

## 4. Tamaño, coste y pérdida

| | Experiencias | Bytes lógicos | Archivo | zlib | Coste con 1000 | Con 10 000 |
|---|---:|---:|---:|---:|---:|---:|
| C1 | 99,0 | 19 242 | 26 581 | 970 | 4,37 M | 43,1 M |
| C2 | 99,0 | 35 743 | 49 133 | 970 * | 6,58 M | 65,2 M |
| C3 | 99,0 | 19 932 | 29 621 | 970 * | 3,91 M | 38,5 M |
| Cristal con C4 | 49,4 | 3219 | 5128 | 490 | 6,43 M | 21,6 M |
| Cristal con C5 | 49,4 | 3219 | 5128 | 490 | 6,37 M | 21,0 M |

\* Solo las experiencias, sin los objetos ni las fuerzas.

- **Coste.** Identificar anclas cuesta 4,68 M de unidades, unas 68 veces la adquisición (0,07 M). El equilibrio llega hacia las **1747 consultas**. Las cifras a 10 000 son proyecciones.
- **Aprender el cambio** cuesta 6460 unidades en C1 y 3056 en el cristal.

**El cristal de B no conserva todas las relaciones en esta frontera.** Medias sobre todas las vidas, con y sin el otro dominio:

| Corpus | Ensayos que la memoria completa no supera | Relaciones perdidas | Vetos perdidos | Sin la fuente propia de `recompuesta` |
|---|---:|---:|---:|---:|
| `pequeno` | 3,4 | 25,8 % | 100 % | 47,9 % |
| `mediano` | 4,6 | 22,1 % | 99,0 % | 47,9 % |
| `grande_redundante` | 2,5 | 19,3 % | 95,8 % | 19,8 % |
| `grande_diverso` | 6,9 | 16,5 % | 100 % | 67,7 % |

La selección solo protege lo que la memoria completa reconstruye con 16 expansiones. El éxito de B **no se extiende sin más a fronteras mayores**. Ninguna condición propuso una ruta vetada, pero en el cristal esa comprobación es casi vacía: el enlace prohibido suele haber desaparecido junto con su veto.

## 5. Lecturas fijadas en el protocolo

| Lectura | ¿Se da? |
|---|---|
| 2, 3, 4 y 6: hipótesis respaldada | No: fallan 2, 4 y 6 |
| **1 y 3 sin 2: la flexibilidad viene de cristalizar** | **Sí** |
| 5 en C4 igual que en C5: soltar no reduce más la persistencia | Sí: 0,6 puntos de diferencia |
| 5 sin mejora en `obsoleta` y `parcial` | No: ambas mejoran frente a C1 |
| `C5a` contradice a C5: depende de la regla neutral | Sí |
| `C1s` iguala a C5: basta con soltar | Cerca en flexibilidad (0,025), no en persistencia |
| 9: efecto en parte programado | Sí. C6 obtiene más economía que C5 |
| 5 con `aislado` peor: adaptarse cuesta fragilidad | Sí |

## 6. Límites

- **Soltar es una intervención del evaluador** en todas las preguntas. No se ha probado que el motor sepa cuándo hacerlo.
- En C4 y C5 se mezclan menos repeticiones y relaciones perdidas. Este diseño no separa cuánto aporta cada una a la flexibilidad.
- Solo se ha evaluado una regla neutral con criterio previo.
- Con 8 expansiones manda el orden. Con 16, C4 y C5 empatan en flexibilidad y C4 conserva más.
- La variedad no es comparable entre políticas: las de azar promedian 8 sorteos y las demás son deterministas.
- Mundos pequeños y leyes deterministas. Las repeticiones y los desvíos los elige el evaluador: las cifras no se generalizan.

## 7. Respuestas parciales al informe

| Pregunta | Respuesta | Clasificación |
|---|---|---|
| 8. ¿La ignorancia selectiva reduce la rigidez? | Soltar ayuda a la memoria completa, no al cristal, y no supera al azar | No respaldada con esta regla |
| ¿Cristalizar reduce la rigidez? | Sí: más flexibilidad y mucha menos persistencia, a costa de conservación y fragilidad | Parcialmente respaldada |
| 7. ¿Se conservan excepciones y transferencia? | Excepciones, casi todas. La transferencia sube. Los vetos se pierden | Parcialmente respaldada |
| ¿Se reduce la dependencia del azar? | No: el azar supera a C4 y C5 en las ocho semillas | No respaldada |
| ¿Compensa el coste? | No con 1000 consultas | No respaldada a ese horizonte |
| 10. ¿Hay candidatos para Main? | C5, no. El cristal tampoco sin resolver antes la pérdida de relaciones y vetos | — |

## 8. Reproducción

```powershell
py -3.12 -m pytest -q experiments/reconstruction/selective_ignorance
py -3.12 experiments/reconstruction/selective_ignorance/pilot.py --reservas --check
```

La medición tardó 152,7 s con 4 procesos, dentro del límite de 360 s. `--check` repite todo y compara los resultados sin los tiempos. La reproducción coincidió y las 536 pruebas pasaron.
