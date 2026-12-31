# Diferenciación relacional · resultados

**La hipótesis no queda respaldada.** Exigía D1, D2, D3, D4 y D11, y fallan los cinco. También fallan D8, que se exigía para hablar de recursión, y D6, que se exigía para hablar de aprendizaje acumulativo.

**Sí hay un efecto parcial.** El motor forma relaciones sin nombres a partir de las consecuencias y las aplica en dominios nuevos: 36 aciertos de 64, frente a 11 de la referencia y 15 con una historia sin ley común. No alcanza el nivel exigido (48 de 64) y en los contracasos observados prevalece la respuesta reciente.

**Rendimiento en la vida completa.** 547 tareas de 640 en ambos motores, los mismos recuentos en todas las tareas y un 18,9 % más de trabajo.

Ejecución primaria del 31-12-2026 con las semillas 220–227, según [PROTOCOL.md](PROTOCOL.md), congelado en `4ea6bd9`. La huella del motor coincide con la congelada. No se ajustó nada después. Codex reprodujo las 16 vidas y 80 sondas con --check. Coincidieron todos los datos deterministas. La suite completa pasó 569 pruebas con py -3.12 -m pytest -q tests experiments.

## Criterios

Se cumplen 11 de 28: 4 de 19 en la sonda y 7 de 9 en la vida. «Ref.» es `212aeff`. «Local» es el mismo motor con las mismas escenas y sin ley común.

| Criterio | Obtenido | Se cumple |
|---|---|---|
| D1 Constitución | `estricta` 0,563 (se exigía 0,75). +0,375 sobre el vacío y +0,328 sobre local, ambos suficientes | **No** |
| D2 Renombrado | `renombrada` 0,578. +0,422 sobre ref., suficiente. Mismo papel en 0,813 de las parejas (se exigía 0,90) | **No** |
| D3 Transformación | 0 de 32, igual que ref. | **No** |
| D4 Contexto | 0 de 32, igual que ref. | **No** |
| D5 Variación | 0,500 (se exigía 0,60). +0,281 sobre ref., suficiente | **No** |
| D6 Residuo | `identica` 14 de 16. `excepcion` 2 de 16. Ambas igual que ref. | **No** |
| D7 Desconocimiento | Ventaja 0,155 mayor en `estricta` que en `desconocida`. Ref., 0. Ninguna reconocida | Sí |
| D8 Recursión próxima | `encadenada` 0,979 y +0,563 sobre ref. Uso superior en 7 de 8 semillas. Solo +0,083 sobre local (se exigía +0,15) | **No** |
| D9 Recursión lejana | 15 de 64, igual que ref. | **No** |
| D10 Permanencia | 0,750, +0,547 sobre ref. | Sí, **justo en el límite** |
| D11 Revisión | 0,484 tras el cambio y 0,203 tras el retorno (se exigía 0,60) | **No** |
| D12 Orden | `permutada` 0,844. Difiere en +0,281 de `relacional` (máximo 0,10) | **No** |
| D13 Coste | Trabajo 1,480 (máximo 1,25). SQLite 1,028 | **No** |
| D14 Traza | 0 fallos | Sí |
| W1, W2 `valores` | 9 de 64 y 0 de 32, igual que ref. | **No**, previsto |
| N1, N2 `nombres` | 11 de 64 y 0 de 32, igual que ref. | **No** |
| D15 Integridad | 0 violaciones, 0 entradas distintas | Sí |
| V1 Conservación | Diferencia 0 en total, en cada fase y en el diálogo | Sí |
| V2 Precisión | Diferencia 0 | Sí |
| V3 Transferencia | Diferencia 0 en `autonoma_B` y `autonoma_C` | Sí |
| V4 Coste por tarea resuelta | Trabajo 1,189 (máximo 1,10). SQLite 1,063. Base 0,938 | **No** |
| V5 Excepciones | 5 de 56 en ambos | **No** |
| V6 Vetos erróneos | 4 en ambos | Sí |
| V7 Capacidades | Las ocho, en 8 de 8 | Sí |
| V8 Integridad | 0 violaciones | Sí |
| V9 Alcance | Sin cambios en constantes, sueño ni tablas | Sí |

## Las seis preguntas

