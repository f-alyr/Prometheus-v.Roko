# ¿Compensa reorganizar lo ya prefijado?

**Resultado negativo para la necesidad aprendida.** Se conserva la vigilia PLR como referencia experimental. En ocho semillas la regulación local discrimina entre flujos, pero no supera a vigilia ni a la política aleatoria. No se deduce que toda consolidación sea inútil.

## Función y mecanismo

La [auditoría histórica](AUDIT.md) atribuye al sueño inicial la inducción y el contraste que faltaban en el control despierto. La prefijación permite usar hipótesis inmediatamente, la generalización reutiliza formas y la latencia filtra activación contextual. Queda una función plausible para consolidar, reducir comparaciones futuras integrando casos y excepciones. Se prueba aquí en procedimientos sintéticos. No se evaluó retirar el sueño del núcleo estable.

**Programado.** Una región agrupa experiencias tras una operación a una resolución. Preguntas o errores generan candidaturas. Se priorizan por errores y trabajo mediante atención existente. El piloto proporciona acciones, señales, exploración inicial y criterio de recompensa. Aplazar mantiene una solicitud y prescindir la retira temporalmente. El contraste comienza con 16 casos y puede ampliar a 32 y 64. Se conserva el historial. No hay calendario. La decisión global previa mantiene su propia política. El piloto local reutiliza Regulation sin simular secuencias reflexivas.

**Adquirido.** El motor construye representaciones y registra consecuencias para escoger acciones. Excluyendo exploración, consolidó en 28,9 % de decisiones con cambios y 10,9 % con redundancia, diferencia positiva en 7/8 semillas. No descubrió por sí mismo el criterio de utilidad. Tampoco aislamos el efecto del aprendizaje del cambio en la mezcla de señales.

## Comparación

Medias de ocho semillas por flujo de 512 tareas. Precisión de tarea tras adaptación sin contradicciones inobservables. Coste lógico total en miles, incluidos aprendizaje, control, registro y consolidación. Llamadas incluye ampliaciones. Lecturas cuenta episodios revisados durante esas llamadas, incluso repetidos. Cada par indica **cambiante / redundante**.

| Política | Precisión % | Coste | Llamadas | Lecturas |
|---|---:|---:|---:|---:|
| Vigilia | 87,6 / 89,3 | 1295 / 1064 | 0 / 0 | 0 / 0 |
| Global anterior | 87,5 / 90,2 | 4881 / 4521 | 268 / 263 | 41686 / 47313 |
| Local siempre que hay oportunidad | 87,1 / 88,8 | 1802 / 1562 | 250 / 227 | 5147 / 4858 |
| Local aleatoria | 87,6 / 89,3 | 1407 / 1089 | 65 / 52 | 1403 / 1123 |
| Global regulada por tarea | 87,5 / 89,1 | 1415 / 1121 | 12 / 9 | 1931 / 1545 |
| Global con foco local | 87,6 / 89,3 | 1559 / 1193 | 22 / 17 | 3101 / 3165 |
| Local aprendida | 87,6 / 89,0 | 1473 / 1144 | 62 / 31 | 1450 / 817 |

La política local aprendida intervino 46,1 / 20,8 veces en 7,4 / 3,1 regiones distintas. Cada llamada revisó una región. Con el mismo método de selección y alcance global se leyeron más episodios y subió el coste medio. Las decisiones posteriores divergen entre políticas. La comparación predefinida con global regulada no acredita ventaja de localidad. Frente a intervenir siempre, aprender reduce el coste cambiante. Frente al azar lo eleva 4,5 % en razones emparejadas.

**Capacidad.** Excepciones en vigilia y local 87,3 / 94,9 %. Transferencia estricta inmediata en ambas 79,9 % con fuente y 69,2 % sin ella. La transferencia ya estaba disponible. Incluyendo adaptación y contradicciones, vigilia resolvió 410,1 / 426,6 tareas y local 410,4 / 425,6. El almacenamiento SQLite medido creció 1,9 / 2,2 % frente a vigilia. No mide memoria RAM ni energía.

## Amortización

Razón local aprendida sobre vigilia, primero por semilla y luego promediada. Puede diferir del cociente entre medias de la tabla.

| Tareas | 8 | 64 | 128 | 256 | 512 |
|---|---:|---:|---:|---:|---:|
| Cambiante | 1,029 | 1,085 | 1,119 | 1,203 | 1,136 |
| Redundante | 1,019 | 1,112 | 1,110 | 1,098 | 1,088 |

A 512 tareas solo 0/8 y 2/8 semillas abarataron el total, respectivamente. El trabajo ordinario bajó unas 49 342 / 81 700 unidades, insuficientes para cubrir 180 200 / 117 779 de consolidación más 47 634 / 43 818 de control.

En el flujo cambiante, el primer uso dio crédito favorable al 44,9 % de consolidaciones evaluables, frente a 57,5 % al aplazar y 53,8 % al prescindir. En las siete visitas siguientes, cargando la intervención una vez, fueron 30,8 %, 44,3 % y 46,8 %. Son comparaciones antes/después con selección de casos y plazos incompletos. No estiman efectos causales. La señal inmediata omite el coste de intervenir y el crédito local excluye control. Queda abierta la utilidad con otros horizontes o necesidades que la vigilia no resuelva.

## Reproducción

[Protocolo](PROTOCOL.md) en 7ee49fa. [Adenda y congelación](../../PROGRESO_EXPERIMENTAL.md) en 14c9a4e. [Datos](results.json) en 48ec719. El [ensayo de Claude](PRELIMINARY.md) corresponde a 1efd63c, anterior a la corrección de crédito. Desde la raíz con Python 3.12 y dependencias del proyecto, usar --check para recalcular sin sobrescribir. Sin esa opción se genera el JSON.

```powershell
py -3.12 experiments/consolidation/pilot.py --check
py -3.12 -m pytest -q tests experiments
```
