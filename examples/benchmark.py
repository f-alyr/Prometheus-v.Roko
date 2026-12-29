from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = PROJECT_ROOT.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from micro_cognitive_engine import EngineConfig, MicroCognitiveEngine


def main() -> None:
    paragraphs = [
        "X se define como una unidad mínima de conocimiento procesable.",
        "X produce asociaciones cuando comparte conceptos con otros fragmentos.",
        "La memoria conserva patrones, interpretaciones y relaciones.",
        "El contexto genera evidencia para responder preguntas.",
    ]
    document = "\n\n".join(paragraphs * 25)
    questions = [
        "¿Qué es X?",
        "¿Cómo se relaciona X con memoria?",
        "Resume el documento",
    ]

    config = EngineConfig(
        max_chunk_chars=240,
        max_retrieved_chunks=8,
        max_assimilation_batch_size=16,
        similar_candidate_limit=32,
    )

    with MicroCognitiveEngine(db_path=":memory:", config=config) as engine:
        engine.assimilate(document, source="benchmark")
        print(_format_metrics(engine.last_metrics))

        for question in questions:
            answer = engine.ask(question)
            print(f"\nQuestion: {question}")
            print(_format_metrics(engine.last_metrics))
            print(answer.splitlines()[0])


def _format_metrics(metrics: object) -> str:
    if metrics is None:
        return "metrics disabled"
    return (
        f"{metrics.operation}: {metrics.elapsed_ms:.2f} ms, "
        f"processed={metrics.objects_processed}, retrieved={metrics.objects_retrieved}"
    )


if __name__ == "__main__":
    main()

