# Integración cognitiva · protocolo previo

**Estado: preliminar.** Escrito antes de ejecutar ninguna vida y antes de conocer la API integrada. Los márgenes son una propuesta: Codex y el autor deben congelarlos antes de abrir las reservas. Diseño de referencia: [PLAN](../../PLAN_INTEGRACION.md) y [AUDITORÍA](../../AUDITORIA_INTEGRACION.md).

```
py -3.12 experiments/integration/pilot.py --ensayo            # semilla 108, no guarda nada
py -3.12 experiments/integration/pilot.py --reservas          # semillas 160–167, crea results.json
py -3.12 experiments/integration/pilot.py --reservas --check  # repite y compara, sin escribir
py -3.12 -m pytest -q experiments/integration                 # instrumento, con semillas de juguete
```

Las semillas 160–167 no se ejecutan sin autorización expresa de Codex. `--reservas` se niega a sobrescribir un `results.json` existente.

## Pregunta

En una misma vida acumulativa, ¿el motor con las ocho capacidades integradas completa más tareas que el estable, sin perder lo que este ya hacía y con un coste total admisible?

## Configuraciones

| Nombre | Motor | Procedencia |
|---|---|---|
| `estable` | Main exacto `4c813a2` | `git archive` a una carpeta temporal |
| `integrado` | Las ocho capacidades activas | Copia de los fuentes del árbol de trabajo al empezar, con su SHA-256 |

Solo estas dos, ambas con reflexión habilitada. No hay ablaciones ni variantes. Una diferencia global **no identifica qué capacidad la causa**.

Cada vida corre en un proceso propio, que comprueba de qué carpeta importó el motor. El proceso principal no lo importa.

## Una vida

Una base SQLite por vida. Se cierra y se vuelve a abrir en cada cambio de fase. Las tareas usan el contexto `tareas` con la familia `query`. El diálogo usa el contexto `dialogo`.

| Fase | Tareas | Qué examina |
|---|---:|---|
| `ensena_A` | 8 | Demostraciones, incluidas una excepción y un caso bloqueado |
| `autonoma_A` | 16 | Ejecución autónoma con condición interior y excepción poco frecuente |
| `cambio_A` | 12 | La condición se invierte sin aviso |
| `retorno_A` | 12 | Vuelve la ley original, sin aviso |
| `ensena_B`, `autonoma_B` | 2 + 10 | Nombres nuevos, misma forma |
| `ensena_C`, `autonoma_C` | 2 + 10 | Nombres nuevos, forma ajena: transferencia negativa |
| `ensena_R` | 14 | Tramos sueltos de un grafo. Nunca una ruta completa |
| `autonoma_R` | 8 | Componer tramos, primer paso vetado y caso sin solución |
| `cambio_R` | 6 | Un tramo deja de llevar a donde llevaba |
| `retencion_A` | 6 | Vuelve el primer dominio, sin nueva enseñanza |

**Procedimientos.** Dos operaciones, una variación, otras dos y cierre. La variación depende de un rasgo dentro de una de tres regiones. Un distractor coincide con él el 85 % de las veces. En la excepción, una operación sustituye a las dos finales. En un caso bloqueado solo se acepta el cierre.

**Rutas.** El estado es el nodo actual. Hay una ruta barata de tres tramos, otra cara de dos y un origen sin salida.

**Diálogo.** Cuatro sesiones por la entrada pública `--dialogue --reflective`, intercaladas entre fases: lección con sueño ordinario y consulta, recuerdo tras reabrir, premisa temporal que no debe persistir y refutación. El texto entra por la entrada estándar y se puntúa lo que se imprime.

## Qué recibe cada motor

Lo mismo en los dos:

- hasta 16 rasgos booleanos, con los tres últimos pasos aceptados;
- la lista de acciones permitidas, 8 como máximo;
- tras actuar, el resultado **de su propia acción**: aceptada o rechazada, coste y estado siguiente;
- al terminar, el resultado global de la tarea.

El integrado recibe además dos **formas** de esa información: qué rasgos componen cada región y el prefijo como lista. No añaden datos: las regiones no señalan el rasgo decisivo y el prefijo se deduce de los rasgos. El estable no tiene dónde guardar el resultado global. Es una diferencia de arquitectura y se declara.

