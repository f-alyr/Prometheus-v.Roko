# Diagnóstico histórico · qué se puede reutilizar

Lectura de código, informes y `results.json` publicados, sin ejecutar el motor. Cortes: `4c813a2`, `73a6dee`, `f020ff6`, `83698a9` y `0339d46`. Los tres de pilotos no tocan el núcleo. Sus archivos se leen con `git show <corte>:experiments/<piloto>/pilot.py`, abreviado aquí `piloto:línea`.

**[H]** dato publicado. **[C]** código leído. **[I]** inferencia sin medir. Las mediciones nuevas corresponden a [METHOD.md](METHOD.md).

## Conclusión

1. **Los cuatro problemas tienen antecedentes.** Ninguno exige, para diagnosticarlo, un operador que no exista.
2. **Rutas es el caso más acotado.** 23 de los 25 errores del integrado en `autonoma_R` caen en su primera tarea [H]. El código permite que un éxito unánime en otro nodo empate con la ruta correcta [C].
3. **Al integrar cambiaron las condiciones de los pilotos.** La ventana, la procedencia y el tipo de realimentación son otros. Sus cifras no se trasladan.
4. **Ningún antecedente resuelve la retención sin coste conocido.** El mejor necesitó unas 1069 consultas para amortizarse y, en un mundo mayor, perdió casi todos los vetos [H].

## 1. Pérdida de conocimiento

**Cuatro reglas de olvido conviven [C].**

| Tabla | Qué expulsa | Símbolo |
|---|---|---|
| `m10_episode` | Primero repeticiones, más de 4 por acción y señales. Después, lo más antiguo | `metacognition.py:411` |
| `m12_transition` | Solo lo más antiguo | `metacognition.py:219` |
| `m13_step` | Como `m10`, pero el estado incluye referencias y prefijo | `integration.py:645` |
| `m13_object` | Lo usado hace más tiempo | `integration.py:672` |

- **La protección de lo raro se debilita en `m13_step`.** Tres regiones de dos rasgos dan 64 contenidos posibles, así que pocas filas se repiten y el orden queda casi cronológico [I].
- **Una fase llena la ventana.** `cambio_A` ocupa 94 decisiones por vida en el integrado, frente a 64 plazas [H].

**Los objetos sobreviven, pero callan [C].** `_judge` solo cuenta resultados cuyo episodio siga en `m13_step` (`integration.py:363`). Sin ellos la fiabilidad vuelve a 0,5 y el objeto no responde, aunque conserve condiciones, aciertos y fallos. Es una decisión explícita del [plan](../../PLAN_INTEGRACION.md).

**Una referencia no recupera su identidad [C].** `m13_ref` se borra con el último paso que la usa (`:649`) y su clave es `AUTOINCREMENT`. Si el contenido vuelve, recibe otro número. Un objeto con una condición `r.región#n` ya no puede cumplirla. Las condiciones `d.región.rasgo` sí sobreviven. Falta saber cuántos objetos afecta.

| Antecedente | Qué aporta | Por qué no es equivalente |
|---|---|---|
| Ventana por operación previa, `recurrence:225` | 64 casos por grupo, sin borrar el registro. Tarea de retorno, 97,4 % con prefijación sola [H] | Multiplica la memoria. El archivo creció sin límite |
| `m11_pair`, `second_order.py:24` | Fila autocontenida: olvidar un episodio no rompe la secuencia | También tiene 64 plazas y solo cubre pares |
| `m9_local`, `trajectory.py:376` | Aciertos y fallos acumulados sin depender de episodios | Inercia: tras 8 éxitos hubo 11 fallos seguidos ante un cambio oculto [H] |
| `Selection`, `crystallization:240` | Ensaya qué puede omitirse. Con 14,6 % de los bytes resolvió el 100 %, frente al 17,6 % por frecuencia y el 38,3 % por cuota [H] | Exige metas ensayables. Costó 53 veces la adquisición |
| Testigos, `Keep.witness`, `retention:294` | Casos en que un rasgo corrigió la respuesta por defecto | Protegió mal: señal rara 69,7 % con testigos y 85,6 % sin ellos [H] |

