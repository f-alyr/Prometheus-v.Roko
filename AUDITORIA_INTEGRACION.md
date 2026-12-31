# Auditoría de integración cognitiva

Lectura de código, informes y resultados guardados. No se ejecutó el motor ni ninguna prueba. Ver el [plan de integración](PLAN_INTEGRACION.md).

**Conclusión.**

1. **Las ocho capacidades no parten del mismo sitio.** Reflexión y objetivos intermedios ya están en el estable. Modulación contextual, contraste e inhibición y generalización procedimental existen en parte. Abstracción referencial, resolución localizada y prefijación solo existen como tales en pilotos.
2. **Los pilotos no son módulos del producto.** La vigilia PLR, su mejor referencia, no usa `Regulation` para predecir ni `AssociativeEngine.ask` para responder.
3. **La combinación que se pide no se ha medido.** Ningún brazo probó prefijación y roles juntos sin latencia ni sueño experimental.
4. **Hay un punto de encuentro viable:** el episodio de `Regulation`, formado por rasgos booleanos, operación, resultado y sucesor.

## 1. Fuentes y convenciones

| Referencia | Contenido |
|---|---|
| `4c813a2` | Estable (`main`) y base de esta rama. Las rutas sin prefijo son de aquí |
| `73a6dee` | Pilotos `referential`, `localized`, `invariance`, `retention`, `recurrence` y `consolidation` |
| `f020ff6` | Añade `plasticity` |
| `83698a9` | Añade `reconstruction` |

- Los tres commits de pilotos son lineales. **Ninguno modifica el núcleo:** solo añaden `experiments/` y `PROGRESO_EXPERIMENTAL.md`. Los pilotos comunes son idénticos en los tres.
- `X/pilot.py:n` abrevia `experiments/X/pilot.py`, línea `n`. Se consulta con `git show 83698a9:experiments/X/pilot.py`.
- **[E]** evidencia en archivos. **[I]** interpretación.

## 2. Qué se ejecuta de verdad en el estable

| Entrada | Cadena de llamadas |
|---|---|
| Pregunta en diálogo | `__main__.dialogue` → `Regulator.require_model` → `Regulator.ask` → `Regulation.choose("query")` → `_evoke` o `AssociativeEngine.ask` → `Regulation.learn` |
| Lección en diálogo | `__main__.lesson` → `teach`/`observe` → `Regulator.after_lesson` → `Regulation.choose("sleep")` → `sleep` |
| Respuesta a una pregunta del motor | `Cycle.reply` → `interpret` → `_insert` y `_consolidate` en una sola transacción |
| `--ask` | `AssociativeEngine.ask`, sin regulador |
| `--legacy` | `legacy_cli` → `MicroCognitiveEngine`. El núcleo 0.9 no la importa |

Cinco condiciones de activación que cambian la lectura del mapa:

