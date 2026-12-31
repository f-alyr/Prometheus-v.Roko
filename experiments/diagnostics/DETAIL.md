# Vetos y referencias huérfanas · detalle

Cierra las dos cuestiones que [README.md](README.md) dejó sin medir. Se repitieron una vez las mismas vidas (160–167) con `diagnose.py` sin editar. El motor no se ha tocado.

**Respuestas**

1. **Los 114 errores «operación» son vetos por coincidencia.** En 109, el único rasgo del camino es una referencia, casi siempre apoyada en dos rechazos. En los otros 5 es el ruido.
2. **La referencia huérfana es un obstáculo distinto, pero nunca fue el único observado.** Afecta a 10 de los 105 objetos de A. Perder la procedencia los calla a todos. La diferencia es que lo segundo se recupera al volver A y lo primero no.

## 1. Qué rasgo veta la acción correcta

| Camino efectivo | Errores «operación» | Llegadas | Todos los vetos | Llegadas |
|---|---:|---:|---:|---:|
| Solo referencia `r.` | 109 | 16 | 170 | 25 |
| Solo señal `s.` (ruido) | 5 | 1 | 5 | 1 |
| Solo interior `d.` | 0 | 0 | 27 | 5 |
| `RECENT` o prefijo | 0 | 0 | 0 | 0 |
| Más de un rasgo | 0 | 0 | 0 | 0 |
| **Total** | **114** | **17** | **202** | **31** |

Todos los caminos tienen un solo rasgo, así que se sabe cuál aplicó el motor. Los errores de una misma llegada son reintentos con el mismo veto: la muestra real es de 17 llegadas, en 7 semillas.

**Evidencia mínima.** En 111 de los 114 el veto se apoya en 0 éxitos de 2, justo el límite (`integration.py:29`, `:380`). En los otros 3, en 0 de 3.

**De dónde vienen esos rechazos**

| Paso | Errores | Llegadas | Rechazos que sostienen el veto |
|---|---:|---:|---|
| 0 | 97 | 12 | Una tarea bloqueada, donde lo correcto era cerrar |
| 2 | 8 | 2 | La condición opuesta de la variación |
| 3 | 6 | 2 | La excepción |
| 5 | 3 | 1 | Otra posición con la misma operación anterior |

Ninguno viene de la misma condición.

**En 103 de los 114 aparece una lectura opuesta de ganancia indistinguible para el observador.** El criterio de coincidencia es una diferencia absoluta menor de 10⁻⁹. La señal compatible con el motivo de rechazo apoyaba la acción correcta, «no hay bloqueo» en 97 y «no es excepción» en 6. Solo para ganancias exactamente iguales el desempate es lexicográfico (`trajectory.py:58`):

- `r.` va siempre antes que `s.`, y se observó que la referencia gana en los 97 del paso 0 y en 1 del paso 3.
- En los otros 5 coinciden dos señales según la tolerancia. El nombre arbitrario puede decidir un empate exacto.

El rasgo **aplicado** es seguro. Que sea el **relevante** no lo es: en esos 103, las mismas filas admitían la lectura contraria.

## 2. Referencias huérfanas al volver A

Una condición `r.región#n` es huérfana si la fila `n` ya no está en `m13_ref`. Si el contenido vuelve, recibe otro número.

**Al empezar `retencion_A`**, los 105 objetos de A carecen de procedencia viva:

| Objetos de A | Total | Recuperan procedencia en la fase | No la recuperan |
|---|---:|---:|---:|
| Sin condición `r.` | 95 | 89 | 6 |
| Con referencia huérfana | 10 | **0** | 10 |

- **En 9 de los 10 huérfanos el contenido volvió.** Se ejecutó su acción y se cumplían sus condiciones por contenido, pero no por número. Esa experiencia no los renovó.
- **Al empezar cualquier fase, ningún huérfano conserva procedencia.** Es una consecuencia del código: la referencia se borra con el último paso que la usa. Por eso la orfandad nunca es la única causa del silencio inicial.

**¿Impidió responder?** Primeros intentos, según qué callaba a los objetos de la acción correcta:

| Situación | `retorno_A` | Errores | `retencion_A` | Errores |
|---|---:|---:|---:|---:|
| Un objeto responde | 185 | 4 | 17 | 0 |
| Falta procedencia | 124 | 53 | 135 | 81 |
| Fuera de lo ya visto | 164 | 16 | 64 | 1 |
| Ningún objeto aplicable | 12 | 12 | 5 | 5 |
| **Solo lo impide la referencia** | **0** | 0 | **0** | 0 |
| Referencia y fuera de lo visto | 1 | 1 | 0 | 0 |
| **Total** | **486** | **86** | **221** | **87** |

En `retencion_A`, 81 de los 87 errores coinciden con falta de procedencia y ninguno con la referencia como único impedimento.

## Límites

- **No se probó ninguna corrección.** Nada aquí indica qué pasaría con otro desempate, umbral o identidad.
- **El empate se midió en el primer rasgo**, que en estos casos es el único.
- **«Solo lo impide la referencia» es un cálculo del observador.** Supone que los contenidos iguales hubieran conservado su número, con la historia que realmente ocurrió.
- **`retencion_A` tiene seis tareas por vida.** El cero no descarta un efecto con retornos más largos o más objetos con `r.`.
- **Son las mismas ocho vidas.** Explica, no replica.

## Verificación

- El resultado completo de `diagnose.py` se obtuvo de nuevo y es **igual a `results.json`**, incluidas las 16 vidas y las huellas de motores e instrumento. Equivale al `--check` que estaba pendiente.
- Cada veto se reconstruyó desde sus filas: coinciden el número de filas y el sentido del veto.
- Cuadran 114, 202 y los objetos de A al empezar cada fase.
- Se depuró solo con la semilla 108. La repetición de 160–167 se hizo una vez y tardó 29 segundos.

```
py -3.12 experiments/diagnostics/detail.py --ensayo   # semilla 108, no guarda nada
```

`detail.json` contiene los totales, el detalle por semilla y cada llegada con veto. Sin `--ensayo`, el programa no sobrescribe un `detail.json` existente.


Para repetir el detalle sin alterar la evidencia, usar una copia independiente del repositorio que incluya el historial de main. En esa copia, tras conservar el JSON original fuera del directorio, ejecutar `py -3.12 experiments/diagnostics/detail.py`. Se niega a sobrescribir el archivo. El diagnóstico principal admite `--check` directamente.