**Riesgos comprobados [H].**

- La fase C perdió del 95,8 al 100 % de los vetos y del 16,5 al 25,8 % de las relaciones. `Selection` no protege lo que la memoria completa ya no reconstruía (`crystallization:257`).
- Conservar más tampoco basta. Repetir 40 experiencias dejó la búsqueda igual (36,7 → 37,5 %) y 40 irrelevantes la empeoraron (23,1 %).

## 2. Variaciones y excepciones

El integrado acierta al primer intento el 38,4 % de las variaciones y 2 de 52 excepciones. En `recurrence`, el mismo contraste logró 91,5 % y 94,3 % [H]. Tres diferencias impiden comparar:

| | `recurrence` | Integrado |
|---|---|---|
| Realimentación | Se revela la operación correcta | Solo si la acción propia funcionó |
| Evidencia por caso | Sirve a todas las opciones (`guess`, `:221`) | Solo a la acción ejecutada (`_judge`, `:351`) |
| Casos raros | 1 de cada 8 en 256 tareas | Uno o dos por dominio y fase |

**El filtro de evidencia es exigente con pocos casos [C, cálculo].** Un rasgo entra si su ganancia supera `log(1+candidatos)`.

| Evidencia | Ganancia | Con 6 candidatos, 1,946 |
|---|---:|---|
| 3 éxitos y 3 fallos separados | 2,169 | Pasa |
| 1 excepción frente a 12 casos habituales | log(7) | No pasa por igualdad con el umbral estricto |
| 2 excepciones frente a 5 | 2,234 | Pasa |

La excepción se reparte además entre las dos variantes, porque `_judge` agrupa por la operación anterior. Con 8 candidatos, `plasticity/AUDIT.md` ya estimó cuatro y cuatro [H].

**Antecedentes.**

- **Alcance del contraejemplo.** Era el bloqueo común de `category-pilot` y `referential`. Vetar por un fallo conservó 160 saltos correctos, frente a 576 sin veto [H]. El veto `condition` (`integration.py:380`) ya tiene alcance contextual. Conviene comprobar si se activa antes de buscar otro.
- **Roles.** No transfieren condiciones ni excepciones, y perjudican con forma ajena [H].

## 3. Representación con evidencia disponible

De los 1632 errores del integrado, 947 ocurren con el episodio guardado [H]. Hay tres precedentes de información conservada y no aprovechada:

| Precedente [H] | Lectura para hoy |
|---|---|
| `localized`: leer todo el contenido transfirió 0,529 | Abrir regiones no basta si la asociación no separa el rasgo |
| `sufficiency`: con el ámbito en paridad, 66,1 %, igual que borrarlo (66,7 %) | El contraste rasgo a rasgo no ve combinaciones. En este mundo decide un solo rasgo, así que no debería ser la causa principal |
| `invariance` y `retention`: alternar fuerza y pertinencia rindió menos que usar solo pertinencia | Ver abajo |

**La mezcla de lecturas tiene un antecedente desfavorable.** Con árbitro aprendido, la precisión fue 90,9 % frente a 97,3 % sin él. En `retention`, 84,5 % frente a 89,7 %, y en señal rara 76,7 % frente a 91,8 % [H]. Hoy `combine` (`integration.py:192`) promedia `stable` y `contrast`, que leen en parte los mismos episodios. No es el mismo operador: el árbitro elegía uno y `combine` reparte peso. La pregunta sí es la misma: cuándo aporta la predicción por frecuencia si ya hay contraste. Esos contrastes fueron exploratorios.

## 4. Rutas costosas con errores iniciales

**Dónde ocurre [H].** Aciertos al primer intento por tramo:

| | Estable | Integrado |
|---|---:|---:|
| `autonoma_R`, tarea 1 | 24 de 24 | 15 de 24 |
| `autonoma_R`, tarea 5, primer paso vetado | 16 de 16 | 14 de 16 |
| `autonoma_R`, resto | 80 de 80 | 80 de 80 |
| `cambio_R`, tarea 1 | 24 de 32 | 21 de 32 |

**Una vía posible [C].** Los tramos se enseñan sueltos, todos sin operación anterior.

