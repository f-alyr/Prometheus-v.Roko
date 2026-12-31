# Fase A · Suficiencia informacional

**Adquirir relaciones pertinentes invierte la ventaja del azar en las metas principales, pero la asociativa casi deja de resolver la meta habitual.** Se cumplen 9 de 10 criterios y el control del instrumento. **Falla el 3:** no queda demostrado que la riqueza pese más que la cantidad.

Hipótesis informacional: **parcialmente respaldada**.

[Protocolo](PROTOCOL.md) · [Depuración](PRELIMINARY.md) · [Código](pilot.py) · [Pruebas](test_sufficiency.py) · [Datos](results.json)

Medición única de las reservas 130–137 con el piloto congelado en `d360611`: 2400 memorias, 56,3 s con 4 procesos. Codex reprodujo la medición en 56,72 s con resultados coincidentes.

## 1. Criterios

Diferencias medias emparejadas por semilla.

| Criterio | Diferencia | Semillas a favor | Resultado |
|---|---:|---:|---|
| 0. Se reproduce la ventaja del azar | 0,176 | 8/8 | Cumple |
| 1. La información la reduce | 0,481 | 8/8 | Cumple |
| 2. La elimina | 0,305 | 8/8 | Cumple |
| 3. Riqueza más que cantidad | 0,083 | **6/8** | **No cumple** (exige 7/8) |
| 4. Repetir no basta (A2 − A1 ≤ 0,03) | −0,019 | — | Cumple |
| 5. No es solo frecuencia | 0,419 | 8/8 | Cumple |
| 6. Cuenta la información independiente | 0,250 | 8/8 | Cumple |
| 7. Límite representacional: A4 frente a `paridad_40` | 0,186 | 8/8 | Cumple |
| 7. Límite representacional: `paridad_40` frente a `ausente_40` | −0,006 | — | Cumple |
| 8. Insuficiencia persistente | 0,153 | 8/8 | Cumple |
| 9. Ganancia neta frente a `base` | 0,119 | 8/8 | Cumple |
| Control del instrumento (6 comprobaciones) | — | — | Cumple |

**Criterio 3.** La media supera el margen de 0,05, pero la semilla 131 da −0,044 y la 133 da 0. Efectos sobre Δ: riqueza +0,268, cantidad +0,185, interacción +0,408. La cantidad ayuda cuando aporta relaciones pertinentes: +0,389 de A3 a A4, frente a −0,019 de A1 a A2.

Como la lectura fijada para «1, 3 y 5» exige los tres, **no se aplica completa**.

## 2. Resultados con 8 expansiones

- **Δ:** asociativa − azar en las metas principales.
- **Δ neta:** igual, con la meta habitual incluida.
- **Habitual:** el tipo *suficiente*, resuelto por la asociativa.
- **Puesto:** posición media de la primera rama correcta.

El azar resuelve el 54,3 % en todos los corpus, salvo `incompleta_40` (51,5 %).

| Corpus | Asociativa | Δ | Δ neta | Síntesis | Habitual | Puesto |
|---|---:|---:|---:|---:|---:|---:|
| `base` | 36,7 % | −0,176 | −0,074 | 21,7 % | 100 % | 4,43 |
| `repetida_5` (A1) | 39,4 % | −0,148 | −0,053 | 25,0 % | 100 % | 4,43 |
| `repetida_10` | 41,7 % | −0,126 | −0,037 | 31,7 % | 100 % | 4,43 |
| `repetida_20` | 42,5 % | −0,118 | −0,030 | 29,2 % | 100 % | 4,43 |
| `repetida_40` (A2) | 37,5 % | −0,168 | −0,068 | 31,7 % | 100 % | 4,43 |
| `relevante_5` (A3) | 45,8 % | −0,084 | −0,005 | 42,5 % | 100 % | 3,64 |
| `relevante_10` | 48,1 % | −0,062 | +0,009 | 50,0 % | 99,2 % | 3,28 |
| `relevante_20` | 52,5 % | −0,018 | +0,022 | 54,2 % | 90,8 % | 2,88 |
| `relevante_40` (A4) | **84,7 %** | **+0,304** | +0,044 | 88,3 % | **3,3 %** | 2,05 |
| `ajena_5` | 41,9 % | −0,123 | −0,035 | 34,2 % | 100 % | 4,01 |
| `ajena_40` | 42,8 % | −0,115 | −0,028 | 35,8 % | 100 % | 3,22 |
| `reiterada_40` | 59,7 % | +0,054 | +0,009 | 61,7 % | 64,2 % | 2,80 |
| `condicionada_40` | 85,3 % | +0,310 | **+0,184** | 98,3 % | 57,5 % | 1,66 |
| `irrelevante_40` | 23,1 % | −0,312 | −0,176 | 0,8 % | 100 % | 5,83 |
| `ambigua_40` | 41,1 % | −0,132 | −0,047 | 28,3 % | 97,5 % | 4,47 |
| `ausente_40` | 66,7 % | +0,124 | −0,089 | 67,5 % | 4,2 % | 2,07 |
| `paridad_0` | 37,2 % | −0,171 | −0,074 | 25,0 % | 98,3 % | 4,47 |
| `paridad_40` | 66,1 % | +0,118 | −0,091 | 66,7 % | 5,0 % | 2,13 |
| `incompleta_40` | 64,2 % | +0,126 | −0,074 | 0 % | 9,2 % | 2,05 |
| `dominio_previo` | 36,7 % | −0,176 | −0,074 | 21,7 % | 100 % | 4,43 |

