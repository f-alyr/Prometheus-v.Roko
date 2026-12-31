# Integración cognitiva

**Estado.** Implementada, con pruebas unitarias. Capa opcional, apagada por defecto. [Evaluación conjunta reproducida](experiments/integration/README.md). Antecedentes en la [auditoría](AUDITORIA_INTEGRACION.md) y el [plan](PLAN_INTEGRACION.md).

## 1. Contrato de uso

```python
from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine.metacognition import Regulation

with AssociativeEngine("vida.sqlite", context="procedimientos") as engine:  # Contexto dedicado.
    r = Regulation(engine, integrated=True)
    task = r.begin()
    choice = r.choose("query", {"luz": True}, ("abrir", "girar"), reflect=True, task=task,
                      regions={"puerta": {"cerrada": True, "roja": False}})
    if choice["integration"]["abstain"]:
        r.discard(choice)                      # No se ejecutó nada: sin crédito.
    else:
        r.learn(choice, False, 3, successor={"luz": False}, local=True)
    r.finish(task, None)                       # Resultado global, aparte de los pasos.
```

| Llamada | Contrato |
|---|---|
| `Regulation(engine, integrated=True)` | Activa la capa. Solo interviene en la familia `query`. Sin la opción no se crean tablas `m13_*` ni se carga el módulo |
| `begin()` | Abre una tarea y devuelve su identificador |
| `choose(..., task=, regions=, integration_budget=)` | Acciones y señales, como en el estable. `regions`: hasta 4 regiones con nombre, cada una con 1 a 16 rasgos booleanos. El nombre de región no admite `.` ni `#` |
| `learn(..., successor=, local=)` | Un solo crédito por elección. `local` es la consecuencia observada del paso |
| `discard(choice)` | Retira una elección no ejecutada, sin crédito |
| `finish(task, outcome)` | `True`, `False` o `None` (desconocido). No modifica ningún paso |
| `pending()`, `tasks()` | Elecciones sin resolver y tareas, leídas de SQLite. Sirven para reanudar |
| `inspect()["integration"]` | Objetos, referencias, tareas, contadores acumulados y bytes |

**Consecuencia local.** Pasar explícitamente `local=None` deja el resultado local indeterminado. Si se omite `local`, se deduce solo de lo observado:

| Observación | `local` |
|---|---|
| Hubo progreso | `True` |
| Sin progreso y el estado cambió | Indeterminada. No cuenta a favor ni en contra |
| Sin progreso y sin cambio, sin sucesor o con sucesor omitido | `False` |

**Tarea.** El motor lleva el prefijo con las operaciones que tuvieron efecto. Un intento sin efecto queda como evidencia y no avanza el prefijo. Solo se admite un paso sin resolver por tarea.

**Traza.** `choice["integration"]["coverage"]` da el estado de `modulation`, `contrast`, `reference`, `resolution`, `procedure`, `prefix`, `reflection` y `goal`:

- `absent`: no hubo nada que consultar.
- `consulted`: se consultó sin apoyar la acción elegida.
- `used`: apoyó la acción elegida o, en el contraste, restringió alguna.

La traza describe la única decisión real. `used` no prueba que sin esa capacidad se hubiera elegido otra acción. No se emite ningún nivel superior.

**Coste de una decisión.** `choice["work"] + choice["intervention"]["work"] + choice["reflection"]["work"] + choice["integration"]["work"]["total"]`. `reflection` puede faltar. El trabajo de `learn` queda en `choice["integration"]["learning_work"]`, y los acumulados por contexto, en `inspect()["integration"]["totals"]`. `audit_work` vale siempre 0 y se conserva por compatibilidad.

**Terminal.** `--dialogue --integrated` activa la capa e incluye `--reflective`. `--operations --integrated` muestra lo guardado. En la API de diálogo, `Regulator(engine, reflective=True, integrated=True)`.

## 2. Recorrido de una decisión

El código está en [integration.py](integration.py). [Regulation.choose](metacognition.py) lo llama antes de registrar la elección, y `learn` lo cierra en la misma transacción.

| Capacidad | Qué hace | Origen |
|---|---|---|
| Modulación | Encadena hasta cuatro rasgos que cambian la consecuencia local de cada acción | `invariance.pertinent` |
| Contraste | Restringe una acción contradicha | `Motor.supported` y la racha de `trajectory.reflect` |
| Referencias | Da un identificador por región y contenido canónico, único en su contexto | `Form.fold`, sin su jerarquía |
| Resolución | Si hay duda, abre hasta dos regiones, solo donde el contraste ya destaca | `Arm.answer` |
| Procedimientos | Si hay duda por nombres, pregunta por roles a pasos con otros nombres | `abstraction.shape`, `Mind.guess` |
| Prefijación | Reutiliza condiciones ya halladas y evita repetir su búsqueda | `Object`, `pick` |
| Reflexión | Aporta sus rutas como una lectura más | `trajectory.reflect`, sin cambios |
| Metas | Continúa la ruta adoptada desde su estado meta | `m12_trace`, `_settle`, `trajectory.reflect` |

