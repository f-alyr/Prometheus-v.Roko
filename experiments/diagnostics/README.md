# Diagnóstico de la integración · resultados

Se repitieron con observadores las 16 vidas publicadas (semillas 160–167). Todas son idénticas a las originales. El motor no se ha tocado. Hipótesis y definiciones, en [METHOD.md](METHOD.md). Antecedentes, en [HISTORY.md](HISTORY.md).

| Problema | Dónde se pierde la respuesta correcta |
|---|---|
| 1. Retención | La ventana de 64 pasos vacía el primer dominio en cuanto termina B. Quedan 105 objetos y 64 tareas resueltas de A, pero ninguno puede responder cuando A vuelve |
| 2. Variación | En 394/502 hay contraste disponible. En un diagnóstico separado, 347/502 no superan el umbral inicial y 40/502 no presentan diversidad de resultados |
| 2. Excepción | En 45 de 52 casos la operación frecuente no tiene ningún fallo visible, así que el motor no busca condiciones |
| 3. Representación | La etiqueta reúne seis causas. El 69 % presenta tasas mixtas y en el 15 % hay evidencia guardada fuera de la lectura de contraste |
| 4. Rutas, errores | La reflexión proponía la acción correcta en los 14 errores propios del integrado. Otra lectura la superó |
| 4. Rutas, coste | El 90 % del sobrecoste corresponde a la capa integrada. El 22,2 % se produce en reintentos. Son desgloses que se solapan |

Las cifras son del integrado salvo indicación.

## 1. Pérdida tras la interferencia

**La ventana de 64 explica la expulsión de los pasos de A.**

| Tabla | Filas de A borradas | Por antigüedad | Por repetición |
|---|---:|---:|---:|
| `m13_step` | 2803 | 2803 | 0 |
| `m10_episode` | 2804 | 2387 | 417 |
| `m12_transition` | 2803 | 2803 | 0 |

- La regla que protege lo raro no actuó nunca sobre A en `m13_step`: sus estados casi no se repiten.
- El límite de objetos no intervino. Hay 39 por vida, de 64 posibles.
- **A se expulsa sobre todo a sí mismo.** El 83 % de los éxitos de A se borra durante sus propias fases. B elimina el resto.
- Los rechazos también ocupan plaza: el 35 % de la ventana al terminar A, y el 56 % en el estable.

**Qué queda de A.** Suma de ocho vidas, con 7 condiciones normales por vida:

| Al empezar | Con éxito guardado | Dominadas antes | Objetos de A | Objetos utilizables | Tareas de A resueltas y guardadas |
|---|---:|---:|---:|---:|---:|
| `ensena_B` | 56 de 56 | 38 | 105 | 48 | 264 |
| `ensena_C` | **0** | 38 | 105 | **0** | 264 |
| `retencion_A` | **0** | 38 | 105 | **0** | 64 |

El cero se repite en las ocho semillas y en los dos motores. Entre el último paso de A y su vuelta pasan unos 237 episodios por vida, 3,7 ventanas.

- **Disponible sin acceso.** Los objetos conservan condiciones, aciertos y fallos, pero `_judge` solo cuenta resultados cuyo episodio siga en `m13_step` (`integration.py:363`). Las tareas guardan la secuencia completa, pero al decidir solo se lee la tarea abierta (`integration.py:249`).
- **¿Llegó a saberse?** En parte. Al volver A hay 63 primeros reencuentros con una condición. En 37 la conducta previa era correcta dos veces seguidas: solo 11 se aciertan de nuevo. Los 26 fallos restantes de ese grupo son compatibles con olvido. En los otros 26 no consta que se dominara.
- **Comparación interna.** En `retorno_A`, los pasos comunes dominados y aún guardados se aciertan 31 de 32 veces. En `retencion_A`, ya sin evidencia, 11 de 34.
- **La inversión borra la variación original.** Al empezar `retorno_A` no queda evidencia de ninguna de las 16 condiciones de variación reencontradas. Solo 4 se habían dominado.

La etiqueta `olvidada` exagera el olvido: indica que hubo algún éxito, no que se supiera.

## 2. Variaciones y excepciones

### Variación, 502 primeros intentos

