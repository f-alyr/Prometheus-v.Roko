# Resolución localizada: resultados

Protocolo en [PROTOCOL.md](PROTOCOL.md), datos en [results.json](results.json). Base aec3256, núcleo sin modificar.

**Conclusión.** En este piloto, Prometheus no aprendió a localizar la región relevante. Las puertas A y C no abren y D no se ejecutó. B abre, pero también abriría con contenido opaco. El fallo de A no es atribuible solo a la localización: el brazo que lee todo el contenido tampoco transfiere a casos nuevos (0,53).

## Cómo reproducir

```
py -3.12 experiments/localized/pilot.py            # mide y guarda results.json (unos 5 s)
py -3.12 experiments/localized/pilot.py --check    # repite y compara sin escribir (ignora tiempo y memoria)
py -3.12 experiments/localized/pilot.py --ensayo   # semilla 100, solo depuración
```

## Diseño

- **Pregunta en cada uso:** ¿sigue valiendo la equivalencia de esta trayectoria? El mundo solo devuelve acierto o error.
- **Trayectorias:** cuatro regiones de 2 o 16 hojas, con dos rasgos por región. Cada contexto tiene su propia reutilización (1, 2, 4 u 8), que no se comunica.
- **Contextos:** uno libre, dos locales (el resultado depende de un rasgo dentro de una región, distinta en cada mundo) y uno con cambio oculto. A mitad de la corrida aparece además un cambio visible en el libre.
- **Tamaño:** 8 semillas, 5 brazos, 256 usos. Todos los brazos reciben la misma secuencia.

| Brazo | Conducta |
|---|---|
| explicita | lee todo en cada uso |
| generalizada | siempre referencias, nunca abre |
| fija | referencias; abre en orden hasta que la predicción llega a 0,75 |
| aprendida | `Regulation` elige forma, región y parada |
| opaca | igual que aprendida y con los mismos costes, pero leer no revela nada |

## Resultados

Medias de 8 semillas. La precisión excluye los usos posteriores al cambio oculto.

| | explicita | generalizada | fija | aprendida | opaca |
|---|---:|---:|---:|---:|---:|
| Precisión | 0,872 | 0,781 | 0,825 | 0,836 | 0,809 |
| Transferencia (primer uso, contextos locales) | 0,529 | 0,480 | 0,494 | 0,475 | 0,482 |
| Conserva lo válido | 0,671 | 0,841 | 0,819 | 0,674 | 0,792 |
| Cambio visible, tras el primer resultado | 0,928 | 0,654 | 0,700 | 0,841 | 0,502 |
| Cambio oculto, tras el primer resultado | 0,608 | 0,760 | 0,684 | 0,719 | 0,792 |
| Primera región abierta correcta, si abre | — | — | 0,420 | 0,240 | 0,230 |
| Regiones expandidas | 100 % | 0 % | 10 % | 43 % | 43 % |
| Coste de contenido | 110 928 | 37 428 | 49 424 | 74 024 | 72 740 |
| Coste de asociación | 162 093 | 85 725 | 139 381 | 212 479 | 136 864 |
| Coste de regulación | 0 | 0 | 0 | 159 865 | 153 026 |
| **Coste total** | 273 021 | 123 152 | 188 805 | 446 368 | 362 630 |
| Objetos creados | 69 | 278 | 278 | 203 | 203 |
| Tiempo, 8 semillas (s) | 2,6 | 1,9 | 2,4 | 6,3 | 5,5 |
| SQLite máximo (KiB) | 224 | 696 | 728 | 732 | 712 |

| Puerta | Resultado | Motivo |
|---|---|---|
| A | **no abre** | Fallan los tres criterios: no supera a opacos en casos nuevos, conserva 0,67 (se pedía 0,9) y localiza al nivel del azar (0,25) |
| B | abre, con reservas | Usa ambas formas y acierta la más barata en 0,769 de las trayectorias cerradas en la segunda mitad, frente a 0,682 de la mejor constante |
| C | **no abre** | Algo más precisa que la fija (+0,011) con 2,4 veces su coste. Tampoco gana a explícita ni a generalizada |
| D | no ejecutado | A y C cerradas |

- **Profundidad:** máximo 3 niveles de 4 permitidos.
- **Longitud:** la lectura por uso, sin construcción, pasa de 49 a 337 unidades en `aprendida` y de 96 a 768 en `explicita`.
- **Amortización:** extrapolando, `aprendida` igualaría el coste de `explicita` con trayectorias unas 5,7 veces más largas, pero con menos precisión. Frente a `fija` y `generalizada`, nunca.
- **Incertidumbre:** no hay acción de abstenerse. Se registra como «sin seguridad» la respuesta con predicción inferior a 0,75: 9 % en `aprendida`.

