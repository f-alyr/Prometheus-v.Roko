# Resolución referencial: resultados del piloto

Protocolo previo en [PROTOCOL.md](PROTOCOL.md), datos en [results.json](results.json). Base estable 4c813a2, motor sin modificar.

**Conclusión.** El motor opera sobre referencias a trayectorias igual que sobre cualquier otro nombre. Eso apoya la clausura (H2), pero también impide atribuir a la referencia los comportamientos de tipo lógico: con átomos vacíos salen idénticos. La progresión se detuvo en 5–6, porque tras una contradicción el error se repite. El sueño de orden superior (fase 7) no se ejecutó.

## Cómo reproducir

```
py -3.12 experiments/referential/pilot.py            # mide y guarda results.json
py -3.12 experiments/referential/pilot.py --check    # repite y compara, sin escribir (ignora tiempo y memoria)
py -3.12 experiments/referential/pilot.py --ensayo   # semilla 100, solo para depurar
```

## Diseño

- **Trayectorias.** Rutas de dos pasos ejecutadas y acreditadas por `Regulation` con reflexión, como en el piloto categórico. La verdad es el registro del mundo, independiente del adaptador.
- **Relaciones.** `sigue`, `coini` (mismo inicio), `cofin` (mismo final) y `comed` (mismo medio) comparan estados observados.
- **No circularidad.** La regla `coini = sigue ∘ cofin` es contingente. En las familias `roto` se cumplen las mismas premisas y la conclusión es falsa.

| Brazo | Nombre de la trayectoria |
|---|---|
| `contenido` | todo su contenido y procedencia, sin referencia |
| `referencia` | identificador, y se abre solo cuando hace falta |
| `expansion` | identificador, pero se abre todo en cada consulta |
| `atomos` | etiqueta vacía: control de mera renominación |

Un rival de asociación simétrica responde a las mismas celdas de los niveles 2 a 4. Hay 8 semillas y 61 consultas por brazo y semilla.

## Resultados

Las 8 semillas dieron el mismo resultado en todas las celdas.

| Nivel | Puerta | Evidencia en `referencia` |
|---|---|---|
| 1. Identidad | abre | Recupera pasos, episodios y condiciones, también en orden 2. Distingue dos ejecuciones iguales |
| 2. Relaciones | abre | Recupera las observadas y se abstiene sin evidencia |
| 3. Composición y categoría | abre | Acierta el caso retenido y el de orden 2. Se abstiene sin premisa, sin triángulos, con una sola fuente, sin testigo o con contraejemplo |
| 4. Analogías lógicas | abre, con reservas | Ver tabla siguiente |
| 5–6. Contradicción | **no abre** | Falla el criterio de revisión |
| 7. Sueño | no ejecutado | — |

| Analogía | Resultado |
|---|---|
| Conjunción, disyunción | Patrón correcto, pero ya programado en `compose` y `search`. No cuentan para la puerta |
| Implicación | Parcial. Predice hacia delante, no afirma la conversa y un contraejemplo la retira. Sin él, afirma una conclusión falsa (8/8). No hay contrapositiva |
| Equivalencia entre relaciones | Parcial. `coini` y `cofin` se sustituyen en ambos sentidos hasta que un contraejemplo lo veta. Es equivalencia observacional |
| Equivalencia entre objetos | **No.** El motor descarta reglas cuya meta también es premisa, así que no sustituye una trayectoria por otra |
| Exclusión | **No.** Lo excluido y lo desconocido reciben la misma abstención. Además, marca conflicto entre dos hechos verdaderos |

**Contradicción**, por semilla, tras el primer error:

| Cambio | Válidas correctas | Errores repetidos | Descubre el rasgo |
|---|---:|---:|---|
| visible | 4/4 | 2 de 4 (se admitía 1) | sí |
| oculto | 4/4 | 4 de 4 | no |

En el cambio visible, el primer error repetido aparece porque la nueva situación empieza sin historial. El segundo coincide con la reapertura por reconocimiento (`trajectory.reconsider`) descrita en el piloto anterior.

## Costes

Unidades sumadas sobre 8 semillas. La experiencia compartida (198 376 más 8656 acciones) va aparte.

| Brazo | Construcción | Consulta | Expansión | Total | Aperturas |
|---|---:|---:|---:|---:|---:|
| contenido | 0 | 52 280 | 3264 | 172 629 | 264 |
| referencia | 18 744 | 31 440 | 3560 | 170 829 | 280 |
| expansion | 18 744 | 31 440 | 20 536 | 187 805 | 1592 |
| atomos | 0 | 32 584 | 0 | 149 669 | 0 |

- El total incluye además comparación, enseñanza, sueño y condiciones, iguales en todos los brazos. Las consultas sin respuesta ya están dentro de «Consulta».
- **Frente a la expansión permanente** la referencia cuesta un 9 % menos, con respuestas idénticas (H3).
- **Frente al contenido explícito** solo cuesta un 1 % menos. La construcción se paga hacia la consulta 55 de 61 por semilla. El ahorro nace de nombres más cortos, porque el motor cobra la carga del modelo por bytes.
- **Memoria.** La base SQLite mayor del motor baja de 155 648 a 90 112 bytes, sin contar la tabla de referencias. `tracemalloc` no ve la memoria de SQLite.
- **Tiempo.** Sin diferencias interpretables: una sola pasada, con el trazado de memoria activo.
- **Crecimiento.** 181 objetos y 304 hechos enseñados por semilla, iguales en todos los brazos.

## Qué es cada cosa

- **Programado por el adaptador:** tabla de referencias, apertura, comparadores, condiciones, búsqueda del rasgo que separa éxitos y fallos, y la decisión de abrir tras una contradicción.
- **Programado en el motor:** unión de premisas, vías alternativas, unicidad de valores, veto y abstención.
- **Aprendido:** qué relaciones se componen o se alinean, y qué categoría se transfiere.
- **Emergente:** nada demostrado. Las celdas de los niveles 2 a 4 son idénticas con `atomos`.
- **No demostrado:** exclusión, contrapositiva, sustitución de objetos, revisión suficiente, detección de cambios ocultos, consolidación de orden superior.

| Hipótesis | Lectura |
|---|---|
| H1 | Apoyada, pero por construcción del adaptador. El contenido explícito también lo logra |
| H2 | Apoyada en relaciones, composición y categoría |
| H3 | Apoyada frente a expandir siempre. Ventaja marginal frente al contenido explícito |
| H4 | No demostrada. Hay equivalentes parciales, no atribuibles a la referencia |
| H5 | Parcial. Encuentra el rasgo visible y conserva lo válido, pero repite errores |

## Límites

- Las semillas cambian nombres, no estructura. No son réplicas independientes y no procede inferencia estadística.
- La semilla 100 se examinó completa antes de medir, y anticipaba el resultado de todas las puertas.
- Antes de medir se corrigió el instrumento: el criterio de exclusión habría aceptado una afirmación falsa, el rival no se ejecutaba, la comparación con `atomos` mezclaba niveles y sobraba una rama en el nivel 2. Tras medir no se cambió nada.
- `imp_adelante` repite la consulta de `con_ambas`: implicación y conjunción no son evidencias independientes.
- La categoría transferida es muy genérica (una relación iguala a la composición de otras dos).
- El rival acierta donde el motor se abstiene por falta de evidencia. La cautela tiene un coste de cobertura.