- **Premisas temporales.** En [Regulator.ask](regulator.py#L147), un contexto temporal fuerza la consulta completa antes de la elección regulada. Conservar esta salida temprana.
- **La reflexión es opcional.** En la CLI se habilita con `--dialogue --reflective`. La API también admite `Regulation.choose(..., reflect=True)` ([regulator.py:162](regulator.py#L162)).
- **El campo de activación también.** `activation`, `familiarity` y `reconsider` solo actúan con `record=True`, sin `acceptance` y tras una abstención con saltos inhibidos ([associative.py:585](associative.py#L585)).
- **La situación la escribe el usuario.** `situation` llega de `--scene` y forma parte de la clave de cada umbral ([associative.py:393](associative.py#L393)). El motor nunca la infiere.
- **En el producto, la reflexión compone como máximo dos pasos.** Solo la familia `query` registra sucesores ([regulator.py:182](regulator.py#L182), `:197`, `:213`), y el único no nulo es el estado previo más `unsettled=True`. La única ruta indirecta posible es `evoke → explore`, con el segundo paso forzado ([regulator.py:183](regulator.py#L183)). Las rutas más largas de [REFLECTION.md](REFLECTION.md) proceden de mundos sintéticos que llaman a la API.

## 3. Mapa de compatibilidad

| Capacidad | En el estable | En pilotos | Estado | Acción |
|---|---|---|---|---|
| 1. Modulación contextual | `activation`, `attend`, umbral por `situation`, `represent`/`predict` | `pertinent` | Parcial, con otro criterio | Reutilizar atención y presupuesto. Adaptar `pertinent` |
| 2. Contraste e inhibición | Vetos, `select`, `m9_local`, `reconsider` | `contrast`, `Motor.supported` | Parcial. Ya detecta contradicciones. Falta contraste local por operación | Conservar las inhibiciones. Adaptar el contraste |
| 3. Abstracción referencial | Índices en `plans`, `schemas` y procedencias | `Arm.refer`/`open`, `Form.fold` | Falta | Adaptar, con identidad única |
| 4. Resolución localizada | Sin apertura selectiva del interior de referencias | `ip.Arm.answer`, `Keep.recall` | Falta | Adaptar la apertura por duda, no la política aprendida |
| 5. Generalización procedimental | `shape`/`induce`, `second_order.induce` | `describe`, `Mind.guess` | Parcial. Pares de acciones y formas textuales | Reutilizar `shape`. Adaptar `guess` |
| 6. Prefijación | `_direct`, `_simulation` (cachés) | `Object`, `pick`, `Mind.shape` | Falta | Adaptar, con retención acotada |
| 7. Reflexión | `Regulation.reflect` → `trajectory.reflect` | Reutilizada sin cambios | **Existe** | Reutilizar. Añadir validación por contraste |
| 8. Objetivos intermedios | `goal`, `pursuing`, `_settle` | `Motor.search`, con meta externa | **Existe**, efecto limitado | Reutilizar. Adaptar la comprobación de llegada |

## 4. Las ocho capacidades

### 4.1 Modulación contextual

- **Estable.** `activation` ([trajectory.py:67](trajectory.py#L67)) reparte atención entre los nodos de la pregunta y propaga un paso. `represent` y `predict` ([metacognition.py:43](metacognition.py#L43), `:74`) agrupan episodios por rasgos compartidos y los ponderan por la regularidad del resultado.
- **Piloto.** `pertinent` (`invariance/pilot.py:169`) encadena hasta cuatro rasgos que **cambian** el resultado dentro del entorno que dejan los anteriores. Solo lee.
- **Diferencia.** `predict` mide cuánto se repite un resultado. `pertinent` mide si un rasgo lo altera.
- **Evidencia.** En el flujo `fuerza`, la precisión equilibrada explícita pasó de 61,2 % a 90,9 %. De seis criterios solo abrió el de pertinencia: **no** abrieron rasgos comunes, invariancia, transferencia estricta, adaptación ni coste.
- **Límite.** Es voraz y va rasgo a rasgo. Puede fallar si la condición solo aparece al combinar dos señales (`reconstruction/sufficiency`, corpus `paridad_40`).

### 4.2 Contraste e inhibición

- **Estable.** Hay cinco inhibiciones distintas, que deben seguir intactas:

| Mecanismo | Alcance |
|---|---|
| Contraejemplo en `compose` y `projections` | Veto de una regla. Se recalcula en cada sueño |
| `m9_local` y `local_threshold` | Umbral de un salto en una situación |
| `reconsider` | Reapertura de **un** salto inhibido, con resultado pendiente |
| `select` ([metacognition.py:90](metacognition.py#L90)) | Repetición sin progreso en el mismo estado exacto |
| `_observed` y `trajectory.reflect` | Enlace contradicho, sin recurrencia o sin cambio |

- **Piloto.** `contrast` calcula ganancias y `pertinent` (`invariance/pilot.py:169`) exige que la ganancia elegida supere `log(1+candidatos)` cuando la compuerta está activa. `Motor.supported` (`plasticity/pilot.py:260`) pregunta si cada enlace de una ruta funcionó en el contexto actual.
- **Evidencia.** Con contraste, ninguna ruta falsa aceptada. Sin él, 14,8 %.
- **Límite.** En ese piloto se estimaron unos cuatro éxitos y cuatro fallos para detectar una condición (`plasticity/AUDIT.md`, §4).
- **Fuera de alcance.** `Mind.latent`, `Keep.out` y la rama de `Keep.answer` que reenciende lo inhibido son la latencia reversible excluida.

### 4.3 Abstracción referencial

- **Estable.** `crystallize` remite a operaciones por índice, pero dentro de un modelo que cada sueño reescribe. No hay referencias persistentes a contenido.
- **Piloto.** Hay dos identidades **incompatibles**:
  - `referential`: una referencia por **ejecución**. Distingue dos ejecuciones iguales.
  - `invariance` (`Form.fold`, `:219`): el nombre depende del **contenido**. Dos regiones iguales comparten nombre.
- **Defecto que no debe heredarse.** `Arm.refer` (`referential/pilot.py:188`) inserta una fila en cada llamada, aunque el contenido se repita. En `fuerza`, la tabla pasó de 6153 a 12 234 nodos entre los usos 128 y 256.
- **Evidencia.** Ahorro del 1 % frente al contenido explícito y del 9 % frente a expandir siempre. Los niveles 2 a 4 salieron idénticos con etiquetas vacías. La referencia aporta acceso, no razonamiento.

### 4.4 Resolución localizada

- **Estable.** `CognitiveResolution` es una etiqueta fija de la ruta documental. En 0.9 no hay cambio de resolución.
- **Piloto.** Hay dos mecanismos con el mismo nombre:
  - `localized.Agent.use` (`:159`): `Regulation` **aprende** qué región abrir. Localizó al nivel del azar y costó 2,4 veces la política fija. Conservar como antecedente experimental.
  - `ip.Arm.answer` (`invariance/pilot.py:309`): abre hasta dos regiones **si duda** y solo donde el contraste ya destaca. Impedir la apertura bajó la precisión equilibrada de 82,7 % a 75,6 %. Es el candidato.
- **Anotación selectiva.** `Keep.learn` y `Keep.build` dejan visible una relación interior que corrigió una respuesta. No es latencia ni sueño, y forma parte del control sobre el que se midieron prefijación y roles. Se conserva.

### 4.5 Generalización procedimental

- **Estable.** Tres formas parciales:
  - `abstraction.induce`: formas sin nombres entre dominios de relaciones textuales. Depende del sueño.
  - `second_order.induce` ([second_order.py:67](second_order.py#L67)): pares de operaciones con guarda común a los éxitos.
  - `memory/skills.py`: rutas con dos demostraciones, solo en `--legacy`.
- **Piloto.** `Mind.guess` (`recurrence/pilot.py:221`) pregunta por contraste qué sigue a la última operación. Primero con nombres. Si duda, con roles por orden de aparición (`describe`, `:115`).
- **Evidencia.** Tarea completa: 65,9 % el estable y 90,8 % el control con contraste. Los roles solo ayudan al empezar un dominio de forma compatible (81,3 % frente a 70,5 % de pasos). Perjudican si la forma difiere y no transfieren condiciones ni excepciones.

### 4.6 Prefijación

- **Estable.** `Regulator._direct` guarda **una** recuperación verificada, en RAM y para una revisión. `Regulation._simulation` guarda la última reflexión. Son cachés, no objetos con condiciones.
- **Piloto.** `Object` (`recurrence/pilot.py:155`) reúne condiciones, operación siguiente, cuatro últimos resultados y frontera de valores ya vistos. Responde solo si es fiable y está dentro de su frontera.
- **Evidencia.** Por sí sola redujo el coste un 68,0 % y un 67,1 %, sin perder tareas. **No redujo memoria:** episodios y procedencias crecen sin límite.

### 4.7 Reflexión

- **Estable.** `trajectory.reflect` ([trajectory.py:531](trajectory.py#L531)) compone hacia atrás desde el progreso. Es una función pura: 8 pasos como máximo, 4 continuaciones por estado y ninguna escritura.
- **Evidencia.** Composición sintética: 40/40 frente a 11/40.
- **Límite para integrar.** Une transiciones por **igualdad exacta** de estados. Con rasgos irrelevantes o variables, el estado apenas se repite y no habrá ruta. Es la incompatibilidad técnica principal entre reflexión y escenas ricas en rasgos.

### 4.8 Objetivos intermedios

- **Estable.** Si gana una ruta indirecta, su primer estado sucesor se guarda como `goal` con estado `pursuing` ([metacognition.py:304](metacognition.py#L304)). `_settle` lo marca `reached`, `completed` o `discarded`.
- **Límite.** `choose` nunca lee la meta vigente: vuelve a reflexionar. [REFLECTION.md](REFLECTION.md) reconoce que no aisló una ventaja de nombrarla.
- **Piloto.** `Motor.search` recibe una meta **externa**. No genera metas intermedias, así que no es equivalente. Tampoco superó al azar con el presupuesto principal (29,8 % frente a 43,8 %).

## 5. Qué usa cada piloto del motor

| Piloto | Texto (`teach`, `ask`) | `sleep` del núcleo | `Regulation` para responder | `reflect` |
|---|---|---|---|---|
| `referential` | Sí | Sí | No. Genera las trayectorias | Sí |
| `localized` | No | No | Sí | No |
| `invariance` | No | No | Evidencia y árbitro. El contraste es propio | No |
| `retention` | No | No | Evidencia. El contraste es propio | No |
| `recurrence` | No | No | **No.** En la variante con sueño, para decidirlo | No |
| `consolidation` | No | No | No. Solo para decidir consolidaciones | No |
| `plasticity` y las tres fases de `reconstruction` | No | No | No | No |

**[E]** En `sin_sueno` (PLR), `Mind` crea `Keep("sin_sueno")`, que siempre responde por pertinencia (`Keep.decide`, `retention/pilot.py:233`), y `Mind.close` retorna antes de usar el regulador. Del motor solo quedan `Meter`, `attend`, las constantes y SQLite como almacén.

## 6. Desacoples entre pilotos y producto

| # | Desacople | Consecuencia |
|---|---|---|
| D1 | **Predecir frente a elegir.** En `recurrence` se revela siempre la operación correcta. En el producto solo se observa el resultado de la acción elegida | Las cifras de los pilotos no se trasladan. La evidencia propia tendrá sesgo de selección |
| D2 | **Prefijo real.** Tras un error, el piloto recibe el paso correcto | No se ha medido la ejecución autónoma de un procedimiento |
| D3 | **Fin de tarea dado.** El mundo entrega `END`, `FAIL` o `VETO` | El producto solo tiene `progress` y sucesor. Falta definir el cierre |
| D4 | **Ventana de evidencia.** El piloto lee 64 casos **por operación previa** y no borra. `Regulation` retiene 64 **por familia** | Con `m10` o `m12` faltaría evidencia. Hace falta un registro propio y acotado |
| D5 | **Regiones dadas.** El adaptador reparte el contenido en cuatro regiones | Nadie ha mostrado cómo segmentar un objeto. La división debe declararla quien llama |
| D6 | **Familias reutilizadas.** `localized` usa `sleep` para elegir formato y `orientation` para abrir. `invariance` usa `orientation` para su árbitro | En la misma base contaminarían el sueño y la reflexión estables |
| D7 | **Escenas frente a señales.** Los pilotos usan entre 8 y 15 rasgos visibles por caso. El diálogo da siete señales a `query` | En el diálogo actual habría poco que abrir o generalizar |
| D8 | **Estado en RAM.** `Log.after`, `Mind.active`, `Keep.slot` y `Keep.witness` no se recargan desde SQLite | Falta la reanudación entre sesiones |
| D9 | **Coste.** El piloto da `WORK` a cada pregunta y cobra las lecturas aparte | El producto necesita un tope único por decisión |

## 7. Redundancias y equivalencias parciales

| Pieza de piloto | Pieza estable | Relación |
|---|---|---|
| `describe` y `target` con roles | `abstraction.shape` | Misma numeración por aparición. Adaptar la entrada a tuplas de un elemento y traducir el rol de salida |
| `smooth(n,n)` | `trajectory.strength(n)` | Iguales con evidencia unánime |
| `SURE` = 0,75 | `strength(2)` = 0,75; `NEUTRAL` = 0,725 | Valor compatible. `NEUTRAL` regula otra cosa: no unificar |
| `Object` fiable | `m11_criterion` activo | Parecidos. El criterio cubre pares y desplaza una expectativa. El objeto propone una operación |
| `Motor.search` | `trajectory.reflect` | Ambas componen. `reflect` ya está acotada, probada y no necesita meta externa |
| `Motor.closed` | Contradicción en `_observed` | `VETO` lo emite el mundo. No existe en el producto |
| `ip.strength` | `metacognition.predict` | Es la misma llamada, por diseño del control |
| `Keep.witness` | — | Solo protege de la inhibición dormida, que se excluye |

## 8. Incompatibilidades que el diseño debe resolver

1. **Estados exactos frente a rasgos pertinentes** (4.7). También afecta a la llegada a la meta: `_settle` compara por igualdad.
2. **Dos identidades de referencia** (4.3).
3. **Quién decide.** Hoy la reflexión sustituye a `select` y al segundo orden cuando encuentra ruta ([metacognition.py:304](metacognition.py#L304)). Un cuarto criterio necesita una precedencia explícita.
4. **Contrato de predicción.** `choose` y el segundo orden leen `progress`, `rate` y `cost`. `pertinent` devuelve `progress`, `path` y `loose`, sin `rate` ni `cost`.
5. **Orden temporal.** `pertinent` usa la mitad reciente como rasgo. El agregado `episodes` pierde ese orden. Reutilizar `rows` antes de agrupar, teniendo en cuenta que SQL ya limita la evidencia reciente por acción y estado ([metacognition.py](metacognition.py#L273)).
6. **Límites de `Regulation`:** 16 rasgos, 8 acciones, nombres de 64 caracteres y cuatro familias cerradas.
7. **Doble crédito.** Una decisión admite un solo `learn`. Los objetos, las notas y las metas deben acreditarse en esa misma transacción.

## 9. Qué se excluye

| Excluido | Símbolos | No confundir con |
|---|---|---|
| Latencia reversible | `Mind.latent`, `Mind.credit`, `Keep.out`, reencendido en `Keep.answer` | `trajectory.reconsider`, que se conserva |
| Cristalización reconstructiva | `reconstruction/crystallization` | `trajectory.crystallize`, que se conserva |
| Ignorancia selectiva | `reconstruction/selective_ignorance` | Descartar un rasgo irrelevante en una respuesta, sin efecto persistente |
| Nuevos descansos | `Keep.sleep`, `Mind.sleep`, `Local.consolidate`, relajación λ | `AssociativeEngine.sleep`, `Cycle` y la familia `sleep`, que se conservan |

**Excluir la latencia es coherente con los datos [E].** En `familia`, `tras_cambio` quedó entre 0,835 y 0,846 en todos los brazos con latencia sobre referencias recuperables. En los brazos contextuales sin ella, entre 0,885 y 0,906. Es una comparación descriptiva, no un contraste previsto en el protocolo.

**El sueño estable sigue siendo imprescindible.** Marcos, composiciones, esquemas y divergencias dependen de `_consolidate` ([associative.py:279](associative.py#L279)). Sin modelo, `ask` solo recupera lo literal.

## 10. Dictámenes previos que condicionan la integración

La implementación sigue pendiente de autorización. Los pilotos no la recomendaban:

- `invariance`: exigía abrir P, G y A para llevar la pertinencia al núcleo. Solo abrió P.
- `referential`: «No se recomienda integrar la tabla en el núcleo por el ahorro observado».
- `localized`: puertas A y C cerradas. B abre también con contenido opaco.
- `recurrence`: abren G, C, X, T e I. No abren A, S, K ni B.
- `reconstruction`: recortar memoria perdió entre 95,8 % y 100 % de los vetos. Refuerza la decisión de no podar.

Por eso el plan propone una capa **opcional, desactivada por defecto y con compatibilidad todavía por verificar**.

## 11. Qué falta

| Falta | Capacidades |
|---|---|
| Registro de pasos con tarea, prefijo y cierre, persistente y acotado | 5, 6 |
| Tabla de referencias con identidad única | 3, 4 |
| Detalle declarado detrás de las señales | 4 |
| Regla de precedencia entre estable, objeto, contraste y reflexión | Todas |
| Proyección de estados y llegada parcial, fuera del diseño inicial por riesgo de confundir estados con excepciones distintas | 1, 7, 8 |
| Reanudación desde SQLite | 3, 5, 6 |
| Evidencia de ejecución autónoma y de las ocho capacidades juntas | Todas |

## 12. Límites de esta auditoría

- Las cifras proceden de los informes y `results.json` citados. No se reprodujeron.
- Todos los pilotos son sintéticos, con ocho semillas como máximo y sin intervalos de confianza.
- La ruta `--legacy` se revisó solo para localizar equivalencias. Queda fuera de la integración.

## 13. Contraste independiente de Codex

- El árbol de archivos de producción es idéntico entre la base y los tres cortes. Las fuentes experimentales se consultan en [resolución](https://github.com/f-alyr/Prometheus-v.Roko/tree/73a6dee/experiments), [plasticidad](https://github.com/f-alyr/Prometheus-v.Roko/tree/f020ff6/experiments/plasticity) y [reconstrucción](https://github.com/f-alyr/Prometheus-v.Roko/tree/83698a9/experiments/reconstruction). Importar pilotos introduciría generadores, estados auxiliares y dependencias no solicitadas.
- [Mind](https://github.com/f-alyr/Prometheus-v.Roko/blob/73a6dee/experiments/recurrence/pilot.py#L176) instancia `Keep` para los brazos experimentales. El conjunto `PLR` incluye latencia. Tampoco `PSR` representa el destino, porque activa sueño experimental. Solo se proponen sus operaciones pertinentes. La ruta estable de aprendizaje durante el sueño permanece intacta.
- [choose](metacognition.py#L253) registra la acción antes de devolverla. [learn](metacognition.py#L332) comprueba que coinciden identidad, contexto, señales y acción antes de consumir la decisión. Un envoltorio que cambie la acción devuelta rompería el aprendizaje. La consulta integrada debe participar antes del registro.
- [reflect](trajectory.py#L531) admite una sucesión reciente consistente pese a desacuerdos antiguos. Proyectar estados puede ocultar una excepción. Ninguna garantía del código actual permite asumir que la proyección sea segura. Se deja fuera del primer diseño.
- La validación aquí es estática. Las cifras históricas pertenecen a sus instrumentos originales. No se ejecutó código del motor ni se midió el conjunto.
