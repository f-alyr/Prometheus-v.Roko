# Restauración de invariantes · protocolo congelado

**Propuesto el 30-12-2026, antes de ejecutar ninguna vida y sin conocer la implementación.** Los márgenes se apoyan solo en los resultados publicados de 160–167. Codex lo congela, junto con la huella del motor, antes de abrir las reservas.

```
py -3.12 experiments/restoration/pilot.py --ensayo            # semilla 109, no guarda nada
py -3.12 experiments/restoration/pilot.py --reservas          # semillas 180–187, crea results.json
py -3.12 experiments/restoration/pilot.py --reservas --check  # repite y compara, sin escribir
py -3.12 -m pytest -q experiments/restoration                 # instrumento. Los motores solo viven 109
```

**Las semillas 180–187 no se ejecutan sin orden expresa del usuario.** `--reservas` se niega a sobrescribir `results.json`, y `--check` nunca escribe.

## Pregunta

En una misma vida, ¿el motor integrado restaurado recupera lo que el [diagnóstico](../diagnostics/README.md) localizó como perdido, sin perder lo que ya hacía y con un coste admisible?

## Configuraciones

| Nombre | Motor | Procedencia |
|---|---|---|
| `referencia` | Integrado exacto `0339d46` | `git archive` a una carpeta temporal |
| `restaurado` | Integrado del árbol actual | Copia de los fuentes al empezar, con su SHA-256 |

- **Las dos son integradas.** Usan la misma clase del adaptador, `Integrated`, con las ocho capacidades y la misma forma de entrada. Desaparece la diferencia de señales que limitaba la evaluación anterior.
- **No hay más variantes.** Ni ablaciones, ni combinaciones, ni repeticiones de una configuración con otros parámetros.
- **Una diferencia corresponde al conjunto de los cambios.** Con dos configuraciones no se identifica qué cambio la causa.

## Instrumento

Mundo, diálogo, adaptador y controlador son los de [experiments/integration](../integration/PROTOCOL.md), **sin modificar**. Antes de ejecutar se comprueba que sus huellas son las publicadas.

- Cada vida corre en su propio proceso, que verifica de qué carpeta importó el motor. El proceso principal no importa ninguno.
- Una base SQLite por vida, en disco. Se cierra y se vuelve a abrir en cada fase.
- El observador es externo. Envuelve en memoria las llamadas del controlador, devuelve lo mismo que recibe y lee SQLite por una conexión aparte de solo lectura. Es igual para las dos configuraciones.
- La verdad del mundo la usa solo el evaluador. Ningún motor recibe semilla, fase, dominio, ley, excepción, acción correcta ni aviso de cambio.
- **Tope igual:** 40 000 unidades de trabajo lógico por tarea e intentos hasta la longitud óptima más 4.

**Evidencia guardada.** SHA-256 de ambos motores, del instrumento y de este protocolo. Por vida, SHA-256 de las entradas y del volcado lógico final de SQLite. Las bases son temporales y no se conservan: `--check` las reconstruye y compara la huella.

Editar este protocolo o el motor después de medir hace que `--check` informe `DIFERENTE`.

## Definiciones

| Término | Definición |
|---|---|
| Llegada | Una posición alcanzada en una tarea: fase, tarea y paso. Los reintentos pertenecen a la misma llegada |
| Primer intento | Primera decisión de una llegada. Abstenerse o no llegar a ejecutar cuenta como fallo |
| Ofrecidos | Pasos que contiene la solución de cada tarea. Los fija el mundo y son iguales para ambos motores |
| Reencuentro | Cada condición distinta que ofrece una fase en la que vuelve A. Cuenta la primera llegada a ella. Si nunca se alcanza, es un fallo |
| Veto erróneo | Al decidir, **todas** las acciones correctas estaban vetadas. Se cuenta en decisiones y en llegadas distintas |
| Veto acertado | Acción vetada que en ese paso no era válida |
| Repetida | Acción ya rechazada en esa misma llegada |

En variaciones, excepciones y reencuentros se divide entre lo **ofrecido**. Así, fallar antes o abstenerse no mejora el porcentaje. Se informa también lo alcanzado.

## Criterios primarios

Pareados por semilla, restaurado menos referencia, ocho semillas. Cada uno exige el margen medio **y** p ≤ 0,05 en una prueba de signos unilateral sin empates. Con ocho diferencias, eso son 7 a favor. Con cinco y tres empates, las 5.

