# Reconstrucción: suficiencia, cristalización e ignorancia selectiva

Rama `experiment/cristalizacion-reconstructiva`, nacida de `f020ff6`. Núcleo sin cambios. Sin fusión con `main`.

| Fase | Pregunta | Estado |
|---|---|---|
| [A. Suficiencia](sufficiency/README.md) | ¿Adquirir relaciones pertinentes reduce la ventaja del azar? | Cerrada. Parcialmente respaldada |
| [B. Cristalización](crystallization/README.md) | ¿Qué hay que conservar para reconstruir? | Piloto depurado con la semilla 106. Pendiente de congelar. Reservas 140–147 sin ejecutar |
| C. Ignorancia selectiva | ¿Soltar el recorrido reduce la rigidez? | No iniciada |

[Auditoría](AUDIT.md) · [Teoría](THEORY.md) · [Protocolo A](sufficiency/PROTOCOL.md) · [Depuración A](sufficiency/PRELIMINARY.md) · [Protocolo B](crystallization/PROTOCOL.md) · [Depuración B](crystallization/PRELIMINARY.md)

```powershell
py -3.12 -m pytest -q experiments/reconstruction
py -3.12 experiments/reconstruction/sufficiency/pilot.py --ensayo --check
py -3.12 experiments/reconstruction/crystallization/pilot.py --ensayo --check
```
