"""Local document memory and question answering."""
import argparse
from pathlib import Path

from . import MicroCognitiveEngine


def main() -> None:
    parser = argparse.ArgumentParser(description="Prometheus MCE")
    parser.add_argument("--db", default="prometheus.sqlite")
    parser.add_argument("--learn", type=Path, help="Documento UTF-8")
    parser.add_argument("--ask", help="Pregunta sobre la memoria local")
    args = parser.parse_args()
    if not (args.learn or args.ask):
        parser.error("Usa --learn o --ask")
    with MicroCognitiveEngine(db_path=args.db) as engine:
        if args.learn:
            data = args.learn.read_text(encoding="utf-8-sig")
            chunks = engine.assimilate(data, source=args.learn.name)
            print(f"Fragmentos asimilados: {len(chunks)}")
        if args.ask:
            print(engine.ask(args.ask))


if __name__ == "__main__":
    main()
