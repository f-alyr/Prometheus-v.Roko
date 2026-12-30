# Prometheus · Función de la consolidación

**Estado actual** — Protocolo publicado. Implementación y pruebas en curso.

Base experimental [1dd3677](https://github.com/f-alyr/Prometheus-v.Roko/commit/1dd36778723f06691b3d03d8894322f10541ec28). Rama estable 4c813a2 intacta. Trabajo aislado en `experiments/consolidation/`. El historial de este archivo conserva cada corte publicado.

## Pregunta y criterio

¿Puede la atención aprendida seleccionar una reorganización local que supere a la vigilia con prefijación? Se compara con `sin_sueno` de [la iteración previa](experiments/recurrence/README.md). Una intervención más barata que pierde capacidad no cuenta como avance. Comparar también con el sueño anterior y separar los efectos de intervenir, dónde hacerlo y cuándo hacerlo.

## Etapas y hallazgos

- `f9a3e3b` abrió el seguimiento. Bases locales y remotas verificadas.
- `c02db31` [Auditoría de Claude](experiments/consolidation/AUDIT.md). El enfriamiento local precede a la inducción por lotes de `bd413e2`, primer método sleep verificado en Git. En 0.8 la vigilia de control no podía inducir. El éxito del modelo consolidado acredita utilidad de inducir en aquel entorno, sin aislar el beneficio de diferir esa operación. La ruta documental y los pilotos procedimentales no son intercambiables. Falta determinar si la prefijación deja necesidades locales cuya resolución compense el coste.
- [Protocolo previo](experiments/consolidation/PROTOCOL.md). Dos flujos de 512 tareas y dos de transferencia. Comparar seis políticas. La intervención local empieza con 16 experiencias y puede extenderse a 64. Separar primer uso y siete posteriores, sin acreditar visitas repetidas a otra decisión de la misma región. Criterios C, T y V obligatorios. Para atribuir aprendizaje, también A y N.

## Pendiente

Solo se autoriza depuración con semilla 103. Sin resultados de evaluación. Verificar temporalidad del crédito, extensión y coste de las intervenciones. Congelar el código y las pruebas antes de ejecutar las semillas 80–87. La comparación antes/después puede recoger regresión a la media. Usar los controles pareados para interpretar las decisiones.
