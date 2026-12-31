# Integración cognitiva · protocolo previo

**Congelado por Codex antes de abrir las reservas 160–167.** Los márgenes se propusieron antes de ejecutar ninguna vida y no se han tocado después. Entradas, presupuesto y definición de uso se conciliaron con el motor integrado al depurar con la semilla 108. El motor queda en d39e3c5 y el instrumento en 2531b77. Diseño de referencia: [PLAN](../../PLAN_INTEGRACION.md) y [AUDITORÍA](../../AUDITORIA_INTEGRACION.md).

```
py -3.12 experiments/integration/pilot.py --ensayo            # semilla 108, no guarda nada
py -3.12 experiments/integration/pilot.py --reservas          # semillas 160–167, crea results.json
py -3.12 experiments/integration/pilot.py --reservas --check  # repite y compara, sin escribir
py -3.12 -m pytest -q experiments/integration                 # instrumento. Los motores solo viven 108
```

Las semillas 160–167 no se ejecutan sin autorización expresa de Codex. `--reservas` se niega a sobrescribir un `results.json` existente.

## Pregunta

En una misma vida acumulativa, ¿el motor con las ocho capacidades integradas completa más tareas que el estable, sin perder lo que este ya hacía y con un coste total admisible?

## Configuraciones

| Nombre | Motor | Procedencia |
|---|---|---|
| `estable` | Main exacto `4c813a2` | `git archive` a una carpeta temporal |
| `integrado` | Las ocho capacidades activas | Copia de los fuentes del árbol de trabajo al empezar, con su SHA-256 |

Solo estas dos, ambas con reflexión habilitada. No hay ablaciones, variantes ni repeticiones sin una fuente. Una diferencia global **no identifica qué capacidad la causa**.

Cada vida corre en un proceso propio, que comprueba de qué carpeta importó el motor. El proceso principal no lo importa.

## Una vida

Una base SQLite por vida. Se cierra y se vuelve a abrir en cada cambio de fase. Las tareas usan el contexto `tareas` con la familia `query`. El diálogo usa el contexto `dialogo`.

| Fase | Tareas | Qué examina |
|---|---:|---|
| `ensena_A` | 8 | Demostraciones, incluidas una excepción y un caso bloqueado |
| `autonoma_A` | 16 | Ejecución autónoma con condición interior y excepción poco frecuente |
| `cambio_A` | 12 | La condición se invierte sin aviso |
| `retorno_A` | 12 | Vuelve la ley original, sin aviso |
| `ensena_B`, `autonoma_B` | 2 + 10 | Nombres nuevos, misma forma |
| `ensena_C`, `autonoma_C` | 2 + 10 | Nombres nuevos, forma ajena: transferencia negativa |
| `ensena_R` | 14 | Tramos sueltos de un grafo. Nunca una ruta completa |
| `autonoma_R` | 8 | Componer tramos, primer paso vetado y caso sin solución |
| `cambio_R` | 6 | Un tramo deja de llevar a donde llevaba |
| `retencion_A` | 6 | Vuelve el primer dominio, sin nueva enseñanza |

**Procedimientos.** Dos operaciones, una variación, otras dos y cierre. La variación depende de un rasgo dentro de una de tres regiones. Un distractor coincide con él el 85 % de las veces. En la excepción, una operación sustituye a las dos finales. En un caso bloqueado solo se acepta el cierre.

**Rutas.** El estado es el nodo actual. Hay una ruta barata de tres tramos, otra cara de dos y un origen sin salida.

**Diálogo.** Cuatro sesiones por la entrada pública `--dialogue --reflective`, con `--integrated` en el integrado, intercaladas entre fases: lección con sueño ordinario y consulta, recuerdo tras reabrir, premisa temporal que no debe persistir y refutación. El texto entra por la entrada estándar y se puntúa lo que se imprime.

## Qué recibe cada motor

El mismo contenido, en la forma que admite cada API:

