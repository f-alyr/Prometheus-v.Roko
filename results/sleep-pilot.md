# ¿Puede el sueño comprimir una reflexión?

Piloto exploratorio sobre da6fd49, sin modificar el motor. Desde el directorio padre del paquete ejecutar `python -m micro_cognitive_engine.examples.sleep_pilot`. [Resultados por semilla](sleep-pilot.json) en orden 0–19, reproducidos dos veces. Pasaron 388 pruebas.

| Escenario | Actual y control sin sueño, cada uno | Con sueño | Coste por brazo sin sueño | Coste con sueño |
|---|---:|---:|---:|---:|
| Transferencia estricta | 10/20 | 20/20 | 10180 | 11000 |
| Evidencia completa | 20/20 | 20/20 | 11460 | 12120 |
| Efectos ambiguos | 10/20 | 10/20 | 10180 | 11300 |
| Relación invertida | 20/20 | 0/20 | 12800 | 13460 |

Aciertos de primera elección. En inversión todos repitieron con deliberación y acertaron 20/20. El coste incluye ambos intentos en esa condición. Cada brazo recibe las mismas dos experiencias fuente completas y los mismos enlaces locales. En transferencia estricta y ambigüedad se ocultan ambos desenlaces. Las etiquetas cambian y se alterna el efecto útil entre semillas. Solo se elige el primer paso, el segundo es forzado. El control ejecuta el mismo código experimental con memoria de reglas vacía.

**Programado.** Una fase de sueño experimental explícita en RAM, separada del sueño de diálogo, lee las cuatro trazas recientes. Comprueba pares de pasos ejecutados y acreditados, abstrae cambios por recuentos de rasgos sin nombres y aplica la inducción de segundo orden existente. Una coincidencia local única permite omitir la reflexión. Un fallo observado retira la regla de ese agente. Las propuestas no escriben evidencia. Se programaron el descriptor y estas condiciones de uso.

**Adquirido.** Qué par de efectos se repite con éxito y qué primera operación local corresponde a su inicio. No se suministraron equivalencias entre etiquetas. Hay transferencia bajo el descriptor compartido. No se demuestra que el motor invente el descriptor, aprenda una secuencia completa autónoma ni generalice a estructuras arbitrarias. En inversión el atajo ignoró evidencia terminal local ya disponible. La recuperación llegó después del error. Con firmas indistinguibles no se activó.

**Economía.** Suma de enseñanza, decisiones, segundo orden, reflexión, acciones unitarias, consolidación y recuperación según los contadores del piloto. En transferencia, ejecutar y recuperar bajó de 740 a 700 unidades, pero dormir añadió 860 y enseñar costó 9440 en ambos casos. No se amortizó con un dominio por agente. No se midieron energía ni E/S.

**Preferencia.** En una sonda separada por condición, el regulador de sueño recibió los resultados efectivos y costes totales de los dos brazos emparejados. Pasó de diferir por desempate a dormir solo en transferencia estricta. En inversión se valoró el resultado final tras reintento. La sonda está fuera del coste de las tareas. Demuestra sensibilidad a experiencia comparada, no elección autónoma de cuándo dormir en línea.
