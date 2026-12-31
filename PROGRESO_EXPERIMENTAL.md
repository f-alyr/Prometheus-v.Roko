# Prometheus · Diagnóstico cognitivo

**Alcance** Investigación dirigida de la ejecución ya publicada. Sin cambios de comportamiento, nuevos operadores, refactorizaciones, ablaciones ni fusiones.

**Estado** Hallazgos generales revisados. Pendiente cerrar la procedencia de los vetos y las referencias caducadas.

## Referencias verificadas

- [0339d46](https://github.com/f-alyr/Prometheus-v.Roko/tree/0339d46) es la nueva referencia experimental estable y base directa de esta rama.
- [4c813a2](https://github.com/f-alyr/Prometheus-v.Roko/tree/4c813a2) se conserva como main.
- [Medición de origen](experiments/integration/results.json) y [protocolo](experiments/integration/PROTOCOL.md). Las semillas ya se evaluaron. El diagnóstico es retrospectivo.

## Historial

- Claude investiga en dos frentes separados. Uno reconstruye las trazas de retención, discriminación y rutas. Otro documenta recursos reutilizables y sus límites. Codex supervisa la atribución de causas y verifica que las referencias sigan intactas.
- 2a64fc1 abrió la rama. [Método dirigido](experiments/diagnostics/METHOD.md) de Claude. Distinguir el límite de 64 de la prioridad de descarte de repeticiones. Una tasa combinada intermedia permite detectar mezcla de apoyos pero no demuestra por sí sola pérdida de representación. Separar primeros intentos y reintentos.
- 8fc24c3 fijó el método. [Revisión histórica de Claude](experiments/diagnostics/HISTORY.md). Una sola excepción en trece observaciones perfectamente separables iguala el umbral con seis candidatos. Es un ejemplo del código, no la frecuencia observada. Investigar si el contraste ignora el nodo cuando sus resultados son unánimes y si el coste desempata en favor de una acción de otro contexto.
- db3b822 publicó los antecedentes. [Datos por semilla](experiments/diagnostics/results.json) e [instrumento](experiments/diagnostics/diagnose.py). Las 16 vidas coinciden con las publicadas salvo tiempos y rutas temporales. 5252 decisiones autónomas de main y 4528 de la referencia integrada. Huellas del instrumento diagnóstico y los datos de origen comprobadas por Codex. Reproducir con py -3.12 experiments/diagnostics/diagnose.py --check.
- 6f66043 publicó las trazas. [Informe](experiments/diagnostics/README.md). Ventana de 64, cero objetos A utilizables de 105 al volver, evidencia de excepción legible en 6/52. La reflexión proponía la acción correcta en los 14 errores de ruta adicionales. El cálculo directo de Codex sitúa el incremento de trabajo en reintentos en 22,2 % del sobrecoste. Un error de agrupación del observador interrumpió un intento previo sin guardar datos. Se corrigió antes del registro válido.
