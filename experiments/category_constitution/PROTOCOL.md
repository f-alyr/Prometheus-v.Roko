# Constitución categórica · protocolo

**Propuesto el 31-12-2026, antes de abrir las reservas.** Codex anota al final la huella del motor y congela el texto.

```
py -3.12 experiments/category_constitution/pilot.py --ensayo            # semilla 119, no guarda nada
py -3.12 experiments/category_constitution/pilot.py --reservas          # semillas 200–207, crea results.json
py -3.12 experiments/category_constitution/pilot.py --reservas --check  # repite y compara, sin escribir
py -3.12 -m pytest -q experiments/category_constitution                 # instrumento. Los motores solo viven 119
```

**Las semillas 200–207 no se ejecutan sin orden expresa del usuario.** `--reservas` se niega a sobrescribir `results.json`, y `--check` nunca escribe. Editar después el motor, el piloto o este texto hace que `--check` informe `DIFERENTE`.

## Pregunta

¿Una regularidad relacional que se mantiene bajo transformaciones y contextos llega a ser algo que el motor **reutiliza, revisa y vuelve a usar como pieza de otra**? ¿Lo hace sin perder lo que ya sabía y con los mismos presupuestos?

## Configuraciones

| Nombre | Motor |
|---|---|
| `referencia` | `git archive` de `212aeff` |
| `actual` | Copia de los fuentes del árbol al empezar, con su SHA-256 |

Las dos son integradas y usan la misma clase `Integrated` del adaptador publicado. No hay ablaciones. Reciben las mismas entradas (se comprueba por huella), 40 000 unidades de trabajo por tarea y las mismas constantes.

## Dos medidas

**Vida.** La de [integration](../integration/PROTOCOL.md) con el observador de [restoration](../restoration/PROTOCOL.md), ambos sin modificar. Mide conservación, precisión, coste, transferencia y errores anteriores.

**Sonda.** Prueba dirigida, nueva. Cada una corre en su propio proceso y con su propia base. El motor decide solo. Las únicas acciones impuestas son las aperturas, que nadie podría anticipar. Tras cada etapa se hacen preguntas sobre **copias desechables** de la base, así que preguntar no enseña y se obtiene el recorrido antes y después.

Cada sonda se vive con dos historias que solo difieren en las fuentes:

- `relacional`: todos los dominios fuente comparten la relación.
- `local`: cada dominio tiene su propia regla, igual de regular, y no hay relación común.

La diferencia entre ambas, **en el mismo motor**, separa la transferencia de una inclinación previa.

### Familia `nombres`: cambia todo menos la relación

Dos operaciones de apertura, y después vuelve una de ellas. Una marca visible sin significado decide si vuelve la primera o la segunda. En cada dominio cambian los nombres de operaciones, rasgos y regiones, y el orden de las acciones. Solo persiste el nombre de la marca.

| Pregunta | Qué se presenta |
|---|---|
| `estricta` (8) | Dominio nuevo, sin ninguna demostración. Mide el primer intento |
| `contracaso` (4) | Se vive un caso del dominio nuevo. Después, el mismo con la marca opuesta: la respuesta cambia |
| `identica` (1) y `excepcion` (2) | Un caso ya vivido, y la excepción señalada del último dominio |
| `compuesta` (4) | Tres piezas: la segunda cierra al revés que la primera, y la tercera igual que ella. Exige relacionar relaciones |
| `novedad` (2), `traslado` (2), `sin_marca` (1) | Longitud nueva, marca dentro de una región, marca ausente. Solo se informan: su respuesta es ambigua |

Etapas: vacío → 2 fuentes (`medio`) → 4 fuentes (`constitucion`) → `composicion` → `interferencia` (72 episodios ajenos, más que la ventana) → `cambio` (ley invertida) → `retorno`. La historia `local` termina en `composicion`.

### Familia `lugares`: cambian las operaciones, no la escena

