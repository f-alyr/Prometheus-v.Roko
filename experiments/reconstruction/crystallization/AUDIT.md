# Auditoría específica · Fase B

Completa la [auditoría general](../AUDIT.md). **[E]** evidencia en código o en la semilla 106. **[I]** interpretación.

## 1. Qué se reutiliza

| Pieza | Uso en B |
|---|---|
| `plasticity.Motor.search` | Reconstruye desde inicio y meta, en el ensayo y en la evaluación |
| `Motor.supported`, `Motor.closed` | Reconocen fallos y vetos vividos |
| `recurrence.Mind` con piezas `control`, `provisional` y `latencia` | B1, B2 y B3, sin cambios |
| `retention.Keep.rehearse` | Solo la idea: responder de nuevo **sin el elemento** |
| `sufficiency.Question`, `scene`, `episode`, `routes` | Preguntas opacas y escenas |

**[I]** No hace falta un motor lógico. Lo nuevo es un procedimiento de selección programado, que pregunta al motor existente.

## 2. Qué no se reutiliza

- **`trajectory.crystallize`:** conserva los episodios como hojas. No libera nada.
- **`referential`:** la tabla de referencias guarda todo el contenido.
- **Prefijación como memoria única:** `Mind.guess` no responde sin episodios. Los objetos **[E]** añaden bytes, no los sustituyen.
- **`Mind.sleep`:** desactiva objetos y no borra episodios.

## 3. Vías de fuga y su cierre

| Riesgo | Cierre | Comprobación |
|---|---|---|
| `Log.after` duplica en RAM lo guardado | La exclusión reconstruye `after` completo desde lo que queda | Prueba de recarga |
| El proceso que responde recuerda el original | Tres grupos de procesos. El último nace con los archivos íntegros borrados | Orden en `run` |
| Páginas libres con contenido borrado | `VACUUM` | El nombre de una señal liberada no aparece en los bytes |
| La condición se deduce del archivo | Nombre opaco y mismo esquema | Prueba de esquema |
| La selección ve preguntas o leyes | `Selection` solo recibe experiencias | Prueba de firma y de código |
| Las señales nombran las anclas | Etiquetas aleatorias y vida barajada | Generador |
| Contar como compresión el esquema del motor | Todas usan el mismo esquema mínimo | Tamaño nativo aparte |

**[E]** El estado nativo de B1 ocupa unos 299 kB en tres bases, casi todo tablas e índices vacíos. Compararlo con el cristal habría inflado el resultado.

## 4. Lo que el motor exige para dar algo por válido

- **[E]** Un enlace sin condiciones necesita **dos** éxitos: (1+2)/(2+2) = 0,75, justo el umbral.
- **[E]** El filtro de evidencia es `log(1+candidatos)`. Con menos señales presentes, bastan menos casos para que una destaque.
- **[I]** Por eso las señales se liberan antes que las experiencias.
- **[I]** El cristal queda en el umbral exacto, sin holgura. Un solo fallo por ruido podría invalidar un enlace correcto. **No se mide aquí.**

## 5. Recurrencia y dependencia

Son dos preguntas distintas. B4 usa la primera: cuántas veces se vivió. B5 usa la segunda: qué deja de poder hacerse sin ello. Ambas se aplican a los mismos elementos y con los mismos bytes, así que solo difiere el criterio.
