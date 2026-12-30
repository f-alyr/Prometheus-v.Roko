# Auditoría: para qué apareció el sueño y qué le queda por hacer

Lectura de código, documentos y resultados guardados. No se ejecutó ninguna versión ni se consultó Git: que `bd413e2` contiene el primer `def sleep` es un dato recibido (`git log -G`), coherente con su ausencia en `41824e9`. `P/` es el paquete del prototipo ZIP. **[E]** evidencia en archivos. **[I]** interpretación.

**Conclusión.** El sueño nació como inducción por lotes: convertir episodios sin vocabulario previo en un modelo que la consulta pudiera leer con presupuesto pequeño. Su mejora inicial (0 → 100/100) demuestra que *inducir* sirve. No demuestra que sirva hacerlo *dormido*, porque la vigilia de control no podía inducir. Cuando los pilotos dieron a la vigilia contraste y prefijación, el sueño dejó de aportar capacidad medible y encareció el proceso.

## 1. Consolidación antes del nombre

| Versión | Mecanismo | Relación con el sueño |
|---|---|---|
| Prototipo | `P/operators/concept_cooler.py:55`: elige hasta 3 regiones por resonancia, debilita periferia y protege núcleo y puentes. Se llama con cada lote (`P/pipeline/engine.py:233`) | Consolidación **local, selectiva y en línea**. No usa la palabra ni resultados observados |
| `41824e9` | `memory/language.py:114` (`retire`): olvido explícito de observaciones aisladas. `LANGUAGE.md:70` lo titula «Consolidación y olvido» | Es poda del índice, no inducción |
| `41824e9` | `memory/language.py:213` (`infer`): composición de dos pasos **durante la consulta** | Hace despierto parte de lo que luego hará el sueño |
| `bd413e2` | `memory/discovery.py:261` (`build`): mapa a demanda, reutilizado hasta que cambia la evidencia | Mismo ciclo de invalidar y reconstruir, sin fase separada |
| `bd413e2` | `associative.py:209` (`sleep`) | Primera fase con ese nombre |

- **[E]** Las pruebas del enfriador (`P/tests/test_concept_cooler.py`) verifican límites y protección del núcleo. No miden si mejora respuestas.
- **[I]** El prototipo ya respondía a «dónde intervenir». El primer `sleep` lo perdió: recorre toda la memoria del contexto. No consta que uno derive del otro.

## 2. Qué problema motivó el sueño

- **[E]** `bd413e2` abandona las reglas lingüísticas («No legacy parser or domain rules», `associative.py:1`). Sin gramática programada, los marcos y relaciones deben salir de comparar muchos ejemplos.
- **[E]** `sleep` lee todos los episodios, induce marcos, aristas, composiciones y uniones, y guarda un modelo (l. 209–250). Dispone de 50 000 unidades. `ask` dispone de 512 (l. 266) y solo lee.
- **[E]** Toda escritura borra el modelo (l. 181). Sin él, `ask` solo devuelve memoria literal (l. 281–285).
- **[I]** El problema era de **coste y disponibilidad**: separar una inducción global cara de una consulta barata y sin efectos. No era interferencia, olvido ni compresión. Ningún documento revisado declara el motivo de forma expresa.

## 3. Qué evidencia hay de que mejoró

| Fuente | Resultado | Qué permite afirmar |
|---|---|---|
| `2fd0924/VERSION_08.md`, protocolo de `bd413e2` | Vigilia 0/100, sueño 100/100, destinos permutados 0/100, transferencia apagada 0/100 | La estructura inducida causa el acierto en esa topología sintética |
| Mismo archivo | «sin probar que el sueño sea mejor que la misma inducción en línea» | El propio autor señala la confusión entre inducir y dormir |
| `41824e9/LANGUAGE.md` | Composición en consulta 32/32, sin sueño | Componer no exigía dormir, aunque allí la gramática estaba programada. No es comparable directamente |
| `2fd0924/README.md` | Orden de exploración: 10/20 → 20/20 con continuaciones conectadas, 10/20 desconectadas | El índice de secuencias orienta la búsqueda. No aumentó la precisión general |
| `00c1915/README.md`, `regulator.py:54` | La preferencia entre dormir y aplazar cambia con el ritmo de datos | Aprende **cuándo**. El crédito mide espera y agrupación, no calidad de lo consolidado |

