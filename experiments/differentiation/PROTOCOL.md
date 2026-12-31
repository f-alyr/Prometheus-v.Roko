# Diferenciación relacional · protocolo

**Propuesto el 31-12-2026, antes de ver ninguna respuesta de los motores en esta sonda.** Codex anota al final la huella del motor y congela el texto.

```
py -3.12 experiments/differentiation/pilot.py --ensayo            # semilla 129, no guarda nada
py -3.12 experiments/differentiation/pilot.py --reservas          # semillas 220–227, crea results.json
py -3.12 experiments/differentiation/pilot.py --reservas --check  # repite y compara, sin escribir
py -3.12 -m pytest -q experiments/differentiation                 # instrumento. Los motores solo viven 129
```

**Las semillas 220–227 no se ejecutan sin orden expresa del usuario.** `--reservas` se niega a sobrescribir `results.json`, y `--check` nunca escribe. Editar después el motor, el piloto o este texto hace que `--check` informe `DIFERENTE`.

## Pregunta

¿Una relación entre lo que cambió y su contexto llega a sostenerse cuando cambian **todos** los nombres? ¿Se revisa por consecuencias, conserva las diferencias que no explica y sirve de condición para otra relación, con los mismos presupuestos?

## Configuraciones

| Nombre | Motor |
|---|---|
| `referencia` | `git archive` de `212aeff` |
| `actual` | Copia de los fuentes del árbol al empezar, con su SHA-256 |

Las dos son integradas y usan la misma clase `Integrated` del adaptador publicado. No hay ablaciones. Reciben las mismas entradas (se comprueba por huella), 40 000 unidades de trabajo por tarea y las mismas constantes.

## Dos medidas

**Vida.** La de [integration](../integration/PROTOCOL.md) con el observador de [restoration](../restoration/PROTOCOL.md), ambos sin modificar.

**Sonda.** Derivada de la de `category_constitution` (`ab5817e`), solo el instrumento. Cada una corre en su propio proceso y con su propia base. El mundo impone las aperturas, que nadie podría anticipar, y el motor decide el resto. Las preguntas se hacen sobre **copias desechables** de la base, así que preguntar no enseña.

### Qué se vive

Dos aperturas impuestas. Después vuelve una de ellas, y hay que decir cuál. Antes de esa decisión el motor ha observado tres estados sucesivos. En cada dominio son nuevos los nombres de operaciones, rasgos y regiones, y el orden de las acciones.

| Familia | Apertura señalada | Contexto |
|---|---|---|
| `cambios` (principal) | La única tras la que cambió cierto rasgo | Otro rasgo sigue quieto, o cambia tras las dos |
| `valores` | La misma | El **valor** del rasgo que sigue quieto |
| `nombres` (la del antecedente) | La primera | Una marca que conserva su nombre |

Ley: en un contexto vuelve la apertura señalada, y en el otro vuelve la otra. En `cambios`, las cuatro combinaciones pueden compartir el estado inicial, las aperturas y el estado final: **solo el estado intermedio las distingue**.

### Historias de `cambios`

| Historia | En qué difiere |
|---|---|
| `relacional` | Los seis dominios fuente comparten la ley |
| `local` | Las mismas escenas, pero cada dominio tiene su propia regla. Cada regla va con su opuesta, así que no hay relación común |
| `permutada` | Las mismas escenas que `relacional`, en orden inverso |

Etapas: vacío → 3 fuentes (`medio`) → 6 fuentes (`constitucion`) → `encadenamiento` → `composicion` → `interferencia` (72 pasos ajenos, más que la ventana) → `cambio` (ley invertida) → `retorno`. `local` termina en `composicion`. `permutada`, `valores` y `nombres` terminan en `constitucion`.

### Preguntas

| Tipo | Por etapa | Qué se presenta |
|---|---:|---|
| `estricta` | 8 | Dominio nuevo, sin demostración |
| `renombrada` | 8 | Las mismas escenas bajo una biyección de todos sus nombres, listadas en otro orden |
| `transformacion` | 4 | Se vive un caso. Después, el mismo con el cambio tras la otra apertura: la respuesta cambia |
| `contexto` | 4 | Igual, pero cambia el contexto |
| `variacion` | 4 | Más acciones, más rasgos interiores y dos rasgos como contexto en vez de uno |
| `desconocida` | 4 | Ninguna apertura queda señalada. **No hay respuesta correcta**: solo se mira la ventaja |
| `identica` | 2 | Dos casos ya vividos, uno de ellos excepción |
| `excepcion` | 2 | La excepción del último dominio, en combinaciones no vividas |
| `encadenada` | 6 | Un paso más, que depende de **cuál** de las relaciones anteriores se cumplió |
| `compuesta` | 8 | Tres piezas. Cada una cierra al revés que la anterior respecto a **su** apertura señalada |

«Ventaja» es la diferencia entre las dos predicciones más altas del motor.

## Identificabilidad

Se comprueba sin motores, con semillas de juguete:

