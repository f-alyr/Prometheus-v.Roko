# Pertinencia contextual e invariancia · protocolo previo

Base `c118e34`, rama `experiment/resolucion-referencial`. Núcleo y pilotos anteriores intactos. Auditoría en [AUDIT.md](AUDIT.md). **Este documento, `pilot.py` y los tests se congelan en git antes de medir.** Semillas 20–27 reservadas para la medición. Solo se ha usado la 100, para depurar.

```
py -3.12 experiments/invariance/pilot.py            # mide y guarda results.json
py -3.12 experiments/invariance/pilot.py --check    # repite y compara sin escribir (ignora tiempo y bytes)
py -3.12 experiments/invariance/pilot.py --ensayo   # semilla 100, no guarda nada
py -3.12 -m pytest experiments/invariance -q        # instrumento, solo semilla 100
```

## Preguntas

1. ¿Mejora la respuesta un acceso por pertinencia, frente a la fuerza asociativa de `Regulation`, con la misma evidencia?
2. ¿Conserva ese mismo operador sus aciertos y sus consecuencias cuando el contenido se sustituye por referencias a regiones?

## Operador

- **Fuerza (estable):** `metacognition.predict`, sin cambios.
- **Pertinencia (experimental):** compara, para cada rasgo presente, los resultados con él y sin él. Elige el que más distingue, se queda con esos episodios y repite dentro de ese entorno, hasta cuatro condiciones.
  - *Apoya* o *contradice* según el sentido de la diferencia. *Irrelevante* si la evidencia no compensa haber buscado entre K rasgos y «ninguno»: ganancia ≤ log(K+1), con el mismo prior α = β = 1 del motor.
  - La mitad reciente de los episodios compite como un rasgo más. Así puede aparecer un cambio de ley.
  - Solo lee. La memoria no cambia al responder.
- **Resolución:** si la respuesta no llega a 0,75, abre hasta dos regiones, por orden de atención y solo si su referencia muestra algún contraste. Los episodios pasados se expanden en una copia de trabajo.

## Qué se aprende y qué se programa

| | |
|---|---|
| **Señal** | Un solo dato por uso: si la equivalencia se mantuvo |
| **Aprendido** | Qué rasgo importa, en qué contexto y en qué sentido, recalculado desde los episodios. Qué acceso usar (fuerza o pertinencia), con `Regulation` y dos señales sin nombres: estado repetido y último error |
| **Programado** | La fórmula de contraste, el umbral log(K+1), la profundidad 4, la mitad reciente, abrir si hay duda y máximo dos, probar un acceso cada ocho usos, la identidad de una región por sus rasgos, los mundos y los criterios |
| **No recibe** | Verdad previa, tipo de contexto, rasgo o región decisivos, instante del cambio, correspondencias entre nombres |

## Igualdad entre brazos

- La equivalencia se prueba siempre, así que todos leen **los mismos episodios** (máximo 64) y responden antes de conocer el resultado.
- Mismo presupuesto lógico por respuesta (`WORK` = 4360) y 256 usos como máximo por flujo.
- El coste separa registro, contenido, lógica y control. El registro incluye una predicción que el instrumento repite al guardar. Es igual para los brazos de una misma forma.
- Como la acción registrada es única, la segunda capa de `Regulation` no interviene en las respuestas.

| Brazo | Diferencia |
|---|---|
| `estable` | solo fuerza |
| `contextual` | elige entre fuerza y pertinencia |
| `sin_contexto` | una sola condición, sin encadenar |
| `sin_irrelevancia` | sin umbral de irrelevancia |
| `sin_revision` | sin la mitad reciente |
| `sin_arbitro` | siempre pertinencia |
| `sin_apertura` | referencias que no se abren |

Formas: `explicita`, `referencia` (contenidos iguales comparten nombre) y `opaca` (nombre nuevo por trayectoria; abrir cuesta y no revela nada). Las ablaciones se hacen en `explicita`, salvo `sin_apertura`.

`previa/explicita` y `previa/aprendida` repiten el piloto anterior en las mismas semillas. Generan su propia evidencia, así que son descriptivas y no entran en ningún criterio.

## Flujos

