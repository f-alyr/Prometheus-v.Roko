# Auditoría previa

Lectura de código e informes en `f020ff6`. No se repitió la suite. **[E]** evidencia en archivos. **[I]** interpretación.

## 1. Referencias

| Referencia | Estado |
|---|---|
| `main` | `4c813a2`, según el registro |
| Rama actual | `experiment/cristalizacion-reconstructiva`, en `f020ff6` |
| Última publicación de plasticidad | `f020ff6`, **posterior** a `6161a65`, que publicó los datos |
| 489 pruebas y 1248 memorias | Dato del registro |

## 2. Qué deja abierto plasticidad

- **[E]** Con 8 expansiones, el azar resolvió 43,8 % y la búsqueda asociativa 29,8 %. En síntesis ganó la asociativa, 18,1 % frente a 5,4 %.
- **[E]** En ese mundo, el ámbito de los problemas (`c0`) **solo se había vivido con la trayectoria dominante**. El contexto no era neutro: señalaba una rama inútil para las metas principales.
- **[E]** La prioridad `p` sale de `Motor.look`, que **no recibe la meta** y cuenta qué enlace se siguió, no si acabó bien. Los fallos solo llegan al contraste.
- **[I]** Hay por tanto dos explicaciones compatibles con la ventaja del azar: falta de cobertura y una política que ignora la meta. La fase A usa el mismo mundo y cambia solo el corpus para separarlas.

## 3. Límites conocidos de la representación

| Límite | Dónde | Consecuencia |
|---|---|---|
| Contraste rasgo a rasgo | `ip.contrast`, `ip.pertinent` | Voraz: una condición que solo aparece al **combinar** dos señales no destaca |
| Filtro de evidencia | `gain <= log(1+candidatos)` | Con pocos casos, la cobertura no llega a notarse |
| Repeticiones | Cada fila cuenta | El motor trata una copia como evidencia independiente |
| Ventana | `MEMORY = 64` por grupo | Más experiencia puede expulsar la anterior |

## 4. Historia y operadores para la fase B

| Mecanismo | Pieza | Reutilizable en B | Qué falta |
|---|---|---|---|
| Categorización | `associative.frames` y `compose` | Reglas parciales con veto por contraejemplo | Actúa sobre texto inducido durante el sueño |
| Cristalización previa | `trajectory.crystallize` | Planes que **remiten** a operaciones sin copiarlas | Conserva los episodios como hojas: no libera nada |
| Generalización perceptiva | `ip.pertinent` | Dice qué rasgos bastan para anticipar | Mide pertinencia, no necesidad |
| Abstracción referencial | `referential.Arm.refer` y `open` | Identidad por contenido y apertura parcial | La tabla guarda todo el contenido. **No es compresión** |
| Esquemas | `abstraction.induce` | Formas compartidas entre dominios | Solo dan apoyo, no afirman hechos |
| Prefijación | `recurrence.Mind.shape` | Condiciones, valor, frontera y fallos en un objeto. Abarató un 68 % | Los episodios y la procedencia permanecen |
| Latencia | `recurrence.Mind.latent` | Excluye sin borrar. Brazo B3 | Solo cambia la vista |
| Inhibición y testigos | `retention.Keep` | `rehearse` responde de nuevo **sin el elemento**: es una prueba de dependencia | Protegió mal la señal rara: 69,7 % frente a 91,8 % sin inhibir |
| Modulación contextual | Prioridad `w^(1−λ)·p^λ` | Regula influencia sin tocar memoria. Útil en C | Relajarla no dio ventaja |
| Composición | `plasticity.Motor.search` | Reconstruye rutas uniendo fragmentos | El recorrido está programado y no usa la meta |
| Contraste y contradicción | `Motor.contrast` y vetos | Valida una reconstrucción y permite abstenerse | Lee la misma memoria que se quiere reducir |
| Consolidación | `Mind.sleep` y el piloto local | Compara lo común con las excepciones | Nunca se amortizó. Desactiva, no borra |
| Relevancia estructural | — | **No existe como tal.** Candidata: ensayo de omisión con `search` y `contrast` | Distinguirla de la frecuencia, sin etiquetas |
| Recuperación de lo inhibido | `Keep.answer`, `trajectory.reconsider` | Reapertura local ante la duda | Exige que el dato siga almacenado. Imposible tras borrar |

**[I] Conclusión para B.** No hace falta un motor lógico. La pieza más próxima a un ancla es el ensayo de omisión, y la reconstrucción puede usar el recorrido y el contraste actuales. Tres riesgos:

1. **Ninguna iteración ha reducido bytes.** `p_episodio`, `p_procedencia` y `p_fuerza` crecen siempre. Además, `Log.after` duplica en RAM lo que hay en SQLite: excluir algo exige retirarlo de ambos.
2. **El contraste también necesita evidencia.** Un enlace condicionado requirió unos 4 éxitos y 4 fallos. Podar episodios puede dejar la ruta conocida y su validez indeterminada.
3. **La frecuencia no equivale a necesidad.** La señal rara de `retention` ya lo mostró.

La medición física puede partir de `retention.on_disk` y añadir `VACUUM` y el tamaño lógico por tabla.
