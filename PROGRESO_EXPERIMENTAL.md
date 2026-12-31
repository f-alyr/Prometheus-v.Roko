# Prometheus · Plasticidad combinatoria

[Iteración anterior](https://github.com/f-alyr/Prometheus-v.Roko/blob/73a6dee/PROGRESO_EXPERIMENTAL.md). Base verificada en GitHub, resultados en 48ec719 y cierre en 73a6dee. El registro confirma 471 pruebas aprobadas y la colección local contiene 471. Referencia PLR sin sueño. Main en 4c813a2. Sin fusiones.

**Estado y continuación** — Concluido y reproducido. Sin fusión ni ajustes pendientes. Mantener PLR como referencia.

## Bitácora

- Rama creada desde 73a6dee. Claude revisa los operadores disponibles y la compatibilidad de relajar solo el acceso. Quedan pendientes la ventaja frente a igual presupuesto, la seguridad del contraste y la utilidad de la localidad. Sin resultados nuevos.
- 9f90b85 abrió la rama. [Auditoría de Claude](experiments/plasticity/AUDIT.md) y [genealogía](experiments/plasticity/THEORY.md). PLR predice pasos. Para evaluar metas hace falta un recorrido común explícito. Probar interpolación geométrica de fuerza y pertinencia solo al ordenar. Veto independiente incluso con exponente cero. Controlar si la fuerza histórica ayuda o distrae.
- a336ce5 publicó auditoría y genealogía. [Diseño aprobado](experiments/plasticity/PROTOCOL.md). Exponente principal 0,5. Exigir ventaja en entorno neutro evita premiar el sesgo del generador. Transferencia descriptiva con dominio previo y sin él. Reservas 120–127 cerradas. Sin bloqueos.
- b9d94c6 fijó la propuesta. [Ensayo de Claude](experiments/plasticity/PRELIMINARY.md) en 104. Verifiqué con sensitivity.py que el producto cambia 6 de 216 recorridos a λ=0,5 y ninguna de 72 síntesis llega al objetivo en ocho expansiones en B o C. El tope observable queda por debajo del margen. Aprobadas las aclaraciones del ensayo. La suite previa pasó las 471 pruebas.
- e8afb29 archivó el producto. Con media geométrica común en 104, C cambia 9,3 % de recorridos y resuelve 15/72 síntesis frente a 14/72 de B. Resultado preliminar, sensibilidad limitada. Se preservan todos los márgenes, λ y presupuestos. Claude comprobó 18 pruebas nuevas. Control ampliado a todos los límites. Sin bloqueos.
- 503ef66 congeló diseño y código. Verificación independiente de 489 pruebas en 152,46 s. Tras la medición publicar results.json, reproducir con --check y validar el informe. Sin cambios del núcleo.
- da172fa autorizó las reservas. [Datos de Claude](experiments/plasticity/results.json) de 1248 mundos. B 29,80 %, C 29,75 %, E 43,79 % en la métrica principal. F acepta 14,78 % de falsas. No se cumplen 2, 3, 5 ni la igualdad exacta de 6. Sin vetos atravesados ni síntesis válidas sin fuente.
- 6161a65 publicó la medición antes de replicar. [Informe final y reproducción](experiments/plasticity/README.md). --check coincide en 31,04 s. Recuento independiente de B 515 y C 514 sobre 1728. El criterio 6 falla por una mejora en la semilla 123 de 142 a 144 casos sencillos, sin pérdida observada. Se respaldan la composición con recorrido común y la protección del contraste. No se acredita ventaja diferencial de relajar. Sigue abierta la hipótesis general del descanso. Sin bloqueos.