| Flujo | Contenido |
|---|---|
| `anterior` | `World` de `experiments/localized`, sin cambios |
| `fuerza` | Dos contextos y dos rasgos. En cada contexto uno decide y el otro es un distractor con su valor habitual el 90 % de las veces. En el uso 128 intercambian papeles. Caso **crítico**: distractor habitual y rasgo decisivo en contra |
| `estricta` | En el uso 128 cambian todos los identificadores, posiciones y leyes, sin avisar ni dar correspondencias |
| `estricta_ingenua` | La segunda mitad de `estricta`, sin experiencia previa |

En `fuerza` y `estricta` cada trayectoria aparece una vez: acertar no puede ser recordar el caso. «Asentada» son los usos 64–127 de cada mitad. La precisión equilibrada promedia ambas verdades, y responder siempre lo mismo da 0,5.

## Criterios

Cada uno se juzga por separado. «Supera» exige la diferencia media indicada y signo positivo en al menos 7 de 8 semillas.

| Criterio | Exige |
|---|---|
| **P** Pertinencia | En `fuerza` asentada, `contextual` supera a `estable` en 0,10, también en casos críticos, y conserva ≥ 0,70 en congruentes |
| **G** Rasgos comunes | En `anterior`, casos nuevos locales: supera a `estable` en 0,05 y a `opaca` en 0,15 |
| **I** Invariancia | `explicita` y `referencia` superan a `opaca` en 0,10; difieren ≤ 0,05; aciertan ambas en ≥ 0,80 de los casos que alguna acierta y la opaca falla; y pasan las sondas |
| **T** Transferencia estricta | Tras el cambio total, la experiencia previa mejora en 0,05 a la versión ingenua |
| **A** Adaptación | Supera a `estable` en 0,05 tras el intercambio, la iguala en el cambio oculto y conserva ≥ 0,90 de lo válido |
| **C** Coste | En `anterior` y en `fuerza`: menor coste total sin perder precisión, o más precisión sin más coste |

- **Sondas:** se invierte un rasgo en una copia de la consulta, sin dejar rastro. Con el decisivo, la respuesta debe cambiar (≥ 0,60). Con el distractor, no (≥ 0,80). Se exige en ambas formas.
- **Ablaciones:** una pieza aporta si quitarla baja 0,03 la precisión asentada en `fuerza`.
- **No cuentan como invariancia** el acuerdo por fallo común (se informa aparte) ni la igualdad que la opaca también alcanza.

## Lectura decidida de antemano

- Solo se propondrá llevar la pertinencia al núcleo si abren P, G y A y `sin_contexto` muestra que el contexto aporta.
- Si P abre e I no, el operador sirve sobre contenido explícito y no hay invariancia demostrada.
- En T, las leyes nuevas son independientes de las antiguas, así que **acertar de entrada no es posible**. Solo puede transferirse la preferencia entre accesos. Un T cerrado es el resultado esperable.
- Una medición y una comprobación con `--check`. Después no se ajusta nada. Un error del instrumento se documenta y exige semillas nuevas.
- Límite de 180 s. Si se supera, el programa se interrumpe sin guardar.

## Ensayo previo (semilla 100)

- **Corrección tras los tests:** el umbral era log(K) y valía cero con un solo rasgo. Pasó a log(K+1).
- **Vista del ensayo:** abren P y A. No abren G, I, T ni C. En `anterior`, `contextual` queda por debajo de `estable` en casos nuevos, con solo 8 casos.
- **Fallo conocido, sin corregir:** al invertir el distractor, la respuesta explícita se mantiene solo en 0,50 de las sondas. Los valores raros tienen pocos episodios.
- Los márgenes se escribieron antes del ensayo y no se han cambiado. Los mundos tampoco.

## Límites

- `fuerza` está construido para separar frecuencia y pertinencia. Que P abra demuestra esa capacidad, no que el problema sea habitual.
- G depende de pocos casos nuevos por semilla (unos 8–16). Una semilla sin ambas verdades queda sin dato y cuenta en contra.
- Las referencias reconocen contenidos iguales porque la tabla compara sus rasgos al construirlas. Esa abstracción está programada y su lectura se cobra.
- La opaca cobra las mismas tarifas, pero su gasto total difiere, porque abre otras regiones.
- El uso del distractor en una cadena no es por sí mismo un error: puede servir para reconocer el contexto. Deciden las sondas.
- Trayectorias sintéticas, dos respuestas posibles y ocho semillas. No se calculan intervalos de confianza.
