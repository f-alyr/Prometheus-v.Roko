# Reconstrucción: suficiencia, cristalización e ignorancia selectiva

Rama `experiment/cristalizacion-reconstructiva`, nacida de `f020ff6`. Núcleo sin cambios. Sin fusión con `main`.

| Fase | Pregunta | Estado |
|---|---|---|
| [A. Suficiencia](sufficiency/README.md) | ¿Adquirir relaciones pertinentes reduce la ventaja del azar? | Cerrada. Parcialmente respaldada |
| [B. Cristalización](crystallization/README.md) | ¿Qué hay que conservar para reconstruir? | Cerrada. Compresión verificada en B con límites de generalización |
| [C. Ignorancia selectiva](selective_ignorance/PRELIMINARY.md) | ¿Soltar el recorrido reduce la rigidez? | Congelada antes de las reservas 150–157 |

[Auditoría](AUDIT.md) · [Teoría](THEORY.md) · [Protocolo A](sufficiency/PROTOCOL.md) · [Depuración A](sufficiency/PRELIMINARY.md) · [Protocolo B](crystallization/PROTOCOL.md) · [Depuración B](crystallization/PRELIMINARY.md)

```powershell
py -3.12 -m pytest -q experiments/reconstruction
py -3.12 experiments/reconstruction/sufficiency/pilot.py --ensayo --check
py -3.12 experiments/reconstruction/crystallization/pilot.py --ensayo --check
py -3.12 experiments/reconstruction/selective_ignorance/pilot.py --ensayo --check
```
