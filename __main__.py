"""Default CLI for the isolated 0.9 model. Use --legacy for 0.7."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from .associative import Answer, AssociativeEngine


def lesson(engine, text, source):
    if "=>" in text:
        q,a = text.split("=>",1)
        return engine.teach(q,a,source)
    return engine.observe(text,source)


def initiative(engine, options):
    if not options["jumps"]:
        return Answer("disabled")
    return engine.initiative(budget=options["budget"])


def print_answer(answer):
    if answer.text:
        if answer.attention and answer.trial:
            print(f"[exploración {answer.trial}] ¿{answer.text}?")
        else:
            print(f"[{answer.state}] {answer.text}")
    if answer.question:
        print(f"¿{answer.question.text}?")
    elif not answer.text:
        print(f"[{answer.state}]")
        for gap in answer.gaps[:3]:
            print(f"¿{gap}?")


def dialogue(engine,budget,options,previous=None):
    print("Enseña con pregunta => respuesta. /sueño consolida. /iniciativa busca una pregunta. /salir termina.")
    if previous and previous.question:
        print_answer(previous)
    while True:
        try:
            text = input().strip()
        except EOFError:
            break
        if not text:
            continue
        if text=="/salir":
            break
        try:
            if text.startswith("/resultado ") and previous and previous.trial:
                print(engine.resolve(previous.trial,text.partition(" ")[2]))
            elif text in ("/sueño", "/iniciativa"):
                if text=="/sueño":
                    result = engine.sleep(budget)
                    print(result)
                    if result["state"]!="ready":
                        continue
                candidate = initiative(engine,options)
                if candidate.question or text=="/iniciativa" or candidate.state=="budget":
                    previous = candidate
                    print_answer(previous)
            elif text=="/ruta":
                print(json.dumps(asdict(previous) if previous else {},ensure_ascii=False))
            elif "=>" not in text and ("?" in text or text.startswith("¿")):
                previous = engine.ask(text,**options)
                print_answer(previous)
            else:
                print("Registrado." if lesson(engine,text,"dialogue") else "Ya estaba registrado.")
        except ValueError as exc:
            print(exc)


def main():
    if "--legacy" in sys.argv[1:]:
        sys.argv.remove("--legacy")
        from .legacy_cli import main as legacy
        return legacy()
    parser = argparse.ArgumentParser(description="Prometheus 0.9 · usa --legacy para el motor 0.7")
    parser.add_argument("--db",default="prometheus.sqlite")
    parser.add_argument("--context",default="")
    parser.add_argument("--scene",default="")
    parser.add_argument("--acceptance",type=float)
    parser.add_argument("--no-jumps",action="store_true")
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--resolve",nargs=2,metavar=("ID","RESULTADO"))
    parser.add_argument("--learn",type=Path)
    parser.add_argument("--source")
    parser.add_argument("--retract")
    parser.add_argument("--sleep",action="store_true")
    parser.add_argument("--inspect",action="store_true")
    parser.add_argument("--initiative", action="store_true",
                        help="Busca una pregunta en la memoria consolidada")
    parser.add_argument("--ask")
    parser.add_argument("--given",action="append",default=[])
    parser.add_argument("--dialogue",action="store_true")
    parser.add_argument("--budget",type=int,default=50000)
    parser.add_argument("--query-budget",type=int,default=512)
    args = parser.parse_args()
    if not any((args.resolve,args.learn,args.retract,args.sleep,args.inspect,args.ask,args.initiative,args.dialogue)):
        parser.print_help()
        return
    with AssociativeEngine(args.db,args.context) as engine:
        options = dict(situation=args.scene,acceptance=args.acceptance,record=args.record,
                       jumps=not args.no_jumps,budget=args.query_budget,context=args.given)
        if args.resolve:
            print(engine.resolve(int(args.resolve[0]),args.resolve[1]))
        if args.retract:
            print(engine.retract(args.retract))
        if args.learn:
            engine.educate(args.learn.read_text(encoding="utf-8-sig"),args.source or args.learn.name)
        opening = None
        if args.sleep:
            result = engine.sleep(args.budget)
            print(result)
            if args.dialogue and not args.initiative and result["state"]=="ready":
                opening = initiative(engine,options)
        if args.inspect:
            print(json.dumps(engine.inspect(),ensure_ascii=False,indent=2))
        if args.initiative:
            print(json.dumps(asdict(initiative(engine,options)),ensure_ascii=False,indent=2))
        if args.ask:
            print(json.dumps(asdict(engine.ask(args.ask,**options)),
                             ensure_ascii=False,indent=2))
        if args.dialogue:
            dialogue(engine,args.budget,options,opening)


if __name__=="__main__":
    main()
