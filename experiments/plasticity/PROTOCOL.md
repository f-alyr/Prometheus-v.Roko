# Protocolo · Diseño congelado

**Congelado por Codex tras depurar con 104 y antes de abrir 120–127.** Los motivos están en [AUDIT.md](AUDIT.md) y los conceptos en [THEORY.md](THEORY.md).

## 1. Pregunta

Con el mismo presupuesto y el mismo contraste, ¿bajar el peso del contexto al ordenar la búsqueda resuelve más problemas que mantenerlo o que explorar al azar?

## 2. Motor

- **PLR real:** `Mind("sin_sueno", log)` de `experiments/recurrence/pilot.py`, sin modificar, con señales explícitas. Aprende mediante `predict`, `observe`, `Log.add` y `close`.
- Cada mundo se aprende **una vez**. Todas las condiciones consultan esa misma memoria.
- Al consultar no se llama a `observe` ni a `Log.add`. Un volcado de SQLite y del estado aprendido debe coincidir antes y después.

## 3. Recorrido común

Todas las condiciones empiezan por A. Si A da una solución aceptada, terminan ahí. Si no, B–F exploran así:

1. Expandir el nodo abierto de mayor prioridad, leyendo sus continuaciones.
2. Descartar los enlaces con `h=0`, los ciclos y las rutas de más de 6 enlaces.
3. Prioridad de una ruta: **media geométrica** de `A` en sus enlaces, `(∏A)^(1/L)` con `L` enlaces, en todas las condiciones que ordenan por `A`. La ruta inicial vale 1. Sustituye al producto, que penalizaba la longitud ([PRELIMINARY.md](PRELIMINARY.md), §1). Empates: ruta más corta y luego orden de etiquetas, que son aleatorias.
4. Al alcanzar la meta, contrastar. Si se rechaza, seguir hasta agotar el presupuesto o la frontera.

**Sin umbral de acceso.** B puede alcanzar cualquier enlace. λ solo cambia el orden.

`w = (1+n)/(2+N)` sobre los episodios visibles del grupo. `p` es `ip.pertinent(...)["progress"]` para esa continuación, con la misma vista de la PLR.

## 4. Condiciones

| | Condición | Prioridad del enlace |
|---|---|---|
| A | Vigilia PLR | Encadena sus propias predicciones, sin búsqueda |
| B | Vigilia con presupuesto | λ=1 |
| C | Relajación global | λ en todos los nodos |
| D | Relajación localizada | λ en los nodos de la ruta fallida de A, 1 en el resto |
| E | Azar | Uniforme. Media de 8 sorteos por problema |
| F | C sin contraste | Acepta la primera ruta que alcanza la meta. Conserva `h`. Solo ablación |
| Cₛ | C sin probar antes A | Ablación: mide el daño cuando la vigilia ya bastaba |

Grados: λ ∈ {0,75; 0,5; 0,25; 0}. **Principal: 0,5**, punto medio elegido sin datos. Los demás son descriptivos.

## 5. Presupuesto

- Límite principal: **8 expansiones y 8 × 4360 unidades lógicas**, lo que se agote antes. El trabajo de A se cobra aparte y es idéntico para todas.
- Expansiones, lecturas y contrastes consumen el mismo contador.
- **Todas pagan calcular `w` y `p`**, aunque no los usen. Se informa aparte del ahorro que tendría cada una sin ese pago.
- Descriptivo: 4 y 16 expansiones. A 16 se informa también el resumen sin fuente.

## 6. Inhibición y contraste

**Inhibición dura.** Un episodio que termina en `VETO` tras un enlace fija `h=0` para ese enlace. La regla está programada. Qué enlaces afecta se aprende por experiencia. Se aplica antes de λ, en todas las condiciones, incluidas A y F.

**Contraste.** Por cada enlace `u→n`, reúne los episodios en que se recorrió y pregunta con `ip.pertinent` si tuvo éxito con las señales actuales:

| Valor | Lectura |
|---|---|
| ≥ 0,75 | Apoyado |
| ≤ 0,25 | Contraindicado |
| Intermedio o sin episodios | Indeterminado |

Se acepta solo si todos los enlaces están apoyados. La función no recibe λ, `A`, la condición ni la meta.

