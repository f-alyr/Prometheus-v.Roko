# Plan de integración cognitiva para revisión

**Estado.** Diseño de Claude revisado por Codex. No hay implementación ni autorización para realizarla. La [auditoría](AUDITORIA_INTEGRACION.md) localiza los operadores y enumera los desacoples D1–D9. Todas las decisiones de esta propuesta están pendientes de evaluación conjunta.

## 1. Unidad de integración

El punto común es la decisión que [Regulation.choose](metacognition.py#L253) registra y [Regulation.learn](metacognition.py#L332) resuelve. Una ejecución tiene una identidad, una vista del contexto, un prefijo realmente ejecutado, una acción, un resultado y, cuando se observa, un sucesor. Las ocho capacidades pueden participar en ese recorrido. No hace falta un selector global adicional.

| Trabajo compartido | Capacidades | Reutilizar | Adaptación mínima propuesta |
|---|---|---|---|
| Distinguir evidencia pertinente | Modulación, contraste e inhibición | `represent`, `predict`, `select`, `attend`, `Meter` | Llevar la lectura contextual de `invariance.contrast/pertinent` a casos ordenados. Conservar por separado la predicción estable, su tasa y su coste |
| Consultar una vista a distintas escalas | Abstracción referencial y resolución localizada | Identidad por contenido de `Form.fold` y apertura de `Arm.answer` | Una referencia por contenido y contexto. Abrir solo la región que justifica el contraste. La ejecución retiene su propia identidad |
| Reutilizar regularidades de pasos | Generalización procedimental y prefijación | `abstraction.shape`, `describe/target`, `Mind.guess`, `Object`, `pick`, `shape/settle` | Comparar primero nombres y después roles si hay duda. El objeto provisional conserva condiciones, procedencia, fiabilidad y frontera de aplicación |
| Componer y comprobar un paso intermedio | Reflexión y objetivos intermedios | `Regulation.reflect`, `trajectory.reflect`, `_trace`, `_settle` | Conservar estados exactos, una intención por familia y la comprobación con el sucesor real. Contrastar la propuesta antes de registrarla |

Los nombres de pilotos remiten al árbol experimental indicado en la auditoría. No importar `experiments` desde producción. La adaptación de funciones puras debe evitar arrastrar generadores, árbitros, tablas de ensayo y el constructor de `Keep`.

## 2. Recorrido propuesto de una decisión

1. **Entrada.** Mantener intactos los puntos de entrada actuales. Una opción explícita de integración, apagada por defecto, habilitaría el recorrido conjunto en el diálogo regulado y en la API. Mantener la consulta directa, las premisas temporales, la ruta heredada, el aprendizaje textual, la iniciativa y el sueño estables. La opción existente de reflexión conserva su significado. En la evaluación conjunta estará habilitada en ambos recorridos.
2. **Base.** Calcular la predicción estable, su competencia y el segundo orden dentro del recorrido actual. La propuesta integrada debe llegar antes de insertar en `m10_choice`. No editar la acción devuelta por `choose`. Mantener la transacción, la resolución diferida por ensayo y el comportamiento de `write_enabled`.
3. **Vista local.** Conservar las señales originales y añadir referencias laterales. En diálogo las regiones propuestas proceden de decisiones de salto, lagunas y pasos de la respuesta previa. En la API las delimita el llamante sin indicar qué campo resuelve la tarea. La segmentación autónoma sigue sin demostrarse. Mantener el orden temporal para que la recencia de `pertinent` sea interpretable.
4. **Reutilización y detalle.** Un objeto fiable dentro de su frontera propone la continuación. Puede ahorrar la búsqueda de condiciones, pero siempre pasa por admisibilidad y contraste de evidencia contraria. Si falta apoyo, examinar los rasgos de la vista y abrir una región por vez, con el límite de dos del piloto. Registrar qué cambió al abrir. Las notas de detalle, si se necesitan, se asocian a las condiciones del objeto con su procedencia. No trasladar inhibición persistente ni reactivación experimental.
5. **Procedimientos.** Aplicar la misma comparación al prefijo por nombres y, si hay incertidumbre, por roles. `shape` recibe operaciones estructuradas. Envolver cada nombre como unidad para impedir que se numeren caracteres. Un rol repetido se vincula al nombre ya observado. Un rol nuevo sin vínculo no elige por sí mismo una acción. Nunca revelar pasos futuros ni corregir el prefijo en ejecución autónoma.
6. **Reflexión.** Si el mecanismo estable la elige, conservar su composición sobre sucesores observados. Verificar la validez de las transiciones dentro de su propio contexto. Solo el primer paso se ejecuta y debe ser admisible ahora. Los demás se vuelven a comprobar si se llega a ellos. Únicamente una ruta adoptada abre una intención. Si la propuesta cambia, mantener coherentes acción, traza y atribución de segundo orden, como en [el registro actual](metacognition.py#L317).
7. **Resultado.** Una observación resuelve una sola elección. El éxito final de una tarea no convierte todos sus pasos en aciertos, ni el fracaso identifica automáticamente al culpable. Conservar el resultado de tarea separado del progreso de cada paso. Distinguir sucesor omitido, sucesor nulo y sucesor observado. Comparar la meta exacta según `_settle`. Una simulación no crea evidencia.

### Precedencia y protección

La lista de acciones permitidas y las restricciones estrictas se aplican siempre. Respetar las inhibiciones estables dentro de su alcance. Una frecuencia alta, una referencia, un objeto fiable o una reflexión nunca rehabilitan un veto. No convertir un rasgo irrelevante en evidencia negativa ni el éxito de una operación en fallo de todas las alternativas no ensayadas.

Como propuesta inicial, mantener la prioridad de la ruta reflexiva estable cuando sea admisible y esté contrastada. Después considerar una continuación prefijada válida y luego una continuación con apoyo contextual suficiente. Ante evidencia indeterminada o agotamiento, la ampliación cede a la decisión estable admisible. Si no queda acción válida, devolver la abstención prevista por el llamante sin inventar una ejecución. El contrato actual exige al menos una acción en `choose`. Resolver la ausencia de acciones antes de entrar o en el adaptador, sin introducir una acción ficticia en la memoria.

No sustituir `NEUTRAL` por el umbral de confianza de un piloto. Los valores 0,75 y 0,25 del contraste son antecedentes experimentales para revisar antes de congelar, sin equivalencia con un veto lógico. No se propone ajustar los umbrales actuales.

## 3. Cambios mínimos y dependencias

| Orden de trabajo futuro | Superficie | Depende de | Condición de compatibilidad |
|---|---|---|---|
| 1 | Contrato del paso y lectura cronológica del episodio en `metacognition.py` | Identidad, ámbito y crédito | Sin opción, mismo comportamiento y esquema. Una única resolución por elección |
| 2 | Funciones puras de contraste, referencias y apertura en una unidad común | 1 | Lectura acotada, sin modificar pesos ni cambiar lo aprendido al abrir una vista |
| 3 | Representación por nombres y roles, objeto provisional y su frontera | 1–2 | Reanudación tras cerrar SQLite, procedencia verificable y pérdida de confianza tras refutación |
| 4 | Incorporación en `choose/learn` y comprobación de la propuesta reflexiva | 1–3 | Una intención vigente. Sin crédito a rutas imaginadas, sin cambios de igualdad de metas |
| 5 | Conexión al diálogo en `regulator.py`, API e inspección en `__main__.py` | 1–4 | Mantener consulta directa y salidas tempranas. Exponer motivo, fuente, coste y resultado |
| 6 | Evaluación conjunta | 1–5 | Congelar antes de medir. Una comparación del conjunto con el estable |

El orden indica dependencias de construcción. No son versiones para ensayar por separado.

### Persistencia y presupuesto

- Usar la base SQLite y las transacciones existentes. El episodio y la transición estables mantienen su semántica. Para los datos ausentes evaluar tres extensiones acotadas, paso con prefijo y cierre, referencia por contenido y objeto provisional con procedencias. Usar vínculos existentes mientras sean válidos. Si caduca el episodio, dejar de usar una propuesta cuya evidencia ya no puede verificarse. No duplicar todo el historial ni crear una tabla independiente por capacidad.
- Identidad de referencia por contexto y contenido canónico, con verificación del contenido ante colisiones. Dos ejecuciones pueden compartir referencia sin compartir crédito. La RAM es aceleración reconstruible. No depender de `Log.after`, `Mind.active` o `Keep.slot` como única fuente.
- El estable admite 16 rasgos booleanos, 8 acciones y 64 episodios por familia. El piloto toma 64 casos por operación previa. Mantener inicialmente los límites estables y medir la cobertura perdida. No multiplicar ventanas por acción por defecto. Declarar y medir bytes de evidencias, referencias y objetos adicionales.
- Conservar los medidores estables de consulta, regulación, segundo orden, reflexión y sueño. Fijar antes de medir un tope total idéntico por tarea para ambas políticas. Cobrar aperturas, lecturas, contraste, roles, validación, escritura y recuperación, sin renovar el contador por alternativa. Contabilizar el trabajo real incluso al desistir. Si no alcanza, registrar cobertura incompleta. El trabajo lógico no mide consumo eléctrico.

### Decisiones de la revisión

La propuesta de Claude incluía una familia `procedure`, proyección de estados, coincidencia parcial de metas y un presupuesto adicional. Se dejan fuera del mínimo inicial. [La lista de familias está cerrada](metacognition.py#L17), la proyección puede ocultar excepciones y el presupuesto adicional confundiría capacidad con trabajo. Para comparar procedimientos usar una instancia con contexto dedicado en ambos motores y el mismo contrato de acciones de `query`, sin escribir en la historia del diálogo. El coste es que la transferencia entre contextos no ocurre automáticamente. La transferencia entre dominios se examina dentro del mismo contexto experimental.

No se incorpora un planificador externo, un árbitro aprendido ni una pila de metas. Quedan excluidas las cuatro líneas indicadas en [la auditoría](AUDITORIA_INTEGRACION.md#9-qué-se-excluye). Conservar la reconsideración, la consolidación y el sueño propios del estable.

## 4. Evaluación posterior a la autorización

Comparar el estable de `4c813a2` con la integración completa sobre el mismo flujo y con reflexión habilitada. Sin combinaciones ni ablaciones. Las verificaciones de integridad protegen el contrato del núcleo y no son variantes de rendimiento.

- Usar una vida continua por agente con enseñanza, ejecución autónoma, excepción poco frecuente, cambio y retorno, transferencia a nombres nuevos, composición de tramos independientes y casos sin solución. Añadir diálogo real con lección, sueño ordinario, consulta, premisas temporales y refutación. El diálogo por sí solo ofrece pocos pasos y no acredita procedimientos largos.
- Entregar a ambos la misma evidencia, acciones y presupuesto. Para la comparación principal, todo el detalle deberá poder representarse también con los 16 rasgos estables. Registrar demostraciones como observaciones equivalentes en ambos o excluirlas de ambos si no se puede garantizar equivalencia. Ningún resultado simulado cuenta como observación.
- Informar tareas completas, errores, abstenciones justificadas, transferencia positiva y negativa, recuperación, excepciones, rechazos incorrectos, contradicciones aceptadas, coste total y por solución, tamaño SQLite, tiempo y continuidad tras reapertura.
- Verificar en trazas las ocho capacidades. Distinguir consulta de un objeto de uso efectivo, apertura de cambio de decisión y meta propuesta de meta alcanzada con progreso posterior. Si falta cobertura, declarar qué quedó sin evaluar. Una mejora global no identifica su causa individual.
- Antes de abrir reservas, acordar y congelar márgenes de conservación, mejora y coste. Exigir ausencia de ejecución prohibida, de crédito duplicado y de contaminación entre contextos. Un resultado desfavorable se documenta y se revisa con el autor antes de retirar o modificar mecanismos.

**Punto de parada.** Revisar el alcance de las regiones, el contexto dedicado para procedimientos y la regla de atribución por paso. No hay implementación, migraciones, ejecución de pruebas ni fusión autorizadas en esta etapa.