1. **¿Diferencia antes de tener significado? Sí, por diseño.** La comparación se guarda antes del resultado y la auditoría no halló fallos. Pero percibir no bastó: con las mismas escenas y sin ley común se formaron **0** relaciones en las fuentes, frente a **24** con ella.
2. **¿Adquiere significado contextual? En parte.** Acierta en dominios nuevos más que la historia local, lo que respalda una contribución de la experiencia con consecuencias compartidas. Cuando dos casos se distinguen únicamente por el contexto o por la transformación, repite siempre el anterior: 0 de 64.
3. **¿Equivalencia bajo renombrado completo? Sí cuando usa una relación, no en conjunto.** En las 29 parejas en que la usa en ambos casos, elige el mismo papel las 29 veces. De las 12 discrepancias, 11 están donde no la usa en ninguno y decide entre empates.
4. **¿Discrimina regularidad, variación, excepción y desconocimiento? No de forma completa.**
   - **Variación:** 16 de 32, frente a 7.
   - **Excepción:** no la distingue. Aplica la regla en 7 de las 16 y falla las siete.
   - **Desconocimiento:** no afirma nada en la historia principal. En `permutada` sí aplicó una relación en 12 de 32 casos sin respuesta. Además, suele declararlo `indifferent` («nada importa») y no `unknown`.
5. **¿Opera recursivamente sobre lo estabilizado? Se observa, pero no se demuestra que haga falta.** Hubo 26 usos de una relación condicionada por otra, los 26 correctos. En las preguntas, los 19 están en una sola de las cuatro situaciones. La historia local acierta 22 de 24 en ella casi sin ese nivel.
6. **¿Reduce el recorrido conservando la discriminación? No.** Hay menos errores al vivir (945 frente a 1097), pero un 43 % más de trabajo en ese mismo curso, y las excepciones empeoran en dos momentos.

## Aciertos

Familia `cambios`, preguntas sobre copias desechables. El azar entre cinco acciones daría unas 13 de 64.

**`estricta`, sobre 64:**

| Momento | Ref. | Relacional | Local | Permutada |
|---|---:|---:|---:|---:|
| `vacio` | 12 | 12 | 12 | 12 |
| `medio` | 17 | 33 | 17 | 37 |
| `constitucion` | 11 | 36 | 15 | 54 |
| `encadenamiento` | 28 | 50 | 42 | – |
| `composicion` | 30 | 57 | 46 | – |
| `interferencia` | 13 | 48 | – | – |
| `cambio` | 11 | 31 | – | – |
| `retorno` | 13 | **13** | – | – |

La columna «Ref.» es la de la historia relacional. En `medio`, la de `permutada` es 15.

- **Local sube desde `encadenamiento`** porque esas lecciones ya siguen la ley común. Por eso deja de ser un control sin relación, y D8 no la supera.
- **D10 no mide solo permanencia.** Entre `constitucion` e `interferencia` hubo dos segmentos más de aprendizaje. Desde `composicion` se pierden 9 aciertos.

**Conservación de lo conocido, sobre 16:**

| Momento | `identica`, ref. → actual | `excepcion`, ref. → actual |
|---|---:|---:|
| `constitucion` | 14 → 14 | 2 → 2 |
| `composicion` | 4 → 9 | 0 → 2 |
| `interferencia` | 5 → 9 | **5 → 1** |
| `retorno` | 4 → 2 | 3 → 3 |
| `constitucion`, `permutada` | 4 → 6 | **4 → 0** |

D6 solo mira la primera fila. Las dos pérdidas marcadas quedan fuera de los criterios, pero van contra la hipótesis: generalizar borró excepciones que la referencia conservaba.

## Recorrido y trabajo

Errores antes de acertar, durante el curso:

| Segmento | Ref. | Actual |
|---|---:|---:|
| Fuentes, relacional | 371 | 275 |
| Fuentes, permutada | 362 | 277 |
| Fuentes, local | 335 | 347 |
| Encadenamiento, relacional | 252 | 173 |
| Composición | 221 | 221 |
| Cambio | 152 | 150 |
| Retorno | 101 | **126** |

Trabajo lógico, curso y preguntas:

| Medida | Ref. | Actual | Razón |
|---|---:|---:|---:|
| `cambios` relacional | 4 390 184 | 5 984 127 | 1,36 |
| `cambios` permutada | 1 095 479 | 1 463 625 | 1,34 |
| `cambios` local | 2 816 016 | 4 421 149 | 1,57 |
| `valores` | 1 043 343 | 1 800 368 | 1,73 |
| `nombres` | 1 134 484 | 1 839 621 | 1,62 |
| **Todas las sondas** | 10 479 506 | 15 508 890 | **1,48** |
| **Vida** | 4 474 827 | 5 319 793 | **1,19** |

