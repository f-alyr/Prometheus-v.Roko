# Prometheus · Función de la consolidación

**Estado actual** — Auditoría terminada. Diseño experimental en curso.

Base experimental [1dd3677](https://github.com/f-alyr/Prometheus-v.Roko/commit/1dd36778723f06691b3d03d8894322f10541ec28). Rama estable 4c813a2 intacta. Trabajo aislado en `experiments/consolidation/`. El historial de este archivo conserva cada corte publicado.

## Pregunta y criterio

¿Puede la atención aprendida seleccionar una reorganización local que supere a la vigilia con prefijación? Se compara con `sin_sueno` de [la iteración previa](experiments/recurrence/README.md). Una intervención más barata que pierde capacidad no cuenta como avance. Comparar también con el sueño anterior y separar los efectos de intervenir, dónde hacerlo y cuándo hacerlo.

## Etapas y hallazgos

- `f9a3e3b` abrió el seguimiento. Bases locales y remotas verificadas.
- [Auditoría de Claude](experiments/consolidation/AUDIT.md). El enfriamiento local precede a la inducción por lotes de `bd413e2`, primer método sleep verificado en Git. En 0.8 la vigilia de control no podía inducir. El éxito del modelo consolidado acredita utilidad de inducir en aquel entorno, sin aislar el beneficio de diferir esa operación. La ruta documental y los pilotos procedimentales no son intercambiables. Falta determinar si la prefijación deja necesidades locales cuya resolución compense el coste.

## Pendiente

Claude diseña los controles y el crédito temporal sin solapamiento. Aún no hay medición. Retomar en `experiments/consolidation/PROTOCOL.md` al publicarse. Congelar código antes de consultar las semillas reservadas 80–87.
