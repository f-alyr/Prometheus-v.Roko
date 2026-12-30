# ¿Bastan los mecanismos categóricos para cristalizar trayectorias?

## Protocolo (escrito antes de ejecutar)

Base 512c0af, motor sin modificar. Ejecutar `py -3.12 examples/category_pilot.py` desde la raíz.

**Mecanismos reutilizados.** `associative.compose` induce `c = b∘a` a partir de triángulos observados, y un contraejemplo la veta. `abstraction.induce` conserva la forma sin nombres y presta soporte a una operación con pocos testigos locales. `ask(situation, record)` y `resolve` regulan el salto por situación. La prueba devuelta contiene la trayectoria. `Regulation` ejecuta, reflexiona y elige si dormir. El experimento solo añade un codificador de transiciones observadas a frases y la política de uso.

**No circularidad.** El extremo de `a;b` no se usa como relación directa: sería cierta por construcción. `c` es otra operación, ejecutada por separado. La equivalencia puede fallar.

**Mundos.** Dos dominios fuente con trayectorias reflexivas ejecutadas y acreditadas. El destino tiene otros nombres aleatorios, un solo triángulo local, un señuelo `d` y cuatro estados donde `c` nunca se probó. La situación son los rasgos que las transiciones conocidas dejan invariantes. 64 tareas, cambios desde la tarea 8, semillas 0–15.

| Condición | Verdad del mundo |
|---|---|
| estable | `c` equivale siempre |
| observable | `c` falla solo en estados con otro valor de un rasgo visible |
| oculto | `c` deja de equivaler en todos, sin señal |
| ambiguo | el testigo local de `c` es contradictorio |
| falso | `c` equivale en el testigo, nunca en los estados de prueba |

**Brazos.** `trayectoria` (reflexión, sin consolidar), `explorar` (Regulation sin reflexión), `sin_fuentes` (duerme solo con el destino), `sueno`, `veto` (como `sueno`, pero cada fallo se enseña como contraejemplo y se vuelve a dormir).

**Coste.** Unidades de los contadores del motor: fuentes, aprendizaje, sueño, guardia (consultas, también las fallidas), deliberación y acciones. Todos los brazos cargan las fuentes; se informa aparte el caso en que solo las paga el sueño. Horizontes 4, 16 y 64. Peso por acción 1 (principal), 10 y 100 (sensibilidad). No se miden E/S ni energía.

**Preferencia.** Regulation, familia `sleep`, recibe resultado final y coste total de `trayectoria` y `sueno` en las semillas 0–7. Se compara su elección con el brazo más barato en 8–15.

**Refutaciones.**
1. Transferencia: falla si `sueno` no salta bien en estable, o si `sin_fuentes` salta igual.
2. Abstención: falla si hay saltos en ambiguo.
3. Validez contextual: falla si en observable el error de un contexto bloquea el otro, o si se repite sin límite.
4. Recuperación: falla si tras un salto erróneo la prueba no permite completar la tarea.
5. Economía: falla si `sueno` no resulta más barato que `trayectoria` con peso 1 en 64 tareas.
6. Preferencia: falla si no coincide con el brazo más barato en las semillas reservadas.

## Hallazgos (después de ejecutar)

[Datos](category-pilot.json). Dos ejecuciones con salida idéntica byte a byte. Entre ambas solo se repartieron las semillas en procesos. La suite completa pasó: 392 pruebas, 4 nuevas.

Aciertos al primer intento sobre 1024 tareas, y coste medio por agente en 64 tareas con peso 1:

| Condición | trayectoria | explorar | sueno | veto |
|---|---:|---:|---:|---:|
| estable | 1024 · 25708 | 1024 · **7750** | 1024 · 16541 | 1024 · 16541 |
| observable | 1024 · 25412 | 708 · 18190 | 912 · 26624 | 1008 · 32657 |
| oculto | 1024 · 25708 | 128 · 28427 | 560 · 32871 | 960 · 39522 |
| ambiguo | 1024 · 25953 | 1024 · 7795 | 1024 · 38172 | 1024 · 38172 |
| falso | 1024 · 25708 | 0 · 29680 | 800 · 37938 | 1008 · 39520 |

`explorar` dejó tareas sin completar en observable (186), oculto (256) y falso (288). Los demás brazos completaron todas. `sin_fuentes` nunca saltó y costó 32–33 mil.

| Refutación | Resultado |
|---|---|
| 1. Transferencia | Superada: 1024/1024 saltos correctos, 0 sin fuentes |
| 2. Abstención | Superada: 0 saltos |
| 3. Validez contextual | **Superada a medias**: 448/448 saltos correctos en el contexto válido tras el cambio, pero 112 errores repetidos en el otro |
| 4. Recuperación | Superada: 800/800 saltos erróneos completados con la trayectoria leída de la prueba |
| 5. Economía | Superada **solo en estable**: −36 %, amortiza hacia la tarea 14. En los otros cuatro casos el sueño cuesta más |
| 6. Preferencia | Coincide en 54/54 comparaciones, con el límite indicado abajo |

**Qué bastó.** Inducción, transferencia, procedencia, abstención y recuperación salieron de mecanismos existentes, sin un módulo de heurísticas. El codificador y la política de uso sí son programados.

**Qué no bastó: olvidar a tiempo.** Ante el cambio oculto hubo 11 fallos seguidos, porque los 8 éxitos previos relajan el umbral. Después el salto se reabrió cada 2 o 3 tareas hasta el final (464 errores en 896 tareas). La reapertura procede de `trajectory.reconsider`, que premia el reconocimiento repetido. `veto` falla una sola vez por agente, pero pierde también los contextos válidos: 160 saltos correctos en observable frente a 576. Ninguna de las dos políticas es adecuada en ambos cambios.

**Estabilidad no es equivalencia.** En falso, el testigo local cumplía `c = b∘a` y el salto falló en todos los estados de prueba. La forma transferida es muy genérica (una operación iguala a la composición de otras dos), así que aporta una conjetura, no una garantía.

**Economía.** En estable la guardia es la mayor partida: 9273 de 16541. Dormir cuesta 1310. Si solo el sueño pagara las fuentes, seguiría ganando en 64 tareas. En observable solo gana con peso 100 (16 y 64 tareas). En la mezcla uniforme de condiciones conviene diferir en todos los horizontes y pesos.

**Límites que rebajan el positivo.**
- `explorar`, que ni duerme ni reflexiona, cuesta menos de la mitad que `sueno` en estable. Allí la consolidación solo gana a un agente que reflexiona en cada tarea sin memorizar la ruta.
- Las semillas cambian nombres y orden, no estructura, y dan secuencias casi idénticas. No equivalen a 16 réplicas y no procede inferencia estadística.
- Por lo mismo, el 54/54 muestra que Regulation retiene costes comparados, no que generalice. Recibe el horizonte como señal y se entrena por condición, dos datos que un agente real no tendría.
- El mundo garantiza que existe una operación directa `c`. No se prueba la invención de atajos ni rutas de más de dos pasos.

## Continuidad

1. Añadir como control una reflexión que memorice su ruta. Si iguala a `sueno` en estable, el ahorro no es atribuible a la categoría.
2. Probar contraejemplos con alcance por situación, entre `sueno` y `veto`. Criterio: un fallo por contexto, sin perder los válidos.
3. Reducir la guardia, por ejemplo consultando solo operaciones no observadas en el estado.
4. Variar estructura entre semillas y ocultar el horizonte a Regulation.
