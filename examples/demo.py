from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = PROJECT_ROOT.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from micro_cognitive_engine import MicroCognitiveEngine


def main() -> None:
    document = """
    X se define como una unidad mínima de conocimiento procesable.

    X produce asociaciones cuando comparte conceptos con otros fragmentos.

    La memoria conserva patrones, interpretaciones y relaciones.
    """

    with MicroCognitiveEngine(db_path=":memory:") as engine:
        engine.assimilate(document, source="example")
        print(engine.ask("¿Qué es X?"))


if __name__ == "__main__":
    main()
