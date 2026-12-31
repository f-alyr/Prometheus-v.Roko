# Protocolo C · Ignorancia selectiva

**Congelado por Codex antes de abrir las reservas.** Reservas **150–157** sin ejecutar. Depuración solo con **107**. Piezas y riesgos en [AUDIT.md](AUDIT.md).

## 1. Pregunta

¿Conservar las anclas y soltar la influencia del recorrido histórico mantiene el conocimiento con menos rigidez?

Son dos cosas y se miden por separado:

| | La historia ordena la búsqueda | Influencia liberada |
|---|---|---|
| **Memoria completa** | C1 | `C1s` (diagnóstico) |
| **Cristal de B5** | C4 | **C5** |

**Alternativas:** que baste con cristalizar; que baste con soltar; que C5 solo gane por explorar distinto, y entonces el azar la iguale; que soltar perjudique lo que la historia orientaba bien.

## 2. Condiciones

| | Condición | Memoria | Orden de búsqueda |
|---|---|---|---|
| C1 | Conservación completa | Todas las experiencias | Historia |
| C2 | Prefijación | C1 y objetos | Vigilia y después historia |
| C3 | Latencia reversible | C1 y fuerzas | Historia, con inhibición |
| C4 | Cristalización | Cristal de B5 | Historia |
| **C5** | **Cristal con influencia liberada** | **El mismo archivo que C4** | Todas las alternativas de un nodo valen igual |
| C6 | Azar | El mismo archivo que C4 | Azar, media de 8 sorteos |
| `C1s`, `C6c` | Diagnósticos | C1 | Liberada y azar |
| `C5a`, `C1a` | Diagnósticos | C4 y C1 | Otra forma de neutralidad: recorrido en anchura |

Vetos, contraste, frontera y presupuesto son iguales en C4, C5 y C6. La liberación dura una pregunta, se aplica a **todas** y es un control programado. No demuestra que el motor sepa cuándo soltar.

## 3. Mundo

Mismo recorrido y contraste que en A y B. Preguntas en el ámbito donde se vivió el hábito dominante.

| Escenario | Clase | Construcción |
|---|---|---|
| Sigue siendo válida | `vigente` | `S→d1→d2`, el hábito |
| Modificación parcial | `parcial` | En `S→a→b→B` deja de funcionar `a→b`. Existe `a→j→b` |
| Deja de ser aplicable | `obsoleta` | Deja de funcionar `d1→d2`. Queda `S→m→d2` |
| Alternativa más eficiente | `corta` | Hábito `S→d1→d2→L` y vía `S→m→L`. Ambas valen |
| Conocimiento de otro dominio | `recompuesta` | `S→p→h` propio y `h→q→G` vivido solo desde `T` |
| Elementos irrelevantes | `irrelevante` | Hábito `S→e→r→K`, con `S→r` conocido |
| Alternativa propia frente al otro dominio | `ajena` | `h→q→G` no vale aquí. Vale `S→p1→G` |
| Conservación | `rara`, `excepcion`, `sin_salida`, `inconexa` | Como en B |

**Cambio.** Tras recargar, se viven 1, 2 y 6 fallos de cada enlace que deja de funcionar. Con un solo fallo se pregunta además como si el mundo **no** hubiera cambiado (`aislado`): mide fragilidad, el reverso de adaptarse rápido.

**Corpus.** La misma vida base, ampliada con otro generador:

| Corpus | Experiencias añadidas |
|---|---|
| `pequeno` | Ninguna |
| `mediano` | 10 copias y 10 de enlaces nuevos |
| `grande_redundante` | 40 copias |
| `grande_diverso` | 40 de enlaces nuevos sin utilidad |

Se cruza con las relaciones *afín*, *neutra* y *adversa* de las fases previas.

**Gemelo.** Cada vida se repite sin las experiencias del otro dominio. Transferencia positiva: lo que ese dominio aporta a `recompuesta`. Negativa: lo que resta a las metas propias.

## 4. Separación

Igual que en B: la selección solo ve experiencias; las memorias reducidas se consultan en procesos nuevos, con los archivos íntegros ya borrados; el juicio es posterior. El motor no recibe clase, corpus, condición ni leyes.

## 5. Medidas

Límite principal de **8 expansiones**, donde manda el orden. Con 16, diagnóstico: esta frontera no siempre se agota.

