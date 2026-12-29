# Prometheus 0.5 · Aprender y contrastar significados

El objetivo experimental es conservar operaciones cuando cambia la
expresión (§§5 y 14 del MC), separar experiencia de evocación (§§10–12)
y elegir preguntas que aporten información (§22). La tarea se restringe
a relaciones binarias y frases cortas en español.

## Prueba local desde PowerShell

Tras instalar el paquete, inicia un diálogo en un contexto nuevo.

```powershell
py -3.12 -m micro_cognitive_engine --db laboratorio.sqlite --context biblioteca --dialogue
```

Introduce las dos primeras líneas por separado y espera dos segundos
antes de continuar. Las dos frases de cada ejemplo deben ir juntas.

```text
Ana ayuda Luis. Luis recibe apoyo de Ana.
Eva ayuda Leo. Leo recibe apoyo de Eva.
Sol recibe apoyo de Luz.
¿A quién ayuda Luz?
Paz ayuda Mar.
/salir
```

Se espera «sol» mediante la construcción aprendida con los roles invertidos.
Para generar una frase, revisar las experiencias o completar una pausa
sin dejar el diálogo abierto usa los mismos argumentos de base y contexto.

```powershell
py -3.12 -m micro_cognitive_engine --db laboratorio.sqlite --context biblioteca --say Paz ayuda
py -3.12 -m micro_cognitive_engine --db laboratorio.sqlite --context biblioteca --episodes
py -3.12 -m micro_cognitive_engine --db laboratorio.sqlite --context biblioteca --rest --budget 8
```

Se espera «mar recibe apoyo de paz.». Para mostrar cómo se elige una
pregunta, crea los siguientes perfiles operativos en el mismo contexto.

```powershell
'Nilo come fruta. Nilo bebe agua. Lira come fruta. Lira bebe agua. Vega come fruta. Vega bebe agua. Vega usa tren. Lira usa bici.' | Set-Content -Encoding utf8 perfiles.txt
py -3.12 -m micro_cognitive_engine --db laboratorio.sqlite --context biblioteca --learn perfiles.txt --distinguish Nilo Lira Vega
```

La pregunta «¿Qué usa nilo?» separa a los dos candidatos. Si se añade
«Nilo usa bici.» solo queda Lira como candidata. Los nombres siguen
siendo entidades distintas.

## Alcance de las siete capacidades

1. La gramática de partida reconoce oraciones simples. Se aprende el
   segmento literal entre dos nombres de una palabra y su orientación
   cuando una segunda oración contigua reutiliza ambos extremos. Se
   requieren al menos dos sujetos y dos objetos distintos, sin conflicto
   de relación ni orientación. La proximidad puede ser accidental.
   No se verifica que dos oraciones sean realmente equivalentes.
2. El contexto de hasta 60 bytes UTF-8 se normaliza y codifica en un
   sufijo hexadecimal de archivo SQLite. Sin contexto se usa la base
   original. No se buscan otras bases automáticamente. Con :memory:
   cada instancia es efímera. La comparación de perfiles exige al menos
   dos relaciones compartidas unívocas, sin diferencias compartidas.
3. --episodes expone fragmentos por orden de ingesta, hora UTC inicial,
   fuente y actividad. Se compactan repeticiones consecutivas idénticas
   de una fuente. Las retiradas conservan la historia en claro. No se
   reconstruyen episodios anteriores a la actualización. Los datos
   nuevos distintos siguen ocupando espacio.
4. --say realiza una proposición unívoca con una construcción aprendida
   o la forma directa. Las negaciones conservan la forma directa. La
   recuperación puede usar una paráfrasis sin convertirla en ejemplo
   que entrene otra regla. La salida no es un generador de prosa abierta.
5. --distinguish compara hasta 32 candidatos aportados. Entre relaciones
   conocidas por todos y desconocidas para el sujeto, minimiza la suma
   de cuadrados de los tamaños de grupo. Esto supone candidatos
   equiprobables. Si no hay una distinción comprobable, no pregunta.
6. El diálogo espera la entrada sin sondeo. Tras dos segundos de espera
   revisa una sola vez hasta ocho patrones pendientes. No instala un
   servicio. --learn termina revisando hasta ocho patrones. --rest
   permite procesar de 1 a 256. Cada patrón usa extremos indexados para
   verificar diversidad y orientación. El presupuesto no equivale a julios.
7. Un conflicto desactiva de inmediato la construcción implicada.
   Al retirar una fuente se deben revisar las formas afectadas con --rest.
   Las coincidencias adicionales conservan la regla activa. No hay
   garantía de retención fuera de estas intervenciones.

## Evaluación

```powershell
py -3.12 -m pytest -q
py -3.12 -m micro_cognitive_engine.examples.evaluate_semantics
py -3.12 -m micro_cognitive_engine.examples.evaluate_language
```

En 24 variantes sintéticas de una estructura invertida, los aciertos
reservados fueron 0, 8, 16 y 24 al incorporar tres lotes de ocho reglas.
Se detectaron 24 conflictos y se recuperaron 24 respuestas al retirar
las fuentes contradictorias. Esto verifica comportamiento controlado.
Quedan por medir transferencia en textos independientes, falsos positivos
y energía con un medidor físico. Véase [protocolo](LANGUAGE.md).
