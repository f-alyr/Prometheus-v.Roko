# Auditoría específica · Fase C

Completa la [auditoría general](../AUDIT.md) y la [de B](../crystallization/AUDIT.md). **[E]** evidencia en código o en resultados publicados. **[I]** interpretación.

## 1. Por dónde condiciona la historia

| Vía | Pieza | ¿La libera C5? |
|---|---|---|
| Orden de exploración: `w` (frecuencia del enlace) y `p` (frecuencia en contexto) | `Motor.look` → `search` | **Sí** |
| Qué enlaces existen | `Motor.rows` | No. Son las anclas |
| Validez de cada enlace | `Motor.contrast` | No |
| Prohibiciones | `Motor.closed` | No |
| Predicción encadenada | `Motor.wake`, objetos de B2 | No interviene en C5 |

- **[E]** `look` no recibe la meta. Lo más seguido se explora antes, sirva o no.
- **[E]** Con recorrido por defecto (`grade=1`) solo cuenta `p`. `w` se neutraliza también, para que no quede una vía abierta.
- **[I]** La inercia ante un cambio **no** está en el orden, sino en el contraste: muchos éxitos antiguos pesan frente a pocos fallos nuevos. Soltar el orden no debería corregirla. Cristalizar sí puede, porque quita repeticiones.
- **[E, semilla 107]** Esa previsión falló en parte: con 8 expansiones, soltar en la memoria completa también reduce la persistencia, porque el hábito deja de proponerse el primero. Ver [PRELIMINARY](PRELIMINARY.md).

Por eso hacen falta dos factores separados: **qué se conserva** y **si lo conservado ordena la búsqueda**.

## 2. Qué se reutiliza sin modificar

| Pieza | Uso |
|---|---|
| `crystallization.Selection`, `archive`, `carve`, `revive` | El cristal de B5 y su recarga |
| `plasticity.Motor` | Recorrido, contraste y vetos |
| `rng` de `Motor.search` | Azar sobre la misma frontera |
| Brazos `provisional` y `latencia` | C2 y C3 |

Lo único nuevo en la consulta es `released`: durante una pregunta, todas las alternativas de un nodo reciben el mismo acceso, `1/n`. Al salir, el motor vuelve a leer su historia.

## 3. Por qué `1/n` y no otra cosa

- Dar `1` a todo convertiría la búsqueda en un recorrido en anchura: ganaría siempre lo corto, por construcción.
- La media de `p` conservaría parte de la historia.
- `1/n` depende solo de cuántas alternativas quedan. Favorece los tramos con pocas bifurcaciones.

**[I]** Sigue siendo una regla programada con sesgo propio. A igualdad, el recorrido desempata por longitud y etiqueta, y las etiquetas son aleatorias. Se eligió por este argumento, antes de ver datos.

El conocido `C0` de plasticidad no sirve: quita `p`, pero deja `w`.

## 4. Riesgos y cierres

| Riesgo | Cierre |
|---|---|
| C5 usa otros datos que C4 | Ambas leen el mismo archivo, en el mismo proceso |
| La liberación deja huella | Se repiten las respuestas ordinarias después y se compara la memoria |
| Una regla sabe cuándo soltar | Se suelta en **todas** las preguntas. Es un control explícito, no una capacidad adquirida |
| El tipo de pregunta llega al motor | Solo recibe señales, inicio y meta |
| Atribuir a soltar lo que hace cristalizar | Diseño 2 × 2 con la memoria completa liberada |
| Atribuir a la estructura lo que hace explorar distinto | Azar sobre el mismo cristal, con los mismos vetos y contraste |
| Transferencia aparente | Vida gemela sin el otro dominio |
| La memoria completa pierde vivencias por la ventana de 64 | Se comprueba que ningún grupo la supera |
