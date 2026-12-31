# Restauración de invariantes · auditoría

Base `a06e788`. Referencia exacta de comparación: `0339d46`, con la misma producción. Lectura de código e informes publicados, sin ejecutar vidas ni experimentos. Lo que se hizo está en [IMPLEMENTATION.md](IMPLEMENTATION.md).

**Conclusión.** Las cinco propiedades ya existían en alguna versión. Se perdieron o se estrecharon al integrar, y todas las pérdidas están en `integration.py`. Ninguna exige un operador nuevo.

## Qué había y dónde se perdió

| Propiedad | Dónde existía | Pérdida en `0339d46` |
|---|---|---|
| 1. Lo abstraído no depende del episodio | `recurrence`: `Object` guarda sus últimos resultados y su frontera (`recent`, `border`). `m11_pair` es autocontenido. `m9_local` conserva su crédito sin episodios | `_judge` solo cuenta resultados cuyo episodio siga en `m13_step`, y sin filas ni siquiera consulta los objetos. La frontera no se guarda. `m13_ref` borra el contenido que un objeto aún nombra |
| 2. Fuerza, acceso y pertinencia son distintos | Prototipo: lo latente se informa, pero no puntúa. `represent`: un estado que no comparte nada no dice nada de este | La lectura de contraste agrupa solo por la operación anterior. Dos éxitos en otro nodo valen 0,75, igual que los propios |
| 3. Contradicción, ignorancia e irrelevancia son distintas | Prototipo: apoyo y conflicto se calculan aparte. `pick`: dos objetos igual de específicos que discrepan no dicen nada | Con ganancias iguales y sentidos opuestos decide el orden del nombre, y puede salir un veto. Un veto por condición no comprueba si sus fallos cubren el caso presente |
| 4. Regularidad y excepción tienen contexto | `category-pilot` dejó pendiente el contraejemplo con alcance. `Object.border` | Un fallo fuera de la frontera resta fiabilidad en todas partes. Un historial sin fallos no se cuestiona aunque el rasgo presente sea nuevo |
| 5. La misma pregunta en cada nivel | `invariance` y `recurrence`: el mismo contraste sobre rasgos, regiones, pasos y formas | La región se elige por su referencia completa. Si el contenido es nuevo, no hay ganancia y la región no puede abrirse, aunque sus rasgos interiores sean conocidos |

**Peso observado** ([diagnóstico](../diagnostics/README.md), [detalle](../diagnostics/DETAIL.md)). Es observacional: no demuestra que restaurar una propiedad recupere esos casos.

- 1: 105 objetos de A y ninguno utilizable al volver. Nueve de diez huérfanos vieron volver su contenido con otro número.
- 2: 14 errores de ruta propios del integrado. En 10 ganó un éxito de otro nodo y en 4 una lectura por roles.
- 3: 103 de 114 vetos operacionales tenían una lectura opuesta de igual ganancia.
- 4: en 45 de 52 excepciones la operación frecuente no tenía fallos visibles.
- 5: en 65 de 115 variaciones con ganancia suficiente el rasgo decisivo no entró en el camino.

## Diseño mínimo

Una sola noción, la **frontera** (valores ya vistos con ese mismo resultado), se aplica a objetos, contraste y vetos.

| # | Cambio | Reutiliza |
|---|---|---|
| 1 | El objeto responde con sus cuatro últimos resultados aunque caduquen los episodios. Guarda su frontera por contenido, con tope. Mientras nombre una referencia, `m13_ref` la conserva, así que el mismo contenido recupera el mismo número | `recent`, `Object.border`, identidad por contenido |
| 1 | Tras una refutación deja de ahorrar la búsqueda. Lo que conserva y ya no está en el registro vivo compite como otra lectura, sin repetir episodios | `combine` |
| 2 | Una lectura fuera de su frontera es **ajena**. Orienta si nada propio responde. Si hay una lectura propia, favorable y segura, no puntúa | `sure`, `SURE` |
| 3 | Ganancias iguales con sentidos opuestos no eligen rasgo: queda la lectura anterior. Un veto por condición exige que sus fallos cubran el caso presente | `contrast`, frontera |
| 4 | Un fallo fuera de la frontera del objeto la confirma y no resta fiabilidad. Un éxito fuera la amplía | `_shape` |
| 5 | La región se elige con el mismo contraste sobre sus rasgos interiores. Cada nivel paga por los candidatos examinados en él | `contrast`, `attend`, `pertinent` |

## Qué no se toca

- Sueño, latencia, podas, ventana de 64, `CAPACITY`, `SURE`, `AGAINST`, `OPEN`, `CHAIN` y `WORK`.
- El motor sin la opción `integrated`, `metacognition.py`, `trajectory.py` y el diálogo.
- La agrupación por operación anterior. Siete excepciones estaban guardadas tras la otra variante y seguirán sin leerse.

## Riesgos previstos

- **Un objeto antiguo puede estar equivocado.** Habla como conjetura y un solo fallo dentro de su frontera le quita la seguridad.
- **La frontera va rasgo a rasgo.** No detecta una combinación nueva de valores ya vistos.
- **Con poca evidencia, una respuesta correcta puede quedar como ajena.** Por eso solo cede ante una lectura propia segura.
- **El precio por nivel admite antes un rasgo interior.** La fórmula no cambia, pero sí el número de candidatos que cuenta.