| Elección | Estable | Integrado |
|---|---:|---:|
| Variante correcta | 148 | 193 |
| Otra variante | 93 | 189 |
| Acción que no es variante | 268 | 120 |

El 38,4 % global incluye 120 elecciones ajenas a las dos variantes. Condicionado a elegir una de ellas, acierta **193/382 (50,5 %)**. No muestra discriminación fiable. No se ejecutó una política aleatoria. El estable acierta el 61,4 % de las suyas, pero solo elige variante en 241 de 509.

| Evidencia legible | Casos | Acierto |
|---|---:|---:|
| Éxito y fracaso informativo | 394 | 44,7 % |
| Solo éxito | 48 | 18,8 % |
| Ningún éxito | 60 | 13,3 % |

La evidencia contrastante se asocia con mayor acierto. El examen de ganancia que sigue usa los 502 casos, no solo los 394 con contraste. Es una lectura del evaluador tras la decisión, sin ofrecer datos al motor.

- **Primer filtro.** En 347 casos la separación no supera el umbral al examinar la región decisiva, o el rasgo no genera una partición. En otros 40 faltan resultados de ambos signos para calcularla. En 115 lo supera. Hay unas 12 filas entre las dos variantes y 8 candidatos. Con esos candidatos, 3 éxitos y 3 fallos perfectamente separados dan 2,169 y se exige 2,197.
- **Apertura y camino.** En 65 de esos 115 el rasgo no entró en el camino. En los otros 50 sí, y también en dos casos que no pasaban el primer filtro aislado.

La región decisiva se abre en 266 casos y su rasgo entra en el camino en 52. Ahí acierta el 71 %, frente al 35 % en el resto. El veto recae sobre la variante correcta en 12 primeros intentos. Se observó un 40 % frente a un 38 % al comparar presencia y ausencia de evidencia de la otra ley.

### Excepción, 52 primeros intentos

| Evidencia de la operación excepcional | Casos | Aciertos |
|---|---:|---:|
| Nunca vista | 14 | 0 |
| Vista y ya borrada | 25 | 0 |
| Guardada, pero tras la otra variante | 7 | 0 |
| Legible | 6 | 2 |

- Se elige la operación frecuente 47 veces. En 45 casos su historial legible solo tiene éxitos: lectura alta y ninguna búsqueda de condiciones.
- **Los dos aciertos son los dos únicos casos con un fallo raro visible.** Solo en ellos entra el rasgo raro en el camino. Con dos casos es un indicio, no una prueba.
- El veto no interviene: no recae en la excepción ni en la frecuente.
- Agrupar por la operación anterior reparte la poca evidencia entre las dos variantes.

## 3. Qué hay dentro de «representación»

| Causa | Errores | De 947 | Qué señala |
|---|---:|---:|---|
| Mezcla de éxitos y fracasos | 655 | 69 % | Representación. 534 son variaciones |
| Rival mejor valorado | 86 | 9 % | Comparación. En 72, la evidencia del rival es de otra condición |
| Sin lectura de la correcta | 62 | 7 % | Acceso |
| Solo fracasos legibles | 56 | 6 % | Acceso. Todos en rutas |
| Correcta vetada | 46 | 5 % | Selección |
| Empate | 42 | 4 % | Selección |

- **Señales.** El rasgo decisivo siempre estaba en la entrada. En ningún caso faltaba la señal.
- **Acceso.** En 143 errores (15 %) el éxito estaba guardado fuera de las filas que se leen al decidir. La restricción de acceso puede bastar para explicar esos casos. Las tasas mixtas también pueden proceder de combinar lecturas parciales. No se identifica causalidad por la tasa sola.
- **«Operación» es veto.** Los 114 errores con esa etiqueta tienen la acción correcta vetada por condición. Resuelve la duda del informe original: es la restricción, no la ejecución.
- **El veto se repite.** Recae sobre la correcta en 202 errores (12 %). De ellos, 101 están en el primer paso y nacen de solo 12 llegadas, en 5 de 8 semillas. En 22 de las 170 tareas fallidas, la última decisión tenía la correcta vetada. El [detalle posterior](DETAIL.md) identifica los rasgos concretos. Los 114 errores operacionales se concentran en 17 llegadas. En 109 se aplicó una referencia y en cinco una señal de ruido. En 103 había evidencia opuesta con ganancia coincidente dentro de 10⁻⁹. El orden del nombre solo resuelve empates exactos.
- **Repetición.** 334 errores (20 %) repiten una acción ya rechazada en esa misma posición de la tarea. En el estable, el 10 %.