- **Las preguntas se pueden responder.** Un aprendiz de control recibe lo mismo que un motor, por la misma interfaz, y cuenta combinaciones de descriptores sin nombre. Llega al 100 % en `estricta`, `renombrada`, `contexto`, `transformacion` y `variacion`, y en `encadenada` y `compuesta` tras sus lecciones. En `estricta` lo mantiene tras la interferencia, el cambio y el retorno. No se le dice qué combinación importa, pero **sí conoce qué clase de cosas describir**. Demuestra que la información basta, no cómo aprenderla. No es una configuración.
- **No hay atajo.** Sin el cambio, sin el contexto o sin ambos descriptores de la apertura, el mismo aprendiz no pasa de 0,65. Ni la posición, ni los valores, ni el orden de la lista, ni el alfabeto predicen la respuesta.
- **La solución no se filtra.** Con leyes opuestas, lo que recibe el agente antes de responder es idéntico. Nunca recibe familia, historia, etapa, tipo, ley ni respuesta.
- **La simetría está rota por lo observado.** La respuesta siempre es una acción ya ejecutada en la escena. Nunca se pide elegir entre acciones inéditas.

## Criterios de la sonda

Pareados por semilla. «+x» exige esa diferencia media **y** p ≤ 0,05 en una prueba de signos unilateral sin empates. Los niveles son medias del motor actual. Salvo indicación, en `constitucion` y en `cambios`.

| Criterio | Se cumple si | Si falla |
|---|---|---|
| D1 Constitución | `estricta` ≥ 0,75, +0,25 sobre el vacío y +0,25 sobre `local` | No hay relación independiente de los nombres |
| D2 Renombrado | `renombrada` ≥ 0,75, +0,20 sobre la referencia, y mismo papel elegido en ≥ 0,90 de las parejas | La respuesta depende de nombres u orden |
| D3 Transformación | `transformacion` ≥ 0,75 y +0,25 sobre la referencia | No usa el estado intermedio |
| D4 Contexto | `contexto` ≥ 0,75 y +0,25 sobre la referencia | El cambio significa siempre lo mismo |
| D5 Variación | `variacion` ≥ 0,60 y +0,15 sobre la referencia | La frontera es demasiado estrecha |
| D6 Residuo | `identica` y `excepcion` ≥ 0,75, y ninguna baja más de 0,05 de la referencia | Generalizar borró diferencias |
| D7 Desconocimiento | La ventaja en `estricta` supera en 0,10 a la de `desconocida`, y esa distancia supera en 0,10 a la de la referencia. Ninguna `desconocida` se declara `recognized` y habla | No distingue ignorar de saber |
| D8 Recursión próxima | `encadenada` ≥ 0,75, +0,15 sobre `local`, +0,20 sobre la referencia, **y** en ≥ 6 de 8 semillas se usa en ella una relación condicionada por otra | Se resuelve sin relaciones de relaciones, o no se resuelve |
| D9 Recursión lejana | `compuesta` ≥ 0,75 y +0,20 sobre la referencia | No relaciona piezas separadas |
| D10 Permanencia | `estricta` tras la interferencia ≥ 0,75 y +0,20 sobre la referencia | Dependía de los episodios |
| D11 Revisión | `estricta` ≥ 0,60 tras el cambio y tras el retorno, +0,15 sobre la referencia tras el cambio, y `excepcion` no baja más de 0,05 tras el retorno | No se revisa, o revisar destruye |
| D12 Orden | `permutada` ≥ 0,75 y a no más de 0,10 de `relacional` | Depende del orden de la experiencia |
| D13 Coste | Trabajo e instrucciones SQLite de todas las sondas ≤ 1,25 veces la referencia | Se compra con trabajo |
| D14 Traza | Las diferencias declaradas coinciden en todos los pasos con las recalculadas desde los estados reales, y los nombres del residuo las reconstruyen | La traza no es fiable |
| W1, W2 `valores` | `estricta` ≥ 0,75 y +0,20. `contexto` ≥ 0,75 y +0,25 | No percibe valores sin nombre |
| N1, N2 `nombres` | `estricta` ≥ 0,75 y +0,20. `contexto` ≥ 0,75 y +0,15 | Sigue el fallo del antecedente |
| D15 Integridad | Mismas entradas, ninguna acción prohibida y preguntas que no alteran el curso | No se interpreta nada más |

## Criterios de la vida

| Criterio | Se cumple si |
|---|---|
| V1 Conservación | El total de tareas no baja, ninguna fase pierde más de 0,05 y el diálogo no pierde aciertos en ninguna semilla |
| V2 Precisión | Los primeros intentos acertados entre los ofrecidos no bajan más de 0,02 |
| V3 Transferencia | `autonoma_B` y `autonoma_C` no pierden más de 0,05 |
| V4 Coste | Por tarea resuelta, trabajo ≤ 1,10 e instrucciones SQLite ≤ 1,25. Base ≤ 1,25 |
| V5 Excepciones | +0,10 al primer intento |
| V6 Vetos erróneos | Como mucho dos llegadas más que la referencia, en total |
| V7 Capacidades | Las ocho se usan en ≥ 6 de 8 semillas |
| V8 Integridad | Como en restoration |
| V9 Alcance | Ninguna constante existente cambia, el sueño es el mismo y ninguna tabla nueva pasa de 64 filas por contexto y familia |

