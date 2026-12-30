# Protocolo de reflexión sobre trayectorias internas

Referencia congelada 707a5df. Documento previo a la implementación y a la apertura del conjunto reservado.

## Diagnóstico y extensión mínima

Los apartados 5, 14, 17, 19 y 22–24 del MCE distinguen conservación de operaciones, coste, estancamiento, cambio de representación y control sobre la selección. El prototipo ya tiene rasgos booleanos, episodios m10, pares y criterios m11, composición de trayectorias, preguntas y atención competitiva. m10 acredita progreso, pero no describe el estado alcanzado. m11 enlaza turnos sucesivos de una familia, incluso si ha cambiado la tarea. La contigüidad por sí sola no identifica una transición. Tampoco hay una señal que permita atribuir una operación posterior a una simulación anterior.

Primero se probará la política existente sin ampliación. Se autoriza añadir al aprendizaje de operaciones una lectura sucesora explícita y trazable, componer las relaciones observadas con los mecanismos de trayectoria y selección existentes y mantener una intención temporal inspeccionable. El criterio superior es progreso en una familia existente. Ningún estado se etiqueta como deseable en el entrenamiento. No se permiten guiones por dominio. Se distingue una búsqueda diseñada de la utilidad aprendida de los estados. Las conjeturas no alimentan el registro de observaciones. Sin lectura de sucesor no se supone ningún enlace. La reflexión no ejecutará por sí misma efectos externos.

## Congelación y diseño

- Desarrollo con semillas 0–19. Reservar 91000–91039 para la evaluación final. Congelar código, pruebas y generador en Git antes de ejecutar esas semillas. No calibrar ni elegir parámetros con sus resultados. Una corrección posterior se identifica como tal.
- Cada mundo genera identificadores de estados, acciones y relaciones, orden y asignaciones mediante aleatoriedad local. Variar longitud (dos, tres y cuatro operaciones), bifurcaciones y costes. Mantener la misma información en cada brazo. No enseñar nunca la solución entera en un episodio. Enseñar enlaces independientes con al menos dos observaciones. Nunca enseñar un objetivo intermedio. Comparar también directos, casos sin ruta, ciclos y señales incompatibles. Una observación adversa se acredita aunque contradiga la propuesta.
- Comparador original con la misma secuencia de acciones admisibles, rasgos, progresos y costes, omitiendo los campos que no admite. Repetir desde bases limpias o copias SQLite. Exigir conservación de la suite anterior. Contar las operaciones del simulador por separado de las consultas externas y no atribuir a energía los contadores internos.
- Criterio por ensayo de elección: acierto si la acción elegida conduce al objetivo según la dinámica reservada, error si se ejecuta otra, abstención sin elección. Separar recomendación, ejecución y llegada observada. En negativos informar también abstenciones correctas. Medir progreso de extremo a extremo con tope de ocho acciones y sin dar al modelo la función de transición del evaluador.

## Contrastes

A. Recomponer una trayectoria sin ejemplo directo y responder a la laguna interna. Comparar con primer y segundo orden previos. Examinar trazas anidadas y alternativas. Contar petición externa evitada solo si el comparador realmente la habría emitido.

B. El acceso directo falla o es más caro. Observar si un estado no premiado se selecciona, dirige una acción, se alcanza y finalmente hay progreso. Una ruta simulada sin acción no basta.

C. Cambiar dominio, nodos, operaciones y rasgos. Separar recomposición con evidencia local de transferencia estricta. Para atribuir transferencia debe haber ventaja frente a un agente sin experiencia fuente con igual evidencia objetivo. No dar traducciones manuales. Informar resultados nulos.

D. Invalidar la continuación útil y aportar resultados contrarios observados. Medir persistencia, abandono o sustitución por una vía alternativa. Probar pérdida de vigencia por cambio de objetivo o señal.

E. Hacer plausible una predicción falsa. Repetir simulaciones sin observar y verificar identidad de los registros de evidencia, ausencia de crédito y revisión con datos contrarios. Incluir aislamiento, topes y no repetición sin progreso.

F. Desde estados equivalentes comparar intacto, lectura interna bloqueada, composición bloqueada, conversión en objetivo bloqueada y señales intercambiadas entre estados comparables. Mantener la tarea y el criterio externo iguales. Distinguir efecto del cálculo de rutas del de habilitar su persecución. Comparar con el mecanismo previo, que podrá acertar por sí solo.

G. Publicar por brazo aciertos, errores, abstenciones, coste de operación y regulación, trabajo adicional, número y profundidad de reflexiones, objetivos seleccionados, usados y descartados, consultas externas y beneficio incremental por coste. Informar casos sin beneficio o adversos. Ejecutar también regresiones del diálogo. Ninguna inferencia de consciencia o voluntad.

## Control adicional antes de la congelación

Además de A sin canal externo, ofrecer en una condición separada de A una consulta a un informante simulado con etiqueta opaca. Solo estará disponible en el origen. Su respuesta resuelve el caso con coste 30. Enseñar ese resultado con la misma recurrencia que los otros enlaces. Contar cada petición ejecutada durante la prueba y el ahorro emparejado solo si la referencia consultó y la alternativa resolvió sin consultar. Es un control de elección de coste con un informante perfecto, sin llamadas a personas o servicios.
