# Constitución categórica · auditoría y diseño

Base `212aeff`. Escrito **antes** de implementar, leyendo código e informes, sin ejecutar vidas. Lo que se hizo finalmente, con sus desviaciones, estará en `IMPLEMENTATION.md`.

**Hipótesis.** Una categoría es una regularidad relacional que se estabiliza bajo transformaciones y contextos, y que puede reutilizarse recursivamente.

**Conclusión.** Los operadores necesarios ya existen. Falta que una regularidad común a varios objetos reciba una referencia propia y vuelva a entrar como rasgo en el mismo contraste. No hace falta un categorizador.

## 1. Operadores existentes

| Operador (`integration.py`) | Qué aporta | Qué le falta para la hipótesis |
|---|---|---|
| Prefijación: `_shape`, `m13_object` | Condiciones bajo las que **una** operación, tras **una** operación previa, tiene éxito. Frontera, procedencia y revisión | Cada objeto queda aislado. Si dos operaciones dependen de la misma relación, nada lo registra |
| Contraste: `contrast`, `pertinent` | Encuentra qué rasgo cambia la consecuencia | Empieza de cero en cada operación. Un rasgo interior solo se ve tras abrir su región |
| Atención: `trajectory.attend` | Reparto acotado entre candidatos | Nada. Se reutiliza |
| Referencias: `_refer`, `m13_ref` | Nombre por contenido idéntico | Nombra contenidos, no relaciones. Un contenido nuevo es una referencia nueva |
| Frontera: `border`, `_within` | Distingue lo ya visto de lo nuevo | Responde sí o no. **No dice qué** quedó fuera |

**Antecedentes.** En [category-pilot](../../results/category-pilot.md), una forma estable resultó no ser equivalente (caso `falso`) y olvidar a tiempo quedó sin resolver: por eso la revisión es parte del diseño. La [restauración](../restoration/AUDIT.md) dejó dos límites que afectan aquí: la frontera va rasgo a rasgo, y la evidencia se agrupa por operación previa.

## 2. Diseño mínimo

**Lugar** = (operación previa, operación). Cada lugar es una transformación en un contexto.

| Paso | Regla | Reutiliza |
|---|---|---|
| Formación | Tras un éxito, si dos objetos fiables de **lugares distintos** comparten una relación, esta recibe una referencia `c.#id` | `m13_object`, `_support`, `SURE` |
| Qué se comparte | Un rasgo interior que ambos distinguen, con igual **o con opuesto** valor, o una conjunción idéntica de dos o más condiciones | Condiciones halladas por contraste |
| Qué no se nombra | Un rasgo suelto que ya se ve sin abrir nada: el nombre no distinguiría más que él | — |
| Reentrada | `c.#id` aparece como un rasgo booleano más en `contrast`. Paga el mismo precio, y puede entrar en caminos y en condiciones de objetos | `_view`, `pertinent`, `_holds` |
| Acceso | Como mucho `CAPACITY` (4) por decisión, elegidas por `attend` según su fiabilidad | `attend` |
| Recursión | El contenido puede nombrar referencias anteriores. Un contenido solo nombra identificadores **menores**, así que no puede haber ciclos | Identidad por contenido |
| Revisión | Solo la consecuencia de una elección que la **usó** la confirma o la refuta. Con menos de la mitad de respaldo reciente queda latente: conserva todo y deja de ofrecerse. Puede recuperarse | `recent`, `smooth` |

**Valor de la relación.** `True` si se cumplen todas sus condiciones, `False` si alguna tiene otro valor, **desconocido** si falta un rasgo que nombra. Lo desconocido no se muestra al contraste.

**Reconocimiento, aproximación e ignorancia.**

| Estado | Definición | Efecto |
|---|---|---|
| `recognized` | Valor resuelto y todo lo presente estaba en su frontera | Su fallo la refuta. Puede apoyar un veto |
| `approximated` | Valor resuelto, pero hay valores presentes nunca vistos con ella: el **residuo** | Orienta, no sostiene un veto. Su fallo se guarda como excepción y no la refuta. Su acierto amplía la frontera |
| `unresolved` | Falta algún rasgo nombrado. El residuo son esos nombres | No interviene |

**Diferencias que se conservan.** Al formar: las condiciones que cada fuente no comparte (`rest`). Al usar: los valores del residuo con su resultado. No se modifica ningún paso, objeto ni contenido de origen.

