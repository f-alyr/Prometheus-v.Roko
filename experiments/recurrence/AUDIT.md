# Auditoría: de la formación de objetos perceptivos a los procedimientos

Lectura de código, sin volver a ejecutar versiones antiguas. `P/` es el paquete del prototipo ZIP verificado en `HISTORY_MCE.md`. No se repiten las auditorías de [resolución](../invariance/AUDIT.md) ni de [poda](../retention/AUDIT.md). El corpus teórico es privado: solo se citan secciones.

**Conclusión.** La historia del motor ya repite un mismo esquema en cada nivel: agrupar lo que recurre, separar núcleo y periferia, y exigir al menos dos apoyos. Pero cada nivel lo **vuelve a escribir** con código, umbrales y vocabulario propios. Ninguna versión aplica *la misma función* a objetos, pasos y formas. Eso es lo que prueba este piloto.

## Cómo se formaban objetos y procedimientos

| Versión | Objetos | Procedimientos | Límite |
|---|---|---|---|
| Prototipo | `P/operators/object_crystallization.py:126`: rasgos nucleares por peso, el resto periferia. `symbolic_stabilizer.py:156`: frontera núcleo, periferia y excluidos | `operation_crystallization.py:110`: requisitos por rol, **construidos sobre los cristales de objeto** (l. 144) | Pesos y umbrales escritos (0,75, 0,45). Verbos en una lista cerrada (`action_abstraction.py:38`). Una operación es un verbo, no una secuencia |
| `e28ed61` | `operators/pattern_recognition.py`: patrones lingüísticos con expresiones regulares | Ninguno | Reconoce, no induce |
| 0.9 `1a7f736` | `associative.py`, `frames`: huecos que varían por separado | `compose`: dos pasos iguales a otra relación. `memory/skills.py`: rutas con dos demostraciones y guardas | Un contraejemplo veta. No hay excepciones dentro de una regla |
| Actual | Los mismos, y `abstraction.py:27` (`shape`): forma sin nombres | `second_order.py:67` (`induce`): pares con guarda. `examples/sleep_macro.py:58`: macros al dormir | Longitud dos. La guarda es lo común a los éxitos, sin contrastar con los fallos |
| Pilotos | `invariance/pilot.py:146` (`contrast`), `retention/pilot.py:128` (`Keep`) | No aplicado: solo juzgan validez | Es el mecanismo más general, y nunca había visto una secuencia |

El prototipo sí apilaba niveles (rasgos, objetos, operaciones). Lo que no hacía era aprender de resultados ni conservar la misma operación al subir.

## Qué se reaprovecha

| Pieza | De dónde | Uso aquí |
|---|---|---|
| Contraste y pertinencia | `invariance`: `contrast`, `pertinent` | Única forma de encontrar condiciones y excepciones, despierto y dormido |
| Control completo | `retention`: `Keep("sin_sueno")`, sin modificar | Responde «¿sigue esta operación?» para cada candidata |
| Dudar y volver a mirar | `Keep.answer`, entrada `out` | La latencia usa esa vía, con un conjunto recalculado cada vez |
| Resoluciones y mundo | `invariance`: `Form`. `localized`: hojas y trayectorias | Mismas tres representaciones |
| Numerar por aparición | `abstraction.shape` | Describe un paso por lo que se repite. Se reescribe para secuencias |
| Fiabilidad | `trajectory`: `CAPACITY` y fórmula de `strength`. `localized`: `SURE` | Un objeto responde solo si sus cuatro últimas pruebas lo sostienen |
| Núcleo, periferia y frontera | Prototipo, solo el principio | Condiciones, valores compatibles ya vistos y rechazo de lo no visto. Sin pesos ni categorías |
| Regulación | `metacognition.Regulation`, familia `sleep` | Cuándo dormir |

## Corpus consultado

§3 (constitución de objetos), §5 (representar conserva operaciones), §11 (acceso distinto de memoria), §12 (estabilizar, cristalizar, enfriar), §14 (transferencia), §17 (compresión y atajo), §20 (coste de aprender cuándo parar) y §44 (ensayos adversos). Consecuencias para el diseño:

- **§11 y §12:** la latencia toca el acceso y nunca los contadores. Una contradicción reabre el objeto.
- **§12:** no se llama compresión a un ahorro si no se cuentan también el representante y sus procedencias. De ahí el criterio B.
- **§14:** la forma propone, y el resultado observado decide.
- **§20:** aplazar siempre impide saber si dormir servía. Por eso cada acción se prueba una vez en cada estado.

## Qué no se recupera

Los umbrales y verbos del prototipo, la entropía como prueba de calidad, el veto por un solo contraejemplo, la inhibición persistente de `retention` y sus ventanas de crédito solapadas.