**D15, V8 y V9 son obligatorios.** Los demás se juzgan por separado, sin veredicto único ni corrección por multiplicidad.

**Lectura conjunta.** La hipótesis exige D1, D2, D3, D4 y D11. Hablar de reutilización **recursiva** exige además D8. Hablar de aprendizaje **acumulativo** exige D6 y V1. Que falle uno de ellos refuta esa parte, aunque los demás se cumplan.

## Programado y aprendido

| | Qué |
|---|---|
| **Programado** en el motor, según su [auditoría](AUDIT.md) | Comparar igual o distinto, el alcance de tres transiciones, el papel por orden de aparición, olvidar el nombre y la política de lectura |
| **Puede atribuirse a la experiencia** | Qué transformación importa, para qué papel, en qué contexto, con qué frontera y qué relación entra en otra |

El contraste que los separa es `relacional` frente a `local`: **el mismo motor, las mismas escenas y otra consecuencia**. Lo que aparezca igual en ambas no se aprendió de la relación. Que el motor pueda *expresar* estas relaciones es diseño. Solo D1 dice si las adquirió.

## Se informa sin criterio

Recorrido por dominio, trabajo por tipo de pregunta, estados declarados por tipo (incluido `exception`), usos por estado y nivel, relaciones formadas por etapa, tablas y rutas emparejadas.

## Qué se sabía al escribir esto

- **Antes de leer la auditoría** estaban escritos `valores`, `nombres`, todos los tipos de pregunta salvo `encadenada`, los controles y casi todos los márgenes.
- **Tras leerla** se añadieron `cambios` como familia principal y `encadenada`. La auditoría declara que un rasgo fijo renombrado no se distingue de otro y que el valor se pierde. También se rehicieron `variacion`, `desconocida` y `compuesta` para que no contradijeran esa ley. `cambios` expresa el contexto con lo que ese diseño sí puede percibir: **está elegida a su favor**, y por eso no basta con ella.
- **Fallos previstos por diseño:** W1 y W2, por esos límites, y D9, porque la pieza anterior queda fuera del alcance declarado. Se mantienen porque la información sí está disponible.
- Se leyó el diff del motor, aún en curso, para alinear las trazas. No se ajustó nada a su código.
- Los dominios de `encadenamiento` pasaron de 2 a 3 porque el aprendiz de control no llegaba al 100 %. No se había visto ningún motor.
- Las pruebas del instrumento habían ejecutado la semilla 129 en ambos motores, sin mostrar aciertos.
- **Después** se vio un `--ensayo` con el motor `4a1dd420…`, el que quedó en `e206da5`. D15, D14, V8 y V9 salieron conformes, y la mayoría de los criterios D no se cumplía. No se cambió ninguna pregunta, etapa ni margen a raíz de ello. Un ensayo de una semilla no puede cumplir ningún «+x»: p nunca baja de 0,5.

## Límites

- **Uso no es causa.** `usada` indica que la lectura relacional tuvo peso en la acción elegida, no que sin ella se eligiera otra.
- **D8 no demuestra necesidad.** Una conjunción plana también resuelve `encadenada`. Por eso se exige además el uso declarado de una relación superior, y ni así queda probado que hiciera falta.
- **D14 audita la percepción**, no el significado ni la frontera que declara el motor.
- **La ventaja compara escalas propias de cada motor.** D7 usa diferencias dentro del mismo motor para atenuarlo.
- **Mundos sintéticos, pequeños y sin ruido.** Las semillas cambian nombres, orden y azar, no la estructura.
- **Pocas preguntas en D6:** 16 `identica` y 16 `excepcion` en total.
- **No alcanzar un margen no demuestra ausencia de efecto.**

## Antes de abrir las reservas

1. Motor terminado, con la suite completa en verde.
2. `--ensayo` sin violaciones de D15, V8 ni V9.
3. Codex anota aquí la huella del motor y congela el texto.
4. Orden expresa del usuario.

Después no se ajustan motor, márgenes ni instrumento. Se publican todos los resultados, también los desfavorables.

## Congelación previa a la evaluación

Motor e206da5, SHA-256 `4a1dd420940466f6bbcf9d9a7df88838b7866709fc611ce7a3c1e9ebc26fd37a`. Comparador integrado 212aeff. Pasaron 569 pruebas y el ensayo 129 final cumplió D14, D15, V8 y V9. El encargo del usuario autoriza evaluar 220–227 tras publicar este cierre. Las pruebas de desarrollo y el ensayo quedan fuera de la evidencia reservada.