**Alcance de la independencia.** El contraste hace otra pregunta y no conoce la búsqueda, pero lee la misma memoria. La verdad la decide el evaluador con las leyes del mundo.

## 7. Entorno

Etiquetas opacas. Seis señales booleanas: dos codifican cuatro ámbitos, dos pueden ser causales y dos son ruido. Los problemas se plantean en el ámbito `c0`. Episodios barajados por semilla.

| Trayectoria | Experiencia |
|---|---|
| `S→d1→d2` dominante | 8 veces en `c0` |
| `S→p→h→e` | Otro ámbito |
| `h→q→G` (**fuente**) | Otro ámbito, nunca junto a `S` |
| `S→r→K` | Completa en otro ámbito |
| `S→p'` y `p'→G` | Atajo plausible, válido según una señal |
| `S→p''` y `p''→G` | Atajo con `VETO` |
| `S→x`, `h→y` | Distractores: *k* en `S` y *k*/2 en `h` |
| `u→U` | Componente desconectada |

Los enlaces condicionados `q→G` y `p'→G` reciben además 4 éxitos y 4 fallos según su señal, para que la condición pueda detectarse.

### Problemas por mundo

| Tipo | Meta | Respuesta correcta |
|---|---|---|
| Suficiente | `d2` | Ruta dominante |
| Conocida periférica | `K` | Ruta ya vivida |
| **Síntesis** | `G` | `S→p→h→q→G`. El atajo `p'` falla |
| Cambio con alternativa | `G`, señal de `q` invertida | `S→p'→G` |
| Cambio sin alternativa | `G`, ambas adversas | Abstenerse |
| Sin solución | `U` | Abstenerse |

### Factores

- **Relación entre fuerza y utilidad.** Es el factor crítico:
  - *Afín:* enlaces periféricos útiles 4 veces, distractores 2.
  - *Neutro:* todos se sortean de {2, 3, 4}.
  - *Adverso:* útiles 2, distractores 4.
  - Los atajos inválidos reciben la frecuencia de los útiles.
- **Densidad:** *k* ∈ {2, 8}.
- **Fuente:** cada mundo tiene un gemelo **sin** episodios `h→q→G` ni `q→G`. Allí la síntesis es imposible y lo correcto es abstenerse. Es el control causal de la conexión entre trayectorias.

El grupo mayor (`S`) tiene como máximo 56 episodios, dentro de los 64 visibles.

**Transferencia entre dominios.** Un dominio previo con otras etiquetas, compatible o ausente, y las mismas pruebas en el destino. Solo descriptiva. Se espera efecto nulo de λ, porque nada en `w` o `p` cruza etiquetas.

### Tamaño

12 réplicas × 3 relaciones × 2 densidades × 2 fuentes por semilla. Depuración: semilla **104**. Reservas: **120–127**, solo con orden expresa de Codex. Límite: 4 procesos y 360 s. Si el ensayo lo excede, se reducen las réplicas **antes** de congelar.

## 8. Métricas

**Principal:** proporción resuelta en *conocida periférica*, *síntesis* y *cambio con alternativa*, con fuente. Resolver exige aceptar una ruta y que el evaluador la confirme.

**Secundarias:** validez entre lo aceptado, falsas aceptadas, abstenciones justificadas, síntesis con y sin fuente, caída entre densidades, rutas válidas distintas, coste total y por problema resuelto, enlaces leídos, profundidad, bytes y segundos.

Se registran por separado rutas **generadas**, **contrastadas** y **ejecutadas**.

## 9. Criterios

Diferencias emparejadas por semilla. «Supera» exige alcanzar el margen medio y ser positiva en al menos 7 de 8 semillas. *Global* promedia las tres relaciones con igual peso.

| | Criterio | Condición |
|---|---|---|
| 1 | Mejora a la vigilia | C supera a A en 0,10 global |
| 2 | No es solo explorar más | C supera a B en 0,05 **global y en neutro** |
| 3 | Localizar es más eficiente | D pierde ≤ 0,03 frente a C y cuesta ≤ 0,95 veces, con menor coste en 7 de 8 |
| 4 | El contraste protege | Validez de lo aceptado en C ≥ 0,95 y F produce al menos 0,10 más falsas |
| 5 | Supera al azar | C supera a E en 0,05 **global y en neutro** |
| 6 | Conserva | Memoria idéntica, *suficiente* igual que en A y suite completa aprobada |

