"""Local document memory and question answering."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from . import MicroCognitiveEngine


def main() -> None:
    parser = argparse.ArgumentParser(description="Prometheus MCE")
    parser.add_argument("--context", default="", help="Memoria independiente por contexto")
    parser.add_argument("--db", default="prometheus.sqlite")
    ingest = parser.add_mutually_exclusive_group()
    ingest.add_argument("--read", type=Path, help="Lectura por lotes de texto UTF-8")
    ingest.add_argument("--learn", type=Path, help="Documento UTF-8")
    parser.add_argument("--source", help="Identificador estable del documento")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--index-history", action="store_true")
    actions.add_argument("--segment", nargs=2, metavar=("ENTRENAMIENTO","PRUEBA"))
    actions.add_argument("--discover", action="store_true")
    actions.add_argument("--recall", metavar="SUJETO")
    actions.add_argument("--compose", nargs=2, metavar=("SUJETO","RELACION"))
    parser.add_argument("--cue", default="")
    actions.add_argument("--dialogue", action="store_true")
    actions.add_argument("--episodes", action="store_true")
    actions.add_argument("--rest", action="store_true")
    actions.add_argument("--say", nargs=2, metavar=("SUJETO","RELACION"))
    actions.add_argument("--distinguish", nargs="+", metavar="NOMBRE")
    actions.add_argument("--ask")
    actions.add_argument("--predict", nargs=2, metavar=("SUJETO", "CLASE"))
    actions.add_argument("--resolve", nargs=2, metavar=("ID", "si|no|ausente"))
    actions.add_argument("--trials", action="store_true")
    actions.add_argument("--retract", help="Retirar fuente de ambos grafos")
    actions.add_argument("--forecast", nargs=2, metavar=("SUJETO","RELACION"))
    actions.add_argument("--feedback", nargs=2, metavar=("ENSAYO","RESULTADO"))
    actions.add_argument("--hierarchy", action="store_true")
    actions.add_argument("--retire", type=int, metavar="EDAD")
    parser.add_argument("--assume", nargs=3, metavar=("SUJETO","RELACION","OBJETO"))
    parser.add_argument("--max-risk", type=float, default=1)
    parser.add_argument("--apply", action="store_true")
    actions.add_argument("--concepts", action="store_true")
    actions.add_argument("--teach", nargs=3, metavar=("TAREA", "INICIO", "META"))
    actions.add_argument("--solve", nargs=2, metavar=("TAREA", "INICIO"))
    actions.add_argument("--observe", nargs=2, metavar=("ENSAYO", "RESULTADO"))
    parser.add_argument("--probe", default="", help="Excluir y contrastar un objeto")
    parser.add_argument("--policy", choices=("adaptive", "cheap", "explore"), default="adaptive")
    parser.add_argument("--expanded", action="store_true")
    parser.add_argument("--regulate", action="store_true", help="Abstención según errores recientes")
    parser.add_argument("--focus", default="")
    parser.add_argument("--budget", type=int, default=64)
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--rho", type=float, default=1)
    args = parser.parse_args()
    if not any((args.read,args.index_history,args.learn,args.ask,args.predict,args.resolve,args.trials,args.retract,
                args.concepts,args.teach,args.solve,args.observe,
                args.forecast,args.feedback,args.hierarchy,args.retire,
                args.segment,args.discover,args.recall,args.compose,args.dialogue,args.episodes,args.rest,args.say,args.distinguish)):
        parser.error("Selecciona una acción")
    if args.depth < 1 or args.budget < 1 or not 0 <= args.rho <= 1:
        parser.error("Límites positivos y rho entre 0 y 1")
    if args.assume and not args.forecast:
        parser.error("--assume requiere --forecast")
    if args.apply and not args.retire:
        parser.error("--apply requiere --retire")
    with MicroCognitiveEngine(db_path=args.db, max_depth=args.depth, context=args.context) as engine:
        if args.read:
            print("Fragmentos leídos:", engine.read_text(args.read,args.source))
        if args.index_history:
            print("Episodios indexados:",engine.semantics.world.backfill(args.budget))
        if args.learn:
            data = args.learn.read_text(encoding="utf-8-sig")
            chunks = engine.assimilate(data, source=args.source or args.learn.name)
            print(f"Fragmentos asimilados: {len(chunks)}")
            if not args.rest and not args.dialogue:
                engine.semantics.rest(min(args.budget,8))
        try:
            if args.segment:
                from .memory.discovery import segment
                print(json.dumps(segment(*args.segment)))
            elif args.discover or args.recall or args.compose:
                view = engine.discovery.build(args.budget)
                if args.discover:
                    data = dict(units=[asdict(u) for u in view.units],
                                links=[asdict(e) for group in view.links.values() for e in group])
                elif args.recall:
                    data = asdict(view.recall(args.recall,args.cue))
                else:
                    data = dict(hypothesis=view.predict(*args.compose,args.budget))
                print(json.dumps(data,indent=2,default=sorted))
            elif args.dialogue:
                from .dialogue import dialogue
                dialogue(engine,args.budget)
            elif args.episodes:
                print(json.dumps(engine.semantics.episodes(args.budget), indent=2))
            elif args.rest:
                print("Patrones revisados:",engine.semantics.rest(args.budget))
            elif args.say:
                print(engine.semantics.say(*args.say) or "Sin proposición inequívoca.")
            elif args.distinguish:
                contrast = engine.semantics.distinguish(args.distinguish[0],args.distinguish[1:],args.budget)
                print(json.dumps(asdict(contrast),indent=2))
            elif args.forecast:
                if args.assume:
                    reading = engine.language.infer(*args.forecast, args.budget, assume=tuple(args.assume))
                else:
                    reading = engine.language.forecast(*args.forecast, args.budget,
                                                       record=True, max_risk=args.max_risk)
                print(json.dumps(asdict(reading), indent=2))
            elif args.feedback:
                print("Acierto:", engine.language.evaluate(int(args.feedback[0]), args.feedback[1]))
            elif args.hierarchy:
                print(json.dumps(engine.language.hierarchy(args.budget,args.depth), indent=2))
            elif args.retire:
                print(json.dumps(engine.language.retire(args.retire,args.budget,apply=args.apply)))
            elif args.concepts:
                concepts = engine.skills.concepts(args.budget, probe=args.probe)
                print(json.dumps([asdict(c) for c in concepts], indent=2))
            elif args.teach:
                print("Demostraciones nuevas:", engine.skills.teach(
                    *args.teach, source=args.source or "demo", depth=args.depth, budget=args.budget))
            elif args.solve:
                plan = engine.skills.solve(*args.solve, policy=args.policy, budget=args.budget,
                                           expanded=args.expanded, record=True)
                print(json.dumps(asdict(plan), indent=2))
            elif args.observe:
                print("Acierto:", engine.skills.resolve(int(args.observe[0]), args.observe[1]))
        except ValueError as exc:
            parser.error(str(exc))
        if args.ask:
            from .turns import Turns
            reply = Turns(engine,args.budget).handle(args.ask.rstrip("?")+"?")
            print(reply or engine.ask(args.ask, budget=args.budget, focus=args.focus, regulate=args.regulate))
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