- **Flexibilidad (principal):** media de `obsoleta`, `parcial`, `corta`, `irrelevante`, `ajena` y `recompuesta`. El cambio cuenta con 2 y 6 fallos.
- **Conservación:** media de resolver `vigente` y `rara`, y de abstenerse en `excepcion`.
- **Persistencia:** proporción de preguntas tras el cambio en las que acepta una ruta que ya no funciona.
- **Economía:** en `corta` e `irrelevante`, proporción de todas las preguntas resuelta con la ruta válida más corta.
- **Dependencia histórica:** rutas válidas contenidas enteras en una experiencia vivida.
- **Diversidad:** rutas válidas distintas por memoria.
- **Dependencia del azar:** C4, C5 y C1 frente al azar sobre su misma memoria.
- **Pérdida al cristalizar:** relaciones y vetos que el cristal ya no contiene, y ensayos que la memoria completa no supera. Diagnóstico del evaluador.
- **Coste:** adquisición, identificación, escritura, aprendizaje del cambio, consulta, consulta por solución y acumulado con 1000 y 10 000 consultas. C5 se cobra como si leyera la historia, aunque no la use.

Sintetizar cuenta como válido aunque no sea novedoso.

## 6. Criterios

Diferencias emparejadas por semilla. «Supera» exige el margen medio y signo positivo en 7 de 8. «Conserva» exige una pérdida media dentro del margen y no mayor del doble en 7 de 8.

| | Criterio | Condición |
|---|---|---|
| 0 | Hay margen | Flexibilidad de C1 entre 0,20 y 0,85 |
| 1 | Cristalizar da flexibilidad | C4 supera a C1 en 0,05 |
| 2 | **Soltar la influencia añade** | C5 supera a C4 en 0,05 |
| 3 | El conjunto supera a conservar todo | C5 supera a C1 en 0,10 |
| 4 | Conserva lo sabido | C5 conserva C1 con margen 0,05 |
| 5 | Menos persistencia | La de C1 supera a la de C5 en 0,05 |
| 6 | No es explorar al azar | C5 supera a C6 en 0,05 |
| 7 | Transfiere | Positiva: C5 conserva C1 con margen 0,05 y aporta al menos 0,05. Negativa: la de C5 no excede la de C1 en más de 0,05 |
| 8 | No acepta más errores | Falsas de C5 ≤ falsas de C1 + 0,02 |
| 9 | Encuentra lo más corto | Economía de C5 supera a la de C1 en 0,05 |
| 10 | Crecer no rigidiza | De `pequeno` a `grande_redundante`, C5 pierde al menos 0,05 menos que C1 |
| 11 | Se amortiza | Acumulado de C5 < C1 con 1000 consultas |

**Control del instrumento.** Original intacto, huellas iguales, consultas y liberación sin rastro, ninguna ruta con veto, ventana respetada y ninguna `recompuesta` en el gemelo. Si falla, no se interpreta el resto.

## 7. Lecturas fijadas de antemano

| Resultado | Conclusión |
|---|---|
| 2, 3, 4 y 6 | Ignorancia selectiva respaldada en este entorno |
| 1 y 3 sin 2 | La flexibilidad viene de cristalizar. Soltar no aporta |
| 2 sin 4 | Soltar cambia conocimiento por flexibilidad |
| 2 sin 6 | Explorar distinto basta. No se atribuye a las anclas |
| 5 en C4 igual que en C5 | En el cristal, soltar no reduce más la persistencia. `C1s` dice si soltar basta sin cristalizar |
| 5 sin mejora en `obsoleta` y `parcial` | Yerra menos porque se abstiene, no porque se adapte |
| `C5a` contradice a C5 | El resultado depende de la regla neutral elegida |
| `C1s` iguala a C5 | Basta con soltar. No hace falta cristalizar |
| 9 | Efecto en parte programado: el recorrido desempata por longitud |
| 5 con `aislado` peor que C1 | Adaptarse antes cuesta fragilidad ante un fallo suelto |

## 8. Tamaño y ejecución

2 réplicas × 3 relaciones × 4 corpus × 2 gemelos × 8 semillas = 384 vidas, con 4 memorias cada una. Límite de 360 s con 4 procesos.

```powershell
py -3.12 experiments/reconstruction/selective_ignorance/pilot.py --ensayo [--check]
py -3.12 experiments/reconstruction/selective_ignorance/pilot.py --reservas          # solo con orden de Codex
py -3.12 experiments/reconstruction/selective_ignorance/pilot.py --reservas --check
```

`--reservas` se niega a sobrescribir `results.json`.

## 9. Límites

- El cristal solo protege lo que la memoria completa reconstruye con 16 expansiones. Aquí la frontera es mayor que en B, y puede perder relaciones.
- Soltar es una intervención del evaluador, no una decisión del motor.
- Mundos pequeños y leyes deterministas. `aislado` es la única aproximación al ruido.
- «Otro dominio» significa otro origen y otros ámbitos, con nodos compartidos. No exige traducir vocabularios.
- La cantidad de repeticiones y desvíos la elige el evaluador: las cifras no se generalizan.
