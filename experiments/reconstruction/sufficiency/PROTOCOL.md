# Protocolo A · Suficiencia informacional

**Congelado por Codex antes de abrir las reservas.** Reservas **130–137** sin ejecutar. Depuración solo con **105**. Motivos en [AUDIT.md](../AUDIT.md) y conceptos en [THEORY.md](../THEORY.md).

## 1. Pregunta

En el mundo donde se observó la ventaja del azar, ¿adquirir relaciones pertinentes la reduce, sin cambiar motor, problemas ni presupuesto?

## 2. Qué se mantiene

- Mundo, leyes, problemas, PLR, recorrido, contraste y vetos de `experiments/plasticity/pilot.py`, **importados sin modificar**. Densidad 2 y relaciones *afín*, *neutra* y *adversa*.
- **Misma frontera.** Todo corpus amplía la misma vida base, que ya contiene todos los enlaces. Se comprueba en cada mundo. La única excepción es `incompleta`.
- **Mismo volumen por punto de decisión.** Las experiencias añadidas siguen ciclos de cinco con inicios `S, h, S, S, p'`. En `irrelevante`, la quinta empieza en la componente desconectada.
- Ningún grupo de `S` rebasa los 64 episodios visibles.

## 3. Corpus

Los problemas se plantean en el ámbito `c0`. La base solo vivió allí la trayectoria dominante.

| Corpus | Añade | Aísla |
|---|---|---|
| `base` | Nada | Situación de plasticidad |
| `repetida` 5, 10, 20, 40 | Copias exactas de la base | Cantidad sin información |
| `relevante` 5, 10, 20, 40 | Enlaces útiles en `c0`, escenas nuevas | Cobertura |
| `ajena` 5, 40 | Los mismos enlaces fuera de `c0` | **Frecuencia** sin cobertura |
| `reiterada` 40 | Cinco episodios relevantes, ocho veces cada uno | Cobertura sin información independiente |
| `condicionada` 40 | Los mismos enlaces, cada uno cuando sus señales lo piden | Información contextual |
| `irrelevante` 40 | Escenas nuevas de distractores, fuera de `c0` | Distractores |
| `ambigua` 40 | Todas las ramas por igual en `c0` | Evidencia sin preferencia |
| `ausente` 40 | `relevante` sin las dos señales de ámbito | Aliasado con pérdida |
| `paridad` 0, 40 | Base y `relevante`, con el ámbito cifrado en la paridad de dos señales | Aliasado **sin** pérdida |
| `incompleta` 40 | `relevante` sin ningún enlace de la fuente `h→q→G` | Contenido |
| `dominio_previo` | Base tras aprender otro dominio rico | Transferencia entre dominios |

| | Riqueza baja | Riqueza alta |
|---|---|---|
| **5 experiencias añadidas** | A1 `repetida_5` | A3 `relevante_5` |
| **40 experiencias añadidas** | A2 `repetida_40` | A4 `relevante_40` |

Los corpus menores de `repetida` y `relevante` están contenidos en los mayores.

## 4. Políticas

| Política | Orden |
|---|---|
| **Asociativa** | Prioridad contextual, λ=1. Es B de plasticidad sin la vigilia previa |
| **Azar** | Uniforme sobre la misma frontera. Media de 8 sorteos, los mismos para todos los corpus |
| Asociativa ampliada | La misma con 16 expansiones. Control secundario |
| Mixta | 4 expansiones asociativas y, si no acepta nada, 4 al azar |
| Vigilia | PLR sin búsqueda. Descriptiva |

Límite principal: **8 expansiones y 8 × 4360 unidades lógicas**. También se informan 4 y 16. Todas pagan calcular `p`. Todas usan el mismo contraste.

Con la misma frontera y los mismos sorteos, P azar apenas puede variar entre corpus. **Los cambios de Δ miden sobre todo a la asociativa.**

## 5. Referencias privilegiadas

Solo las calcula el evaluador, después de que el motor responda.

- **Techo:** existe una ruta conocida y válida según las leyes.
- **Determinable:** todas las leyes compatibles con la evidencia coinciden en que alguna ruta funciona ahora. Conoce la clase de leyes (siempre, nunca o según una señal), no cuál rige. El motor puede superarlo, porque acepta con evidencia no concluyente.

## 6. Evaluación ciega