## Hipótesis

| Hipótesis | Lectura |
|---|---|
| Aprende dónde abrir | No respaldada en este diseño |
| Aprende cuándo y cuánto abrir | No demostrada. Abre más en contextos locales (0,44 frente a 0,19 en el libre), pero sin beneficio que lo compense |
| Aprende qué forma conservar | Respaldo parcial: 6 de 8 semillas superan a la mejor constante |
| Recuperar contenido aporta una capacidad propia | No en casos nuevos. Sí hay diferencia tras el cambio visible (0,841 frente a 0,502), sin explicación comprobada |
| Consolidación en el sueño | Pendiente |

## Explicaciones posibles, sin comprobar

1. **La asociación es el cuello de botella.** `explicita` ve el rasgo decisivo y no transfiere. `predict` promedia hasta cuatro coincidencias y retiene 64 episodios, así que los rasgos irrelevantes pueden taparlo.
2. **La seguridad interna es excesiva.** Dos coincidencias casuales bastan para 0,75, lo que haría parar demasiado pronto.
3. **El crédito es ambiguo.** Abrir la región equivocada también se premia si la respuesta acierta por azar.
4. **Hay poca experiencia:** unos 16 casos locales nuevos por semilla en la fase final.

## Qué es cada cosa

- **Reutilizado:** `Regulation` (elección, atención, utilidad), y la tabla, la apertura y la decodificación del piloto anterior.
- **Programado:** mundos, lectura, umbral 0,75, criterio fijo, asignación del crédito y evaluación retrospectiva de la forma.
- **Aprendido:** respuesta, forma, región y parada. Solo la forma muestra ventaja.
- **Emergente:** nada demostrado.

## Comparación con la iteración anterior

Antes el entorno entregaba la condición y abrir era solo un requisito. Ahora el rasgo sale del contenido leído y los opacos tienen el mismo permiso para aprender. Con ese control más justo, no aparece ventaja en casos nuevos. Los costes no son comparables entre pilotos.

## Límites

- **B depende del evaluador.** Al cerrar una trayectoria, una fórmula programada dice si la otra forma habría costado menos, y supone cero aperturas para las explícitas, lo que favorece a la referencia. `opaca` obtiene 0,794 frente a 0,699: B no acredita recuperación de contenido.
- «Conserva lo válido» tiene pocos casos en algunas semillas: dos dan 0,0 y pesan mucho en la media.
- Los márgenes de las puertas (0,15, 0,9 y 7 de 8 semillas) se fijaron en el código antes de medir. El protocolo no los cuantificaba.
- Tras el ensayo con la semilla 100 se subió de 128 a 256 usos, el máximo permitido. Tras medir no se cambió nada.
- Las trayectorias son sintéticas, no ejecutadas por el motor.
- Construir una referencia recorre todo el contenido. Se cobra, pero sus rasgos no llegan al agente.

## Revisión independiente

La reproducción determinista coincidió. La política elige forma para la trayectoria entera. La selección regional afecta a qué abrir. Queda pendiente aprender qué segmentos abstraer dentro del mismo objeto. La política de apertura ve el exterior, la señal de seguridad y las posiciones abiertas, sin acceso directo a los valores ya leídos. La respuesta sí recibe esos valores.

La puerta A usa todas las referencias locales tardías (12,7 % de primeras aperturas acertadas, incluyendo las que nunca se abrieron). El 24 % de la tabla se condiciona a haber abierto alguna. La ventaja estimada de B corresponde a coste de contenido retrospectivo. El control opaco también la obtiene. No hubo amortización observada de la política aprendida frente a la fija. El factor 5,7 es una extrapolación de longitud, no un punto temporal medido.

Los costes son medias por semilla. Los tiempos por brazo suman tareas paralelas (5,23 segundos de reloj en total). SQLite mide tamaño de bases al final, no memoria residente. Los objetos de la tabla cuentan identificadores superiores o trayectorias explícitas. El brazo aprendido también acumuló en promedio 2226 nodos internos en la base de referencias. No se aisló el efecto del orden frente a la longitud. No se midió consolidación porque D no se abrió.

## Siguiente experimento mínimo

Sin localización ni referencias: solo `explicita`, un contexto local y rasgos irrelevantes crecientes (0, 1, 3 y 7). Mide si `Regulation` puede asociar un rasgo decisivo visible con su consecuencia en casos nuevos. Si no lo logra ni con pocos rasgos, regular la resolución no puede ayudar y la decisión de diseño está en la asociación.