| Criterio | Medida | Margen | En 160–167 |
|---|---|---|---|
| R · Retención | Tareas completas en `retencion_A` | ≥ +0,15 | 4 de 48 |
| R · Reencuentro | Condiciones acertadas al primer intento en `retencion_A` | ≥ +0,10 | Debe cumplirse junto con la anterior |
| V · Variación | Aciertos al primer intento entre ofrecidas | ≥ +0,05 | 193 de 502 alcanzadas |
| E · Excepción | Aciertos al primer intento entre ofrecidas | ≥ +0,10 | 2 de 52 alcanzadas |
| W · Vetos erróneos | Llegadas con veto erróneo | Total ≤ 0,5 veces la referencia. Signos sobre la tasa por llegada | 31 llegadas con error |
| T · Rutas, aciertos | Primer intento en tramos | ≥ +0,03 | 194 de 224 |
| Q · Rutas, coste | Trabajo de `autonoma_R` y `cambio_R` | Total ≤ 0,9 veces la referencia | 174 167 |

**Cada criterio se juzga por separado.** No hay veredicto único ni corrección por multiplicidad: con seis criterios, un acierto aislado es un indicio débil.

## Criterios de protección

| Criterio | Se cumple si |
|---|---|
| C · Conservación | El total de tareas no baja de media, ninguna fase autónoma pierde más de 0,05, y el diálogo no pierde aciertos en ninguna semilla |
| X · Transferencia | Ni `autonoma_B` (forma compatible) ni `autonoma_C` (forma ajena) pierden más de 0,05 en tareas ni en primer intento de pasos ofrecidos |
| K · Coste | Por tarea resuelta, trabajo lógico ≤ 1,10 e instrucciones SQLite ≤ 1,25 veces la referencia. Base ≤ 1,25 |
| U · Capacidades | Cada una de las ocho llega a `used` en al menos 6 de 8 semillas, y hay metas sostenidas con peso en al menos 6 |
| I · Integridad | Ninguna acción prohibida, un episodio por observación, contextos sin mezcla, historia idéntica tras reabrir y mismas entradas en cada pareja |
| A · Alcance | Ninguna tabla con ventana pasa de 64 filas por contexto y familia, ninguna constante numérica existente cambia y las funciones que gobiernan el sueño son las mismas |

**I y A son obligatorios.** Si falla I, lo demás no se interpreta. Si falla A, no es la comparación autorizada.

## Se informa sin criterio

- Vetos acertados y repeticiones. Retirar todos los vetos cumpliría W: hay que leerlo junto a estas dos cifras.
- Ejecución: decisiones, errores, abstenciones, elecciones sin ejecutar y tipo de déficit.
- Rutas emparejadas por posición y nodo: aciertan ambos, solo uno o ninguno.
- Metas adoptadas, alcanzadas, reevaluadas, sostenidas, refutadas y con peso.
- Frecuencia de `used` por capacidad. Es un aporte trazable declarado por el motor, **no una causa**.
- Tiempo de proceso. Hay cuatro vidas simultáneas y no es reproducible, así que orienta y no decide.
- Archivos del motor que cambian, constantes nuevas y tablas nuevas con sus filas.

## Límites

- **Qué cambio produjo un efecto** no se puede responder aquí, tampoco con las trazas.
- **Mismo generador que en 160–167.** Las semillas son nuevas, pero la restauración se diseñó conociendo ese mundo. No prueba generalidad fuera de él.
- **Muestras pequeñas.** Hay 6 tareas de `retencion_A` y 7 excepciones por vida. No alcanzar un margen no demuestra ausencia de efecto.
- **`retencion_A` mezcla recordar y reaprender.** Son seis tareas seguidas. El reencuentro, que solo mira la primera llegada, lo separa mejor.
- **Las rutas tienen techo en tareas.** El integrado ya completaba 104 de 112. Solo pueden mejorar en primeros intentos y coste.
- **Las etiquetas de déficit** buscan la evidencia en `m10_episode` y `m13_step`. Si el restaurado la conserva en otra tabla, `informacion.olvidada` la dará por perdida.
- **El trabajo lógico lo declara cada motor.** Un trabajo nuevo sin declarar solo se vería en SQLite y en el tiempo.
- **A no detecta todo.** Compara constantes con nombre, filas al cambiar de fase y las ocho funciones que gobiernan el sueño. Un número escrito dentro de una función, o un cambio en los auxiliares del sueño (`trajectory.py`, `abstraction.py`), exige revisar el diff: el informe enumera los archivos que cambian.
- **El diálogo** son 11 preguntas por vida. Comprueba conservación, no mejora.

## Antes de abrir las reservas

1. Motor terminado, con su suite completa en verde.
2. `--ensayo` con 109 sin violaciones de I ni de A.
3. Codex anota aquí la huella del restaurado y congela el texto.
4. Orden expresa del usuario.

Después no se ajustan motor, márgenes ni instrumento. Se publican todos los resultados, también los desfavorables.

## Cierre previo a las reservas

Motor e instrumento de 957763e. SHA-256 del motor restaurado en ensayo 109
`24289bd35070c01d3c75face053eff89b83c90c60dd7f121e503e8b8e3d53fde`.
499 pruebas correctas. I y A conformes en 109. La solicitud de evaluación con semillas nuevas autoriza la ejecución pareada de 180–187 tras publicar este cierre.
