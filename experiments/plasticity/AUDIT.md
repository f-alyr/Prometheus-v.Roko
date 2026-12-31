# Auditoría: qué puede relajarse sin añadir un módulo

Lectura de código en `9f90b85` (motor sin cambios desde `73a6dee`). No se ejecutó ningún experimento ni la suite. Solo se comprobaron referencias Git y el mínimo de evidencia del contraste (§4). **[E]** evidencia en archivos. **[I]** interpretación.

**Conclusión.** El motor ya contiene las piezas: fuerza, pertinencia contextual, atención acotada, composición y contraste. La PLR las usa para predecir **un** paso, no para buscar una meta. Falta un recorrido de prueba que encadene sus continuaciones. Ese recorrido es andamiaje programado y debe ser idéntico en todas las condiciones. La relajación cabe en una línea: el exponente con que el contexto ordena el acceso.

## 1. Referencias

| Referencia | Estado |
|---|---|
| `main` | `4c813a2`, coincide |
| `experiment/resolucion-referencial` | `73a6dee`, local y remota. Es posterior a `48ec719`, que publicó los datos |
| Rama actual | `experiment/plasticidad-combinatoria`, nacida de `73a6dee` |
| 471 pruebas | Dato del registro. No se repitieron aquí |

## 2. Relajaciones que ya existen en el núcleo

| Mecanismo | Qué hace | Alcance |
|---|---|---|
| `ask(acceptance=…)`, `associative.py:391` | Sustituye todos los umbrales de salto en una consulta | **Global**, temporal, sin escribir memoria |
| `reconsider` y `opened`, `trajectory.py:168` y `416` | Reabre un solo salto inhibido | **Local**. No baja de `NEUTRAL` = 0,725 |
| `strict`, `associative.py:449` y `498` | Impide los saltos | Restricción inversa |
| Contradicción en `compose`, `trajectory.projections` | Un contraejemplo veta | **Dura**, independiente del umbral |

- **[E]** La asimetría importa: `acceptance` admite valores por debajo de `NEUTRAL`, mientras que `opened` conserva ese suelo.
- **[I]** El núcleo ya separa acceso y validez: un salto abierto produce `hypothesis`, no `observed`.
- **[I]** Estas piezas actúan sobre marcos textuales inducidos por `sleep`. Usarlas aquí mezclaría la pregunta con el sueño del núcleo. Sirven de precedente, no de instrumento.

## 3. Qué restringe el acceso en la PLR

`experiments/recurrence/pilot.py`, brazo `sin_sueno`.

| Restricción | Dónde | ¿Se relaja? |
|---|---|---|
| Responde con una sola continuación | `guess`, l. 221 | No. Es la condición A |
| El objeto prefijado contesta antes de contrastar | l. 232 | No. Forma parte de A |
| La latencia oculta rasgos habituales sin utilidad | `latent`, l. 262 | No. Vista común a todas las condiciones |
| Solo ve los 64 últimos episodios por grupo | l. 225 | No. Es límite de evidencia. El entorno no lo rebasará |
| La pertinencia favorece lo visto en contextos parecidos | `ip.pertinent`, `invariance/pilot.py:169` | **Sí** |

**[E]** `predict` no recibe la meta. A solo la alcanza si está en su continuación habitual. Superar a A será, por tanto, poco informativo. **La comparación decisiva es con B y E.**

## 4. Operadores reutilizables

| Función | Pieza | Detalle |
|---|---|---|
| Fuerza histórica `w` | Recuento de `Log.after` | `(1+n)/(2+N)`, la misma suavización del motor |
| Pertinencia `p` | `ip.pertinent(...)["progress"]` | Probabilidad de la continuación en el contexto actual |
| Atención | `tr.attend` | Orden estable y capacidad 4 |
| Composición | Producto de fiabilidades en `tr.reflect`, l. 531 | Encadena transiciones sin repetir estados. Exige estados exactos, por lo que no se llama directamente |
| Contraste | `ip.pertinent` sobre resultados | Otra pregunta: ¿este enlace funcionó aquí? |
| Coste | `Meter`, `Mind.cost` | Unidades lógicas |

**Mínimo de evidencia [E].** Con unas ocho divisiones candidatas, el filtro exige una ganancia superior a log 9 = 2,197. Una separación perfecta de 3 aciertos y 3 fallos aporta 2,169. Con 4 y 4 aporta 3,227. Una condición necesita al menos 4 y 4 para detectarse de forma fiable. Dos aciertos sin fallos dan 0,75, el umbral `SURE`.

## 5. Compatibilidad de `A = w·m^λ`

Compatible, con dos precisiones.

1. **`m` no necesita pesos nuevos.** Tomando `m = p/w`:

   `A = w·(p/w)^λ = w^(1−λ)·p^λ`

   Con λ=1 queda la pertinencia contextual existente. Con λ=0 queda la fuerza histórica. Ambas se leen, ninguna se escribe.

2. **La inhibición absoluta no puede vivir en `m`.** Si `m=0`, entonces `m^0=1` y el enlace prohibido reaparece con λ=0. Se necesita un factor externo:

   `A = h·w^(1−λ)·p^λ`, con `h ∈ {0,1}` calculado sin λ.

## 6. Riesgos que condicionan el diseño

1. **Ordenar no crea soluciones.** Si λ solo cambia prioridades, una búsqueda sin límite encuentra lo mismo con cualquier λ. La ventaja solo puede existir con presupuesto finito, y es de eficiencia.
2. **Un umbral amañaría la prueba.** Si la vigilia tuviera un corte de acceso, B no lo superaría con ningún presupuesto. B debe poder alcanzar todo.
3. **El generador puede decidir el resultado.** Relajar pasa a confiar en `w`. Ayudará si lo fuerte en otros contextos suele servir y perjudicará si suele distraer. Esa relación debe ser un factor declarado, con un caso neutro.
4. **«No visto aquí» no es «falló aquí».** Sin fallos registrados, el contraste solo castigaría la rareza.
5. **Costes distintos.** λ=0 y el azar no necesitan calcular `p`. Para no regalarles expansiones, todas las condiciones pagan la misma evaluación.
6. **Transferencia entre dominios.** `w` y `p` se indexan por etiqueta. Solo los roles (`R`) cruzan dominios, y solo describen repeticiones. No hay razón para esperar que λ transfiera síntesis.

## 7. Qué no se reutiliza

El sueño y sus reguladores, `Regulation` como política de descanso, la inhibición persistente de `retention` y los pesos escritos del prototipo.
