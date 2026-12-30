# Auditoría histórica: enfriamiento, poda y olvido

Fuentes: prototipo ZIP (`P/`, paquete `micro_cognitive_engine`), primer commit con código `e28ed61` y estable `4c813a2`. Es lectura de código: no se volvió a ejecutar el prototipo. Los componentes de modulación y resolución están en [la auditoría anterior](../invariance/AUDIT.md) y no se repiten.

**Conclusión.** El `ConceptCooler` del prototipo ya podaba sin borrar, de forma local y acotada. Pero decidía con umbrales escritos, no aprendía de resultados y su poda no llegaba a cambiar ninguna respuesta. No aparece en `e28ed61` ni en `4c813a2`. Lo que falta en el estable es decidir **qué dejar de mirar** a partir de consecuencias.

## `P/operators/concept_cooler.py`

- **Qué hace:** ante una entrada nueva, puntúa los protoconceptos por resonancia, elige hasta tres regiones y «debilita» dentro de ellas hasta 10 nodos y 30 aristas (l. 27–33, 55–162).
- **Qué protege:** el núcleo, los nodos puente y los de la relación estabilizadora (l. 287).
- **Cómo decide:** pesos menores que 0,40 y 0,45, o solo coaparición débil (l. 402–407). La resonancia también usa pesos escritos (l. 250–258).
- **Reversible de hecho:** guarda listas de nodos podados y aristas debilitadas en `cooling_results` y `local_cooling_updates`. No toca el grafo. `allow_global_update` se declara y no se usa (l. 33).

### Usos

| Lugar | Uso |
|---|---|
| `P/pipeline/engine.py:233` | Se ejecuta en cada lote ingerido, sin decidir cuándo conviene |
| `P/operators/crystallization.py:95` | Recalcula las medidas sin las aristas debilitadas y las guarda en columnas `*_after_cooling` |
| `P/pipeline/engine.py:1350`, `P/operators/transformation.py:965` | Informan de lo enfriado cuando se pregunta por ello |

### Límites

1. **Frecuencia en lugar de necesidad.** Un vínculo raro y decisivo tiene poco peso, así que es justo el que se poda. `over_pruning_penalty` lo mide después, con el propio grafo, y no deshace nada.
2. **Sin consecuencias.** La puntuación (l. 321) mezcla entropía y conservación internas. Ningún acierto o error observado vuelve a la decisión.
3. **Sin efecto en el acceso.** Entre los usos encontrados, ninguno filtra la recuperación por lo podado.
4. **Sin reactivación.** `crystallization.run` reescribe las medidas en cada lote (l. 45, 333) y el enfriador las recalcula. Eso es repetir, no recuperar algo que vuelve a hacer falta.
5. **Entropía que no puede subir.** Si se poda algo, la posterior se limita a la anterior (l. 306). Que no aumente no demuestra nada.

## Qué hay en el estable

| Pieza | Relación con la retención |
|---|---|
| `Regulation.learn` (`metacognition.py:363`) | Borra episodios antiguos y conserva los de estados raros. **Es borrado físico**, por capacidad y no por utilidad |
| `select` (`metacognition.py:90`) | Inhibe el acceso tras fallos y no cambia la predicción |
| `reconsider` (`trajectory.py:168`) | Reabre saltos inhibidos por reconocimiento, no por contraste |
| Familia `sleep` (`regulator.py:57`) | Aprende cuándo consolidar. No ensaya podas |
| `Macro.sleep` (`examples/sleep_macro.py:66`) | Comprime trayectorias dormido y retira una regla si falla |
| `retire` (`memory/language.py:114`) | Olvido explícito por edad, en la ruta documental, con borrado |

## Qué se recupera y qué no

- **Se recupera el principio:** poda local, acotada, que no borra y que protege algo antes de podar.
- **Cambia el criterio:** «peso bajo» pasa a «ningún uso recordado lo necesita», y la vuelta depende de un resultado observado.
- **No se recuperan** los umbrales, la resonancia ponderada, las categorías de relación ni la entropía como prueba de calidad.
