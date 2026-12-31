# Diferenciación relacional · auditoría y contrato

Base `212aeff`. Escrita antes de implementar, leyendo código e informes, sin ejecutar vidas ni reservas. Lo que se hizo está en [IMPLEMENTATION.md](IMPLEMENTATION.md). El contrato se corrigió después de implementar, y allí se enumeran los cambios.

**Conclusión.** El motor discrimina estados, pero no percibe lo que cambia entre ellos. Los estados sucesivos de una tarea ya están en `m13_step` y nadie los compara. Basta una operación nueva, **comparar**, aplicable a sus propios resultados. Todo lo demás (contraste, apertura, frontera, objetos, refutación) ya existe y puede trabajar sobre esas comparaciones.

## Qué falta en `212aeff`

| Pregunta | Estado actual | Consecuencia |
|---|---|---|
| ¿Se percibe una diferencia antes de saber qué significa? | No. `Step.here` contiene el estado presente y las operaciones previas `p.2` y `p.3` | Dos historias con el mismo estado final son el mismo caso |
| ¿Hay algo independiente de los nombres? | Solo `_form`: el papel de cada operación por orden de aparición | Dice qué se repite, no en qué circunstancias |
| ¿Se estabiliza lo independiente de los nombres? | No. `_form` recalcula y nunca forma objetos | No hay nada que reutilizar ni revisar |
| ¿Quién manda ante un caso distinto con aspecto conocido? | Dos aciertos propios cierran la pregunta | Es el fallo `contracaso` del antecedente |

**Antecedente** (`ab5817e`, `category_constitution`). Comparaba condiciones por su **nombre**, y con nombres nuevos formó 0 relaciones. Su marca era un rasgo fijo entre otros: con todos los nombres cambiados, nada observable la distingue del ruido. Eso no lo arregla ningún motor. Una **transformación** sí puede distinguirse, porque deja un patrón en el tiempo. No se porta nada de aquel motor.

## Diseño mínimo

1. **Comparar.** De cada nombre visible, en los últimos estados de la tarea: ¿sigue igual? Y esa respuesta, ¿es igual que la anterior? Y así sucesivamente. Es una sola operación aplicada a su resultado. Alcance: tres transiciones, las mismas que ya cubren `p.1` a `p.3`.
2. **Olvidar el nombre, no la diferencia.** La lectura dice qué recorridos existen, no quién los hizo. `=` es igual y `!` es distinto. `!` significa «algo cambió ahora». `!=` significa «algo cambió ahora, igual que antes». `!!` significa «algo cambió ahora, a diferencia de antes». Los nombres quedan en la traza como residuo.
3. **Mismo contenido, misma referencia.** Cada nivel se guarda como una región en `m13_ref`. Una transformación idéntica con otros nombres recibe el mismo número, sin tabla de correspondencias.
4. **Mismos operadores.** Un paso se traduce a otro `Step`: acción = papel, prefijo = papeles, regiones = niveles. `_judge`, `_search`, `_within` y `_shape` trabajan sobre él sin saber que es relacional. El significado viene solo de `local`.
5. **Recursión sobre lo estabilizado.** Un paso anota qué relaciones se cumplieron en él. El paso siguiente las ve como una región más, así que una relación puede tener otra como condición.
6. **La diferencia abre la duda.** Un acierto propio obtenido bajo otra transformación ya no cierra la pregunta.

## Qué está programado y qué se adquiere

- **Programado:** comparar igual o distinto, orden temporal, papel por orden de aparición, alcance, política de lectura. Son supuestos, no hallazgos.
- **Adquirido:** qué transformación importa, a qué nivel, para qué papel, con qué frontera y excepciones, y qué relación entra en otra.
- **No hay** lista de transformaciones (inversa, repetición, etc.), umbral nuevo, distancia ni categorizador.

## Límites de identificabilidad

El piloto no debería contar como fallo del motor lo que aquí es indistinguible. Sí puede usarlo como control negativo.

1. **Un rasgo fijo con nombre nuevo no se distingue de otro rasgo fijo.** Solo informa lo que cambia.
2. **Se pierde el sentido del cambio.** Encender y apagar son el mismo `!`. Si los nombres son arbitrarios, «abierto» y «no cerrado» también lo son.
3. **Aparecer y desaparecer se distinguen de cambiar de valor, pero no entre sí.** Si un rasgo no está en todos los estados comparados, solo se sigue si se mostraba (`?!`), no su valor.
4. **Se leen existencias, no cantidades.** Uno o tres rasgos con igual recorrido dan la misma lectura. Un ruido con el mismo recorrido que la señal la tapa.
5. **Una acción no ejecutada aún en la tarea no tiene papel.** Con nombres nuevos, nada permite elegir entre dos acciones inéditas.
6. **No se usa qué rasgo concreto cambió**, ni siquiera con nombres estables. Queda en la traza.
7. **La frontera va rasgo a rasgo.** Una combinación nueva de partes conocidas sale como aproximación.
8. **Sin `task` no hay secuencia** y, por tanto, no hay diferencias.

