# Dinámica del aprendizaje

[Directorio del estudio](experiments/learning_dynamics). Partida 4dc2bb2, control 212aeff. Ambos motores integrados se mantienen intactos. [Informe antecedente](https://github.com/f-alyr/Prometheus-v.Roko/blob/18d2313/experiments/differentiation/README.md).

## Bitácora

- Inicio. Claude prepara protocolo e instrumento longitudinales. Se compararán dosis, diversidad, información, excepciones y orden de exposición con sondas independientes. Reservas 240–247 cerradas.

- ce2baee inició la rama. [Diseño preliminar de Claude](experiments/learning_dynamics/PROTOCOL.md) con sondas fijas y contrastes pareados de información, dosis, orden y retorno. El criterio de transición contempla falsas alarmas. Instrumentación y verificación en curso.

- Tras el diseño a9ed980, 62 pruebas y ensayo 139. [Protocolo final congelado](experiments/learning_dynamics/PROTOCOL.md) antes de abrir 240–247. Cambios de desarrollo registrados, incluido el control de evidencia caducada. Siete figuras previstas. Motores sin cambios.

- b2b9931 fijó el protocolo. [Datos de 272 ejecuciones](experiments/learning_dynamics/results.json) y [curvas](experiments/learning_dynamics/curves) reproducidas desde los datos. L17 y L18 conformes. La generalización mejora con exposición diversa pero fallan los contracasos. En curso réplica completa e informe.

- 037f028 publicó observaciones y curvas. [Informe de Claude revisado por Codex](experiments/learning_dynamics/README.md). Se recalcularon las 18 pruebas de criterio, regímenes, transiciones y resúmenes desde las 272 corridas. Coincidencia completa. Pendiente la repetición con motores.

- Cierre. Tras 8b069d1, la réplica con ambos motores devolvió «Idéntico» para las 272 ejecuciones. Curvas y CSV verificados. No se detectó salto sostenido en las ocho semillas de diferenciación. Solo cambiaron el estudio y esta bitácora respecto de 4dc2bb2. Sin fusión.
