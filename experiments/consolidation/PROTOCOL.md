# Consolidación selectiva · protocolo previo

Base `1dd3677`. Núcleo y pilotos anteriores intactos. Auditoría en [AUDIT.md](AUDIT.md). Diseño y criterios se escribieron antes de la primera ejecución. Semillas 80–87 reservadas. Solo se usa la 103, para depurar. Cualquier corrección posterior se explica en [PRELIMINARY.md](PRELIMINARY.md), no aquí.

```
py -3.12 experiments/consolidation/pilot.py            # mide y guarda results.json
py -3.12 experiments/consolidation/pilot.py --check    # repite y compara sin escribir (ignora tiempos)
py -3.12 experiments/consolidation/pilot.py --ensayo   # semilla 103, no guarda nada
py -3.12 -m pytest -q experiments/consolidation        # instrumento, solo semilla 103
```

## Pregunta

¿Puede el motor aprender, con la atención y el aprendizaje que ya tiene, cuándo y dónde necesita reorganizar lo que sabe? No se supone que dormir haga falta: no intervenir es una respuesta válida, y la vigilia es el rival que hay que superar.

## Brazos

Todos comparten contraste, objetos provisionales, latencia y descripción por roles (`PLR` de `recurrence`), los mismos episodios y las mismas tareas.

| Brazo | Qué es | Qué aísla |
|---|---|---|
| `vigilia` | `sin_sueno` de `recurrence`, sin cambios | Control real: no consolida |
| `global` | `completa` de `recurrence`, sin cambios | La política anterior |
| `local` | Intervención en una región, decidida por `Regulation` | **Propuesta** |
| `global_regulada` | Misma decisión y crédito, sobre todo lo pendiente a la vez | Localidad |
| `local_siempre` | Interviene en cada oportunidad que tendría `local` | Aprender cuándo |
| `local_azar` | Elige al azar entre las mismas tres acciones | Aprender cuándo |

Todos en `referencia`. `vigilia` y `local` también en `explicita`. En los flujos estrictos, solo `vigilia`, `global` y `local` en `referencia`.

## Mecanismo de `local`

- **Región.** Las experiencias que siguieron a una misma operación, con nombres o por roles. Es la unidad que el motor ya usa para preguntar.
- **Necesidad.** Una región la acumula cuando un objeto no bastó y hubo que contrastar, o cuando falló. Suma errores y trabajo. Si no hubo nada de eso, no hay decisión ni gasto de `Regulation`.
- **Atención.** Al acabar cada tarea, `attend` elige como mucho una región.
- **Decisión.** `Regulation`, sin modificar, elige según tres señales de esa región (error, duda, trabajo sobre su media). Las señales no llevan nombres.
  - `prescindir`: olvida la necesidad e ignora las nuevas hasta cerrar el plazo.
  - `aplazar`: la conserva, y vuelve a competir al cerrar el plazo.
  - `consolidar`: interviene ahora.
- **Intervención.** El sueño de `recurrence`, limitado a esa región y a sus 16 experiencias más recientes. Se dobla hasta 64 solo si el caso que originó la necesidad sigue sin explicarse o no hubo presupuesto. Un objeto del que ese vecindario no contiene ningún caso no se toca.
- **Nada se borra.** Lo sustituido queda inactivo con su procedencia. Episodios y latencia no cambian. `Regulation` conserva su memoria acotada de siempre.

## Crédito

Cada decisión abre un plazo de 8 visitas reales a su región (en `global_regulada`, 8 tareas). Hasta que se cierra no hay otra decisión sobre ella, así que ninguna visita acredita dos decisiones.

| Horizonte | Visitas | Progresa si, frente a las 8 anteriores de la región |
|---|---|---|
| Inmediato | 1.ª | No acierta menos y no trabaja más |
| Futuro | 2.ª a 8.ª | Lo mismo, sumando el coste de la intervención |

Son dos episodios de `Regulation` en el mismo estado, sin fórmula que los combine. Las visitas anteriores solo sirven de referencia y pueden haber acreditado otra decisión. Lo que ocurre al consolidar no cuenta como acierto. Una decisión sin plazo cumplido al final no recibe crédito.

**Contabilidad aparte.** Decidir, atender y registrar cuesta igual con cualquier acción, por lo que no entra en el crédito. Sí entra en el coste total, igual que toda intervención, acreditada o no.

**Programado:** región, señales, acciones, tamaños 16 y 64, plazo de 8, probar una vez cada acción en un estado nuevo, y qué cuenta como progreso. **Aprendido:** qué acción conviene en cada estado, y los objetos resultantes.

## Flujos