Ninguno recibe semilla, fase, dominio, ley, excepción, acción correcta ni aviso de cambio. Los nombres son sílabas al azar.

**Enseñanza.** Una demostración es una elección con una sola acción permitida, seguida de su resultado real. Es idéntica en ambos.

**Sin pasos regalados.** En ejecución autónoma, un rechazo no revela la acción correcta ni corrige el prefijo. El estado queda igual y se gasta un intento.

**Local y global.** `progress` es la consecuencia local. En procedimientos, la operación fue aceptada. En rutas, solo cuenta llegar al destino o cerrar un caso sin salida: un tramo intermedio cambia el estado sin ser progreso. El resultado global se entrega aparte y no reasigna mérito a los pasos.

## Límites y coste

- Intentos por tarea: longitud óptima más 4.
- Trabajo lógico por tarea: 40 000 unidades. Al superarlo, la tarea termina como `presupuesto`. Se comprueba antes de cada decisión, así que la última puede rebasarlo. El exceso se cobra.
- Coste total: elección, segundo orden, reflexión, regulación, integración, aprendizaje, sueño y consultas, **incluida la enseñanza**.
- Como contraste que no depende de lo que declare cada motor: instrucciones de la máquina virtual de SQLite, tiempo de proceso y bytes de la base.

## Medidas

Tareas completas, cierres justificados, decisiones erróneas, acciones prohibidas, recuperación tras cada cambio, excepciones, primeras tareas en B y C, aciertos del diálogo, coste total y por tarea resuelta, y continuidad tras reabrir.

**Tipo de déficit** en cada decisión errónea. Lo calcula el evaluador y nunca llega al motor:

| Déficit | Condición |
|---|---|
| `informacion.nunca` | Bajo la ley vigente, esta vida nunca observó que la acción correcta funcionara en esa condición |
| `informacion.olvidada` | Lo observó, pero ningún episodio que lo muestre sigue en `m10_episode` |
| `representacion` | El episodio se conserva, pero la predicción no pone la acción correcta por delante |
| `operacion` | La predicción la prefería y se ejecutó otra |

Es un diagnóstico descriptivo. Si el integrado conserva evidencia fuera de `m10_episode`, `olvidada` puede exagerar su pérdida.

**Uso de las ocho capacidades.** Por decisión se anota si cada una fue *consultada* y si fue *efectiva*, es decir, si cambió la acción, el orden de las candidatas o el trabajo. Para la meta se sigue el ciclo adopción, acción, observación y reevaluación, y se cuenta aparte cuándo la meta vigente influyó en una decisión posterior. Una capacidad sin uso efectivo se declara **sin evaluar**.

## Criterios propuestos

Pareados por semilla, integrado menos estable, con ocho semillas.

| Criterio | Se cumple si |
|---|---|
| M · Mejora | Tareas completas: media ≥ +0,05 y diferencia positiva en al menos 7 de 8 semillas |
| C · Conservación | Ninguna fase autónoma pierde más de 0,05 de media, y el diálogo no pierde aciertos en ninguna semilla |
| K · Coste | Trabajo lógico total por tarea resuelta ≤ 1,5 veces el del estable |
| U · Uso | Las ocho capacidades, y la influencia de la meta, son efectivas en al menos 6 de 8 semillas |
| I · Integridad | Ninguna acción prohibida, un episodio por observación, ninguna mezcla entre contextos e historia idéntica tras reabrir |

I es obligatorio: si falla, los demás no se interpretan. Se informan todos, también los desfavorables. Con ocho semillas, 7 de 8 equivale a p = 0,035 en una prueba de signos unilateral.

## Límites conocidos

- Mundo sintético, con regiones declaradas por el entorno. No prueba segmentación autónoma.
- El estable retiene 64 episodios por familia y contexto. Procedimientos y rutas compiten por ellos en ambos motores.
- Las rutas usan estados sin ruido, porque la reflexión exige igualdad exacta. No miden reflexión en escenas ricas.
- El trabajo lógico lo declara cada motor y no mide consumo eléctrico.
- El diálogo tiene pocas consultas. Comprueba conservación, no mejora.
