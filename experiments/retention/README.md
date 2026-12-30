# Retención selectiva e inhibición reversible

**Resultado.** Prometheus redujo la información activa y recuperó parte de lo inhibido. No conservó su capacidad en todos los controles. La reducción tampoco se convirtió en ahorro físico ni en una ventaja general de coste. Mantener aislado el piloto.

[Auditoría](AUDIT.md) · [Protocolo previo](PROTOCOL.md) · [Implementación](pilot.py) · [Pruebas](test_retention.py) · [Datos por semilla](results.json)

Congelación 95e3f90 sobre f6fbd42. Ocho semillas reservadas (40–47), flujos sintéticos de 256 usos completos y control de destino sin experiencia fuente. Todos los brazos de una misma representación ven la misma evidencia. El control estable usa el predictor de 4c813a2 en la tarea binaria del piloto. El control f6fbd42 conserva el árbitro entre fuerza y pertinencia. El candidato de partida usa siempre pertinencia.

## Comparación sobre referencias

Medias por semilla. Fuerza mide precisión equilibrada en la segunda mitad de cada etapa de discriminación contextual. Retorno mide precisión equilibrada durante toda la secuencia A → C → A. Rara mide aciertos desde el uso 56 cuando invertir únicamente el rasgo infrecuente cambia la respuesta. Las aperturas son regiones solicitadas por uso en fuerza. El coste cubre los 256 usos de fuerza, incluyendo registro, contenido, decisión, retención y sueño.

| Variante | Fuerza | Retorno | Rara | Aperturas | Coste lógico |
|---|---:|---:|---:|---:|---:|
| Estable | 68,5 % | 71,7 % | 44,9 % | 0 | 1 316 127 |
| f6fbd42 | 84,5 % | 81,9 % | 76,7 % | 0,299 | 1 118 158 |
| Sin árbitro | 89,7 % | 85,3 % | 91,8 % | 0,450 | 992 405 |
| Anotación selectiva sin sueño ni poda | 92,5 % | 86,1 % | 90,2 % | 0,151 | 1 007 646 |
| Retención con sueño e inhibición | 87,0 % | 84,9 % | 69,7 % | 0,130 | 1 108 419 |
| Sin anotaciones | 86,7 % | 83,9 % | 69,4 % | 0,263 | 1 033 471 |
| Sueño periódico | 90,6 % | 85,1 % | 77,6 % | 0,144 | 885 748 |
| Sin expansión selectiva | 84,7 % | 82,8 % | 79,3 % | 0 | 996 369 |
| Sin reactivación | 50,0 % | 49,7 % | 7,1 % | 0,009 | 790 843 |
| Sin protección por testigos | 85,8 % | 86,0 % | 85,6 % | 0,142 | 976 002 |
| Sin exigir corrección para conservar | 89,0 % | 85,2 % | 73,9 % | 0,142 | 1 151 205 |

## Qué permiten concluir los controles