| Contenido | Estable | Integrado |
|---|---|---|
| Rasgos generales y tres últimos pasos aceptados | Señales | Las mismas señales |
| Detalle interior: 3 regiones de 2 rasgos | Explícito, como señales `región/rasgo` | Solo en `regions`. **No se repite en las señales** |
| Acciones permitidas, 8 como máximo | Igual | Igual |
| Aceptación, coste y estado siguiente de **su propia acción** | Estado completo | Estado sin el detalle: `learn` no admite regiones |
| Principio y resultado global de la tarea | No tiene dónde guardarlos | `begin` y `finish` |

El estable recibe 12 rasgos booleanos en procedimientos, de los 16 que admite.

**Comparabilidad.**

- La entrada de uno se reconstruye exactamente a partir de la del otro, y una prueba lo comprueba. El nombre `región/rasgo` da también al estable la agrupación, aunque no tenga operadores para usarla.
- Omitir las regiones en el estado siguiente no pierde nada: no cambian dentro de una tarea y vuelven a entregarse en la decisión siguiente.
- El estable puede deducir el principio de una tarea de los pasos vacíos. El motor integrado guarda el resultado global, pero no lo usa para decidir.
- `local` se omite. El motor lo deduce del mismo progreso y estado que recibe el estable.
- **La información es igual, pero la forma no.** El estado plano del integrado tiene seis rasgos menos, así que se repite más y diluye menos su predicción de base. Una ventaja puede venir de esa forma y no de abrir referencias. Con dos configuraciones no se puede separar.

Ninguno recibe semilla, fase, dominio, ley, excepción, acción correcta ni aviso de cambio. Los nombres son sílabas al azar.

**Mismas entradas, comprobadas.** Cada vida resume con SHA-256 las tareas ofrecidas, las demostraciones con sus resultados y el diálogo. Si los resúmenes de una pareja difieren, falla el criterio I.

**Enseñanza.** Una demostración es una elección con una sola acción permitida, seguida de su resultado real. Es idéntica en ambos: si el integrado se abstuviera, el paso se ejecuta igualmente y se cuenta como `impuestas`.

**Sin pasos regalados.** En ejecución autónoma, un rechazo no revela la acción correcta ni corrige el prefijo. El estado queda igual y se gasta un intento.

**Abstención.** En ejecución autónoma, si el integrado se abstiene no se ejecuta nada, la elección se descarta y la tarea acaba como `desistimiento`. No cuenta como completa ni en un caso sin solución, porque el estable no dispone de esa salida. Se informa cuántas eran justificadas.

**Local y global.** `progress` es la consecuencia local. En procedimientos, la operación fue aceptada. En rutas, solo cuenta llegar al destino o cerrar un caso sin salida: un tramo intermedio cambia el estado sin ser progreso. El resultado global se entrega aparte y no reasigna mérito a los pasos.

## Límites y coste

- Intentos por tarea: longitud óptima más 4.
- Trabajo lógico por tarea: 40 000 unidades, igual para ambos y también en la enseñanza. Se comprueba antes y **después de elegir**. Si la elección lo rebasa, su acción no se ejecuta, no recibe crédito y la tarea termina como `presupuesto`.
- Todo el trabajo hecho se cobra, también el de una elección no ejecutada. Aprender de una acción ya ejecutada puede rebasar el límite. Se informan tareas cortadas, elecciones sin ejecutar y exceso.
- El integrado retira la elección con `discard`. El estable no ofrece esa operación: queda abierta, sin crédito, hasta que caduca.
- Coste total: elección, segundo orden, reflexión, regulación, integración, aprendizaje, sueño y consultas, **incluida la enseñanza**. Abrir, cerrar y retirar tareas no declara trabajo, pero sí aparece en SQLite y en el tiempo.
- Como contraste que no depende de lo que declare cada motor: instrucciones de la máquina virtual de SQLite, tiempo de proceso y bytes de la base.

## Medidas

Tareas completas, cierres justificados, decisiones erróneas, acierto en el **primer intento** de cada posición, acciones prohibidas, recuperación tras cada cambio, excepciones, primeras tareas en B y C, aciertos del diálogo, coste total y por tarea resuelta, y continuidad tras reabrir.

**Tipo de déficit** en cada decisión errónea. Lo calcula el evaluador y nunca llega al motor:

