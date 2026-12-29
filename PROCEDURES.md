# MCE 0.3 · Procedimientos y regulación

Esta extensión experimental usa SQLite y Python 3.12. Se activa con datos
relacionales. La clasificación de 0.2 y las preguntas de texto siguen
disponibles. No se importan los textos antiguos automáticamente. Para
reproducir los ejemplos usa una base nueva y el paquete instalado.

## Una transferencia reproducible

Cada línea expresa un origen, una operación y un destino. Las etiquetas
de operación las proporciona quien prepara el corpus. Deben conservar
su significado al cambiar de dominio. Usa nombres de hasta seis palabras
sin puntuación interna y líneas que quepan en un fragmento.

```powershell
@'
llave | activa | cerradura
cerradura | libera | puerta
tarjeta | activa | lector
lector | libera | barrera
pulso | activa | circuito
circuito | libera | señal
'@ | Set-Content -Encoding utf8 escenas.txt
py -3.12 -m micro_cognitive_engine --db lab.sqlite --learn escenas.txt --source escenas
py -3.12 -m micro_cognitive_engine --db lab.sqlite --teach efecto llave puerta
py -3.12 -m micro_cognitive_engine --db lab.sqlite --teach efecto tarjeta barrera
py -3.12 -m micro_cognitive_engine --db lab.sqlite --solve efecto pulso
py -3.12 -m micro_cognitive_engine --db lab.sqlite --observe 1 señal
```

Se espera la candidata «señal» con dos pasos comprobables. El número de
ensayo es el campo trial de --solve. Los ensayos de clasificación usan
otra numeración. --observe registra una referencia aportada por el usuario.
El resultado nunca se incorpora por sí mismo como hecho.

## Cinco hipótesis de trabajo

1. **Conceptos (§12)**. La ingesta acepta oraciones como «pera tiene piel».
   --concepts agrupa rasgos que corresponden exactamente a los mismos
   objetos. Para n objetos y m rasgos exige nm > n + m. saved_links estima
   el ahorro estructural contando las dos partes del diccionario. Se
   conservan los originales y no se garantiza ahorro de bytes. Con
   --probe kiwi, se excluye kiwi antes de formar los grupos y se sugieren
   rasgos faltantes si comparte dos o más. El límite de escaneo se controla
   con --budget. Si se rebasa, se rechaza el cálculo parcial.
2. **Transferencia (§14)**. --teach descubre rutas simples y funcionales
   desde el inicio hasta la meta. --depth vale tres por defecto y admite
   hasta ocho durante el aprendizaje. La transferencia reutiliza roles
   conocidos sobre objetos nuevos. No descubre sinónimos entre dominios.
3. **Cristalización (§17)**. Dos inicios distintos para la misma tarea
   y secuencia habilitan una macro. Los contadores se actualizan al
   escribir. --expanded vuelve a seleccionar en cada paso. Ambos modos
   comprueban existencia, unicidad y ausencia de ciclos. Si falla la
   ruta elegida se abstienen. Cambiar los destinos de un paso de
   demostración invalida esa demostración y exige repetir --teach.
   --retract retira las relaciones de la fuente de ambos grafos y
   las demostraciones atribuidas a ella. Conserva el archivo y el
   historial de ensayos. Las copias de una misma arista no dan más votos.
4. **Historial propio (§23)**. Antes de conocer el resultado se guarda
   la candidata con su ruta, procedencia y riesgo estimado. Por tarea
   y secuencia se usan los últimos ocho errores evaluables, con estimador
   (errores + 1)/(casos + 2). Una corrección solo puede aplicarse una vez.
   Los registros contienen texto local y crecen con los ensayos.
5. **Selección (§24)**. --policy adaptive elige el menor riesgo asequible
   y desempata por trabajo. cheap prioriza el coste y explore el menor
   número de observaciones recientes. La unidad de presupuesto es abstracta.
   Se reservan dos unidades para consulta y retorno, una por contador leído,
   una por historial acotado, una por decisión y una por paso verificado.
   El límite excluye persistencia del ensayo, preparación, tamaño de texto
   y costes internos de SQLite. En enseñanza se cuentan nodos y filas.
   Esta política elige entre procedimientos disponibles para una tarea dada.

## Controles y resultados

```powershell
py -3.12 -m pytest -q
py -3.12 -m micro_cognitive_engine.examples.evaluate_skills
```

En cada ejecución se entrenan dos procedimientos válidos en dos ejemplos.
Se presentan 64 escenas nuevas, con dos alternativas por escena. Cambia
la referencia correcta al llegar a la mitad. Se repite el ensayo con
el orden inverso y memoria nueva. El límite por predicción es 12 en
todas las condiciones. La política de exploración fuerza una consulta
exploratoria cada ocho escenas. Se mide la selección sin escritura en
8192 repeticiones por condición tras el entrenamiento de la política.

| Política | Orden inicial | Orden inverso | Trabajo total | CPU media por selección en cada orden |
|---|---:|---:|---:|---:|
| Barata | 32/64 | 32/64 | 1024 | 21,0 y 21,0 µs |
| Adaptativa | 57/64 | 59/64 | 1088 | 24,8 y 30,5 µs |
| Con exploración | 52/64 | 50/64 | 1084 | 26,7 y 28,6 µs |

En las mismas decisiones adaptativas, la pérdida de Brier al anticipar
errores fue 0,0798 y 0,0634 frente a 0,1084 y 0,0859 al ocultar la
estrategia y usar solo los últimos ocho resultados globales. Menor es
mejor. La prueba mide predicción secuencial con realimentación. Las
escenas reutilizan la misma estructura, por lo que falta evaluar lenguaje
libre, tareas de otros dominios y cambios menos regulares. La selección
adaptativa consumió más CPU en esta ejecución. Falta medir energía física.