- **Cuesta más donde menos sirve.** En `valores` y `nombres` se pregunta por relaciones que casi nunca existen: se formó 1 en total.
- **Presupuesto:** ninguna tarea se cortó. El máximo fue 21 184 de 40 000 en la sonda y 17 686 en la vida.

## Efectividad

| Usos con peso en la acción elegida | Relacional | Permutada | Local |
|---|---:|---:|---:|
| Total | 611 | 287 | 132 |
| Correctos | 505 (83 %) | 248 (86 %) | 120 (91 %) |
| `recognized`, correctos | 361 de 401 | 238 de 254 | 98 de 103 |
| `approximate`, correctos | 143 de 209 | 10 de 33 | 22 de 29 |
| `exception`, correctos | 1 de 1 | – | – |

- **En `constitucion`, si la usa, acierta:** 30 de 30 en `estricta`. Frente a la referencia hay 25 aciertos nuevos y ninguno perdido.
- **Donde estorba:** al vivir el cambio de ley, 4 aciertos de 23 usos. En excepciones, 0 de 31 usos entre `constitucion`, `composicion` e `interferencia`.
- **Aproximar es poco fiable,** sobre todo en `permutada`.
- **En la vida,** la vía por papeles se consultó 60 veces más y no cambió ningún recuento. `results.json` no guarda allí las relaciones formadas.

## Dónde se interrumpe

Lo marcado como *inferencia* sale de leer el código. No se ejecutó ningún motor para comprobarlo.

| Eslabón | Estado |
|---|---|
| Percibir la diferencia | Funciona en lo auditado |
| Olvidar el nombre | Funciona, con la pérdida de rasgos descrita abajo |
| Formar la relación | **Incompleto**, y depende del orden |
| Usarla frente a un acierto propio reciente | **Se interrumpe en los contracasos examinados** |
| Reconocer la excepción | **Se interrumpe** |
| Revisar | **Se apaga** y no se recupera |

### 1. Uso: la relación existe y no decide (D3, D4)

- **Hecho.** En las 192 preguntas de contraste mínimo de la historia relacional el motor repitió la respuesta del caso recién vivido. Lo mismo en las 64 de `permutada`, que en `estricta` acierta 54 de 64. Falta de aprendizaje no lo explica.
- **Hecho.** En 48 de las 128 preguntas de `constitucion` e `interferencia` hablaba la relación del papel correcto, en situaciones donde `estricta` la usó 48 de 48 veces. Aquí se usó **0**. La predicción final de esa acción no pasó de 0,5.
- ***Inferencia.*** Un único acierto en ese mismo estado visible podría bastar para dar la pregunta por resuelta (`settled`, `integration.py:772`), y entonces se descarta lo relacional. La duda que debía impedirlo (`doubtful`, `integration.py:687`) solo examina el respaldo que `firm` considera seguro, y no la lectura `stable`. `results.json` no guarda `settled` ni `doubtful`.

### 2. Adquisición: media relación (D1, D2, D5)

- **Hecho.** En `constitucion` acierta 27 de 32 cuando debe volver la primera apertura y solo 9 de 32 cuando debe volver la segunda. De los 28 fallos, 25 eligen una acción que no estaba en la escena: hay empate en 0,5 y decide el orden.
- **Hecho.** Entre `medio` y `constitucion` la segunda apertura **baja** de 19 a 9 y la primera sube de 14 a 27. En `permutada` la segunda termina en 31 de 32.
- ***Inferencia.*** Las dos excepciones de las fuentes ocupan justo las situaciones donde debía volver la segunda. En `relacional` llegan al final, y en `permutada` al principio. La vista relacional no ve el rasgo que las marca, así que las cuenta como fallos de la regla. Encaja con D12, pero el orden cambia más cosas y no está aislado.

### 3. Excepción: la diferencia que explica el fallo se pierde (D6)

El rasgo de la excepción no cambia dentro de la escena. La lectura relacional solo conserva **que** algo sigue igual. El nombre queda en la traza, pero no llega a la decisión. Estado `exception`: 1 uso en todas las sondas.

### 4. Revisión: silencio en vez de recuperación (D11)