| Flujo | Tareas | Contenido |
|---|---|---|
| `continuo` | 512 | 0–127 dominio A. 128–255 se invierte su ley. 256–383 dominio B, desconocido y con otra forma. 384–447 vuelve A con su primera ley. 448–511 A y B mezclados, la mitad repeticiones |
| `redundante` | 512 | Un dominio estable. Desde la tarea 64, la mitad repite escenas |
| `estricta` | 128 + 128 | De `recurrence`: todos los nombres y leyes nuevos, misma forma |
| `estricta_ingenua` | 128 | Mismo destino, sin fuente |

En los dos primeros, desde la tarea 64, 1 de cada 16 tareas contradice la regla sin aviso. Ese error es irreducible: consolidar no lo arregla, y quien aprenda bien debería dejar de intentarlo. Ningún brazo recibe dominio, fase, repetición ni contradicción.

## Medidas

- **`tarea`**: tareas predichas enteras, paso a paso con el prefijo real. **`inedita`**: igual, en escenas nuevas. **`variacion`**: precisión equilibrada en el paso que depende de un rasgo interior. Las tres excluyen las 16 primeras tareas de cada fase y las contradichas.
- **`excepcion`**: el paso infrecuente (1 de cada 8 tareas), desde la tarea 16.
- **`tras_cambio`**: `variacion` en las 16 tareas tras la inversión y tras el retorno. **`inmediata`**: pasos acertados en las 8 primeras tareas de un dominio nuevo.
- **Coste** lógico total: enseñanza, contenido, lógica, registro, control (atender, decidir y aprender) y sueño.
- **Intervención**: decisiones por acción, exploradas o no, episodios revisados, ampliaciones, regiones distintas.
- **Bytes** de los archivos SQLite.

## Criterios

«Supera»: diferencia media indicada y signo favorable en 7 de 8 semillas. «Conserva»: pérdida media ≤ margen, y ≤ el doble en 7 de 8. «Abarata»: razón media de coste ≤ 0,95 y menor que 1 en 7 de 8.

| | Exige a `local` | Si no se cumple |
|---|---|---|
| **C** Capacidad | Conserva frente a `vigilia`: `tarea`, `inedita` y `variacion` (0,03) y `excepcion` (0,05) en los dos flujos largos, `tras_cambio` (0,05) en `continuo`, `tarea` y `variacion` (0,03) también en `explicita` | Hay deterioro, y ningún ahorro cuenta |
| **T** Transferencia | En `inmediata`: conserva frente a `vigilia` en `estricta` (0,05), y supera en 0,05 a no tener fuente | No conserva la transferencia |
| **V** Vigilia | En `continuo`, abarata frente a `vigilia` o la supera en 0,03 en `tarea`. En `redundante`, su coste no pasa de 1,05 veces | **Reorganizar no hace falta aquí** |
| **G** Global | Abarata frente a `global` y conserva `tarea` (0,03), en los dos flujos | La intervención mínima no mejora la anterior |
| **L** Localidad | Lo mismo frente a `global_regulada` | El ahorro no se debe a la localidad |
| **A** Aprender cuándo | En `continuo`, frente a `local_siempre` y a `local_azar`: abarata conservando `tarea`, o supera en 0,03 | No hace falta aprender cuándo |
| **N** Necesidad | Elige consolidar sin explorar en 7 de 8 semillas de `continuo`, y en mayor proporción que en `redundante` (0,05) | La necesidad no se adquiere, o no distingue situaciones |
| **B** Bytes | Archivo no mayor que el de `vigilia`, en los dos flujos | No hay compresión física |

## Lectura decidida de antemano

- **Resultado positivo** solo si abren C, T y V. Decir que la necesidad se **aprende** exige además A y N.
- Si abre G y no V, es una mejora sobre la política anterior, **no** un motivo para consolidar.
- Si `local` acaba prescindiendo casi siempre, puede ser la conducta correcta, pero no demuestra que consolidar sirva.
- Una medición y una comprobación. Si no es favorable, se documenta y se para. No se ajustan márgenes, tamaños ni plazo.
- Límite: 360 s y 4 procesos.

## Límites conocidos

- `Regulation` es un mecanismo distinto del contraste. Ni siquiera A y N probarían un origen común.
- El crédito compara antes y después, no con lo que habría pasado sin intervenir. La comparación causal es entre brazos.
- La necesidad surge en momentos peores que la media, así que cualquier acción puede parecer buena después.
- Un plazo de 8 visitas puede ser corto para amortizar una consolidación cara, lo que favorece prescindir.
- Una región puede beneficiarse de un cambio en otra. Ese efecto no se acredita.
- Los episodios completos se conservan siempre, por lo que B difícilmente puede abrir.
- Mundo sintético, dos formas de procedimiento y ocho semillas. Sin intervalos de confianza.