**[I]** Mejoró por tres causas que nunca se separaron: acceso a inducción, presupuesto cien veces mayor y persistencia del resultado.

## 4. Qué funciones absorbieron otros mecanismos

Referencias a `experiments/recurrence/pilot.py`, congelación `3496394`, resultados `1dd3677`.

| Función del sueño | Quién la cubre ahora | Evidencia |
|---|---|---|
| Dejar un resultado reutilizable y abaratar la consulta | **Prefijación** (`shape`, l. 311, llamada al acertar en `observe`, l. 271) | Coste 0,32 y 0,33 veces el control en familia y retorno, sin perder tareas |
| Extraer condiciones y excepciones | **Generalización por contraste**, despierta (`guess`, l. 221) | Tarea familia: 65,9 % estable, 90,8 % control sin sueño |
| Transferir forma sin nombres | **Roles** (`describe`, l. 115) | 81,3 % inicial frente a 70,5 % sin roles. Solo repeticiones, con numeración programada |
| Reducir lo que se compara | **Modulación** por latencia (`latent`, l. 262), reversible y sin borrar | Coste 0,82 y 0,86 veces el control |

Lo que añadió el sueño en ese piloto **[E]**:

- Completa con sueño frente a sin sueño: −0,4 puntos en familia y −0,1 en retorno, con 4,94 y 3,58 veces el coste.
- Sueño solo frente al control: +0,7 y +0,1 puntos, con 1,67 y 1,19 veces el coste. No alcanza los 3 puntos exigidos.
- Dormir selectivamente costó 0,61 y 0,64 veces dormir siempre. Elegir cuándo ayuda, pero no basta.
- Archivo sin reducción (B: 1,003 y 1,007). Lo sustituido se conserva inactivo.

**Alcance.** La absorción se observó en pilotos aislados. En el núcleo actual, marcos, composiciones y esquemas **siguen dependiendo** de `_consolidate` (`associative.py:279`), y sin modelo `ask` solo recupera lo literal (l. 401). No se puede retirar el sueño del núcleo a partir de estos datos.

## 5. Necesidades pendientes

1. **Reorganización local.** El núcleo reconstruye todo tras cada escritura. El piloto recorre todos los grupos con experiencia nueva, aunque nada fallara (`observe` marca `dirty` siempre, l. 286; límite reconocido en `PROTOCOL.md`).
2. **Adaptación tras un cambio.** En las 16 tareas posteriores a la inversión, la completa quedó en 83,5 % frente a 90,6 % del control. No está aislado qué pieza lo causa. Es el hueco más claro donde reorganizar podría aportar.
3. **Revisión con alcance.** En `results/category-pilot.md`, dormir repitió errores ante un cambio oculto, y vetar por contraejemplo perdió también contextos válidos (160 saltos correctos frente a 576).
4. **Integrar objetos dispersos.** La prefijación crea objetos caso a caso. Falta probar si fusionarlos da algo que la vigilia no obtenga.
5. **Compresión real.** Ni aquí ni en `retention` (`569d4e1`) bajaron los bytes. En `retention`, añadir sueño e inhibición juntos bajó además la señal rara (90,2 % → 69,7 %), sin aislar cuál de los dos lo causó.
6. **Crédito causal.** Acertar tras dormir no prueba que dormir ayudara. Falta comparar la misma tarea con y sin intervención.

## 6. Consecuencias para este estudio

**[I]** El control pertinente es `sin_sueno` (vigilia con prefijación), no una vigilia sin inducción. Para atribuir algo al sueño conviene separar:

- **Intervenir**: misma reorganización y mismo presupuesto, ejecutada en línea o diferida.
- **Dónde**: región elegida por atención, al azar o todas.
- **Cuándo**: decisión aprendida, horario fijo o nunca.

Si la versión en línea iguala a la diferida, el mérito es de la reorganización y no del sueño. Si ninguna supera a `sin_sueno` en capacidad o coste, la función histórica del sueño queda cubierta en estas tareas.

## Límites

Mundos sintéticos y pocas semillas. Los costes son contadores lógicos, no energía. Las cifras proceden de los informes citados y no se reprodujeron aquí.
