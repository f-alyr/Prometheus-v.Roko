# Prometheus · Suficiencia, reconstrucción y flexibilidad

**Decisión de integración.** Mantener la vigilia PLR. La evaluación por omisión merece continuar como diagnóstico reversible en copias. La pérdida de evidencia de veto en C desaconseja aplicar su recorte al conocimiento persistente. Ningún cambio de comportamiento pasa a main.

Rama `experiment/cristalizacion-reconstructiva` desde f020ff6. [Teoría](THEORY.md) · [Auditoría](AUDIT.md) · [Bitácora](../../PROGRESO_EXPERIMENTAL.md).

| Fase | Congelación | Datos | Reservas | Informe |
|---|---|---|---|---|
| A | [d360611](sufficiency/PROTOCOL.md) | [ea2a815](sufficiency/results.json) | 130–137 | [Suficiencia](sufficiency/README.md) |
| B | [52fd028](crystallization/PROTOCOL.md) | [9f3914c](crystallization/results.json) | 140–147 | [Cristalización](crystallization/README.md) |
| C | [9bca2df](selective_ignorance/PROTOCOL.md) | [e027af2](selective_ignorance/results.json) | 150–157 | [Ignorancia selectiva](selective_ignorance/README.md) |

## Diez conclusiones

1. **La insuficiencia explica parte de la ventaja del azar. Parcialmente respaldada.** Con ocho expansiones y 40 experiencias pertinentes, la diferencia asociativa menos azar en las tres metas principales pasó de −17,6 a +30,4 puntos. Al incluir la meta habitual pasó de −7,4 a +4,4. El orden de búsqueda sigue importando. A 16 expansiones ambas políticas alcanzaron el techo de A. Δ describe este corpus y presupuesto.
2. **La riqueza domina a la cantidad. Insuficientemente evaluada para afirmarlo.** Repetir no bastó. El contraste predefinido de riqueza frente a cantidad favoreció la riqueza en seis semillas de ocho, por debajo de las siete requeridas. La inversión del signo apareció recién con 40 experiencias pertinentes y el coste por solución subió de 17 836 a 49 762 unidades.
3. **Persisten límites de representación. Respaldada en A.** Con el ámbito distinguible mediante la paridad de dos señales, la resolución fue 66,1 %, próxima a ocultar el ámbito y 18,6 puntos inferior a mostrarlo directamente. Sigue abierta la atribución exacta entre representación y política.
4. **Anclas sin etiquetas de indispensabilidad. Parcialmente respaldada.** El motor ensayó omisiones con su experiencia. A 16 expansiones B5 alcanzó 100 % frente a 29,4 % del recorte aleatorio y 17,6 % del recorte por frecuencia con tamaños lógicos próximos. El procedimiento y el criterio de selección se programaron. La suficiencia depende de qué metas pudo ensayar.
5. **Reconstrucción funcional autónoma. Respaldada en B.** Un proceso nuevo recibió la memoria reducida, el inicio, las señales y la meta. Reconstruyó rutas sin pasos correctos intermedios. Sin la fuente de la síntesis se abstuvo. Con ocho expansiones B5 resolvió solo 56,5 %. La evidencia no acredita anclas mínimas universales.
6. **Compresión física. Respaldada en B.** Frente al archivo completo bajo el mismo esquema, B5 conservó 14,6 % del contenido lógico, 18,9 % de SQLite compactado y 47,4 % al comparar ambos con zlib. Conservó todas las relaciones distintas. Buena parte de la reducción procede del formato y las repeticiones. La selección no se amortizó a 1000 consultas. El equilibrio estimado es de unas 1069.
7. **Excepciones y transferencia. Parcialmente respaldada.** B conservó la excepción, el cambio de ámbito y la incorporación de un fragmento nuevo. En C pasó el criterio de transferencia, pero el recorte perdió del 16,5 al 25,8 % de enlaces y del 95,8 al 100 % de vetos, según corpus. Ninguna ejecución observada cruzó un veto. Reaprender el enlace sin su prohibición sigue siendo un riesgo sin evaluar.
8. **Liberar la influencia reduce la rigidez sin pérdida. No respaldada.** En C la flexibilidad pasó del 22,7 % al 33,2 % al cristalizar. Igualar prioridades la llevó al 34,8 %, frente al 44,6 % del azar sobre esas anclas. La conservación cayó de 77,2 % a 60,2 % respecto a la memoria completa. La menor persistencia de rutas obsoletas vino acompañada de fragilidad ante fallos aislados. La búsqueda en anchura fue un diagnóstico posterior al ensayo, sin criterio propio.
9. **Recurrencia de los operadores. Parcialmente respaldada.** Se reutilizaron observación, asociación, latencia, prefijación, pertinencia y contraste. Se adquirieron frecuencias, dependencias y consecuencias de episodios. El recorrido hacia metas se heredó del piloto previo. Programamos la omisión, los requisitos de conservación y la neutralización temporal. La elección del contenido dependió de la experiencia. No se demostró aprendizaje autónomo de cuándo olvidar ni de cómo reconocer insuficiencia.
10. **Integración inmediata. No respaldada.** Priorizar como prueba futura la protección de excepciones y evidencia negativa al evaluar omisiones, incluyendo reaparición de relaciones. Mantener aisladas las tres fases. La medición de trabajo lógico no equivale a energía.

## Por qué difieren B y C

B pregunta si la información permanece disponible cuando cabe recorrer la frontera. C ensancha esa frontera y limita la búsqueda principal a ocho expansiones. Una ruta que la memoria completa ya falla durante el ensayo de omisión puede quedar sin protección. Así puede desaparecer evidencia útil para preguntas posteriores. El cambio de mundo y de presupuesto impide atribuir toda la diferencia entre fases a un único factor.

## Reproducción desde la raíz del repositorio

Con Python 3.12 y las dependencias del proyecto. Los controles de reproducción comparan los datos experimentales y excluyen tiempos. Consultar cada informe para la contabilidad del almacenamiento y los límites del diseño. Los ensayos de desarrollo 105, 106 y 107 permanecen separados de las reservas.

```powershell
py -3.12 experiments/reconstruction/sufficiency/pilot.py --reservas --check
py -3.12 experiments/reconstruction/crystallization/pilot.py --reservas --check
py -3.12 experiments/reconstruction/selective_ignorance/pilot.py --reservas --check
py -3.12 -m pytest -q tests experiments
```

Las tres reproducciones coincidieron. Tras A pasaron 505 pruebas, tras B 522 y tras C 536.
