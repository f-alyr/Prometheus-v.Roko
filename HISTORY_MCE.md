# Historia del MCE · El prototipo original y el repositorio

Esta nota compara el ZIP del prototipo original con el primer commit con código
(`e28ed61`), la versión 0.9 (`1a7f736`) y las secciones 8 y 11 del corpus teórico.
No cubre cambios posteriores a `1a7f736`.

SHA-256 del ZIP: `c566178b4fc9b181c3a5c44053adf09f725705f3ec73bc913e55629366ec6713`

## Qué se perdió de vista

El original incluía `context_modulation`, `activation_field` y
`local_semantic_reasoner`. Ninguno aparece en el historial de git. `e28ed61` se
centra en asimilar documentos, recuperar evidencia y responder. 0.9 induce marcos
y composiciones a partir de ejemplos, sin importar aquellos operadores.

## Principios recuperables

1. **El contexto modula sin reescribir la memoria.** El original pondera los rasgos
   de cada escena y rebaja los requisitos no pertinentes de 1,2 a 0,35. Una prueba
   comprueba que los requisitos guardados de la operación no cambian.
2. **Lo latente se distingue de lo activo.** Los apoyos y conflictos poco relevantes
   se informan, pero no puntúan. Los umbrales son 0,35 y 0,45.
3. **La propagación es local y acotada.** Por defecto explora dos pasos, multiplica
   los pesos del camino y descarta los inferiores a 0,35. No continúa a través de
   relaciones negativas.
4. **Apoyo y conflicto se calculan por separado.** Una escena puede tener ambos, y
   los caminos que los sustentan se pueden inspeccionar.

## Diferencias

| Aspecto | Original | `e28ed61` | 0.9 |
|---|---|---|---|
| Unidad principal | Rasgos y relaciones tipadas | Fragmentos y unidades de documentos | Marcos, composiciones y saltos |
| Contexto | Pondera rasgos de la escena | Selecciona recuerdos para la pregunta | Aporta observaciones temporales y separa políticas |
| Origen de las relaciones | Declaradas, con peso escrito o 1 | Extraídas de documentos | Inducidas de ejemplos |
| Resultado observado | Los tres operadores no lo usan | Sin equivalente al crédito por salto | Ajusta el umbral del salto responsable |

**Frente a §8.** El original se aproxima a la puerta contextual y a la propagación,
pero no implementa la atención descrita. Normaliza por el máximo, no reparte una
masa total de uno, y no usa temperatura ni una dinámica temporal del campo. 0.9
tampoco calcula ese reparto: busca con presupuesto y acepta o rechaza saltos.

**Frente a §11.** Los tres operadores calculan acceso, no aprendizaje. 0.9 sí
conserva aciertos y fallos con descuento, y su peso corresponde a la fórmula de §11
con α = β = 1. Es una realización parcial: el resultado es binario, solo se registra
un ensayo con una política responsable única y el peso cambia el umbral de
aceptación, no la fuerza de la asociación. El descuento avanza al resolver ensayos,
no con el tiempo.

## Qué no conviene trasladar tal cual

- Las constantes y categorías están fijadas a mano, sin calibración conocida.
- La exploración respeta la dirección de «implica» y «permite», pero la consulta
  directa de pesos las trata como simétricas.
- Un mismo vínculo puede contar varias veces como apoyo. La combinación de pesos
  equivale a suponer evidencias independientes.
- Un apoyo local alto puede limitar a 0,45 la violación de restricciones, incluso
  si otra señal la había elevado.

Una recuperación prudente llevaría los principios a la memoria inducida de 0.9, con
controles que activen y desactiven cada mecanismo.

## Evidencia y límites

Se verificó el SHA-256 y se ejecutaron las tres versiones por separado con Python 3.12.

| Versión | Pasan | Fallan |
|---|---|---|
| ZIP original | 198 | 7 |
| `e28ed61` | 62 | 0 |
| 0.9 | 155 | 0 |

- Son suites distintas. Sus totales no miden qué versión razona mejor.
- En el ZIP fallaron una prueba de abstracción de acciones, cuatro de consultas
  y dos de manejo de texto multilínea. Las de modulación, activación y atención contextual pasaron.
- Las pruebas de contexto revisadas usan pocas escenas, con relaciones y rasgos
  introducidos a mano. Muestran el comportamiento previsto, no generalización.
- La ausencia de los módulos en git está comprobada. El motivo y la relación exacta
  entre el ZIP y `e28ed61` no constan.
- Que el código se parezca a §8 o §11 no valida la teoría. Falta medir si recuperar
  estos principios mejora a 0.9 en casos no vistos.