Un rasgo interior, uno entre seis, decide qué operación sigue a la apertura. Los otros cinco son ruido. Cada lugar tiene operaciones nuevas y las regiones conservan su nombre.

Etapas: 3 lugares fuente de 10 tareas → `destino_5` y `destino_10` (lugar nuevo) → `recursion` (dos lugares donde decide la **conjunción** de ese rasgo y otro) → `cambio` (en el lugar de destino pasa a decidir el segundo rasgo) → `retorno`. Tras cada una se hacen 16 o 18 preguntas equilibradas con contenidos aleatorios.

## Evaluación externa

- El motor recibe la escena, las acciones admisibles y la consecuencia de lo que hace. Nunca recibe familia, historia, etapa, tipo de pregunta, ley ni respuesta correcta.
- Con leyes opuestas, la escena es idéntica: la respuesta no se puede leer en ella.
- **Control positivo.** Un aprendiz mínimo, que recibe por la misma interfaz solo lo que recibe un motor, llega al 100 % en `estricta` (también tras la interferencia, el cambio y el retorno), en `contracaso` y en `compuesta`. Sabe qué mirar: prueba que las preguntas se pueden responder, no cómo aprenderlas. No es una configuración de la comparación, solo una prueba del instrumento.
- La traza la declara el motor y **se audita contra el caso real**. De cada relación visible se comprueba su valor, que `recognized` equivalga a residuo vacío, que cada diferencia del residuo sea cierta y que contenido, frontera y residuo cubran juntos todo el detalle presente.

## Criterios de la sonda

Pareados por semilla. «Margen» exige la diferencia media indicada **y** p ≤ 0,05 en una prueba de signos unilateral sin empates. «Nivel» es la media mínima del motor actual.

| Criterio | Se cumple si | Si falla |
|---|---|---|
| S1 Constitución | `estricta` ≥ 0,75, +0,25 sobre el vacío y +0,25 sobre la historia local | No hay relación independiente de los nombres |
| S2 Transferencia | `estricta` +0,20 sobre la referencia | No aporta sobre lo que había |
| S3 Contracaso | Nivel ≥ 0,75 y +0,15 sobre la referencia | Domina la semejanza de superficie |
| S4 Permanencia | Tras la interferencia ≥ 0,75, pierde ≤ 0,10 y +0,20 sobre la referencia | Dependía de los episodios |
| S5 Revisión | `estricta` ≥ 0,60 tras el cambio y ≥ 0,60 tras el retorno | No se revisa por consecuencias |
| S6 Residuo conductual | `identica` y `excepcion` ≥ 0,75, y ninguna baja más de 0,05 de la referencia | Generalizar borró diferencias |
| S7 Recursión | `compuesta` ≥ 0,75, +0,25 sobre la historia local y +0,20 sobre la referencia | No hay relación de relaciones sin nombres |
| L1 Formación | En ≥ 6 de 8 semillas, tras las fuentes hay una relación cuyo contenido es exactamente el rasgo que decidía | Lo formado no corresponde a la regularidad |
| L2 Ahorro | `destino_5` y `destino_10` juntas: +0,10 sobre la historia local y sobre la referencia | Se forma, pero no sirve en otro lugar |
| L3 Recursión | Una relación de nivel > 1 **usada** en ≥ 6 de 8, y `recursion` +0,05 sobre la historia local y sobre la referencia | Nombrar niveles no basta |
| L4 Revisión | Alguna refutación o latencia en `cambio`, y ni `cambio` ni `retorno` bajan más de 0,05 de la referencia | La relación estorba al cambiar el mundo |
| L5 Residuo reconstruible | Hay relaciones visibles y ningún fallo en la auditoría | La traza no permite reconstruir el caso |
| S8 Integridad | Mismas entradas, ninguna acción prohibida y preguntas que no alteran el curso | No se interpreta nada más |

## Criterios de la vida

