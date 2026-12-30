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

## Resolución localizada (2026-12-29)

**Estado.** Ese control está hecho en [../localized](../localized/README.md), sobre 0a69e8e. Una medición con semillas 0–7. Pasaron 392 pruebas de regresión y 18 experimentales (8 anteriores y 10 nuevas). Núcleo y piloto anterior sin cambios. Validación independiente completada con `--check` y cuatro pruebas críticas. Publicación exclusiva en experiment/resolucion-referencial.

**Dónde se detuvo.** A y C no abren, B abre con reservas y D no se ejecutó. La política aprendida abre la región correcta al nivel del azar y cuesta 2,4 veces la fija.

**Lo decisivo.** El brazo que lee todo tampoco transfiere a casos nuevos (0,53). Falta demostrar que `Regulation` asocia un rasgo decisivo visible antes de volver a estudiar dónde buscarlo.

**Para validar.**

```
py -3.12 experiments/localized/pilot.py --check
py -3.12 -m pytest -q experiments/referential experiments/localized
py -3.12 -m pytest -q tests
```

**Para retomar.**
1. Experimento mínimo: solo contenido explícito, un contexto local y 0, 1, 3 y 7 rasgos irrelevantes.
2. Si falla, decidir el diseño de la asociación contextual antes de tocar la resolución.
3. Si funciona, revisar la seguridad interna (dos coincidencias bastan para 0,75) y el crédito de las aperturas.

**No hacer.** Ajustar umbrales sobre las semillas 0–7, ejecutar D con las puertas cerradas ni citar B como prueba de recuperación de contenido: el brazo opaco también la cumple.
