"""Local document memory and question answering."""
import argparse
import json
from pathlib import Path
from . import MicroCognitiveEngine


def main() -> None:
    parser = argparse.ArgumentParser(description="Prometheus MCE")
    parser.add_argument("--db", default="prometheus.sqlite")
    parser.add_argument("--learn", type=Path, help="Documento UTF-8")
    parser.add_argument("--source", help="Identificador estable del documento")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--ask")
    actions.add_argument("--predict", nargs=2, metavar=("SUJETO", "CLASE"))
    actions.add_argument("--resolve", nargs=2, metavar=("ID", "si|no|ausente"))
    actions.add_argument("--trials", action="store_true")
    actions.add_argument("--retract", help="Retirar fuente solo del grafo de clasificación")
    parser.add_argument("--regulate", action="store_true", help="Abstención según errores recientes")
    parser.add_argument("--focus", default="")
    parser.add_argument("--budget", type=int, default=64)
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--rho", type=float, default=1)
    args = parser.parse_args()
    if not any((args.learn,args.ask,args.predict,args.resolve,args.trials,args.retract)):
        parser.error("Selecciona una acción")
    if args.depth < 1 or args.budget < 1 or not 0 <= args.rho <= 1:
        parser.error("Límites positivos y rho entre 0 y 1")
    with MicroCognitiveEngine(db_path=args.db, max_depth=args.depth) as engine:
        if args.learn:
            data = args.learn.read_text(encoding="utf-8-sig")
            chunks = engine.assimilate(data, source=args.source or args.learn.name)
            print(f"Fragmentos asimilados: {len(chunks)}")
        if args.ask:
            print(engine.ask(args.ask, budget=args.budget, focus=args.focus, regulate=args.regulate))
        elif args.predict:
            result = engine.predict(*args.predict, focus=args.focus, budget=args.budget, record=True, regulate=args.regulate)
            print(result.render())
        elif args.resolve:
            try:
                outcome = {"si": True, "sí": True, "no": False, "ausente": None}[args.resolve[1]]
                engine.reasoner.resolve(int(args.resolve[0]), outcome, rho=args.rho)
            except (ValueError, KeyError) as exc:
                parser.error(f"Ensayo o resultado inválido: {exc}")
        elif args.trials:
            print(json.dumps(engine.reasoner.trials(), ensure_ascii=False, indent=2))
        elif args.retract:
            print("Hechos retirados del grafo:", engine.reasoner.retract(args.retract))


if __name__ == "__main__":
    main()
