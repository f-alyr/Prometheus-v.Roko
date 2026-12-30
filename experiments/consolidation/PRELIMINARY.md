# Consolidación selectiva · análisis preliminar

**Lectura provisional: desfavorable.** En la semilla de depuración, reorganizar una región cuando el motor lo decide cuesta mucho menos que la política global anterior, pero **no supera a la vigilia**. Es una sola semilla y no es evidencia. Las reservadas 80–87 no se han abierto y no existe `results.json`.

[Protocolo](PROTOCOL.md) · [Auditoría](AUDIT.md) · [Código](pilot.py) · [Pruebas](test_consolidation.py)

## Criterios en la semilla 103

| | Abre | Dato |
|---|---|---|
| **C** Capacidad | Sí | Mayor pérdida: 2,9 puntos en `tras_cambio`. `tarea`: −0,8 en `continuo` y 0 en `redundante` |
| **T** Transferencia | Sí | 72,3 % inmediata, igual que la vigilia. Sin fuente, 61,7 % |
| **V** Vigilia | **No** | Coste 1,18 veces en `continuo`, sin ganar tareas. 1,03 en `redundante` |
| **G** Global | Sí | Coste 0,37 y 0,22 veces, conservando tareas |
| **L** Localidad | **No** | 1,10 veces `global_regulada` en `continuo`. 0,94 en `redundante` |
| **A** Aprender cuándo | **No** | 0,76 veces intervenir siempre, pero 1,03 veces elegir al azar |
| **N** Necesidad | **No** | Elige consolidar 18 veces sin explorar. Proporción 15,8 % frente a 12,4 %: 3,4 puntos de los 5 exigidos |
| **B** Bytes | **No** | 1,02 veces en ambos |

Con una semilla, «7 de 8» se reduce a esa única semilla.

## Coste y capacidad

En `referencia`. «Despierto» es el total menos control y sueño.

| Flujo | Brazo | Tarea | Total | Despierto | Control | Sueño | Consolidaciones |
|---|---|---:|---:|---:|---:|---:|---:|
| `continuo` | `vigilia` | 84,4 % | 1 312 659 | 1 312 659 | 0 | 0 | 0 |
| | `local` | 83,6 % | 1 544 341 | 1 328 563 | 35 522 | 180 256 | 24 |
| | `global_regulada` | 83,9 % | 1 399 329 | 1 257 531 | 14 023 | 127 775 | 10 |
| | `local_azar` | 83,4 % | 1 505 891 | 1 284 732 | 3 308 | 217 851 | 48 |
| | `local_siempre` | 81,9 % | 2 025 614 | 1 419 080 | 3 408 | 603 126 | 236 |
| | `global` | 83,6 % | 4 156 825 | 1 518 044 | 136 781 | 2 502 000 | 207 |
| `redundante` | `vigilia` | 89,6 % | 1 035 634 | 1 035 634 | 0 | 0 | 0 |
| | `local` | 89,6 % | 1 068 869 | 864 760 | 55 926 | 148 183 | 29 |

En `explicita`, `local` conserva la capacidad y cuesta 1,07 y 1,18 veces la vigilia. En `estricta`, 1,11 veces.

## Qué sugiere

- **Consolidar puede ahorrar trabajo, pero no lo paga.** En `redundante`, `local` trabaja despierto un 16,5 % menos que la vigilia. Ahorra 170 874 unidades y gasta 204 109 en conseguirlo. En `continuo` ni siquiera ahorra.
- **Más consolidación no es mejor.** `local_siempre` pierde 2,5 puntos en `continuo` y aumenta también el trabajo despierto.
- **El motor tiende a no intervenir.** En `continuo` prescinde o aplaza 108 de 132 veces. Es coherente con su experiencia: a largo plazo progresa el 33 % de lo consolidado, el 35 % de lo aplazado y el 44 % de lo prescindido. Esas tasas son descriptivas, no causales.
- **Aprender cuándo no se distingue del azar.** Lo que ahorra frente a intervenir siempre puede deberse solo a intervenir menos.
- **La ampliación se usa.** Hubo 18 en 24 consolidaciones en `continuo`, con 33 episodios de media al terminar y 6 de 16 regiones. No hay un brazo que mida si aporta.

Si las semillas reservadas lo confirman, la conclusión fijada de antemano es: mejora frente a la global, **sin motivo para consolidar** en estas tareas. Es compatible con la auditoría: contraste, prefijación y latencia ya cubren esa función.

## Correcciones después del primer ensayo

El protocolo no cambió, y ningún margen, tamaño, plazo ni mecanismo se ajustó tras ver resultados.

1. **Categoría de coste.** Reactivar un objeto durante la consolidación se anotaba como `registro` y no como `sueno` (4 unidades de 180 256 en `local`, `continuo`). Lo detectó una prueba. Totales, crédito, decisiones y criterios quedaron idénticos.
2. **Procesos del ensayo.** Usa 2 en vez de 4, para que la prueba de determinismo lance dos a la vez sin pasar de 4. La medición sigue con 4.

## Precisiones de lectura

- **Reflexión.** Se usa `Regulation` con su segundo orden, pero no la simulación de secuencias (`reflect=False`, como en los pilotos previos). Activarla añadiría hasta 4360 unidades por decisión. Que ayude queda **sin probar**.
- `local_siempre` y `local_azar` no pagan `Regulation`. Es deliberado: aprender cuándo debe compensar también su propio coste.
- Los brazos difieren en cuántas decisiones toman, porque aplazar conserva la necesidad y prescindir la descarta.
- `global` conserva además el regulador y el crédito de `recurrence`. La localidad se juzga con `global_regulada`, no con `global`.
- En la variante sin localidad cambian juntos la región, los episodios (hasta 64 por grupo) y la unidad de crédito (tareas, no visitas).

## Verificación

- 14 pruebas superadas en 22,5 s, solo con la semilla 103. Cubren uso exclusivo del pasado, crédito disjunto, cargo único de la intervención, localidad, conservación en disco, ampliación, controles, lectura de criterios, repetición con otra semilla de *hash* y `--check` sin escritura.
- Ensayo: 11,6 s con 2 procesos y 21,1 s de proceso. Para ocho semillas y 4 procesos se estima cerca de 45 s, bajo el límite de 360 s. La medición y `--check` no se han ejecutado.
