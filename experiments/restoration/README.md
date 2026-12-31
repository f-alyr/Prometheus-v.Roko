# Restauración de invariantes · evaluación conjunta

**Resultado parcial.** Recuperar respaldo y acotar la intervención contextual coincide con más retención, mejor discriminación de variaciones y menos vetos incorrectos. Persiste la dificultad para anticipar excepciones. No se propone fusión.

[Auditoría histórica](AUDIT.md) · [Implementación](IMPLEMENTATION.md) · [Protocolo congelado en 3309701](PROTOCOL.md) · [Datos completos](results.json)

## Evidencia

Ocho parejas con semillas 180–187, 80 tareas autónomas por vida, aprendizaje acumulativo con reapertura de SQLite, mismas entradas y presupuestos. Control integrado 0339d46 y restauración conjunta 957763e. Los intentos posteriores dependen de las decisiones propias. Los denominadores del primer intento incluyen los pasos ofrecidos a los que no se llegó.

| Medida | Control | Restauración | Criterio previo |
|---|---:|---:|---|
| Tareas resueltas incluyendo abstenciones justificadas | 475/640 | 534/640 | C pasa |
| Éxitos sin esas abstenciones | 456 | 512 | Descriptivo |
| Retención final en A | 7/48 | 34/48 | R pasa, p=0,0078 |
| Primer reencuentro final | 12/72 | 48/72 | R pasa, p=0,0039 |
| Pasos comunes al primer intento | 2009/2448 | 2253/2448 | Descriptivo |
| Variaciones | 197/512 | 262/512 | V pasa, p=0,0078 |
| Excepciones | 5/56 | 4/56 | E falla, p=1 |
| Llegadas con veto incorrecto | 18/3048 | 1/3164 | W pasa, p=0,0078 |
| Decisiones con veto incorrecto | 129 | 8 | Descriptivo |
| Tramos correctos al primer intento | 192/224 | 208/224 | T pasa, p=0,0039 |
| Trabajo de rutas | 170996 | 155646 | Q falla, razón 0,910 frente a 0,900 |
| Trabajo total | 4678705 | 4436770 | Incluye enseñanza y sueño |
| Instrucciones SQLite estimadas, miles | 129142 | 121735 | Descriptivo |
| CPU acumulada, segundos | 54,28 | 52,33 | Variable |
| Bases acumuladas, bytes | 4562944 | 4718592 | +3,4 % |

K pasa. Por tarea resuelta el trabajo baja 15,6 % y las instrucciones estimadas 16,1 %. La enseñanza sube de 152164 a 171822 unidades. El ahorro de rutas aparece en las ocho parejas pero no alcanza el 10 % exigido. La reducción del trabajo total es menor que la del trabajo por tarea porque se resuelven más tareas. No se midió energía.

## Conservación y límites

- Las ocho capacidades registran uso y las metas tienen peso en las ocho vidas restauradas. El diálogo conserva todos los aciertos. Todas las decisiones se ejecutaron (4462 y 4115), ninguna impuesta. Los errores bajan de 1548 a 1037 y las repeticiones de 296 a 201. I, A y U pasan, sin cambios de constantes previas, sueño ni excesos de ventana.
- X pasa. En B compatible ambos resuelven 80 %. En C ajeno pasan del 75 al 77,5 %. En primeros intentos las diferencias son 0 y +1,69 puntos respectivamente. Esto acredita conservación bajo el margen elegido. No aísla transferencia causal. El retorno temprano a A pierde 3,12 puntos, dentro del margen de cinco. No hay conservación perfecta.
- La retención mejora con igual alcance de reencuentros (67/72). La prueba dirigida verifica que un objeto sobrevive al desplazamiento de sus episodios y puede ser refutado. Los diagnósticos del observador bajan de 398 a 191 errores de información olvidada, de 156 a 115 sin información previa, de 897 a 728 representacionales y de 97 a 3 operacionales. Estas etiquetas dependen de la evidencia visible al observador.
- Los vetos totales bajan de 1917 a 740, también los acertados de 1788 a 732. El único veto erróneo restante afecta una variación en la semilla 186. Ningún veto erróneo registrado afecta excepciones. Ambos alcanzan 54 de 56 excepciones y fallan todas las de cambio, retorno, B y C. La diferencia de un acierto ocurre en retención final, semilla 183. El problema persiste incluso con la acción correcta disponible. La cobertura por valores separados puede ocultar combinaciones y la agrupación por operación previa sigue limitando qué se consulta. Son explicaciones pendientes, sin atribución individual. Tampoco se acierta en los 16 bloqueos al primer intento en ninguno de los dos motores.
- El contraste se reutiliza a dos resoluciones bajo presupuesto. No queda demostrada invariancia general entre resoluciones. Los márgenes y pruebas de signos son individuales, sin corrección por multiplicidad. Ocho semillas del mismo generador y una sola comparación conjunta no identifican la contribución de cada modificación.

## Reproducción

En la raíz del paquete con el historial de Git disponible, ejecutar `py -3.12 -m pytest -q tests experiments` y `py -3.12 experiments/restoration/pilot.py --reservas --check`. La suite dio 499 pruebas correctas. La segunda ejecución reprodujo íntegramente la parte determinista de los datos, excluyendo tiempos y rutas temporales. El protocolo detalla cómo generar el archivo por primera vez. No se ajustó el motor tras el cierre.

Claude preparó la auditoría, la implementación inicial, el protocolo y el instrumento con sus pruebas. Al agotarse su cuota, Codex terminó la revisión de regresiones, ejecutó el instrumento, verificó los agregados y redactó el cierre.
