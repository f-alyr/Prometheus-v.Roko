# Dinámica del aprendizaje · instrumento y datos

Las reservas 240–247 se ejecutaron después del cierre. Consulta el [informe](README.md) y las [curvas](curves). El diseño, los criterios y los límites están en [PROTOCOL.md](PROTOCOL.md).

## Comandos

Desde la raíz del repositorio, con historial completo de git:

```
py -3.12 -m pytest -q experiments/learning_dynamics                 # instrumento
py -3.12 experiments/learning_dynamics/pilot.py --ensayo            # semilla 139, imprime y no guarda nada
py -3.12 experiments/learning_dynamics/pilot.py --reservas          # solo desde el cierre b2b9931 si no existe results.json
py -3.12 experiments/learning_dynamics/pilot.py --reservas --check  # réplica: «Idéntico» o «DIFERENTE», sin escribir
```

Usa 10 procesos a la vez (`WORKERS` en `pilot.py`). El ensayo tardó entre 133 y 156 s en un equipo de 12 núcleos, según la carga. Las reservas son ocho veces ese trabajo: unos 20 minutos.

## results.json

Cada clave ocupa una línea del archivo. Para graficar bastan `diseno` y `resumen`.

| Clave | Contenido |
|---|---|
| `semillas`, `motores`, `instrumento`, `limite` | Identidad de lo medido: semillas, huellas y presupuesto por tarea |
| `diseno` | Dosis, puntos preguntados, bifurcación, troncos, ramas, sondas por brazo y nombre de las cuatro situaciones |
| `criterios` | L1–L18. Cada uno con `cumple` y sus partes |
| `regimenes` | `[brazo][motor][tipo]`: régimen, primera dosis ≥ 0,75, cambio tardío, máximo, final y causas de los fallos tardíos. `lectura`, solo en `diversa` y `actual` |
| `transiciones` | `["diversa"][motor]`: candidatos por semilla con antecedentes, número de semillas y falsa alarma |
| `resumen` | `[brazo][motor]` → `puntos` y `medidas` |
| `corridas` | Datos crudos, una entrada por semilla, brazo y motor |

### resumen

- `puntos[n]` tiene `fase`, `dosis` (unidades dentro de esa fase) y `cobertura`.
- `medidas[nombre][n][s]` es el valor en el punto `n` y la semilla `s`, en el orden de `semillas`. Es `null` si no existe ahí, por ejemplo, los errores de práctica en la dosis 0.
- **Una rama empieza tras 16 unidades de su tronco.** Su curva completa son los puntos del tronco (`diseno.ramas[rama][0]`) hasta 16 y después los suyos.
- `cobertura` es la de la primera semilla. La de cada semilla está en `corridas`.

| Medida | Qué es |
|---|---|
| `acierto.<tipo>` | Proporción de aciertos. No existe para `desconocida` |
| `acierto.estricta.situacion0`…`3`, `.contexto_quieto`, `.contexto_alterna` | La misma, por situación y por contexto |
| `otra.<tipo>`, `ajena.<tipo>` | Eligió la otra apertura, o una acción que no era ninguna de las dos. En `estricta`, `otra` es acertar según la ley contraria. En `contexto` y `transformacion`, repetir el caso recién vivido |
| `equivalencia` | Parejas `estricta`–`renombrada` con el mismo papel elegido |
| `ventaja.<tipo>`, `separacion` | Distancia entre las dos predicciones más altas, y la de `estricta` menos la de `desconocida` |
| `discriminacion` | Situaciones con `ancla` y `excepcion` acertadas a la vez |
| `practica.trabajo_acumulado` | Coste de practicar hasta ese punto. En una rama incluye su tronco |
| `practica.errores_por_escena`, `practica.primer_intento`, `practica.completas` | Desde el punto anterior. Una escena se corta al agotar sus intentos, y entonces **no muestra su solución**: conviene mirarlo antes de atribuir algo a la dosis |
| `trabajo.<tipo>`, `resolucion.trabajo` | Coste de resolver: medio por pregunta, y total del punto |
| `disponible.estricta`, `usada.estricta` | Hay lectura favorable al papel correcto, y una relación pesó en lo elegido |
| `uso_superior` | Preguntas `encadenada` en que pesó una relación condicionada por otra |
| `colision` | Preguntas con la misma descripción interna que otra de respuesta contraria |
| `causa.<tipo>.<clase>` | Fallos de cada clase, sobre todas las preguntas del tipo. Suman 1 − `acierto` |
| `fallo_con_rastro.<tipo>`, `fallo_sin_rastro.<tipo>` | Inaccesibilidad y desaparición de la operación vivida |
| `relaciones.*` | Guardadas, con diferencias, superiores, nuevas, perdidas y reaparecidas desde el punto anterior, y su evidencia reciente favorable |
| `memoria.*` | Objetos, pasos y referencias guardados |

`disponible`, `usada`, `colision`, `causa` y `relaciones` **solo existen en `actual`**: la referencia no declara relaciones sin nombres. Su ausencia no es un cero.

### corridas

- `sondas` describe las preguntas en su orden: `tipos` (cuántas de cada uno, seguidas), `papel` correcto (`0` o `1` según la apertura, `-` si es otra acción), `situacion` y `operacion`.
- `puntos[n].sondas` guarda una columna por dato, en ese mismo orden:

| Columna | Valores |
|---|---|
| `acierto`, `consultada`, `usada`, `resuelta`, `dudosa` | Texto de `0` y `1` |
| `papel` | Papel elegido: `0`, `1` o `-` |
| `estado` | Relación del papel correcto: `r` reconocida, `a` aproximada, `u` desconocida, `i` indiferente, `e` excepción, `-` ninguna |
| `respaldo` | Lectura del papel correcto: `r` desde una relación guardada, `e` desde episodios, `-` no habla |
| `favor` | Progreso que predice esa lectura. A favor si es ≥ 0,5 |
| `nivel` | `2` si pesó una relación superior, `1` si una simple, `0` si ninguna |
| `relacion`, `firma` | Índices en `claves` y `firmas` de la corrida |
| `confianza`, `ventaja`, `trabajo` | Listas |

- `puntos[n].sondas.motivos` y `puntos[n].practica.finales` cuentan por qué se detuvo una pregunta y cómo terminó cada escena practicada.
- `puntos[n].memoria.relaciones` son filas `[clave, fila, aciertos, fallos, recientes favorables, recientes, con diferencias, superior]`. **La identidad es `claves[clave]`**, no la fila: sirve para seguir una relación entre puntos.
- `puntos[n].memoria.rastro` da, por operación, objetos guardados y pasos confirmados.
- `puntos[n].practica.primeros` es el resultado al primer intento de cada escena practicada, en orden. Permite una curva escena a escena.
- `huella_base` es el contenido de la base a las 16 unidades. Debe coincidir entre una rama y su tronco.

## Para el informe

- **Comparar `bloques` con `diversa`, y `inicio` y `final` con `frecuente`, solo en 8, 16, 24 y 32.** En las demás dosis no han vivido las mismas escenas.
- La unidad estadística es la semilla. Mostrar las ocho, no solo la media.
- Escala de dosis: los puntos no son equidistantes.
- La media de semillas puede ocultar saltos en dosis distintas. Las transiciones se buscan semilla a semilla.
- En `excepcion` no hay `otra`: ninguna apertura es la respuesta.
- No llamar «límite arquitectónico» a más que lo que permite la lectura conjunta del protocolo.
- `analyse(corridas, semillas)` en `pilot.py` rehace todo lo derivado sin ejecutar motores.
