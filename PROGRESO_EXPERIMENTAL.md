# Prometheus · Integración cognitiva

**Alcance** Auditoría estática y diseño para revisión. Sin autorización de implementación. Se conserva el núcleo con sus dinámicas actuales. Se excluyen latencia reversible experimental, cristalización reconstructiva, ignorancia selectiva y nuevos mecanismos de descanso.

**Estado** Auditoría y diseño concluidos. Detenido para revisión del autor antes de implementar.

## Referencias verificadas

- [Main 4c813a2](https://github.com/f-alyr/Prometheus-v.Roko/tree/4c813a2) es la base directa de esta rama.
- [Resolución 73a6dee](https://github.com/f-alyr/Prometheus-v.Roko/tree/73a6dee), [plasticidad f020ff6](https://github.com/f-alyr/Prometheus-v.Roko/tree/f020ff6) y [reconstrucción 83698a9](https://github.com/f-alyr/Prometheus-v.Roko/tree/83698a9) son fuentes de consulta. No se fusionan.

## Historial

- Claude recibe el encargo de auditar las ocho capacidades y diseñar una integración conjunta. Codex contrasta rutas reales, compatibilidad de estados y límites de transferencia.
- cca0d9c abrió la rama. Verificación de Codex en __main__.py y regulator.py. La consulta directa usa AssociativeEngine.ask. El diálogo crea Regulator y la reflexión depende de su opción. Las premisas temporales omiten la decisión de evocación. En 73a6dee, recurrence.Mind usa retention.Keep para opciones distintas de estable. Importar el piloto completo arrastraría infraestructura excluida. Extraer únicamente las operaciones pertinentes.
- 6778035 documentó rutas. [Auditoría y mapa](AUDITORIA_INTEGRACION.md). Claude identifica dos capacidades presentes, tres parciales y tres que requieren trasladar operaciones experimentales. Codex verificó la identidad del núcleo y el registro transaccional de la elección. Se descarta cambiar la acción después de choose. La proyección de estados no tiene garantía de preservar excepciones.
- c50892f publicó el mapa. [Plan final para revisión](PLAN_INTEGRACION.md). Se conserva el ciclo choose/learn, la igualdad exacta de estados, las familias estables y el sueño propio. Revisar las regiones declaradas, el aislamiento de procedimientos y la atribución por paso. La futura comparación conjunta no contempla ablaciones. Sin código, migraciones, pruebas ni fusiones.