Por tipo, el azar resuelve en `base` 75,7 % de *conocida*, 77,5 % de *cambio con alternativa*, 9,6 % de *síntesis* y 76,9 % de *habitual*. **En síntesis, la asociativa ya lo superaba sin información añadida** (21,7 %).

## 3. Análisis

- **La curva no es gradual.** Con 5, 10 y 20 experiencias relevantes, el azar sigue por delante. La inversión aparece con 40. No se midieron tamaños intermedios.
- **Importa dónde se vivió la relación.** `ajena_40` contiene los mismos enlaces fuera del ámbito y Δ sigue en −0,115.
- **Se sustituye un hábito por otro, con ganancia neta.** La meta habitual cae del 100 % al 3,3 %. Aun así, contando las cuatro metas, la asociativa pasa de 52,5 % a 64,4 %, frente a 59,9 % del azar.
- **Las señales que anuncian la meta mejoran el equilibrio.** `condicionada_40` logra la mayor Δ neta y conserva más de la meta habitual.
- **Más información irrelevante perjudica.** `irrelevante_40` es el peor corpus.
- **Hay información que el motor conserva y no aprovecha.** Con el ámbito cifrado en paridad rinde como si se hubiera borrado. El puesto apenas cambia frente a A4 (2,13 y 2,05), así que la causa de la pérdida no está aislada.
- **El límite restante está en el orden de búsqueda.** Con 16 expansiones, la asociativa y el azar alcanzan el techo en todos los corpus.
- **`ambigua_40` mantiene Δ negativa** (−0,132). Es compatible con un coste propio de la política, según la lectura descriptiva fijada.

### Presupuesto

| Δ con | 4 expansiones | 8 expansiones | 16 expansiones |
|---|---:|---:|---:|
| `base` | −0,158 | −0,176 | 0 |
| `relevante_40` | +0,098 | +0,304 | 0 |

Repartir el presupuesto con azar resta entre 4 y 36 puntos a la asociativa. La excepción es `irrelevante_40`, donde suma 3.

### Relación entre dominios

| Δ | Afín | Neutra | Adversa |
|---|---:|---:|---:|
| `base` | −0,111 | −0,176 | −0,241 |
| `relevante_40` | +0,364 | +0,224 | +0,326 |

El signo se invierte en las tres.

### Coste, predicción y transferencia

| | `base` | A2 | A4 |
|---|---:|---:|---:|
| Adquisición por mundo (unidades lógicas) | 27 468 | 66 965 | 102 958 |
| Total por solución, asociativa | 17 836 | 39 680 | 49 762 |
| Total por solución, azar | 15 588 | 34 966 | 52 440 |
| Acierto al predecir resultados | 49,3 % | 69,8 % | 83,8 % |
| Brier | 0,020 | 0,013 | 0,009 |
| Mismas metas en otro ámbito, asociativa | 49,2 % | 51,1 % | 60,8 % |

- **A4 resuelve más, pero no abarata cada solución** en este horizonte.
- **Repetir mejora la predicción sin reducir la ventaja del azar.** El acierto sube 20 puntos entre `base` y A2.
- En el otro ámbito, el azar resuelve el 53,5 %.
- `dominio_previo` no cambia la búsqueda, como se esperaba.
- No hubo falsas aceptaciones. La abstención justificada fue del 100 %.
- **La vigilia sin búsqueda** resuelve 0 % de las metas principales en `base` y 0,6 % en A4.

## 4. Respuestas provisionales

| Pregunta | Respuesta | Estado |
|---|---|---|
| ¿La insuficiencia informacional explica la ventaja del azar? | En parte. La cobertura pertinente la invierte, pero el orden de búsqueda también limita | Parcialmente respaldada |
| ¿Importa más la riqueza que la cantidad? | Repetir no basta y ambas interactúan. La primacía de la riqueza no alcanza el criterio | No respaldada según el criterio 3 |
| ¿Persisten límites representacionales con información suficiente? | Sí, en el caso de la paridad | Respaldada en este entorno |

## 5. Límites

- **Parte del efecto es esperable por construcción:** vivir ramas útiles en el ámbito sube su prioridad. Lo empírico es la magnitud y lo que se pierde.
- **El evaluador eligió las experiencias pertinentes.** No se mide si Prometheus sabría buscarlas.
- Δ refleja sobre todo cambios de la asociativa, porque el azar usa la misma frontera y los mismos sorteos.
- Solo *síntesis* une fragmentos nunca vividos juntos. *Conocida* pasa a ser un recuerdo en el ámbito.
- Mundos pequeños, de densidad 2 y con leyes deterministas. No informa sobre ruido ni fronteras grandes.
- La paridad es un único cifrado. No representa todos los límites representacionales.

## 6. Reproducción

Desde la raíz del repositorio:

```powershell
py -3.12 experiments/reconstruction/sufficiency/pilot.py --reservas --check
```

Repite las reservas y las compara con `results.json` sin sobrescribirlo.  `--reservas` sin `--check` se niega a medir si el archivo ya existe. Tras la medición pasaron las 505 pruebas.
