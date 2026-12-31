# Fundamento

La tesis es del autor del MCE. La traducción operativa es de este piloto. Ninguna de las dos está demostrada.

## Hipótesis

El azar puede compensar una representación que no distingue las condiciones de las que depende un resultado. Permite actuar, pero no recupera la información perdida. Por eso, que el azar gane sería **un indicio** de insuficiencia, no un motivo para incorporarlo.

Hay una **explicación rival**: que la información exista y la política de búsqueda no la use. El piloto debe poder distinguirlas.

## Cuatro cosas que no son lo mismo

| Término | En el piloto | Si falta |
|---|---|---|
| **Contenido** | Qué enlaces se conocen | La solución es inalcanzable para cualquier política |
| **Cobertura** | En qué contextos se vivieron | El enlace se conoce, pero nada lo recomienda aquí |
| **Frecuencia** | Cuántas veces se vivieron | Repetir añade casos, no información independiente |
| **Aliasado** | Si la codificación permite distinguir el contexto | La información puede estar en memoria y no servir |

## Medidas

- **Δ(K) = P asociativa(K) − P azar(K).** Compara dos políticas con el mismo corpus, frontera y presupuesto. No mide de forma absoluta la dependencia del azar.
- **Entropía de Shannon** de la primera rama, H(R), y **entropía condicional** dado el ámbito, H(R|C). Son estimaciones sobre las frecuencias del corpus y sesgadas con pocos casos. Describen variedad, no utilidad: un corpus puede reducir H(R|C) y señalar la rama equivocada.
- **Longitud comprimida con zlib.** Es la longitud de una descripción concreta y, salvo una constante, una cota superior de la complejidad de Kolmogórov. Esta última no es computable y aquí no se estima.

## Aprendizaje, cristalización e ignorancia selectiva

| Dinámica | Reduce | Fase |
|---|---|---|
| Aprendizaje | Indeterminación | A |
| Cristalización | Redundancia | B |
| Ignorancia selectiva | Condicionamiento | C |

Que el sistema distinga las tres es una hipótesis. La fase A solo examina la primera.