**No se predefine** ninguna categoría, frontera, etiqueta ni métrica de semejanza. Sí son programadas las reglas de formación, acceso y revisión.

## 3. Trazas exactas para el instrumento

Todas son **aditivas**. Nada existente cambia de nombre ni de tipo, `coverage` conserva sus ocho claves y no hay una novena capacidad.

### 3.1 Al decidir: `choice["integration"]["constituted"]`

Siempre presente. Con nada formado: `{"visible": [], "unresolved": [], "used": []}`.

```
visible:    [{id, level, value: bool, state: "recognized"|"approximated", residue: [[nombre, bool], ...]}]
unresolved: [{id, level, missing: [nombre, ...]}]     # Solo si algún rasgo que nombra está presente.
used:       [{id, level, value, state, residue, via: "object"|"contrast", anticipated: bool}]
```

- `visible`: las que se ofrecieron al contraste (≤ 4).
- `used`: las que están en el camino de la acción **elegida** y cuya lectura tuvo peso. `anticipated` es el éxito previsto.
- Uso por acción, también en las no elegidas: `evidence[accion]["path"]` contiene `["c.#7", "supports"|"contradicts"]`.
- Trabajo propio: `integration["work"]["constitution"]`. Solo existe si ya hay referencias.

### 3.2 Al aprender: `choice["integration"]["constitution"]`

Lista de sucesos, vacía si no hubo. La escribe `Regulation.learn`.

| `event` | Campos además de `id` | Significado |
|---|---|---|
| `formed` | `level, content, sources` | Nueva referencia |
| `recurred` | `place: [previa, operación]` | Un lugar **nuevo** se sostiene en la misma relación |
| `inverted` | `place` | Un lugar conocido la usa ahora con el valor opuesto |
| `confirmed` | `state, residue` | La consecuencia coincidió con lo anticipado |
| `refuted` | `state, residue` | Falló estando reconocida |
| `excepted` | `state, residue` | Falló siendo aproximación. No cuenta contra ella |
| `latent`, `recovered` | — | Cruzó el umbral de respaldo reciente |
| `retired` | — | Se borró por tope. Nadie la nombraba |

### 3.3 Estado: `inspect()["integration"]["constituted"]`

```
[{id, level, content: {nombre: bool}, sources: [{object, last, action, values, rest, episodes}],
  hits, misses, exceptions, recent: [[episodio, bool], ...], latent: bool,
  residue: [[episodio, bool, [[nombre, bool], ...]], ...], border, formed, used}]
```

`formed` y `used` son episodios de `m10_episode`. `hits`, `misses` y `exceptions` solo cuentan usos **posteriores** a la formación.

### 3.4 SQLite, para un observador de solo lectura

- Tabla `m13_relation(id, ctx, family, level, content, sources, hits, misses, exceptions, recent, residue, border, formed, used)`. Tope de 64 por contexto y familia.
- Columna `m13_step.relations`: JSON de `used`, o `NULL`.
- `m13_object.conditions` puede contener claves `c.#id`.
- `m13_total`: `constitution.<event>`, `constitution.used`, `constitution.recognized`, `constitution.approximated` (estos dos, por uso) y `work.constitution`.

### 3.5 Cómo medir sin engañarse

- **Uso no es causa.** `used` prueba que la lectura elegida pasó por la referencia, no que sin ella se hubiera elegido otra cosa.
- **Recurrencia** = lugares distintos en `sources`, no número de usos.
- **Recursión** = `level > 1` **y** además usada. Formarse no basta.
- **Demostraciones.** También dan consecuencias. Se distinguen porque `readings` tiene una sola acción.

## 4. Qué no se toca

Sueño, constantes, ventanas, presupuestos, firma de `choose` y `learn`, agrupación por operación previa, `trajectory.py` y el motor sin `integrated`. Con `write_enabled=False` no se forman ni se consultan.

## 5. Riesgos previstos

- **Una correlación puede nombrarse.** Dos objetos engañados por el mismo distractor forman una referencia falsa. Solo la corrige el uso.
- **Un candidato más encarece el contraste.** El precio crece con `log(1+candidatos)`, así que una referencia inútil retrasa hallazgos.
- **No transfiere a otros nombres.** En un dominio con otras regiones, la relación queda sin evaluar.
- **Puede no mejorar la conducta.** Los objetos ya cubren buena parte de estos casos, y las excepciones siguen agrupadas por operación previa.
