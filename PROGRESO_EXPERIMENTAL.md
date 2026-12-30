# Prometheus · Función de la consolidación

**Estado actual** — Concluido y reproducido. Sin fusión.

Base experimental [1dd3677](https://github.com/f-alyr/Prometheus-v.Roko/commit/1dd36778723f06691b3d03d8894322f10541ec28). Rama estable 4c813a2 intacta. Trabajo aislado en `experiments/consolidation/`. El historial de este archivo conserva cada corte publicado.

## Pregunta y criterio

¿Puede la atención aprendida seleccionar una reorganización local que supere a la vigilia con prefijación? Se compara con `sin_sueno` de [la iteración previa](experiments/recurrence/README.md). Una intervención más barata que pierde capacidad no cuenta como avance. Comparar también con el sueño anterior y separar los efectos de intervenir, dónde hacerlo y cuándo hacerlo.

## Etapas y hallazgos

- `f9a3e3b` abrió el seguimiento. Bases locales y remotas verificadas.
- `c02db31` [Auditoría de Claude](experiments/consolidation/AUDIT.md). El enfriamiento local precede a la inducción por lotes de `bd413e2`, primer método sleep verificado en Git. En 0.8 la vigilia de control no podía inducir. El éxito del modelo consolidado acredita utilidad de inducir en aquel entorno, sin aislar el beneficio de diferir esa operación. La ruta documental y los pilotos procedimentales no son intercambiables. Falta determinar si la prefijación deja necesidades locales cuya resolución compense el coste.
- `7ee49fa` [Protocolo previo](experiments/consolidation/PROTOCOL.md). Dos flujos de 512 tareas y dos de transferencia. Comparar seis políticas. La intervención local empieza con 16 experiencias y puede extenderse a 64. Separar primer uso y siete posteriores, sin acreditar visitas repetidas a otra decisión de la misma región. Criterios C, T y V obligatorios. Para atribuir aprendizaje, también A y N.
- `1efd63c` [Ensayo de Claude](experiments/consolidation/PRELIMINARY.md) con 103 antes de corregir el crédito. Coste relativo preliminar 1,18 y 1,03. No es evidencia reservada.
- Integración previa a la medición. Una predicción consultaba nombres y roles y podía producir dos visitas. Solo la representación utilizada recibe la visita con el coste de ambas consultas. Se conserva la evidencia supervisada. Se mide trabajo de aprendizaje del regulador y se acumula carga sin recorrer el historial. Quince pruebas aprobadas con datos de depuración.
- Adenda previa al análisis. Se incorpora `global_foco` como control descriptivo con igual política local y alcance global bajo presupuesto. Se cuentan las lecturas efectivas durante cada llamada, incluidas ampliaciones. Cortes acumulados en 1, 8, 64, 128, 256 y 512 tareas con aciertos completos incluso bajo contradicción. Ningún cambio en los criterios de decisión.
- `14c9a4e` congeló el código. [Resultados por semilla y medias](experiments/consolidation/results.json) de 80–87. Primera medición en 58,54 s. Se conservan capacidad y transferencia según protocolo. La preferencia difiere por 18 puntos, pero la razón media de coste frente a vigilia es 1,136 y 1,088. No supera el control aleatorio.
- `48ec719` publicó la medición antes de reproducirla. --check coincide. Se comprobó por semilla que el coste al cierre de ambos flujos largos suma todos los componentes. Pasaron las 471 pruebas de tests y experiments.

[Informe final y comandos](experiments/consolidation/README.md). La consolidación local ahorró comparaciones, pero no amortizó su coste medio hasta 512 tareas. Se mantiene vigilia PLR como referencia. Sigue abierta la utilidad en tareas que exijan integración diferida o con plazos mayores. No hay ajustes pendientes sobre las reservas.
