# Plasticidad combinatoria · Informe final

**La relajación asociativa no aportó ventaja.** Con λ=0,5 y el mismo presupuesto, resolvió 514 de 1728 problemas principales, frente a 515 de la vigilia, y quedó 14 puntos por debajo del azar. La mejora sobre la PLR ordinaria se explica por explorar más, no por relajar el contexto.

Reservas 120–127, medidas con el piloto congelado en `503ef66`. El control del instrumento se cumple: ninguna ruta aceptada contiene un veto y ninguna condición con contraste resuelve la síntesis sin su fuente, con 4, 8 y 16 expansiones.

[Protocolo](PROTOCOL.md) · [Depuración](PRELIMINARY.md) · [Auditoría](AUDIT.md) · [Teoría](THEORY.md) · [Datos](results.json) · [Código](pilot.py)

## 1. Criterios

| Criterio | ¿Se cumple? | Resultado |
|---|---|---|
| 1. C mejora a la vigilia (A) | Sí | +29,7 puntos, 8 de 8 semillas. Es débil: A no conoce la meta |
| 2. C supera a B, no es solo explorar más | **No** | −0,1 global (2 de 8) y −0,2 en neutro (0 de 8) |
| 3. Localizar es más eficiente | **No** | D no pierde capacidad, pero cuesta lo mismo que C (razón 1,000) |
| 4. El contraste protege | Sí | Validez del 100 %. Sin él, 14,8 puntos más de falsas (8 de 8) |
| 5. C supera al azar (E) | **No** | −14,0 global y −12,8 en neutro (0 de 8 en ambos) |
| 6. Conserva lo anterior | **No**, en sentido estricto | La memoria queda idéntica, pero *suficiente* no es igual que en A |

**Sobre el criterio 6.** Exigía igualdad exacta. En la semilla 123, A resuelve 142 de 144 problemas *suficiente* y C los 144. La diferencia es una mejora, no una pérdida: cuando A falla, C sigue buscando. El criterio estaba mal formulado, pero se mantiene como no cumplido. Codex aprobó las 489 pruebas antes de abrir las reservas.

## 2. Resultados

Con fuente y 8 expansiones, salvo «falsas», que cuenta todos los problemas. El coste es de búsqueda y contraste, en unidades lógicas por problema.

| Condición | Global | Afín | Neutro | Adverso | Conocida | Síntesis | Cambio | Falsas | Coste |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A. Vigilia PLR | 0 % | 0 % | 0 % | 0 % | 0 % | 0 % | 0 % | 0 % | 0 |
| B. Vigilia con presupuesto | 29,8 % | 43,4 % | 31,8 % | 14,2 % | 34,7 % | 18,1 % | 36,6 % | 0 % | 2529 |
| **C. Global, λ=0,5** | 29,7 % | 44,1 % | 31,6 % | 13,5 % | 34,7 % | 17,9 % | 36,6 % | 0 % | 2529 |
| D. Localizada, λ=0,5 | 29,8 % | 43,4 % | 31,8 % | 14,2 % | 34,7 % | 18,1 % | 36,6 % | 0 % | 2529 |
| E. Azar | **43,8 %** | 43,7 % | 44,4 % | 43,3 % | 62,8 % | 5,4 % | 63,2 % | 0 % | 2462 |
| F. C sin contraste | 28,8 % | 41,8 % | 30,9 % | 13,5 % | 34,7 % | 14,9 % | 36,6 % | **14,8 %** | 2472 |
| Cₛ. C sin probar A | 29,7 % | 44,1 % | 31,6 % | 13,5 % | 34,7 % | 17,9 % | 36,6 % | 0 % | 2975 |

### Grados y presupuesto (descriptivo)

| | B | C 0,75 | C 0,5 | C 0,25 | C 0 | E |
|---|---:|---:|---:|---:|---:|---:|
| Global, 4 expansiones | 8,2 % | 8,2 % | 8,2 % | 8,1 % | 8,4 % | 20,4 % |
| Global, 8 | 29,8 % | 29,9 % | 29,7 % | 30,5 % | 31,5 % | 43,8 % |
| Global, 16 | 81,6 % | 81,6 % | 81,5 % | 82,2 % | 82,4 % | 83,2 % |
| Síntesis, 8 | 18,1 % | 18,2 % | 17,9 % | 19,3 % | 23,3 % | 5,4 % |
| Síntesis, 16 | 76,9 % | 76,9 % | 76,7 % | 77,3 % | 78,0 % | 63,0 % |

### Otras métricas

| Por problema, salvo indicación | B | C 0,5 | E | F |
|---|---:|---:|---:|---:|
| Rutas generadas / contrastadas / ejecutadas | 0,49 / 0,49 / 0,32 | 0,49 / 0,49 / 0,32 | 0,61 / 0,61 / 0,39 | 0,48 / 0 / 0,48 |
| Enlaces leídos | 12,0 | 12,0 | 11,5 | 11,7 |
| Profundidad máxima | 2,16 | 2,15 | 1,88 | 2,11 |
| Consulta por problema resuelto | 8232 | 8241 | 6563 | 8173 |
| Lo mismo, con adquisición | 45 584 | 45 636 | 37 137 | 46 149 |
| Abstenciones justificadas, con y sin fuente | 100 % | 100 % | 100 % | 74,9 % |
| Global con densidad 2 → 8 | 38,2 → 21,4 % | 37,7 → 21,8 % | 53,6 → 34,0 % | 36,7 → 20,8 % |
| Rutas válidas distintas por mundo | 1,89 | 1,89 | 3,30* | 1,86 |

\* No comparable: E acumula 8 sorteos por problema.