| Criterio | Se cumple si |
|---|---|
| V1 Conservación | El total de tareas no baja, ninguna fase pierde más de 0,05 y el diálogo no pierde aciertos en ninguna semilla |
| V2 Precisión | Los primeros intentos acertados entre los ofrecidos no bajan más de 0,02 |
| V3 Transferencia | `autonoma_B` y `autonoma_C` no pierden más de 0,05 |
| V4 Coste | Por tarea resuelta, trabajo ≤ 1,10 e instrucciones SQLite ≤ 1,25. Base ≤ 1,25 |
| V5 Excepciones | +0,10 al primer intento. Era el fallo que dejó la restauración |
| V6 Vetos erróneos | Como mucho dos llegadas más que la referencia, en total |
| V7 Capacidades | Las ocho se usan en ≥ 6 de 8 semillas |
| V8 Integridad | Como en restoration |
| V9 Alcance | Ninguna constante existente cambia, el sueño es el mismo y ninguna tabla nueva pasa de 64 filas por contexto y familia |

**S8, V8 y V9 son obligatorios.** Los demás se juzgan por separado, sin veredicto único ni corrección por multiplicidad.

**Lectura conjunta.** La hipótesis en su forma fuerte (independencia de los nombres) exige S1, S3 y S7. La forma débil (independencia de la operación, dentro de una misma escena) exige L1, L2 y L3. Cumplir solo la débil **no** permite afirmar la fuerte.

## Se informa sin criterio

Recorrido por dominio, confianza por tipo de pregunta, usos por estado, nivel y etapa, sucesos, relaciones no fieles, tablas y coste de la sonda. También las rutas emparejadas: aciertos y errores de cada motor en la misma posición.

## Qué se sabía al escribir esto

- La familia `nombres` y los criterios S se escribieron **sin conocer** el diseño del motor.
- La familia `lugares` y los criterios L se añadieron tras leer [AUDIT.md](AUDIT.md), porque el motor forma relaciones entre operaciones que comparten rasgos y la primera familia no podía mostrarlo. Esa auditoría avisa de que la relación no pasa a otros nombres, así que **S1, S2 y S7 pueden fallar por diseño**. Se mantienen.
- Los márgenes se fijaron antes de ver ese motor en las preguntas de `lugares`. Después se vio la semilla 119 y no se cambiaron.

## Límites

- **Uso no es causa.** La traza dice que la lectura elegida pasó por la relación, no que sin ella se eligiera otra cosa. La evidencia causal disponible es el contraste entre historias y con la referencia.
- **S7 es necesaria, no suficiente.** Una descripción plana y completa del prefijo también la resolvería. Por eso L3 exige además que la relación superior se use.
- **El residuo se audita con la frontera que declara el motor.** Se detecta un caso incompleto o falso, no una frontera inflada.
- **Mundos sintéticos y pequeños.** Una marca o uno de seis rasgos deciden sin ruido. Las semillas cambian nombres, orden y azar, no la estructura.
- **Pocas preguntas en S6.** Son 8 `identica` y 16 `excepcion` en total.
- **No alcanzar un margen no demuestra ausencia de efecto.**

## Antes de abrir las reservas

1. Motor terminado, con la suite completa en verde.
2. `--ensayo` sin violaciones de S8, V8 ni V9.
3. Codex anota aquí la huella del motor y congela el texto.
4. Orden expresa del usuario.

Después no se ajustan motor, márgenes ni instrumento. Se publican todos los resultados, también los desfavorables.

## Cierre antes de las reservas

Motor f8f60e5 con SHA-256 `039b1d2f03e382e6958919f69fc88ce08ef4e3cb4e7ac610598f783b7109ebac`. Control 212aeff. Ensayo 119 conforme en S8, V8 y V9. La suite completa pasó 547 pruebas tras distinguir el nombre del archivo de pruebas de otro existente. Las sondas exploratorias descritas en IMPLEMENTATION.md no cuentan como evidencia reservada. Se congela por encargo del usuario para evaluar las semillas 200–207 tras publicar este cierre.
