# Prometheus · Restauración de invariantes

**Alcance** Restauración conjunta mediante los recursos existentes. Se conservan los presupuestos, umbrales y límites de memoria. Sin ablaciones ni fusiones.

**Estado** Evaluación y réplica terminadas. Detenido para revisión, sin fusión.

## Referencias verificadas

- [a06e788](https://github.com/f-alyr/Prometheus-v.Roko/tree/a06e788) es la base de esta rama. [Diagnóstico previo](experiments/diagnostics/README.md).
- [0339d46](https://github.com/f-alyr/Prometheus-v.Roko/tree/0339d46) con integración activa es el control experimental. Main permanece en 4c813a2.

## Historial

- Investigación y correcciones encargadas a Claude. Evaluación separada del desarrollo, con dos motores integrados y las mismas experiencias. Codex revisa la compatibilidad, congela y verifica.
- Desde f32ffe4, [auditoría de Claude](experiments/restoration/AUDIT.md) y [protocolo preliminar](experiments/restoration/PROTOCOL.md). Pérdidas parciales en la integración, entre ellas respaldo dependiente de episodios y desempate arbitrario. Pendiente verificar si corregirlas mejora la conducta.
- c33abe5 publicó el diseño. Claude implementó motor, piloto y pruebas del instrumento antes de agotar su cuota. Codex resolvió tres regresiones en la delimitación de objetos y verificó retención revisable y empates. 499 pruebas pasan. Ensayo 109 sin infracciones de integridad ni alcance.
- 957763e contiene ambos componentes. [Implementación final](experiments/restoration/IMPLEMENTATION.md) y huella en el protocolo. Sin ajustes posteriores. Pendientes resultados y réplica.
- 3309701 congeló la comparación. [Datos de las 16 vidas](experiments/restoration/results.json). Retención y variaciones mejoran, vetos erróneos de 18 a 1 llegadas. Excepciones y coste específico de rutas no satisfacen sus márgenes.
- 212aeff publicó los datos. [Informe comparativo](experiments/restoration/README.md). Réplica determinista idéntica. 534 frente a 475 tareas resueltas, incluyendo abstenciones justificadas. Persisten excepciones y no se alcanza el ahorro específico de rutas. No hubo ajustes tras el cierre.
