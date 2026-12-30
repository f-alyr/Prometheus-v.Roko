# Auditoría histórica: modulación contextual y resolución

Fuentes: `HISTORY_MCE.md`, prototipo ZIP (`P/`, paquete `micro_cognitive_engine`), primer commit con código `e28ed61` y main `4c813a2`. Las líneas son las de cada versión. Es lectura de código. No se volvieron a ejecutar las versiones antiguas.

**Conclusión.** Los tres operadores contextuales nunca entraron en git. Sus principios volvieron en parte con `bc504ba`, dentro de `trajectory.py`. Los tres modelos de resolución siguen en main sin cambios, pero solo los usa el motor documental, no `AssociativeEngine` ni `Regulation`. Lo que falta en main es una **pertinencia por contraste**: `Regulation` valora cuánto se repite un resultado, no si un rasgo cambia ese resultado.

## Los seis componentes

| Componente | Prototipo | `e28ed61` | main `4c813a2` |
|---|---|---|---|
| `context_modulation` | `P/operators/context_modulation.py` | ausente | ausente |
| `activation_field` | `P/operators/activation_field.py` | ausente | sin el módulo. `trajectory.activation` (l. 67) recupera la idea con otra fórmula |
| `local_semantic_reasoner` | `P/operators/local_semantic_reasoner.py` | ausente | solo `_smooth_score`, copiado en `trajectory.py:45` |
| `CognitiveResolution` | `P/core/models.py:34` | igual | igual |
| `SemanticNeighborhood` | `P/core/models.py:110` | igual | igual |
| `SemanticCalibration` | `P/core/models.py:119` | igual | igual |

### 1. `context_modulation`
- **Qué hace:** pondera los rasgos de la escena, normaliza por el máximo y separa requisitos activos de suprimidos. El cristal guardado no cambia (`test_context_modulation_engine.py:71`).
- **Usos:** `activation_field`, y `pipeline/engine.py` (l. 161, 356, 397, 476).
- **Límite:** la pertinencia sale de pesos escritos (0,4, 0,5, 0,2; 1,2 frente a 0,35) y de categorías como «dominio» o «vulnerabilidad» (l. 159). No aprende de resultados.

### 2. `activation_field`
- **Qué hace:** suma activaciones sujeto–operación, objeto–operación y mecanismo, y calcula aparte la violación de restricciones.
- **Usos:** `compatibility_field.py` y `pipeline/engine.py` (l. 168, 351).
- **Límite:** haber visto antes el término fija la activación en al menos 0,9 (l. 98–101). Ahí la familiaridad sustituye a la pertinencia.

### 3. `local_semantic_reasoner`
- **Qué hace:** explora dos pasos, corta caminos débiles y no sigue a través de relaciones negativas (l. 134). Separa apoyo y conflicto, y en cada uno lo activo de lo latente.
- **Usos:** los dos operadores anteriores y `pipeline/engine.py:155`.
- **Límite:** lo latente es lo más parecido a «irrelevante», pero lo decide un umbral fijo (0,35 y 0,45) sobre relaciones declaradas.

### 4. `CognitiveResolution`
- Cinco niveles: token, término, concepto, idea y proposición. Los asigna `operators/cognitive_recognition.py` al reconocer.
- Es una **etiqueta fija** de cada unidad. Ninguna versión cambia de resolución durante una consulta según la incertidumbre.

### 5. `SemanticNeighborhood`
- Vecinos y pesos por unidad, en `semantic_neighborhoods`. Se consulta por contexto dominante (`memory/sqlite_store.py`).
- Los pesos crecen por coaparición: **fuerza, no pertinencia**.

### 6. `SemanticCalibration`
- Guarda pesos de antes y después, y el motivo. La escribe `recalibrate_unit` (`e28ed61`, `memory/sqlite_store.py:190`).
- **Sí modifica la memoria:** suma 0,2 por coaparición, o 0,3 si hay contraste o causa. Nunca resta, así que un contraste también refuerza. Es lo contrario de modular sin reescribir.

## Diferencias hasta main

- `core/models.py` no cambia entre `e28ed61` y `4c813a2`. En `memory/sqlite_store.py` solo se añade el clasificador `Reasoner`.
- `1a7f736` (0.9) añade crédito y umbral locales por salto.
- `bc504ba` añade atención acotada con reparto (`attend`), activación propagada un paso y reconsideración de saltos inhibidos.
- `00c1915` añade `Regulation`, que aprende qué operación conviene a partir de resultados observados.

## Principios

| Principio | Estado en main |
|---|---|
| Modular sin reescribir la evidencia | **Permanece.** `reconsider` no toca `pos`/`neg`. `select` inhibe el acceso, no la predicción |
| Atención local con presupuesto | **Permanece**, mejor definida: `attend`, `Meter`, capacidad 4 |
| Separar latente y activo | **Permanece en parte:** saltos inhibidos que pueden reabrirse |
| Separar apoyo y conflicto | **Parcial:** `m9_local` cuenta aciertos y fallos. `predict` los une en una frecuencia |
| Distinguir contradicción de irrelevancia | **Perdido** en `Regulation` |
| Pertinencia según el contexto, distinta de la fuerza | **Perdido.** El prototipo la declaraba a mano y main no la aprende |
| Resolución variable | **Nunca existió** como decisión. `experiments/localized` lo intentó y no aprendió a localizar |

`predict` (`metacognition.py:74`) ordena las representaciones por la frecuencia suavizada del resultado que prevalece. Una coincidencia frecuente y sin efecto puede así dominar a otra escasa y decisiva. Es la explicación que `experiments/localized/README.md` dejó sin comprobar, y la que contrasta este experimento.

## Qué no se recupera

Los pesos y umbrales del prototipo, sus categorías, las relaciones declaradas, el suelo por familiaridad y el refuerzo por coaparición.