El motor recibe un identificador, señales, inicio y meta. No recibe tipo de problema, nombre del corpus, leyes ni solución. Responde a todo antes de que se evalúe nada, y consultar no modifica la memoria.

## 7. Métricas

- **Principal:** proporción resuelta en *conocida*, *síntesis* y *cambio con alternativa*, en `c0` y con 8 expansiones. De ella sale Δ.
- **Neta:** la misma, añadiendo *suficiente*, la meta habitual.
- **Secundarias:** tipos, falsas, abstención justificada, puesto de la primera rama correcta, beneficio de mezclar azar, coste de adquisición, de inferencia y total por solución.
- **Predicción:** acierto y Brier sobre ocho escenas inéditas por mundo, en los dos enlaces que dependen de una señal.
- **Corpus:** episodios, distintos, contenido, cobertura, entropías y bytes comprimidos.
- **Transferencia:** las mismas metas en otro ámbito (`c1`) y tras un dominio previo. La segunda se espera nula, porque nada en `p` cruza etiquetas.

## 8. Criterios

Diferencias emparejadas por semilla. «Supera» exige el margen medio y signo positivo en al menos 7 de 8. Salvo indicación, comparan Δ.

| | Criterio | Condición |
|---|---|---|
| 0 | Se reproduce la ventaja del azar | En `base`, azar supera a asociativa en 0,05 |
| 1 | La información la reduce | A4 supera a `base` en 0,10 |
| 2 | La elimina | Δ(A4) supera 0 en 0,05 |
| 3 | Riqueza más que cantidad | Efecto principal de riqueza supera al de cantidad en 0,05 |
| 4 | Repetir no basta | A2 − A1 ≤ 0,03 de media |
| 5 | No es solo frecuencia | A4 supera a `ajena_40` en 0,05 |
| 6 | Cuenta la información independiente | A4 supera a `reiterada_40` en 0,05 |
| 7 | Límite representacional | A4 supera a `paridad_40` en 0,05 **y** `paridad_40` queda a ≤ 0,05 de `ausente_40` |
| 8 | Insuficiencia persistente | El techo supera a la asociativa de A4 en 0,10 |
| 9 | Ganancia neta | Con la métrica neta, A4 supera a `base` en 0,05 |

**Control del instrumento.** Sin vetos atravesados, nada por encima del techo, misma frontera, memoria idéntica, ventana respetada y ninguna síntesis en `incompleta`. Si falla, no se interpreta el resto.

## 9. Lecturas fijadas de antemano

| Resultado | Conclusión |
|---|---|
| Falla 0 | No hay ventaja del azar que explicar |
| 1, 3 y 5 | La cobertura pertinente explica al menos parte de la ventaja |
| 1 sin 5 | Basta con la frecuencia. La hipótesis informacional no queda respaldada |
| 1 sin 9 | Se cambió un hábito por otro. No es ganancia de competencia |
| 7 | La información almacenada no sirve si el operador no puede distinguirla |
| 8 | Queda un límite que más información de este tipo no resolvió |
| Δ(`ambigua`) < 0 | Descriptivo: compatible con un coste propio de la política |

**Cota.** El orden ignora la meta. Si las tres ramas útiles ocuparan siempre los tres primeros puestos, sin distinguir señales, el puesto medio sería 2. Bajar de ahí exige que las señales anuncien la meta, como en `condicionada`.

## 10. Tamaño

5 réplicas × 3 relaciones × 20 corpus × 8 semillas = 2400 memorias. Unos 60 s con 4 procesos, con límite de 360 s.

## 11. Programado y adquirido

| Programado | Adquirido |
|---|---|
| Recorrido, prioridad, umbrales, regla de veto, presupuesto, corpus y cifrado | Enlaces, frecuencias, pertinencia, condiciones de fallo y vetos |

## 12. Límites

- **El efecto de la cobertura es en parte esperable por construcción:** vivir ramas útiles en `c0` sube su `p`. Lo empírico es la magnitud, si alcanza al azar, cuánta evidencia necesita y qué se pierde.
- El evaluador elige qué experiencias son pertinentes. **No se mide si Prometheus sabría buscarlas.**
- `conocida` pasa a ser un recuerdo en `c0`. Solo *síntesis* une fragmentos nunca vividos juntos.
- Las leyes son deterministas. La evidencia contradictoria solo aparece como preferencia ambigua o por aliasado, no como ruido.
- Con densidad 2, 16 expansiones agotan la frontera. No informa sobre mundos grandes.
