# Continuidad

**Estado.** Rama `experiment/resolucion-referencial`, base estable 4c813a2. Corrida de medición hecha con las semillas 0–7 y reproducida con `--check`. Pasaron 8 pruebas del experimento y 392 de regresión. El núcleo no cambió. Sin commit ni publicación.

**Dónde se detuvo.** Puerta 5–6: con cambio visible hubo 2 errores repetidos por semilla y se admitía 1. La fase 7 no está ejecutada ni implementada. Detalle en [README.md](README.md).

**Para validar.** Desde la raíz del repositorio:

```
py -3.12 experiments/referential/pilot.py --check
py -3.12 -m pytest -q experiments/referential
py -3.12 -m pytest -q tests
```

**Qué revisar primero.**
1. Si la puerta 4 debe darse por abierta. Pasó por implicación y equivalencia entre relaciones, ambas parciales e idénticas con átomos vacíos.
2. Si el 1 % de ahorro frente al contenido explícito justifica mantener una tabla de referencias.

**Si se continúa** (con protocolo nuevo, sin relajar el umbral):
1. Contraejemplos con alcance por situación, pendientes desde el piloto categórico. Es el bloqueo común a ambos.
2. Un control en el que el contenido de la trayectoria cambie la respuesta. Sin él, ninguna conducta puede atribuirse a la referencia.
3. Variar la estructura entre semillas, no solo los nombres.

**No hacer.** Ejecutar la fase 7 con la puerta cerrada, fusionar sin autorización ni incorporar `MC_teoria_asociativa_04.md`.

## Dictamen de revisión

La comprobación independiente con `--check` reprodujo los resultados deterministas. La puerta 4 permite estudiar una predicción asociativa nueva y su refutación. No acredita emergencia lógica. El control de símbolos opacos iguala los niveles 2–4. En 5–6 el adaptador recibe la condición del entorno y usa la apertura como requisito para buscar diferencias. No extrae por sí mismo el rasgo desde el contenido recuperado. El contraste con símbolos opacos mezcla acceso al detalle y permiso para refinar.

El protocolo fijó una verificación independiente. Claude también ejecutó una comprobación técnica adicional de reproducibilidad. No se usaron esas repeticiones para ajustar el modelo. No se recomienda integrar la tabla en el núcleo por el ahorro observado. Sí se justifica un control en que solo el detalle reconstruido revele el contexto, dando a todos los brazos la misma oportunidad de revisarlo.
