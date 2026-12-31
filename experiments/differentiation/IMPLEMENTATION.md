# Diferenciación relacional · de la auditoría al motor

Base `212aeff`. Todo el cambio de motor está en `integration.py`. No se ejecutaron vidas ni reservas. **Esto no valida la hipótesis:** las pruebas son unitarias, con mundos mínimos escritos por el mismo autor que el motor. La evaluación corresponde al piloto.

## Qué hace ahora

- **Percibe antes de saber.** `_perceive` compara los últimos estados de la tarea y `differ` describe el recorrido de cada nombre, sin usar resultados. La lectura se guarda en `m13_step.change` al elegir, antes de la consecuencia.
- **Un solo comparador.** `undergone` pregunta si algo sigue igual, y repite la pregunta sobre su propia respuesta. Alcance: tres transiciones (`REACH`), como `p.1` a `p.3`.
- **Reconoce sin nombres.** Cada nivel es un contenido de `m13_ref`. Idéntico contenido, misma referencia. No hay tabla de correspondencias.
- **Mismos operadores un nivel más arriba.** `related` traduce un paso a papeles y diferencias. `_judge`, `_search`, `_within` y `_shape` se reutilizan sobre él. Las relaciones son filas de `m13_object` con la familia `query~`.
- **Recursión.** `m13_step.held` anota las relaciones cumplidas en un paso, y el siguiente las ve como otra región.
- **La diferencia abre la duda.** `_met` pregunta si el acierto propio ocurrió bajo una transformación como esta. Si no, la acción queda en `doubtful` y se consulta lo relacional.
- **La ignorancia no puntúa.** Fuera de la frontera no hay lectura. Si además hay una relación fiable para ese papel, tampoco conjetura `_form`.

`_relate` nunca veta. Sin una transformación que importe, `_form` responde como antes.

## Cambios respecto a la primera auditoría

1. **Aparecer ya no es cambiar.** En la primera versión, los rasgos del tipo `tras1=a`, que aparecen y desaparecen en cada paso, tapaban toda señal y el resultado quedaba al azar. Ahora se sigue aparte si un rasgo se mostraba (`?`).
2. **La excepción es simétrica.** Al principio solo se reconocía contra una regla favorable.
3. **Las referencias caducan** como las demás. El mismo número solo se garantiza mientras algo guardado lo nombre.
4. Campos añadidos al contrato: `silent`, `complete` y `forms`.

## Qué se comprobó

`tests/test_differentiation.py`, 20 pruebas. Con toda la carpeta `tests`, pasan 464. No se ejecutaron las pruebas de `experiments`.

| Propiedad | Prueba |
|---|---|
| Diferencia guardada antes del resultado y sin él | Sí |
| Lectura igual con otros nombres, otro orden y otra polaridad | Sí |
| Una ley y su contraria se aprenden y pasan a nombres nuevos | Sí |
| Sin ley, no se afirma nada | Sí |
| Aproximación, desconocimiento y excepción se distinguen en la conducta | Sí |
| Inversión de la ley y retorno | Sí, tras 8 casos por transformación |
| Mismo estado visible y otra historia: el hábito no cierra la pregunta | Sí |
| Una relación como condición de otra | Sí |
| Reinicio, caducidad de episodios, base antigua, criterios congelados y topes | Sí |

**Sonda exploratoria** durante el desarrollo, no reproducible desde el repositorio y sin valor de evidencia. Nombres nuevos en cada tarea, tres acciones, seis semillas. Aciertos al primer intento en las tareas 21 a 40, sobre 120:

| Rasgos de ruido | `212aeff` | Actual | Trabajo máximo por decisión |
|---|---:|---:|---:|
| 0 | 40 | 109 | 471 → 1163 |
| 0, con `tras...` | 40 | 109 | 477 → 1179 |
| 1 | 47 | 108 | 471 → 1479 |
| 3 | 35 | 79 | 479 → 1731 |

El azar da 40. Con ruido la mejora baja y varía mucho: con tres rasgos, una semilla se quedó en 7 de 20.

## Programado, adquirido y no demostrado

- **Programado:** comparar igual o distinto, orden temporal, papel por orden de aparición, alcance de tres, descripción por existencias, los cinco estados y la política de lectura.
- **Adquirido:** qué transformación importa, a qué profundidad, para qué papel, con qué respaldo, frontera y excepciones.
- **No demostrado:** que estas relaciones sean categorías. Tampoco que la recursión sea necesaria: en la prueba, la ventana directa también contenía la información. A igual ganancia, la relación anterior se prefiere porque su nombre interno ordena antes, no por una razón aprendida.

## Límites

- Siguen todos los de [identificabilidad](AUDIT.md#límites-de-identificabilidad).
- **La frontera marginal acepta de más.** «Nada cambió» sale como aproximación, no como desconocido, si cada una de sus partes ya se vio por separado.
- **Durante una inversión hay un tramo mudo.** Mientras la evidencia vieja y la nueva se compensan, el estado es `indifferent` y no se orienta.
- **Se necesitan fallos.** Con solo aciertos no hay contraste, y ninguna relación se forma.
- **Los pasos con igual estado visible comparten poda** aunque su historia difiera. No se cambió para conservar las ventanas de la base.
- **Las identidades de relación cambian al formarse otras.** Una condición sobre una relación borrada deja de cumplirse.
- **El trabajo por decisión sube** entre 2,5 y 3,6 veces en la sonda, dentro del mismo límite de 4360. El efecto en la vida completa **no se ha medido** y puede ser negativo.

## Independencia del piloto

El motor quedó terminado antes de que su autor leyera `pilot.py`, que otra instancia escribía a la vez. Después no se modificó el motor. La única diferencia con el contrato que aquel usa es la marca `?`: su función `audited` no la calcula, y daría un falso fallo si una escena mostrara un rasgo solo en algunos estados. En las escenas leídas, los rasgos se muestran siempre.
