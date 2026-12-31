# Reconstrucción: suficiencia, cristalización e ignorancia selectiva

Rama `experiment/cristalizacion-reconstructiva`, nacida de `f020ff6`. Núcleo sin cambios. Sin fusión con `main`.

| Fase | Pregunta | Estado |
|---|---|---|
| [A. Suficiencia](sufficiency/README.md) | ¿Adquirir relaciones pertinentes reduce la ventaja del azar? | Piloto depurado con la semilla 105. Pendiente de congelar. Reservas 130–137 sin ejecutar |
| B. Cristalización | ¿Qué hay que conservar para reconstruir? | Solo auditada |
| C. Ignorancia selectiva | ¿Soltar el recorrido reduce la rigidez? | No iniciada |

[Auditoría](AUDIT.md) · [Teoría](THEORY.md) · [Protocolo A](sufficiency/PROTOCOL.md) · [Depuración A](sufficiency/PRELIMINARY.md)

```powershell
py -3.12 -m pytest -q experiments/reconstruction
py -3.12 experiments/reconstruction/sufficiency/pilot.py --ensayo --check
```