## Interfaz para el piloto

La misma `choose`/`learn`. Ningún argumento nuevo.

```python
r = Regulation(engine, integrated=True)
t = r.begin()
c = r.choose("query", S0, ("a",), task=t);           r.learn(c, False, 1, local=True)   # apertura impuesta
c = r.choose("query", S1, ("b",), task=t);           r.learn(c, False, 1, local=True)
c = r.choose("query", S2, ("a","b","z"), task=t)     # pregunta. Ya ve S0→S1→S2
r.learn(c, acierto, 1, local=acierto);               r.finish(t, acierto)
```

- **El cambio se ve en el siguiente `choose`** de la misma tarea, al comparar sus `signals` y `regions` con los anteriores. `successor` no interviene en las diferencias.
- **Solo cuentan los pasos que avanzan** (`local=True`, progreso o sucesor distinto). Un fallo no añade posición.
- **Para sondear sin enseñar**, usar `r.discard(c)` tras `choose`, sobre una copia desechable de la base.
- **La ley debe responder con el papel de una acción** ya ejecutada en la tarea (repetir la primera o la segunda), según la transformación observada.
- **El significado necesita contraste.** Hacen falta aciertos y fallos del mismo papel bajo transformaciones distintas. Con pocos casos, el precio logarítmico existente calla.
- **Los nombres del evaluador no deben llegar al motor.** Cualquier rasgo pasado en `signals` se compara, incluidos los del tipo `tras1=...`, que cambian en cada paso.

Controles sugeridos: renombrado total (rasgos, regiones y acciones), historia con la ley barajada, transformación nunca vista, inversión de la ley y retorno, cambio de un rasgo de ruido.

## Contrato de trazas

En `choice["integration"]`:

| Campo | Contenido |
|---|---|
| `differences.levels` | Recorridos presentes por profundidad: `{"1":["!","="],"2":["!!","=="]}`. Vacío en el primer paso |
| | Con `?` delante, el recorrido es el de mostrarse o no: `"?!"` |
| `differences.names` | Residuo con nombre: recorrido de cada rasgo (`s.x`, `d.region.x`) a la mayor profundidad |
| `differences.refs` | Referencia de cada nivel. Igual número significa igual lectura, con cualquier nombre, mientras algo guardado la nombre. Si caduca, vuelve con otro número. La clave `""` son las relaciones cumplidas en el paso anterior |
| `differences.held` | Identificadores de esas relaciones |
| `relations[acción]` | `null` si no se preguntó o la acción no tiene papel. Si no, los campos siguientes |
| `.role` | Papel de la acción, por orden de aparición |
| `.state` | Uno de los cinco estados de abajo |
| `.conditions` | Condiciones de la relación leída, sin nombres del dominio |
| `.object` | Relación estabilizada que habló, o `null` si salió del contraste |
| `.reading` | `progress`, `rate`, `cost` y `support` ofrecidos a la elección, o `null` |
| `.residue` | Partes de este caso que la evidencia leída no contiene, como pares `[nombre, valor]` |
| `.silent` | `true` si hay una relación fiable para ese papel y este caso queda fuera: tampoco habla `_form` |
| `.complete` | `false` si se agotó su parte del presupuesto |
| `.forms` | `true` si un acierto puede estabilizar estas condiciones |
| `doubtful` | Acciones con respaldo propio seguro, pero nunca acertadas bajo esta transformación |

| `state` | Significa |
|---|---|
| `recognized` | Esta misma transformación ya tuvo ese resultado |
| `approximate` | El conjunto es nuevo o ya no es comprobable. Sus partes son conocidas |
| `unknown` | Hay partes nunca vistas, o no hay evidencia. Es ignorancia, no fracaso |
| `exception` | Una relación lo cubre, pero este mismo caso la contradijo las dos últimas veces. Vale en ambos sentidos |
| `indifferent` | Todo es conocido y ninguna transformación ha importado hasta ahora |

En `inspect()["integration"]["relations"]` están las relaciones estabilizadas: `id`, `action` (papel), `conditions`, `hits`, `misses`, `recent`, `border` y `used`. Una condición `d..N` nombra la relación `N`, y `r.#M` el conjunto de relaciones cumplidas en el paso anterior (contenido de `M` en `references`): son relaciones de relaciones.

La lectura entra en la elección con la fuente `procedure`. Las ocho capacidades y su cobertura no cambian de nombre.

## Presupuestos

Sin cambios en `WORK`, `MEMORY`, `CAPACITY`, `CHAIN`, `OPEN`, `SURE` ni `AGAINST`. Comparar y relacionar se cobra del mismo límite por decisión, como `work.difference` y `work.relation`. Revisar relaciones al aprender se cobra como `relations`. Las relaciones comparten con los objetos el tope de 64 filas.

## Riesgos

- **Más trabajo por decisión** cuando no hay respaldo propio seguro.
- **Las vidas pueden cambiar.** La lectura relacional participa donde antes solo hablaba `_form`. Hay que medirlo, y aquí no se ha medido.
- **Las relaciones compiten por espacio** con los objetos concretos.
