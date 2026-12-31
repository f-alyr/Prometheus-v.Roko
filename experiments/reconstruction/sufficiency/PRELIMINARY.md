# Fase A · Depuración

**En la semilla 105, adquirir relaciones pertinentes invierte la ventaja del azar, pero a costa de la meta habitual.** Es un ensayo con una sola semilla, no evidencia. Las reservas 130–137 no se han ejecutado y no existe `results.json`.

[Protocolo](PROTOCOL.md) · [Código](pilot.py) · [Pruebas](test_sufficiency.py) · [Datos de 105](ensayo_105.json)

## 1. Resultados en 105

Proporción resuelta con 8 expansiones, 45 problemas principales por corpus. El azar resuelve 54,7 % en todos los corpus con la misma frontera.

| Corpus | Asociativa | Δ | Δ neta | Síntesis | Habitual | Puesto |
|---|---:|---:|---:|---:|---:|---:|
| `base` | 42,2 % | −0,125 | −0,035 | 40,0 % | 100 % | 4,16 |
| `repetida_5` (A1) | 40,0 % | −0,147 | −0,052 | 40,0 % | 100 % | 4,27 |
| `repetida_40` (A2) | 35,6 % | −0,192 | −0,085 | 20,0 % | 100 % | 4,51 |
| `relevante_5` (A3) | 53,3 % | −0,014 | +0,048 | 53,3 % | 100 % | 3,62 |
| `relevante_40` (A4) | **91,1 %** | **+0,364** | +0,081 | 93,3 % | **0 %** | 2,07 |
| `ajena_40` | 44,4 % | −0,103 | −0,019 | 13,3 % | 100 % | 3,29 |
| `reiterada_40` | 62,2 % | +0,075 | −0,002 | 60,0 % | 53,3 % | 2,76 |
| `condicionada_40` | 84,4 % | +0,297 | **+0,148** | 100 % | 46,7 % | 1,64 |
| `irrelevante_40` | 24,4 % | −0,303 | −0,169 | 0 % | 100 % | 5,69 |
| `ambigua_40` | 44,4 % | −0,103 | −0,019 | 20,0 % | 100 % | 4,24 |
| `ausente_40` | 68,9 % | +0,142 | −0,085 | 60,0 % | 0 % | 2,07 |
| `paridad_40` | 66,7 % | +0,119 | −0,102 | 60,0 % | 0 % | 2,07 |

«Habitual» es el tipo *suficiente*. El resto de corpus está en el JSON.

- **Curva no gradual.** Con 5, 10 y 20 experiencias relevantes, Δ queda en −0,014, −0,058 y −0,058. El salto llega con 40, aunque el puesto mejora de forma continua (3,62, 3,29, 3,02 y 2,07).
- **Más información irrelevante perjudica.** Es el peor corpus.
- **Se desplaza un hábito.** Con A4, *suficiente* cae de 100 % a 0 % con 8 expansiones. El orden no conoce la meta y todas compiten por el mismo presupuesto.
- **Mezclar azar casi nunca compensa.** Repartir el presupuesto resta entre 1 y 39 puntos a la asociativa. La excepción es `irrelevante_40`, donde suma 6.
- **Con 16 expansiones, la asociativa y el azar resuelven todo lo alcanzable.** La mixta no, porque reparte el presupuesto en dos recorridos. El límite está en el orden, no en el contraste.
- **Coste por solución, con adquisición:** `base` 15 746 y A4 46 587. La información extra no se amortiza con seis problemas por mundo.
- **Predicción de resultados:** 51,7 % en `base`, 67,5 % en A2 y 88,3 % en A4.
- **Transferencia:** el dominio previo no cambia nada, como se esperaba.

## 2. Criterios en 105

Con una semilla, la regla de 7 de 8 no se puede juzgar. El error por semilla se estimó con los 15 mundos de 105.

| Criterio | Diferencia | Error por semilla | ¿Alcanza el margen? |
|---|---:|---:|---|
| 0. Ventaja del azar | 0,125 | — | Sí |
| 1. La información la reduce | +0,489 | 0,064 | Sí |
| 2. La elimina | +0,364 | — | Sí |
| 3. Riqueza más que cantidad | +0,178 | 0,079 | Sí |
| 4. Repetir no basta | −0,044 | — | Sí |
| 5. No es solo frecuencia | +0,467 | 0,054 | Sí |
| 6. Información independiente | +0,289 | 0,064 | Sí |
| 7. Límite representacional | +0,244 y −0,022 | 0,039 | Sí |
| 8. Insuficiencia persistente | +0,089 | — | **No** |
| 9. Ganancia neta | +0,117 | 0,048 | Sí |
| Control del instrumento | — | — | Sí |

Efectos: riqueza +0,344, cantidad +0,167, interacción +0,422. La cantidad solo ayuda cuando hay riqueza, así que los efectos principales deben leerse junto con la interacción.

## 3. Cambios durante la depuración

Todos con 105 y antes de congelar.

1. **Métrica neta y criterio 9**, añadidos al ver que *suficiente* caía a cero. Sin ellos, A4 habría parecido una mejora limpia.
2. **`paridad_0` y la segunda mitad del criterio 7.** Cifrar el ámbito también borra el contexto engañoso de la base, así que hacía falta una referencia propia.
3. **Réplicas de 8 a 5**, para que las reservas ronden los 60 s. Con 8, la diferencia del criterio 8 era 0,125 y lo cumplía. Con 5 es 0,089. **El margen de 0,10 no se ha tocado.**

## 4. Decisiones para Codex

- **Criterio 8.** Solo mira las metas principales. Si se incluyera la habitual, la brecha sería mucho mayor, pero ese cambio se propondría después de ver el dato. Recomiendo dejarlo como está.
- **Paridad.** Iguala el puesto de A4 (2,07) y resuelve menos. La pérdida no está en elegir la primera rama. La causa no se ha aislado.
- **Réplicas.** Volver a 8 reduce el error por semilla cerca de un 20 % y llevaría la medición a unos 100 s.

## 5. Verificación

- **Pruebas:** 16 nuevas aprobadas en 1,5 s. La suite previa no se repitió, por encargo.
- **Reproducción:** `--ensayo --check` coincide, sin comparar tiempos ni bytes.
- **Tiempo:** 7,6 s por semilla con 4 procesos.
- El error por semilla se calculó aparte y no está en el JSON.

```powershell
py -3.12 -m pytest -q experiments/reconstruction
py -3.12 experiments/reconstruction/sufficiency/pilot.py --ensayo --check
```

Tras congelar, y solo con orden de Codex: `--reservas` mide y se niega a sobrescribir. `--check` repite y compara.