1. Una acción que dio progreso dos veces en **otro** nodo comparte ese grupo. Sus resultados son unánimes, `pertinent` no busca condiciones y devuelve 0,75.
2. La ruta correcta también vale 0,75: dos observaciones por enlace y media geométrica en `travelled` (`:186`).
3. Con empate, `select` prefiere el menor coste. La acción ajena cuesta 1 y la ruta, 3.
4. El tramo intermedio correcto no genera lectura propia, porque su `local` queda indeterminado.

El estable no pasa por ahí: ejecuta directamente la ruta de `reflect`. Es coherente con los datos, pero falta confirmarlo en las trazas [I].

**Antecedentes directos.**

- `localized` ya advirtió que «dos coincidencias casuales bastan para 0,75» [H].
- **La frontera ya existe.** Un objeto solo habla dentro de los valores vistos en sus aciertos (`recurrence:235`, hoy `integration.py:370`). La lectura `contrast` no tiene esa comprobación.
- `cad40ad` corrigió en diálogo un caso afín: lo observado en una pregunta se aplicaba a otra.

**Coste.**

- La reflexión ya era cara: 615 462 unidades frente a 213 855, y 1710 sin ganancia cuando el camino era directo [H].
- En `category-pilot` estable, reflexionar siempre costó 25 708 y no hacerlo, 7750, con los mismos aciertos. El control que memoriza la ruta quedó pendiente [H].
- `_simulation` (`metacognition.py:199`) evita repetir una reflexión, pero su clave incluye todas las transiciones. Cualquier experiencia nueva la invalida [C].
- La media geométrica de `travelled` es la de `plasticity:218`, que perdió ante el azar con 8 expansiones (29,8 % frente a 43,8 %) [H]. Allí ordenaba una búsqueda limitada. Aquí valora rutas ya compuestas, así que ese resultado no la descalifica.

## 5. Aplicación recursiva

Son preguntas que el motor ya sabe hacer en un nivel y no hace en otro. Sirven para diagnosticar, no como cambios aprobados.

| Pregunta existente | Dónde se aplica | Dónde falta |
|---|---|---|
| ¿Estoy dentro de lo ya visto? | Objetos | Lectura de contraste |
| ¿Qué rasgo cambia el resultado? | Pasos y roles | Elección entre fuentes de lectura |
| ¿Qué dejo de poder hacer sin esto? | Señales y experiencias en `crystallization` | Episodios que expulsa la ventana |
| ¿Se sostiene cada enlace? | Rutas y metas | Objetos cuya procedencia caducó |

## 6. Orden de revisión por parsimonia

| | Revisar | Por qué en este orden | Se descarta si |
|---|---|---|---|
| 1 | Lectura unánime sin frontera en rutas | Un punto del código y pocas tareas | La acción errónea no tenía éxitos en otro nodo |
| 2 | Peso de `stable` frente a `contrast` | Ya está en las trazas. Dos antecedentes | La acción correcta también pierde leyendo solo `contrast` |
| 3 | Objetos mudos y condiciones `r.` huérfanas | Se cuentan en la base, sin tocar nada | Apenas hay objetos de A al volver A |
| 4 | Evidencia por condición frente al filtro | Separa falta de casos de fallo de lectura | Hay casos suficientes y el rasgo no destaca |
| 5 | Qué expulsa cada tabla | Afecta a todos los dominios y al coste | La pérdida no coincide con la expulsión |
| 6 | Ensayo de omisión, solo en copias | Informativo, pero caro y con riesgo para los vetos | 3 y 5 ya explican la pérdida |

**No retomar sin una razón nueva [H]:** sueño experimental (3,58 a 4,94 veces el coste, sin mejora), consolidación local aprendida (4,5 % más cara que al azar), inhibición persistente, relajación λ, liberación de la historia y apertura de regiones aprendida (al nivel del azar).

## Límites

- Todos los pilotos son sintéticos y sus mundos, presupuestos y señales difieren. Comparar porcentajes entre ellos solo orienta.
- La vía de la sección 4 y los efectos de la sección 1 se deducen del código. No se ha medido su frecuencia ni su peso causal.