- **Transferencia:** un dominio previo no cambia la proporción global de ninguna condición. Era lo esperado.
- **Recursos:** 31,5 s con 4 procesos, 1248 memorias y 338 KB de SQLite por memoria.

## 3. Interpretación

- **La síntesis existe, pero no se debe a relajar.** B ya conecta trayectorias aprendidas por separado: 18,1 % con 8 expansiones y 76,9 % con 16. Sin la trayectoria fuente, ninguna condición con contraste lo consigue.
- **Más presupuesto ayuda mucho más que λ.** Duplicarlo sube B 51,8 puntos. Eliminar el contexto por completo (λ=0) la sube 1,7.
- **El orden importa según la ruta.** E encuentra mejor las rutas de dos enlaces; B y C, la síntesis de cuatro. La explicación probable es que la media geométrica profundiza antes de agotar los vecinos de `S`. No se ha aislado con una ablación.
- **La fuerza histórica solo guía si coincide con la utilidad.** C empata con E en *afín* (+0,4) y pierde 29,7 puntos en *adverso*.
- **El contraste es indispensable.** Con 16 expansiones y fuente, F acepta un 30,5 % de falsas y baja a 58,3 % global.
- **La previsión acertó en el signo, no en la magnitud.** C frente a B da +0,7 en *afín*, −0,2 en *neutro* y −0,7 en *adverso*, siempre lejos del margen de 5 puntos.

**Cuándo es innecesaria o perjudicial.** Es innecesaria cuando la vigilia basta o hay presupuesto para explorar. Omitir la vigilia (Cₛ) no pierde soluciones, pero encarece la búsqueda un 18 %. No se demostró un daño frente a B en *adverso*: la diferencia es de 0,7 puntos y aparece en 3 de 8 semillas.

## 4. Respuesta a las cinco preguntas

1. **¿Es una capacidad funcional de la arquitectura existente?** En parte. Componer trayectorias independientes sí lo es, con la memoria y la pertinencia actuales más un recorrido hacia la meta programado para este experimento. Que esa capacidad surja de la relajación no queda respaldado.
2. **¿Requiere mecanismos adicionales?** Para la síntesis hicieron falta búsqueda con meta, presupuesto y contraste, que la PLR no incluye. Queda por determinar si otra forma de ordenar aportaría una ventaja.
3. **¿Ofrece ventajas frente a la exploración ordinaria?** No. Empata con B y pierde ante el azar con el presupuesto principal.
4. **¿Es candidata a integración?** La relajación, no. La búsqueda con contraste merece un estudio propio, y antes debería superar al azar.
5. **¿Justifica investigar el descanso como relajación asociativa?** No en esta forma. Los datos no refutan la hipótesis general, porque no se evaluó el descanso. Retomarla exigiría un entorno donde el contexto altere de verdad la búsqueda y un protocolo nuevo.

## 5. Límites

- **Poca sensibilidad a λ=0,5.** En la depuración solo cambió el 9,3 % de los recorridos. El resultado nulo vale para este operador y este entorno, no para toda relajación. No se midió ese porcentaje en las reservas.
- **λ=0 no es un hallazgo.** Su ventaja en síntesis es descriptiva, está por debajo del margen en el global y sigue 12,2 puntos por debajo del azar. Elegirlo ahora sería ajustar por resultados.
- **El orden geométrico se eligió tras ver el fallo del producto en la semilla 104.** Fue antes de las reservas, pero los resultados dependen de él.
- **Mundo pequeño y sintético.** Las trayectorias se unen por un nodo con la misma etiqueta y `c0` nunca respalda los enlaces periféricos útiles.
- **El contraste lee la misma memoria que la búsqueda.** Su validez del 100 % corresponde a leyes deterministas, sin ruido.
- **Ocho semillas** dan poca potencia para efectos pequeños. No superar un criterio no prueba igualdad.

## 6. Programado y adquirido

- **Programado:** recorrido, media geométrica, λ, zona de D, regla de veto, umbrales del contraste y presupuesto.
- **Adquirido:** enlaces, frecuencias, pertinencia contextual, condiciones de fallo y enlaces vetados.

## 7. Reproducción

```powershell
py -3.12 experiments/plasticity/pilot.py --check
py -3.12 -m pytest experiments/plasticity
```

`--check` repite las ocho semillas y compara con `results.json`, sin tiempos ni bytes. Codex reprodujo las ocho semillas en 31,04 s. Los resultados coinciden y se observaron de nuevo 338 448 bytes por mundo.


## Comprobación independiente de Codex

En los mundos con fuente, C superó a B en dos semillas de ocho y a E en ninguna. Al aumentar los distractores de 2 a 8, la resolución principal bajó de 37,73 % a 21,76 % en C y de 38,20 % a 21,41 % en B. El dominio previo compatible dejó el resultado de C en 40,62 %, igual que sin exposición previa.

Por consulta con fuente, C generó y contrastó 0,4904 rutas que alcanzaron la meta y ejecutó 0,3154. Se examinaron 12,02 enlaces y se hicieron 6,35 expansiones de media. El contador de profundidad de búsqueda registró 2,15 de media. Estas métricas de búsqueda excluyen el recorrido inicial de vigilia, cobrado por separado.

Incluyendo la adquisición prorrateada, la vigilia inicial y la búsqueda, el coste medio por problema con fuente fue 14 379 unidades tanto para B como para C, redondeado. La media por semilla del coste por solución fue 45 584 para B, 45 636 para C y 37 137 para E. El contador lógico no equivale a energía consumida. La adquisición y el almacenamiento se comparten entre políticas dentro de cada mundo.
