# Prometheus 0.9 · Transferencia contextual

El motor aprende marcos y composiciones en SQLite. El usuario puede revisar
cada salto y corregir una predicción sin penalizar otras operaciones.
El motor de conversación con reglas manuales sigue bajo --legacy.

## Experimento guiado

Desde la raíz del repositorio en PowerShell, con Python 3.12 y una base nueva

```powershell
py -3.12 -m pip install -e ".[dev]"
py -3.12 -m micro_cognitive_engine --db aula.sqlite --learn examples/aula09.txt --sleep --ask "¿Quién responde por el lienzo?" --given "El lienzo descansa en el cofre Azul." --given "El cofre Azul lo custodia Clara."
```

Se espera la hipótesis «por el lienzo responde clara». Repite sin la segunda
premisa para inspeccionar los huecos. Las cadenas de custodia, cauces y
aprendizaje son convenciones pedagógicas locales. No son reglas universales.
[Ejemplos del aula](examples/aula09.txt) · [Otros ejercicios](examples/pedagogia09.txt).

También se pueden presentar ejemplos como preguntas seguidas de respuestas
en un archivo. En --dialogue usa «pregunta => respuesta», /sueño, /ruta y
/resultado seguido del texto correcto cuando exista un ensayo registrado.
--record activa el registro. --inspect permite revisar la memoria.
--scene añade una etiqueta opcional dentro de --context. Ambos se guardan
en claro. --no-jumps desactiva saltos y --acceptance fija un umbral.
Usa --resolve ID "resultado" con el mismo --db y --context para corregir
un ensayo una sola vez. Solo se registra una hipótesis si la prueba sustenta
una única política de salto. No se asigna crédito ambiguo.

## Auditoría y decisiones

A. En 0.8.1 el contexto de consulta ya modificaba las aristas disponibles.
La guarda de unión exigía demostraciones conjuntas. La política por escena
del borrador 0.9 introdujo interferencia al aumentar el umbral de todos los
saltos de una escena por un único fallo. Se conserva el modo strict=True
para contrastar la guarda antigua. No se importan operadores de 0.7.

B. Durante el sueño se conservan objetos con pasos, soporte y episodios,
planes de composición, proyecciones e índices. No se escriben las hipótesis
como experiencias. Los planes inéditos combinan operaciones que coinciden
en el marco intermedio. Su soporte n es el mínimo entre los dos tramos.
El puente entre nodos requiere al menos dos rasgos comunes compatibles.
Las proyecciones requieren coincidencias funcionales sin contraejemplo
observado. La fuerza es (1+n)/(2+n), multiplicada por la cobertura de
rasgos para puentes. Es un estimador experimental, no una probabilidad
calibrada. Una política se identifica por escena, objetivo, tipo de salto
y operaciones implicadas o conjunto de rasgos activos.

La regla de aceptación usa λ = 0,5 + 0,45 × (1 − W), donde W es el peso
suavizado de resultados de esa política. Parte de 0,725. Los coeficientes
son decisiones de implementación. El descuento rho se aplica al resolver.
threshold(scene) es un resumen diagnóstico; cada decisión devuelve el
umbral local exacto. Un registro antiguo sin atribución no se puntúa.
Este λ de aceptación es una extensión del criterio regulable del §24,
distinto de la ganancia del campo (§8) y del reparto de crédito (§11).
El sueño es determinista y explícito. Falta probar exploración espontánea,
variación de λ durante el sueño y lenguaje libre.

C. El aula se mantiene separada del motor. Los marcos aún requieren
ejemplos alineados. La enseñanza no demuestra adquisición gramatical
general ni fluidez conversacional. Las memorias 0.8 deben ejecutar de
nuevo --sleep para construir los índices.

D. Controles reproducibles

```powershell
py -3.12 -m pytest -q
py -3.12 -m micro_cognitive_engine.examples.evaluate_contextual
```

Cinco semillas, 20 pruebas por condición. Con sueño y saltos, 100/100
uniones y 100/100 puentes sintéticos correctos, 100/100 abstenciones ante
señuelos. Sin saltos el motor se abstuvo en los dos primeros grupos.
Con rho=1, aciertos / errores / abstenciones por cada 100 casos

| Escenario | Fijo | Adaptativo | Reexaminar cada cuarta abstención |
|---|---|---|---|
| Favorable | 50/0/50 | 50/0/50 | 85/0/15 |
| Adverso | 0/50/50 | 0/10/90 | 0/30/70 |
| Favorable a adverso | 25/25/50 | 25/25/50 | 35/35/30 |
| Adverso a favorable | 25/25/50 | 0/10/90 | 10/20/70 |

El reexamen baja el umbral a cero en una consulta adicional. Tiene mayor
coste y solo se usa en el evaluador. La búsqueda indexada y lineal dieron
iguales respuestas en 300 consultas. Disminuyó el coste lógico, sin ventaja
uniforme de CPU. No se midieron julios. Los resultados sintéticos no
permiten extrapolar precisión a una conversación humana.

[Guía anterior y límites del protocolo 0.8](VERSION_08.md)