- **Hecho.** Tras el retorno, 58 de 64 respuestas se dan sin que hable ninguna relación, y el resultado es el de la referencia. Siguen guardadas las mismas 44 relaciones que tras el cambio: no se borraron.
- ***Inferencia.*** Perdieron la confianza al mezclarse evidencia de ambas leyes, y dos dominios no bastaron para restaurarla. [IMPLEMENTATION.md](IMPLEMENTATION.md) ya preveía un tramo mudo.

### 5. Alcance (D9)

Ningún uso relacional en `compuesta` y respuestas idénticas a la referencia. La pieza anterior queda fuera de las tres transiciones. Estaba previsto.

## Información, representación o uso

| Causa | Qué afecta | Por qué |
|---|---|---|
| **Falta información** | Solo `desconocida` | No tiene respuesta. En `cambios`, el aprendiz de control demuestra que la información de las demás preguntas basta |
| **Límite de representación** | W1, W2, N1, N2, D6 y D9 | Se olvidan el valor y el nombre de lo que no cambia, y lo que ocurrió hace más de tres pasos |
| **Límite de adquisición** | D1, D2, D5 y D12 | La diferencia está representada, pero no se estabiliza para los dos papeles, o se contamina con excepciones |
| **Límite de uso** | D3 y D4 | Hay relación aplicable y se descarta |
| **Límite de revisión** | D11 | La relación sigue guardada, pero no vuelve a hablar |

Arreglar solo el uso no garantiza D3 ni D4: dependen también de que exista la relación, y en `constitucion` está a medias.

## Programado, adquirido y emergente

| | Qué |
|---|---|
| **Programado** | Comparar igual o distinto y repetirlo sobre el resultado, alcance de tres, papel por orden de aparición, olvidar el nombre, los cinco estados, prioridad de lo propio, y que una relación pueda ser condición de otra |
| **Adquirido por experiencia** | Qué transformación importa, para qué papel, a qué profundidad y con qué respaldo. Lo separa el contraste entre 24 relaciones y 0 |
| **Emergente** | Nada demostrado. El uso de relaciones sobre relaciones apareció sin que se indicara cuál, pero el mecanismo lo prevé y no se probó que fuera necesario |

Lo obtenido es una **regla condicional sin nombres, útil cuando nada propio compite con ella**. No es una categoría en el sentido de la hipótesis: no resiste los contraejemplos mínimos, no separa sus excepciones y no se recupera tras una revisión.

## Límites

- **Ocho semillas y mundos sintéticos sin ruido.** No alcanzar un margen no demuestra ausencia de efecto.
- **`cambios` se eligió a favor del diseño.** En las otras dos familias el efecto es nulo.
- **D7 pasa sobre todo por silencio.** La ventaja en `desconocida` es exactamente 0 en la historia principal. En `permutada` es positiva en 20 de 32.
- **Uso no es causa,** y no hay ablaciones ni corrección por multiplicidad.
- **D14 audita la percepción,** no el significado.
- **`habla` no indica si la relación favorece o desaconseja.** Por eso arriba solo se cuentan los 48 casos en que la situación gemela permite saberlo.
- **El diagnóstico es posterior a los resultados** y no forma parte del protocolo.

## Reproducción

Desde la raíz del repositorio, con historial completo:

```
py -3.12 experiments/differentiation/pilot.py --reservas          # lo ejecutado aquí, una vez, en 4ea6bd9. Exige que no exista results.json
py -3.12 experiments/differentiation/pilot.py --reservas --check  # réplica, sin escribir
```

| Pieza | SHA-256 |
|---|---|
| Motor actual | `4a1dd420940466f6bbcf9d9a7df88838b7866709fc611ce7a3c1e9ebc26fd37a` |
| Referencia `212aeff` | `24289bd35070c01d3c75face053eff89b83c90c60dd7f121e503e8b8e3d53fde` |
| `pilot.py` | `4daed3ec0704c744f5fc93020f321a8fce90cf5a35477695f4b77b6dec443d1c` |
| `PROTOCOL.md` | `350faf4050dcd46e542a5a110a7e7275663102237b4478293f10d4c6d7001a42` |
| `results.json` | `5fd7a9e14b53a833dee06dfb01c3ebb23ac3f138f035f1d06dea612dbdfb87d6` |

La última huella identifica este archivo, no una repetición: incluye tiempos de reloj, que `--check` ignora.

Los criterios están en `criterios`, las tasas en `resumen` y cada respuesta en `sondas`. Para clasificar las preguntas por situación se reconstruyeron las escenas en memoria con la clase `Probe` del piloto, **sin ejecutar ningún motor**.
