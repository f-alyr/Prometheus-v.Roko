# Prometheus · Integración cognitiva

**Alcance** Implementación autorizada tras revisión de c66fd80 y evaluación conjunta en esta rama. Se conserva el núcleo con sus dinámicas actuales. Se excluyen latencia reversible experimental, cristalización reconstructiva, ignorancia selectiva y nuevos mecanismos de descanso.

**Estado** Datos reservados disponibles. En reproducción independiente. Sin cambios tras congelación.

## Referencias verificadas

- [Main 4c813a2](https://github.com/f-alyr/Prometheus-v.Roko/tree/4c813a2) es la base directa de esta rama.
- [Resolución 73a6dee](https://github.com/f-alyr/Prometheus-v.Roko/tree/73a6dee), [plasticidad f020ff6](https://github.com/f-alyr/Prometheus-v.Roko/tree/f020ff6) y [reconstrucción 83698a9](https://github.com/f-alyr/Prometheus-v.Roko/tree/83698a9) son fuentes de consulta. No se fusionan.

## Historial

- Claude recibe el encargo de auditar las ocho capacidades y diseñar una integración conjunta. Codex contrasta rutas reales, compatibilidad de estados y límites de transferencia.
- cca0d9c abrió la rama. Verificación de Codex en __main__.py y regulator.py. La consulta directa usa AssociativeEngine.ask. El diálogo crea Regulator y la reflexión depende de su opción. Las premisas temporales omiten la decisión de evocación. En 73a6dee, recurrence.Mind usa retention.Keep para opciones distintas de estable. Importar el piloto completo arrastraría infraestructura excluida. Extraer únicamente las operaciones pertinentes.
- 6778035 documentó rutas. [Auditoría y mapa](AUDITORIA_INTEGRACION.md). Claude identifica dos capacidades presentes, tres parciales y tres que requieren trasladar operaciones experimentales. Codex verificó la identidad del núcleo y el registro transaccional de la elección. Se descarta cambiar la acción después de choose. La proyección de estados no tiene garantía de preservar excepciones.
- c50892f publicó el mapa. [Plan final para revisión](PLAN_INTEGRACION.md). Se conserva el ciclo choose/learn, la igualdad exacta de estados, las familias estables y el sueño propio. Revisar las regiones declaradas, el aislamiento de procedimientos y la atribución por paso. La futura comparación conjunta no contempla ablaciones. Sin código, migraciones, pruebas ni fusiones.
- c66fd80 cerró el diseño. El autor aprueba regiones declaradas, contexto dedicado y separación de consecuencias. Prevalecen dos ajustes sobre el plan original. Selección común sin prioridad fija por origen y reevaluación de la meta observada en la decisión posterior. Solo dos configuraciones, sin fusión ni ablaciones.
- a8bddac registró el encargo. [Protocolo preliminar](experiments/integration/PROTOCOL.md). Dos procesos independientes por semilla, mundos emparejados, 106 tareas por vida incluidas demostraciones y cuatro sesiones de diálogo. Revisar igualdad de presupuestos, continuidad de metas y definiciones de uso efectivo antes de congelar.
- c3e15f4 publicó el diseño preliminar. Claude conectó Regulation con el registro SQLite de pasos, contraste, roles, prefijación y continuación de metas verificadas. Se usa attend para distribuir atención y select para elegir. Codex sustituyó la instrumentación contrafactual propuesta por observación de la única decisión real. Compilación correcta. Las reservas siguen cerradas.
- 255d7ef conectó la capa. Se corrigió la abstención en el primer paso y en la exploración posterior. No se ejecuta ni acredita una acción vetada. Pasaron 48 casos de tests/test_integration.py, incluidos reanudación de meta, refutación, fronteras y separación de resultados. Sin reservas.
- cad40ad protegió la abstención. Claude detectó una regresión en diálogo. Explorar sin hallar respuesta no demuestra que explorar sea incorrecto para otra pregunta. Ahora local=None explícito conserva esa incertidumbre. [Contrato](INTEGRACION.md). Pasaron 50 pruebas dirigidas, con recuperación de un hecho tras 5 y 7 consultas fallidas.
- d39e3c5 fijó el motor. [Preliminar](experiments/integration/PRELIMINARY.md) en 108. 24 frente a 60 tareas completas sobre 80, con retención final nula en ambos. Codex confirmó la huella y repitió 108. Pasaron 477 pruebas de esta rama, que parte de main y no arrastra las suites experimentales anteriores. La representación del detalle difiere entre motores. Sin evidencia reservada aún.
- 2531b77 fijó el instrumento. [Protocolo congelado](experiments/integration/PROTOCOL.md). Se conservan los márgenes publicados. Informar frecuencias y también las exigencias originales del plan sobre coste, ganancia y excepción. Ejecutar py -3.12 experiments/integration/pilot.py --reservas y repetir con --reservas --check.
- 6c61546 congeló el protocolo. [Resultados por vida y tarea](experiments/integration/results.json). Las huellas coinciden. Medición inicial de Claude, 241/640 tareas frente a 470/640, mejora en 8/8 parejas. Coste lógico por tarea resuelta relativo 0,507 y 132 continuaciones de meta con peso. La memoria física crece. Pendientes contraste por fase y reproducción.