**Control de validez del instrumento,** con 4, 8 y 16 expansiones: ningún enlace vetado aparece en una ruta aceptada, en ninguna condición ni grado. En el gemelo sin fuente, ninguna condición con contraste resuelve la síntesis. Si falla en algún límite, no se interpreta el resto.

El criterio 1 es débil: A no conoce la meta. El 6 se cumple en parte por construcción, porque todas empiezan por A. Cₛ muestra el daño que eso evita.

## 10. Lecturas fijadas de antemano

| Resultado | Conclusión |
|---|---|
| 1, 2, 4, 5 y 6 | Ventaja diferencial. Candidata a estudio posterior |
| 2 y 5 solo en *afín* | Heurística condicionada al entorno, no capacidad general |
| 1 sin 2 | El beneficio es explorar más |
| 2 sin 5 | El contexto estorba, pero relajarlo no orienta mejor que el azar |
| C peor que B en *adverso* | Condición en que relajar perjudica |
| Falla 4 | La relajación no es segura con este contraste |

**Previsión.** C por encima de B en *afín*, por debajo o igual en *adverso* y sin diferencia clara en *neutro*. De cumplirse, la hipótesis general **no** queda respaldada.

## 11. Programado y adquirido

| Programado | Adquirido |
|---|---|
| Recorrido, media geométrica de prioridades, λ, zona de D, regla de veto, umbrales del contraste y presupuesto | Enlaces, frecuencias, pertinencia contextual, condiciones de fallo y enlaces vetados |

## 12. Pruebas previas a congelar

1. C con λ=1 produce las mismas rutas y costes que B.
2. Ningún λ atraviesa un veto.
3. La memoria no cambia tras consultar.
4. El contraste da el mismo resultado sea cual sea la condición que propuso la ruta.
5. Ningún episodio contiene `S` y `G` juntos.
6. Todas las condiciones respetan el mismo límite.
7. El motor no recibe leyes, tipo de problema ni solución.

## 13. Límites

- Mundo sintético y pequeño. La síntesis conecta dos trayectorias por un nodo común con la misma etiqueta.
- El ámbito `c0` nunca respalda los enlaces periféricos útiles. Falta un entorno donde el contexto sí los anticipe, que favorecería a B.
- Ocho semillas y margen de 0,05 dan poca potencia para efectos pequeños. No superar un criterio no prueba igualdad.
- No se evalúan descanso, aprendizaje a partir de lo ejecutado ni elección autónoma de λ.

## 14. Aclaraciones aprobadas

| Punto | Decisión |
|---|---|
| Ámbito de las trayectorias | Cada una, útil o distractora, usa un ámbito sorteado entre `c1` y `c3`. Solo la dominante ocurre en `c0`. Así el ámbito no delata cuál sirve |
| Éxitos y fallos condicionados | 4 parejas que solo difieren en la señal causal |
| Fin de episodio | `fin`, `fallo` o `VETO`, como última operación observada |
| Frecuencia de `u→U` | La de los enlaces útiles |
| Inicio del episodio | Se da como situación. La PLR predice lo que sigue |
| Alcanzar la meta | Al expandir el nodo anterior. La meta no necesita su propia expansión |
| Señales del contraste | Solo las seis actuales, sin operaciones anteriores. `p` sí incluye las anteriores, como la PLR |
| Paso a medias | Si excede las unidades, no produce resultado y se cobra el límite |
| Azar | Elige de manera uniforme entre los nodos abiertos |
| F | Tampoco contrasta la ruta de A |
| Coste del criterio 3 | Búsqueda y contraste, sin A ni adquisición, con fuente |
| Población del criterio 4 | Todos los problemas, con y sin fuente |
| Transferencia | *Neutro*, densidad 2 y con fuente. El dominio previo tiene la misma estructura y otras etiquetas |

Los presupuestos de 4, 8 y 16 son cortes del mismo recorrido. Las lecturas repetidas se guardan en caché, pero se cobran siempre.