**Sin prioridad fija.** Cada fuente da progreso, tasa y coste en la misma escala. `attend` reparte una unidad entre las lecturas de cada acción según su fiabilidad, y `select` elige. Leer dos veces la misma evidencia no la suma. Una ruta indirecta sustituye a la lectura inmediata de su primera acción, porque ya incluye esos episodios.

**Restricción común.** Una acción queda contradicha si fallaron sus dos últimas consecuencias en ese estado exacto, o si una condición pertinente deja su progreso en 0,25 o menos. Entonces no recibe apoyo de objetos, roles, rutas ni metas, y se excluye mientras quede otra acción. También descarta las rutas que pasan por ella. Si todas están contradichas, `abstain` es `True`.

**Meta vigente.**

1. **Adopción.** La ruta que apoya la acción elegida fija su primer estado sucesor como meta.
2. **Acción y observación.** `learn` compara el sucesor real por igualdad exacta.
3. **Reevaluación.** En la decisión siguiente, si el estado es la meta, `trajectory.reflect` comprueba de nuevo los enlaces restantes con las observaciones actuales. La continuación compite aunque no se pida reflexionar.

La meta se suelta si el estado es otro, si falla un enlace, si cambia la tarea o si hubo otra decisión en medio. Tras un reinicio se lee de SQLite. No hay pila de metas.

**Crédito.** Una elección se resuelve una vez. Ese resultado actualiza el episodio, el paso y los objetos cuyas condiciones cumple. El resultado global solo cierra la tarea.

## 3. Persistencia

| Tabla | Contenido | Límite por contexto |
|---|---|---|
| `m13_step` | Paso, prefijo, consecuencia local y traza | 64 resueltos, 4 por estado exacto, 4 trazas |
| `m13_ref` | Contenido de cada región | Caduca con el último paso que la usa |
| `m13_object` | Condiciones y procedencia de los cuatro últimos resultados | 64 |
| `m13_task` | Prefijo ejecutado y resultado global | 64, primero caducan las cerradas |
| `m13_total` | Contadores de uso y trabajo | Uno por nombre |

Un objeto cuya procedencia ha caducado deja de usarse. Con `write_enabled=False` se registran los pasos, pero los objetos ni se escriben ni se consultan.

## 4. Comprobaciones

- **Pruebas dirigidas.** 145 correctas, 48 de ellas en [tests/test_integration.py](tests/test_integration.py). Tras corregir la atribución en búsquedas sin respuesta pasaron los 50 casos dirigidos y la suite completa de 477 pruebas.
- **Opción apagada.** En 12 secuencias aleatorias de regulación y 24 de diálogo, las elecciones, las respuestas y el volcado de SQLite coincidieron con `4c813a2`.
- **Incidencia en la elección siguiente.** Las pruebas comparan la misma situación con y sin meta vigente, reflexión, experiencia de roles o apertura de regiones. En los cuatro casos cambia la acción.
- **Coste en datos sintéticos.** No es una evaluación de rendimiento:

| Señales, regiones, acciones | Trabajo medio de la capa | Máximo | Primer orden | Lecturas incompletas |
|---|---:|---:|---:|---:|
| 6, 2, 4 | 518 | 1055 | 485 | 0/100 |
| 16, 4, 8 | 556 | 1140 | 579 | 9/100 |

## 5. Límites

- **Metas y rutas exigen estados idénticos.** Un rasgo irrelevante que cambie impide continuar la meta.
- **Búsquedas sin respuesta.** Antes de congelar, Claude detectó que cinco o siete consultas fallidas podían impedir recuperar un hecho conocido. Las señales de actividad no identifican la pregunta. Ahora se registra la falta de progreso, pero la búsqueda sin respuesta deja la pertinencia local de explorar indeterminada. Dos pruebas de regresión cubren ambos casos. La abstención por opciones contraindicadas se mantiene.
- **El diálogo apenas ejercita la capa.** Solo hay dos operaciones, `evoke` y `explore`. No acredita procedimientos largos.
- **Hipótesis pendientes en diálogo.** El vínculo con su ensayo sigue en RAM, como en el estable. Tras reiniciar, su tarea queda abierta sin crédito.
- **Ventana de 64 pasos.** Con muchos contextos o posiciones puede faltar evidencia. Es el límite estable, sin ampliar.
- **El contraste es voraz.** Puede no ver una condición que solo aparece al combinar dos rasgos.
- **Los roles no transfieren condiciones ni excepciones,** y pueden perjudicar si la forma del dominio nuevo difiere.
- **La búsqueda reparte el presupuesto entre acciones.** Con ocho acciones, algunas lecturas quedan incompletas. `incomplete` las enumera.
- **El trabajo es lógico.** No mide CPU, energía ni el borrado de filas caducadas.
- **Los umbrales 0,75 y 0,25** proceden de los pilotos y no se han ajustado. La media geométrica que valora una ruta es heurística.