En el estable no hay vetos. Sus 131 errores con la correcta mejor valorada vienen del criterio de segundo orden (123) y de la reflexión (8).

## 4. Rutas

### Errores iniciales

| Pareja en la misma posición | Casos |
|---|---:|
| Ambos bien | 226 |
| Solo falla el integrado | 14 |
| Fallan ambos | 16 |
| Solo falla el estable | 0 |

**Los 14 propios del integrado**, entre 1 y 3 por semilla. La reflexión proponía la acción correcta en todos.

| Qué la superó | Casos | Mecanismo |
|---|---:|---|
| Contraste con éxitos de **otro** nodo | 10 | Empata y gana por coste: 1 frente a los 3 de la ruta |
| Lectura por roles, sin filas legibles de esa acción en esa posición | 4 | Supera a la ruta o empata y cuesta menos |

Los diez empates son compatibles con la explicación de HISTORY.md. El paralelismo con la excepción es una hipótesis: **un historial sin fallos no se cuestiona, aunque venga de otra situación**.

**Los 16 compartidos** son del cambio de ley, dos por vida. Uno sigue la ruta antigua. El otro es el nodo `M1` de la cuarta tarea, la única que nadie completa: solo se ha visto una vez adónde lleva ahora, la reflexión exige dos y no propone ruta.

### Coste

| Trabajo | Estable | Integrado | Diferencia |
|---|---:|---:|---:|
| Primer orden | 26 689 | 32 276 | +5 587 |
| Reflexión | 40 200 | 44 070 | +3 870 |
| Segundo orden | 4 286 | 4 795 | +509 |
| Capa: cargar pasos y objetos | – | 33 737 | +33 737 |
| Capa: lectura por roles | – | 31 836 | +31 836 |
| Capa: contraste | – | 10 529 | +10 529 |
| Capa: meta vigente | – | 10 000 | +10 000 |
| Capa: resto y aprendizaje | – | 6 924 | +6 924 |
| **Total** | **71 175** | **174 167** | **+102 992** |

- **Carga y roles son el 64 % del sobrecoste.** Cargar cuesta unas 102 unidades por decisión, sirva o no: la ventana entera más los objetos, incluidos los de A que ya no pueden responder.
- **Desglose por intento.** Los reintentos pasan de 48 a 76 y de 11 684 a 34 520 unidades. Su diferencia de 22 836 representa el 22,2 % del incremento total. Los primeros intentos correctos aportan 69 899 adicionales (67,9 %) y los incorrectos 10 257 (10,0 %). Este desglose incluye trabajo de la capa. No se suma al desglose por etapa.

## Causas por tipo

**P** principal, **s** secundaria.

| Tipo | Retención | Variación | Excepción | Rutas, errores | Rutas, coste |
|---|---|---|---|---|---|
| Técnico | **P** · capacidad fija de 64 | s · filtro de evidencia | s · caducidad | – | s · lectura completa |
| Informacional | **P** · evidencia expulsada | **P** · pocas filas por variante | **P** · 39 de 52 sin evidencia guardada | s · una sola observación tras el cambio | – |
| Representacional | – | **P** · rasgo decisivo sin separar | s · rasgo raro no examinado | **P** · éxito de otro nodo leído como propio | – |
| Operacional | – | s · apertura, repetición | s · repetición | s · desempate por coste del tramo | s · roles consultados sin aportar |
| Arquitectónico | **P** · objetos y tareas dependen de la misma ventana | s · agrupación por operación anterior | s · la misma agrupación | s · lecturas de distinto alcance en una escala | **P** · carga completa en cada decisión |

No se encontró un error de programación que por sí solo explique los cuatro problemas. Los límites de capacidad y el modo de lectura son decisiones de implementación. No permiten deducir una limitación general del MCE. El problema de clasificación está en la etiqueta del evaluador, que reúne acceso, veto y representación.

## Orden propuesto de revisión, sin intervenciones