- **Capacidad.** En fuerza con contenido explícito, la precisión equilibrada pasó de 95,3 % sin árbitro a 88,4 % con inhibición. Excede la tolerancia de tres puntos. Con referencias perdió 2,7 puntos. En el escenario anterior la precisión con referencias pasó de 84,7 % a 84,3 % y la adaptación al cambio oculto tras el primer resultado de 70,5 % a 58,2 %.
- **Abstracción.** Sin sueño, las anotaciones redujeron las aperturas frente a la base y dieron la mayor precisión en fuerza sobre referencias. Este contraste es descriptivo. Con inhibición, retirar las anotaciones apenas restó 0,3 puntos. Prescindir de la exigencia de corrección tampoco empeoró el resultado. No queda aislada una ventaja del criterio de crédito.
- **Resolución.** Se cumplió la prueba de concordancia de esta iteración. La brecha entre formas fue 1,4 puntos y el acierto conjunto fue 88,2 % donde la opaca falló y alguna forma acertó. Parte de la convergencia procede de que empeoró la forma explícita. El protocolo anterior exigía además resistir al distractor en 80 % de las sondas. Aquí solo lo hicieron en 46,5 % y 43,8 % (explícita y referencia). No se demuestra invariancia general.
- **Transferencia estricta.** Tras renovar identificadores y ley, 72,0 % con fuente y 70,3 % sin ella en los primeros 64 usos con realimentación. La ventaja no alcanzó cinco puntos. Tampoco se demuestra transferencia sin ejemplos.
- **Retorno.** En las ocho secuencias con referencias hubo 57 reactivaciones acompañadas de corrección y 12 de deterioro. Hubo 43 correcciones desde el primer cambio. Puede concurrir otra expansión. La precisión asentada al volver A alcanzó 96,8 % frente a 48,8 % sin reactivación y 98,4 % sin sueño. El primer contraste muestra cuánto cuesta bloquear la vuelta después de inhibir, no una ventaja frente a conservar.
- **Señal rara.** Hubo en promedio 18,25 casos decisivos por semilla. La señal era exterior. Su relación estuvo inhibida en el 45,7 % de los usos. Quitar la protección mejoró el acierto en este subconjunto. Una explicación pendiente es que al inhibir más crezca la duda y se consulte con mayor frecuencia lo inhibido. Los testigos protegen aciertos pasados contra la mayoría, sin garantizar que cubran una necesidad futura.
- **Sueño.** En retorno hubo 133,1 sueños por 256 usos, 126,3 elegidos fuera de exploración. Costó 8,6 % más que no dormir y 23,8 % más que el horario fijo. Las ventanas de crédito se solapan. La comparación antes/después no identifica qué decisión produjo un beneficio.

## Actividad y almacenamiento

En fuerza con referencias quedaron 96 elementos activos de media frente a 512 sin árbitro al uso 256, antes de abrir o reactivar. Son ocurrencias visibles en episodios. Ambas formas retuvieron 512 elementos en 64 episodios y 12 162 nodos de referencia. La ocupación media por páginas SQLite del candidato creció de 699 904 bytes al uso 64 a 1 874 944 al 256. La base sin árbitro terminó en 1 697 792. Las copias físicas finales máximas ocuparon 1 994 752 y 1 810 432 bytes respectivamente. No se midió RAM del proceso ni energía.

La lógica de respuesta bajó de 264 757 a 117 195 unidades. El sueño añadió 229 182 y su control 32 380. El registro común costó 591 705. El total aumentó 11,7 % frente a la base sin árbitro. Ningún ahorro físico se atribuye a la inhibición.

## Atribución y continuidad

Se programaron las operaciones disponibles, el contraste previo, la exploración inicial, la propuesta de inhibir lo menos usado, el ensayo con hasta cuatro testigos, la apertura ante incertidumbre y el crédito diferido. Se reutilizaron la atención, los episodios observados, la reevaluación de respuestas y la familia de regulación del sueño. El ensayo de omisión es un adaptador experimental nuevo. No es una capacidad espontánea del sueño estable.

La experiencia determina las relaciones concretas anotadas, inhibidas y restauradas, y las preferencias entre dormir y diferir. Las simulaciones no cuentan como observaciones. Las referencias y los testigos inactivos siguen en SQLite. La memoria episódica conserva los límites ordinarios del núcleo. No se demostró descubrimiento autónomo del criterio de descarte.

Para retomar, el contraste mínimo es aislar la anotación selectiva sin poda frente a la misma política sin exigir corrección, midiendo señal rara y coste total. No adoptar la variante ganadora de este piloto sin evaluación independiente.

Desde la raíz, con Python 3.12, ejecutar `py -3.12 experiments/retention/pilot.py --check` para comprobar las métricas deterministas sin sobrescribir el informe. El mismo comando sin la opción regenera los datos. Las pruebas se ejecutan con `py -3.12 -m pytest -q tests experiments`.

Validación final. La segunda ejecución reprodujo las métricas deterministas. Pasaron 442 pruebas, 392 de regresión y 50 experimentales.