| Déficit | Condición |
|---|---|
| `informacion.nunca` | Bajo la ley vigente, esta vida nunca observó que la acción correcta funcionara en esa condición |
| `informacion.olvidada` | Lo observó, pero ese episodio ya no está en `m10_episode` ni, en el integrado, en `m13_step` |
| `representacion` | El episodio se conserva, pero la predicción no pone la acción correcta por delante |
| `operacion` | La predicción la prefería y se ejecutó otra |

Es un diagnóstico descriptivo. «Predicción» es la lectura que cada motor comparó al elegir. En el integrado, la combinada.

**Uso de las ocho capacidades.** En cada decisión autónoma ejecutada se lee la traza de la única elección real:

| Nivel | Significado |
|---|---|
| `absent` | No hubo nada que consultar |
| `consulted` | Se consultó sin apoyar la acción elegida |
| `used` | Aportó a la acción elegida o, en el contraste, restringió alguna |

`used` es un **aporte trazable, no una causa**: no dice que sin esa capacidad se hubiera elegido otra cosa. Lo declara el propio motor.

**Objetivos** es más estricto. Solo cuenta como `used` si la meta vigente se reevaluó, se sostuvo (`held`) y recibió peso mayor que cero en la acción elegida. El adaptador lo comprueba en la traza. Se cuentan por separado metas adoptadas, alcanzadas, reevaluadas y con peso. Adoptar una meta no basta.

Una capacidad sin `used` se declara **sin evaluar**.

## Criterios congelados

Pareados por semilla, integrado menos estable, con ocho semillas.

| Criterio | Se cumple si |
|---|---|
| M · Mejora | Tareas completas: media ≥ +0,05 y diferencia positiva en al menos 7 de 8 semillas |
| C · Conservación | Ninguna fase autónoma pierde más de 0,05 de media, y el diálogo no pierde aciertos en ninguna semilla |
| K · Coste | Trabajo lógico total por tarea resuelta ≤ 1,5 veces el del estable |
| U · Uso | Cada una de las ocho capacidades alcanza `used` en al menos 6 de 8 semillas |
| I · Integridad | Ninguna acción prohibida, un episodio por observación, ninguna mezcla entre contextos, historia idéntica tras reabrir y mismas entradas en cada pareja |

I es obligatorio: si falla, los demás no se interpretan. Se informan todos, también los desfavorables. Con ocho semillas, 7 de 8 equivale a p = 0,035 en una prueba de signos unilateral.

## Límites conocidos

- U solo exige un uso por vida. Cumplirlo no significa que la capacidad pese en el resultado: hay que leerlo junto a su frecuencia.
- Mundo sintético, con regiones declaradas por el entorno. No prueba segmentación autónoma.
- El estable retiene 64 episodios por familia y contexto. Procedimientos y rutas compiten por ellos en ambos motores.
- Las rutas usan estados sin ruido, porque la reflexión exige igualdad exacta. No miden reflexión en escenas ricas.
- El trabajo lógico lo declara cada motor y no mide consumo eléctrico.
- El diálogo tiene pocas consultas. Comprueba conservación, no mejora.

## Decisiones finales antes de las reservas

Se mantiene U como cobertura mínima. Informar también las frecuencias absolutas y relativas de uso. El detalle plano frente al declarado por regiones es parte de la comparación conjunta. Puede cambiar la facilidad para reconocer un estado aun si nunca se abre una región. No permite aislar la contribución individual.

Se conservan los criterios M, C, K, U e I publicados en el borrador. Para confrontar también el objetivo más estricto del plan inicial, informar por separado si la mejora alcanza diez puntos, si el coste por solución queda por debajo o igual al estable y si la pérdida en el primer intento de pasos excepcionales es nula. No se recomendará integrar automáticamente aun si todos se cumplen.

Huellas normalizadas de los fuentes de ejecución verificadas con 108 antes de medir.

- Main 4c813a2 · `5dfd145c0e0f59dfe12520eb61aa8fca509623dd4c1ba00442135c6c62a056b5`
- Integrado d39e3c5 · `b20b941cec1d98afc3a1428a4107f9abb7d315fc24d43c1a91dae8a5e95ae393`