1. **Alcance de la evidencia.** Revisar los 14 fallos adicionales de rutas y las 17 llegadas con veto operacional. Examinar si la frontera de aplicación que ya consulta `_judge` para objetos también permitiría detectar lecturas de otro nodo. Contrastar señales opuestas antes de tratar una coincidencia como veto. Riesgo de perder respuestas correctas con poca evidencia.
2. **Continuidad de procedencia.** Revisar la caducidad conjunta de `m13_step`, `m13_ref` y objetos antes de considerar ampliar la memoria. Contrastar con la recuperación por contenido y las referencias históricas descritas en [HISTORY.md](HISTORY.md). Un objeto sin apoyo vigente no debería validarse por su sola persistencia.
3. **Variación y excepción.** Examinar por separado la evidencia de la operación anterior y el detalle que la apertura localizada permite recuperar. La aplicación del mismo contraste en la región interior es un candidato. Reducir un umbral global podría reforzar el distractor.
4. **Trabajo de rutas.** Revisar si la selección por contexto y la prefijación existente permiten evitar leer objetos ajenos o recalcular roles. Mantener contabilizados el acceso, la validación y los reintentos. El ahorro es hipotético.

Son posibilidades para una revisión posterior. No se modificó ningún parámetro, operador ni tabla.

## Alternativas no descartadas

| Conclusión | Otra explicación posible | Qué la distinguiría |
|---|---|---|
| La ventana causa la pérdida de A | Con más memoria, la evidencia antigua podría confundir tanto como ayudar | Leer A con su evidencia intacta tras B, C y R |
| El umbral frena la variación | Bajarlo podría admitir el distractor, que coincide el 85 % de las veces | Contar qué otros rasgos superarían un umbral menor |
| Con el rasgo decisivo se acierta más | Son casos con más evidencia, quizá más fáciles | Comparar a igual número de filas |
| El historial sin fallos oculta la excepción | Aun mirándola, faltaría evidencia en 39 de 52 | Excepciones con evidencia legible suficiente |
| El contraste ajeno causa los 10 errores de ruta | Sin él, otra lectura podría ganar igual | Observar esos estados sin éxitos de otro nodo |

## Incertidumbre

- **Es observacional.** Localiza dónde se pierde la respuesta. No demuestra que intervenir ahí la recupere.
- **Son las mismas ocho vidas.** Explica los resultados publicados y no los replica.
- **La cascada es ordenada.** Un error con varias causas cuenta solo en la primera.
- **«Dominada» es un criterio de conducta.** Dos aciertos seguidos pueden ser casuales.
- **La ganancia se midió en el primer eslabón**, con la región decisiva abierta y la mejor de las dos variantes. Un camino más largo podría cambiarla.
- **Muestras pequeñas.** Excepciones legibles (6), errores propios de ruta (14) y llegadas con veto inicial (12).
- **Seguimiento.** [Vetos y referencias huérfanas](DETAIL.md). Diez de los 105 objetos de A quedaron con una referencia caducada. En nueve volvió el contenido con otro identificador. No se observó que esta fuera la única barrera para elegir bien.

## Verificación

- Las 16 vidas coinciden con `results.json` en todos los campos reproducibles, incluidos trabajo, instrucciones SQLite y tamaño de la base.
- Coinciden las huellas de ambos motores y las de `pilot.py`, `world.py` y `adapter.py`.
- En cada tarea se recontaron trabajo, decisiones, primeros intentos y errores por etiqueta: 5252 decisiones del estable y 4528 del integrado, sin diferencias.
- Los costes de ruta suman 71 175 y 174 167, como en el informe original.
- **Un intento previo sobre 160–167 se interrumpió** por un error al agrupar en `diagnose.py`. No guardó ni mostró resultados. Se corrigió, se ensayó con 108 y se repitió.
- El observador adicional `detail.py` volvió a obtener el mismo resultado completo y lo contrastó con `results.json`. No se necesitó una tercera ejecución de `--check`.

```
py -3.12 experiments/diagnostics/diagnose.py --ensayo   # semilla 108, no guarda nada
py -3.12 experiments/diagnostics/diagnose.py --check    # repite 160–167 y compara, unos 33 segundos
```

`results.json` contiene los totales y el detalle por semilla. No guarda decisiones individuales.
