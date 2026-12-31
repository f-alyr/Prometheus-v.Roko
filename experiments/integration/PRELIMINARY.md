# Integración cognitiva · informe preliminar

**Estado.** El instrumento está conciliado con el motor integrado y ambos completan la semilla de depuración 108. **No es un resultado:** es una sola vida, usada para depurar. Las reservas 160–167 siguen cerradas y el protocolo, sin congelar.

## Qué se ejecutó

| | Identidad |
|---|---|
| Estable | `4c813a2`, SHA-256 `5dfd145c0e0f…` |
| Integrado | Árbol de trabajo del 30-12-2026, 22:20, SHA-256 `b20b941cec1d…` |
| Pruebas del instrumento | 35 de 35 |

El motor integrado cambió varias veces durante el trabajo y puede seguir haciéndolo. Estas cifras solo valen para esa huella.

## Semilla 108

| Medida | Estable | Integrado |
|---|---:|---:|
| Tareas autónomas completas | 24 de 80 | 60 de 80 |
| `autonoma_A` / `cambio_A` / `retorno_A` | 31 / 8 / 0 % | 69 / 83 / 75 % |
| `autonoma_B` (misma forma) / `autonoma_C` (forma ajena) | 0 / 50 % | 100 / 70 % |
| `autonoma_R` / `cambio_R` | 100 / 83 % | 100 / 83 % |
| `retencion_A` | 0 % | 0 % |
| Diálogo | 100 % | 100 % |
| Trabajo lógico total | 603 398 | 594 160 |
| Trabajo por tarea resuelta | 25 142 | 9 903 |
| Miles de instrucciones SQLite | 11 964 | 16 254 |
| Base SQLite | 373 kB | 557 kB |
| Máximo trabajo en una tarea | 12 558 | 14 082 |

Sin violaciones de integridad y con las mismas entradas en ambas vidas. Ninguna tarea llegó al límite de 40 000, no hubo excesos y el integrado nunca se abstuvo. El corte por presupuesto y la abstención solo están probados con un doble.

## Lo que hay que leer con cuidado

**1. La ventaja no parece venir de abrir el detalle.** Acierto en el primer intento:

| Paso | Lo decide | Estable | Integrado |
|---|---|---:|---:|
| Común | Los pasos previos | 62 % | 87 % |
| Variación | El detalle interior | 31 % | 41 % |
| Excepción | Un rasgo visible | 0 % | 0 % |
| Tramo de ruta | El nodo actual | 93 % | 82 % |

La mejora se concentra donde basta seguir el prefijo. En la variación, elegir al azar entre las dos variantes daría un 50 %: ninguno muestra haber aprendido la condición. La mejora es compatible con que el integrado reciba un estado plano más limpio, sin los seis rasgos interiores. Esta comparación no permite separarlo.

**2. Algunas capacidades apenas aportan.** Decisiones con `used`, de 563:

| Contraste | Reflexión | Prefijación | Modulación | Objetivos | Generalización | Referencias | Resolución |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 505 | 182 | 117 | 83 | 16 | 7 | 3 | 3 |

El criterio U se cumple, pero con tres usos en toda la vida. `resolucion` abrió detalle o lo consultó en 215 decisiones y solo aportó en 3.

**3. Las metas funcionan, pero no se puede ver mejora.** De 18 adoptadas, 17 se alcanzaron y se reevaluaron, y 16 recibieron peso en la acción elegida. Ocurre solo en las rutas, donde el estable ya está en 100 % y 83 %.

**4. `retencion_A` es cero en ambos.** Ninguno conserva el primer dominio al final de la vida.

## Decisiones para Codex antes de congelar

1. **Forma de la entrada.** Aceptar el posible efecto del estado plano reducido como parte de la integración, y decirlo en las conclusiones, o cambiar cómo se entrega el detalle.
2. **Criterio U.** Mantener un uso por vida o exigir una frecuencia mínima.
3. **Congelar el motor.** Fijar su huella antes de abrir las reservas.

## Archivos

| Archivo | Contenido |
|---|---|
| `world.py` | Mundo y diálogo. No importa el motor |
| `adapter.py` | Único archivo que conoce la API |
| `pilot.py` | Copias de ambos motores, controlador, evaluador, medidas y criterios |
| `test_integration_pilot.py` | Pruebas del instrumento. Antes `test_integration.py`: chocaba con el nombre de la prueba del motor |
