# Protocolo 0.8 previo a la evaluación

Congelar el núcleo y el generador antes de correr evaluate_associative.
Cinco semillas y veinte casos nuevos por semilla. Renombrar los símbolos
del vocabulario y reservar todas las entidades de prueba. No añadir las
conclusiones evaluadas a las experiencias. Cada consulta dispone de 512
unidades de trabajo. Los ejemplos de entrenamiento son idénticos entre
vigilia y sueño. Variar el orden de los destinos para el control permutado.

Criterios previos para este generador sintético

- Al menos 95/100 composiciones exactas después del sueño y más que en
  vigilia, con destinos permutados y con transferencia desactivada.
- Ninguna afirmación al retirar una premisa. Medir por separado si una
  pregunta identifica el eslabón ausente y permite recuperar la solución.
  Apagar las preguntas debe mantener las respuestas de las cadenas completas.
- Sin ejemplos de unión entre operaciones, el filtro de nivel superior
  debe bloquear la unión. Comparar con búsqueda sin filtro. Este control
  mide prudencia y pérdida de cobertura, no determina verdad externa.
- Las consultas no deben modificar la memoria. Declarar fallos y no
  ajustar el motor después de medir sin identificar un nuevo experimento.

Esto no es una prueba de comprensión abierta. No se comparan la utilidad
de distintos algoritmos de inducción ni la energía física.
