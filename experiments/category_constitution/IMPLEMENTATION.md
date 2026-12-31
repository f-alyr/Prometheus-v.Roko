# Constitución categórica · implementación

Motor sobre `212aeff`. Cambia [integration.py](../../integration.py) y una línea de [metacognition.py](../../metacognition.py). Pruebas en [test_constitution.py](../../tests/test_constitution.py). El contrato de trazas es el de la [auditoría](AUDIT.md), §3. Donde haya diferencias, vale este documento.

**Estado.** Implementado y con pruebas unitarias. **No se ha ejecutado ninguna vida**, así que no hay evidencia de mejora en el mundo experimental.

## Dónde está cada cosa

| Función | Papel |
|---|---|
| `Contents.trait`, `Contents.value` | Valor de un rasgo o de una relación en un estado: sí, no o desconocido |
| `Contents.fold` | Reexpresa unas condiciones con las relaciones ya nombradas. Da la identidad: lo mismo dicho de otra forma no crea otro objeto ni otra relación |
| `_perceive`, `_encounter` | Acceso por atención, y reconocimiento o aproximación con su residuo |
| `_view`, `_search`, `_holds` | Los operadores de siempre, que ahora también ven `c.#id` |
| `_uses` | Qué relaciones sostuvieron la acción elegida |
| `_constitute` | Revisión por consecuencias, recurrencia y formación |
| `_common`, `_name` | Qué comparten dos lugares, y cómo se guarda |

## Precisiones y desviaciones

- **Una formación por resultado.** Primero se nombra el rasgo interior. La conjunción que lo contiene puede nombrarse con un éxito posterior y ya se apoya en él. Así aparece el nivel 2.
- **Uso en sentido estricto.** Solo cuenta si `c.#id` está en el camino. Los objetos formados antes que la referencia conservan sus palabras (`d.uno.x`), y usarlos no es usar la referencia.
- **Aproximar solo quita el veto por condición.** No convierte en ajena una lectura que el registro propio ya cubre. Esa regla sigue siendo la de la restauración.
- **También se confirma un fracaso anticipado.** Amplía la frontera igual que un éxito anticipado.
- **Lugar indiferente.** Si una operación funciona con ambos valores en el mismo lugar, este no respalda la relación.
- **Un resultado cuenta una sola vez** en el respaldo reciente de cada relación. Un lugar nuevo o invertido también aporta un acierto a ese respaldo, sin sumar en `hits`.
- **Sin presupuesto, se omiten.** `incomplete` incluye entonces `"constitution"` y el contraste sigue como antes.
- **Objetos nuevos.** Se guardan ya reexpresados, de modo que nombran `c.#id`.
- **Trabajo de aprender.** `m13_total` acumula en `work.constitution` lo gastado al decidir y al aprender, incluso antes de que exista ninguna referencia.
- **`inspect()["stored"]`** solo incluye `m13_relation` cuando tiene filas.

No cambian constantes, ventanas, presupuestos, sueño ni firmas públicas.

## Comprobaciones

- **Suite unitaria:** 468 pruebas correctas, 444 previas sin modificar y 24 nuevas.
- **No ejecutadas:** las pruebas de `experiments/`, porque recorren vidas de la semilla 109.

Las pruebas nuevas cubren formación y procedencia, reentrada sin abrir la región, nivel 2 usado, ciclo corrupto, residuo, excepción frente a refutación, latencia y recuperación con valor invertido, topes, persistencia, contextos separados y reversión de transacciones.

**Sondas sintéticas de desarrollo.** Compararon la misma experiencia con y sin formación. Son casos construidos por quien hizo el motor: orientan, no evalúan.

| Sonda | Con referencias | Sin ellas |
|---|---:|---:|
| Aprender dos operaciones nuevas sobre una distinción ya nombrada, 40 semillas: aciertos | 345 de 480 | 338 de 480 |
| Semillas mejores, iguales y peores | 9, 29, 2 | — |
| Trabajo de decidir en esa sonda | 120 455 | 122 158 |
| Flujo aleatorio de 600 pasos: trabajo medio por decisión | 884 | 802 |
| Mismo flujo: trabajo medio al aprender | 41 | 42 |
| Mismo flujo: decisiones incompletas | 49 | 43 |

En el flujo aleatorio las elecciones divergen, así que la diferencia de trabajo no se debe solo a las referencias.

## Límites

- **El efecto esperable es pequeño.** Donde ya hay un objeto fiable, la referencia no añade nada. Ayuda al aprender una operación **nueva** sobre una distinción conocida.
- **Puede encarecer decisiones.** Cada referencia es un candidato más, y con el presupuesto justo deja más lecturas incompletas.
- **Tras invertirse la ley se vuelve latente justo cuando podría ayudar.** Se recuperó con la misma identidad, pero solo cuando la evidencia nueva dominó la ventana (unas 25 rondas en la prueba).
- **Puede nombrar una correlación.** Ocurrió en una prueba: un rasgo coincidía siempre con el decisivo y se nombró el equivocado. Solo la experiencia que los separe lo corrige.
- **El residuo se conserva y se informa, pero no decide por sí mismo.** Si una diferencia se repite, es el contraste sobre los pasos quien puede encontrarla.
- **No transfiere a regiones con otros nombres,** ni cambia la agrupación por operación previa que limita las excepciones.
- **Diagnósticos anteriores.** `experiments/diagnostics/detail.py` llama a `_holds` con un lector propio que no conoce `c.#id`. Fallaría si se aplicara a una base con objetos que las nombren.

Las reglas de formación, acceso y revisión son programadas. Qué relaciones existen, con qué contenido y dónde valen procede de las consecuencias.
