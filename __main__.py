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


def dialogue(engine,budget,options,previous=None,*,write_enabled=True,reflective=False,integrated=False):
    from .cycle import Cycle
    from .regulator import Regulator

    regulator = Regulator(engine,budget=budget,query_budget=options["budget"],
                          write_enabled=write_enabled,reflective=reflective,integrated=integrated)
    offered = False

    print("Enseña con pregunta => respuesta. /omitir deja una pregunta. /ruta muestra la traza. /mente muestra decisiones. /operaciones muestra lo aprendido. /salir termina.")
    def new_cycle():
        return Cycle(engine,budget=budget,query_budget=options["budget"])

    cycle = new_cycle()
    waiting_for = None
    trace = None

    def present(candidate, force=False):
        """Only unsolicited questions compete with waiting. Direct replies remain available."""
        nonlocal offered, cycle
        offered = False
        if candidate and candidate.question:
            if not regulator.offer(candidate,force=force):
                cycle = new_cycle()
                return None
            offered = True
            print_answer(candidate)
        elif candidate and (force or candidate.state=="budget"):
            print_answer(candidate)
        return candidate

    if previous is None and options["jumps"]:
        previous = cycle.start()
    elif previous and previous.question:
        cycle.focus(previous)
    previous = present(previous)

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
            if text=="/operaciones":
                print(json.dumps(regulator.regulation.inspect(),ensure_ascii=False,indent=2))
                continue
            if text=="/mente":
                print(json.dumps(dict(last=regulator.regulation.last,history=regulator.history()),ensure_ascii=False))
                continue
            if text=="/ruta":
                print(json.dumps(trace if trace is not None else
                                 (asdict(previous) if previous else {}),ensure_ascii=False))
                continue
            if text=="/omitir":
                if offered:
                    regulator.feedback(False)
                offered = False
                cycle = new_cycle()
                previous = waiting_for = trace = None
                print("Pregunta omitida.")
                continue
            if text.startswith("/resultado "):
                if previous and previous.trial:
                    print(regulator.resolve(previous.trial,text.partition(" ")[2]))
                else:
                    print("No hay un ensayo pendiente.")
                continue
            if text in ("/sueño", "/iniciativa"):
                dirty = engine.needs_sleep()
                if not regulator.require_model():
                    print("Presupuesto insuficiente para consolidar las observaciones.")
                    continue
                if text=="/sueño":
                    if not dirty:
                        result = engine.sleep(budget)
                        print(result)
                        if result["state"]!="ready":
                            continue
                    else:
                        print("Memoria consolidada.")
                candidate = cycle.start() if options["jumps"] else Answer("disabled")
                previous = present(candidate,force=text=="/iniciativa")
                waiting_for = trace = None
                continue
            if text.startswith("/"):
                print("Comando desconocido.")
                continue
            if "=>" not in text and ("?" in text or text.startswith("¿")):
                if not regulator.require_model():
                    print("Presupuesto insuficiente para consolidar las observaciones.")
                    continue
                previous = regulator.ask(text,**options)
                offered = False
                cycle = new_cycle()
                waiting_for = trace = None
                if previous.question:
                    cycle.focus(previous)
                    waiting_for = text
                print_answer(previous)
                continue
            if cycle.pending and cycle.pending.question and "=>" not in text:
                question = cycle.pending.question
                result = cycle.reply(text)
                trace = dict(question=asdict(question),reply=result)
                if result["state"]=="budget":
                    print("Sin presupuesto para completar el ciclo. Respuesta sin registrar.")
                    continue
                if result["state"]=="stale":
                    print("La memoria cambió. Respuesta sin registrar.")
                    previous = present(cycle.pending)
                    waiting_for = None
                    continue
                if result["state"]!="learned":
                    print("No pude identificar una respuesta única. Usa la frase completa o /omitir.")
                    continue
                if offered:
                    regulator.feedback(True)
                offered = False
                print("Respuesta registrada y consolidada.")
                previous = cycle.pending
                if waiting_for:
                    # Revisit the original query once, without recording a second trial.
                    resumed = engine.ask(waiting_for,**{**options,"record":False})
                    if not resumed.question:
                        waiting_for = None
                    trace["resumed"] = asdict(resumed)
                    if resumed.text or resumed.question:
                        print_answer(resumed)
                        if resumed.question:
                            cycle.focus(resumed)
                            previous = resumed
                            continue
                previous = present(previous)
                continue
            if lesson(engine,text,"dialogue"):
                regulator.after_lesson()
                offered = False
                cycle = new_cycle()
                previous = waiting_for = trace = None
                print("Registrado.")
            else:
                print("Ya estaba registrado.")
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
    parser.add_argument("--reflective",action="store_true",help="Regular la reflexión durante el diálogo")
    parser.add_argument("--integrated",action="store_true",
                        help="Integrar contraste, referencias, procedimientos y metas. En diálogo incluye --reflective")
    parser.add_argument("--operations",action="store_true",
                        help="Inspeccionar operaciones internas del contexto")
    parser.add_argument("--freeze-criteria",action="store_true",
                        help="Calcular propuestas sin escribir cambios de segundo orden en diálogo")
    parser.add_argument("--history",action="store_true",help="Ver experiencias de regulación del contexto")
    parser.add_argument("--initiative", action="store_true",
                        help="Busca una pregunta en la memoria consolidada")
    parser.add_argument("--ask")
    parser.add_argument("--given",action="append",default=[])
    parser.add_argument("--dialogue",action="store_true")
    parser.add_argument("--budget",type=int,default=50000)
    parser.add_argument("--query-budget",type=int,default=512)
    args = parser.parse_args()
    if not any((args.resolve,args.learn,args.retract,args.sleep,args.inspect,args.operations,args.history,args.ask,args.initiative,args.dialogue)):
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
        if args.operations:
            from .metacognition import Regulation
            print(json.dumps(Regulation(engine,integrated=args.integrated).inspect(),ensure_ascii=False,indent=2))
        if args.history:
            from .regulator import Regulator
            print(json.dumps(Regulator(engine).history(),ensure_ascii=False,indent=2))
        if args.inspect:
            print(json.dumps(engine.inspect(),ensure_ascii=False,indent=2))
        if args.initiative:
            print(json.dumps(asdict(initiative(engine,options)),ensure_ascii=False,indent=2))
        if args.ask:
            print(json.dumps(asdict(engine.ask(args.ask,**options)),
                             ensure_ascii=False,indent=2))
        if args.dialogue:
            dialogue(engine,args.budget,options,opening,write_enabled=not args.freeze_criteria,
                     reflective=args.reflective or args.integrated,integrated=args.integrated)


if __name__=="__main__":
    main()
