"""Does the integrated engine complete more of one cumulative life than the stable one?

Protocol in PROTOCOL.md. Run with:
    py -3.12 experiments/integration/pilot.py --ensayo              debug seed, stores nothing
    py -3.12 experiments/integration/pilot.py --reservas            held-out seeds, creates results.json
    py -3.12 experiments/integration/pilot.py --reservas --check    repeats and compares, stores nothing
Every life runs in its own process against a copy of one engine. This process imports none.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
from time import perf_counter, process_time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESULTS = HERE/"results.json"
STABLE = "4c813a222656eb98eb7545cae77ad8078dfd0419"
DEBUG,RESERVED = 108,tuple(range(160,168))
CONFIGS = ("estable","integrado")
LIMIT = 40000            # Logical work per task, the same for both. Beyond it nothing is executed.
WORKERS,SECONDS = 4,600  # Processes at once, and wall time of one life.
PACKAGES = ("core","operators","memory","pipeline")
VOLATILE = ("segundos","segundos_cpu","ruta")  # Never compared by --check.


def sibling(name):
    """Load a neighbour under its own name: other pilots share these file names."""
    full = f"integration_{name}"
    if full not in sys.modules:
        spec = importlib.util.spec_from_file_location(full,HERE/f"{name}.py")
        sys.modules[full] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[full]


# --- Engines. Git is only read. ---

def digest(folder):
    """Identity of the code that is measured."""
    total = hashlib.sha256()
    for path in sorted(folder.rglob("*.py"),key=lambda p: p.relative_to(folder).as_posix()):
        total.update(path.relative_to(folder).as_posix().encode()+b"\0")
        total.update(path.read_bytes().replace(b"\r\n",b"\n")+b"\0")
    return total.hexdigest()


def runtime(path):
    parts = path.parts
    return path.suffix==".py" and (len(parts)==1 or parts[0] in PACKAGES)


def prepare(folder):
    """Both engines as plain copies. Edits made during a run cannot reach it."""
    engines = {}
    for config in CONFIGS:
        target = folder/config/"micro_cognitive_engine"
        target.mkdir(parents=True)
        if config=="estable":
            data = subprocess.run(["git","archive","--format=tar",STABLE],cwd=ROOT,check=True,
                                  capture_output=True).stdout
            with tarfile.open(fileobj=io.BytesIO(data)) as tar:
                tar.extractall(target,[m for m in tar if m.isfile() and runtime(Path(m.name))],filter="data")
        else:
            sources = [*ROOT.glob("*.py"),*(p for name in PACKAGES for p in (ROOT/name).rglob("*.py"))]
            for path in sources:
                copy = target/path.relative_to(ROOT)
                copy.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(path,copy)
        engines[config] = dict(ruta=str(target.parent),sha256=digest(target))
    return engines


# --- One life, in its own process. ---

class Evaluator:
    """Knows the truth. Nothing it computes is given to the agent."""

    def __init__(self, path, records=(("m10_episode","id"),)):
        self.audit,self.records = sqlite3.connect(path),records
        self.seen = {}   # (condition, action) -> episodes where it was accepted.

    def close(self):
        self.audit.close()

    def value(self, sql, *args):
        return self.audit.execute(sql,args).fetchone()[0]

    def last_episode(self):
        return self.value("SELECT COALESCE(MAX(id),0) FROM m10_episode")

    def note(self, key, action, accepted, episode):
        if accepted:
            self.seen.setdefault((key,action),[]).append(episode)

    def deficit(self, key, correct, action, predicted):
        known = [e for a in correct for e in self.seen.get((key,a),())]
        if not known:
            return "informacion.nunca"
        marks = ",".join("?"*len(known))
        if not any(self.value(f"SELECT COUNT(*) FROM {table} WHERE {field} IN ({marks})",*known)
                   for table,field in self.records):
            return "informacion.olvidada"
        best = max((predicted[a] for a in correct if a in predicted),default=0)
        return "operacion" if best>predicted.get(action,0) else "representacion"


class Inputs:
    """What the world gave to one life, engine aside. Both lives of a seed must agree."""

    def __init__(self):
        self.parts = {k:hashlib.sha256() for k in ("tareas","demostraciones","dialogo")}

    def note(self, part, *content):
        self.parts[part].update(json.dumps(content,sort_keys=True,ensure_ascii=False).encode()+b"\0")

    def digest(self):
        return {k:h.hexdigest() for k,h in self.parts.items()}


def shown(view):
    return [view.signals,view.regions,list(view.actions)]


def perform(task, agent, ledger, evaluator, capabilities, taught, inputs):
    """One task. A taught step is imposed. Otherwise the agent only sees what it did."""
    started,row = ledger.total(),Counter()
    uses,goals,errors,examples = Counter(),Counter(),Counter(),[]
    piece = hasattr(task,"lesson")  # Taught on its own: it has no global result.
    fresh = True  # First attempt in this position. A retry has already discarded an option.
    inputs.note("tareas",shown(task.view()),task.limit)
    agent.begin()
    while not task.result:
        if ledger.total()-started>=LIMIT:
            task.result = "presupuesto"
            break
        view,key,kind,correct = task.view(),task.key(),task.kind(),task.correct()
        only = (task.lesson if piece else next(iter(correct))) if taught else None
        before = evaluator.last_episode()
        choice = agent.decide(view,only)
        action = choice["action"]
        if ledger.total()-started>LIMIT:  # Paid, but too late to act.
            agent.withdraw(choice)
            row["sin_ejecutar"] += 1
            row["credito_indebido"] += evaluator.last_episode()!=before
            task.result = "presupuesto"
            break
        if action not in view.actions or only and action!=only:
            row["prohibidas"] += 1  # Reported as a violation. It is never executed.
            task.result = "fracaso"
            break
        if agent.abstains(choice):
            if not taught:  # Nothing is executed, so there is nothing to learn.
                agent.withdraw(choice)
                row["credito_indebido"] += evaluator.last_episode()!=before
                row["abstenciones"] += 1
                row["justificadas"] += kind in ("bloqueo","sin_solucion")
                task.result = "desistimiento"
                break
            row["impuestas"] += 1  # The teacher acts anyway: both lives see the same lesson.
        outcome = task.act(action)
        if taught:
            inputs.note("demostraciones",shown(view),action,outcome.accepted,outcome.progress,
                        outcome.cost,shown(outcome.successor))
        else:
            row["decisiones"] += 1
            row[f"pasos_{kind}"] += 1
            row[f"primero_{kind}"] += fresh
            if action in correct:
                row[f"bien_{kind}"] += 1
                row[f"primero_bien_{kind}"] += fresh
            else:
                errors[evaluator.deficit(key,correct,action,agent.predicted(choice))] += 1
            used,goal,review = agent.uses(choice),agent.adopted(choice),agent.reviewed(choice)
            for name in capabilities:
                uses[f"{name}.{used[name]}"] += 1
            if review:
                goals["reevaluada"] += 1
                goals[f"reevaluada.{review}"] += 1
                goals["con_peso"] += used["objetivos"]=="used"
            if goal:
                goals["adoptada"] += 1
                goals["alcanzada"] += agent.state(outcome.successor)==goal
            if goal or review:
                examples.append(dict(paso=row["decisiones"],accion=action,correcta=action in correct,
                                     apoyos=[n for n in capabilities if used[n]=="used"],
                                     meta_adoptada=goal,meta_vigente=review))
        fresh = outcome.accepted
        agent.observe(choice,outcome)
        episode = evaluator.last_episode()
        row["credito_indebido"] += episode!=before+1
        evaluator.note(key,action,outcome.accepted,episode)
        if piece:
            break
    agent.finish(None if piece else complete(dict(resultado=task.result)))
    spent = ledger.total()-started
    return dict(resultado=task.result,trabajo=spent,exceso=max(0,spent-LIMIT),**row,errores=dict(errors),
                usos=dict(uses),metas=dict(goals),ejemplos=examples[:3])


def converse(agent, path, session):
    """The public dialogue, from standard input to printed text."""
    from micro_cognitive_engine.__main__ import main
    argv = ["prometheus","--db",str(path),"--context","dialogo","--dialogue",*agent.dialogue_flags]
    for premise in session["given"]:
        argv += ["--given",premise]
    # The echo of each turn separates what was printed after it.
    mark,turns = "\x1e",session["turns"]
    printed = io.StringIO()

    class Input(io.StringIO):
        def readline(self, *args):
            printed.write(mark)
            return super().readline(*args)
    saved = sys.argv,sys.stdin
    sys.argv,sys.stdin = argv,Input("\n".join([*(t["text"] for t in turns),"/salir",""]))
    try:
        with redirect_stdout(printed):
            main()
    finally:
        sys.argv,sys.stdin = saved
    replies = printed.getvalue().split(mark)[1:]  # Before the first turn there is only a greeting.
    rows = []
    for turn,reply in zip(turns,replies,strict=False):
        if "never" in turn:
            text = reply.lower()
            right = (turn["says"] is None or turn["says"] in text) and not any(n in text for n in turn["never"])
            rows.append(dict(pregunta=turn["text"],respuesta=reply.strip(),bien=right))
    if len(rows)!=sum("never" in t for t in turns):
        raise RuntimeError("El diálogo terminó antes de tiempo")
    return rows


def tables(db, *columns):
    """Every table with these columns, whichever the engine."""
    names = [n for n, in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    return [n for n in names if set(columns)<={c[1] for c in db.execute(f"PRAGMA table_info({n})")}]


def fingerprint(path, context):
    """All that is stored of a context, to compare before and after reopening."""
    db = sqlite3.connect(path)
    try:
        rows = [(t,db.execute(f"SELECT * FROM {t} WHERE ctx=? ORDER BY rowid",(context,)).fetchall())
                for t in tables(db,"ctx")]
    finally:
        db.close()
    return hashlib.sha256(json.dumps([r for r in rows if r[1]],default=str).encode()).hexdigest()


def mixed(path, tasks, talk):
    """Traits stored in one context that belong to the other."""
    db = sqlite3.connect(path)
    try:
        found = {c:{n for t in tables(db,"ctx","signals")
                    for s, in db.execute(f"SELECT signals FROM {t} WHERE ctx=?",(c,))
                    for n in json.loads(s)} for c in (tasks,talk)}
    finally:
        db.close()
    return len(found[tasks] & found[talk])


def live(config, seed, engine, folder):
    """The whole life of one agent. Only this process imports an engine."""
    sys.path.insert(0,engine)
    import micro_cognitive_engine
    if Path(micro_cognitive_engine.__file__).resolve().parent!=(Path(engine)/"micro_cognitive_engine").resolve():
        raise RuntimeError("Se importó otro motor")
    world,adapter = sibling("world"),sibling("adapter")
    ledger = adapter.Ledger()
    ledger.install()
    life,path = world.Life(seed),Path(folder)/"vida.sqlite"
    phases,broken,sealed,inputs = {},0,None,Inputs()
    evaluator = None
    clock,cpu = perf_counter(),process_time()
    for phase,kind,_ in world.LIFE:
        start = ledger.total()
        agent = adapter.AGENTS[config](path)  # Reopened in every phase.
        broken += sealed is not None and fingerprint(path,adapter.TASKS)!=sealed
        if kind=="D":
            agent.close()
            session = life.talk.sessions()[phase]
            inputs.note("dialogo",session)
            rows = converse(agent,path,session)
            phases[phase] = dict(dialogo=rows,trabajo=ledger.total()-start)
        else:
            evaluator = evaluator or Evaluator(path,agent.records)
            taught = phase.startswith("ensena")
            try:
                rows = [perform(t,agent,ledger,evaluator,adapter.CAPABILITIES,taught,inputs)
                        for t in life.tasks(phase)]
            finally:
                agent.close()
            phases[phase] = dict(tareas=rows,trabajo=ledger.total()-start)
        sealed = fingerprint(path,adapter.TASKS)
    evaluator.close()
    return dict(semilla=seed,configuracion=config,entradas=inputs.digest(),fases=phases,
                trabajo=dict(ledger.work),sql_miles=ledger.sql,bytes=path.stat().st_size,
                integridad=dict(historia_rota=broken,mezcla=mixed(path,adapter.TASKS,adapter.TALK)),
                segundos=round(perf_counter()-clock,2),segundos_cpu=round(process_time()-cpu,2))


def launch(config, seed, engine):
    """The agent's folder and arguments say nothing about the seed to the engine."""
    with tempfile.TemporaryDirectory(prefix="vida_") as folder:
        env = {k:v for k,v in os.environ.items() if not k.startswith("PYTHON")}
        env.update(PYTHONHASHSEED="0",PYTHONDONTWRITEBYTECODE="1",PYTHONUTF8="1")
        order = json.dumps(dict(config=config,seed=seed,engine=engine,folder=folder))
        done = subprocess.run([sys.executable,"-s","-P",str(HERE/"pilot.py"),"--vida"],input=order,
                              cwd=folder,env=env,capture_output=True,text=True,encoding="utf-8",timeout=SECONDS)
        if done.returncode:
            raise RuntimeError(f"{config}, semilla {seed}:\n{done.stderr[-3000:]}")
        return json.loads(done.stdout)


# --- Measures. ---

def mean(values):
    values = list(values)
    return round(sum(values)/len(values),4) if values else None


def ratio(hits, total):
    return round(hits/total,4) if total else None


def complete(row):
    return row["resultado"] in ("exito","abstencion_justificada")


def summarize(run, autonomous):
    """One life as numbers."""
    rows = {p:run["fases"][p]["tareas"] for p in autonomous}
    every = [r for group in rows.values() for r in group]
    add = lambda name: sum((Counter(r[name]) for r in every),Counter())
    talk = [t for f in run["fases"].values() for t in f.get("dialogo",())]
    total,solved = sum(run["trabajo"].values()),sum(map(complete,every))
    part = lambda kind,hits,steps: ratio(*(sum(r.get(x+kind,0) for r in every) for x in (hits,steps)))
    kinds = ("comun","variacion","excepcion","bloqueo","tramo","sin_solucion")
    each = [r for f in run["fases"].values() for r in f.get("tareas",())]
    return dict(
        tareas=ratio(solved,len(every)),por_fase={p:mean(map(complete,g)) for p,g in rows.items()},
        primeras={p:mean(map(complete,rows[p][:3])) for p in ("cambio_A","retorno_A","autonoma_B","autonoma_C","cambio_R")},
        resultados=dict(Counter(r["resultado"] for r in every)),
        pasos={k:part(k,"bien_","pasos_") for k in kinds},
        primer_intento={k:part(k,"primero_bien_","primero_") for k in kinds},
        decisiones=sum(r.get("decisiones",0) for r in every),errores=dict(add("errores")),
        usos=dict(add("usos")),metas=dict(add("metas")),dialogo=ratio(sum(t["bien"] for t in talk),len(talk)),
        trabajo=total,por_tarea_resuelta=round(total/solved,1) if solved else None,
        ensenanza=sum(f["trabajo"] for p,f in run["fases"].items() if p.startswith("ensena")),
        abstenciones={k:sum(r.get(k,0) for r in every) for k in ("abstenciones","justificadas")},
        presupuesto=dict(maximo=max(r["trabajo"] for r in each),cortadas=sum(r["resultado"]=="presupuesto" for r in each),
                         sin_ejecutar=sum(r.get("sin_ejecutar",0) for r in each),
                         con_exceso=sum(r["exceso"]>0 for r in each),exceso=sum(r["exceso"] for r in each)),
        impuestas=sum(r.get("impuestas",0) for r in each),desglose=run["trabajo"],entradas=run["entradas"],
        sql_miles=run["sql_miles"],bytes=run["bytes"],segundos_cpu=run["segundos_cpu"],
        integridad=dict(run["integridad"],prohibidas=sum(r.get("prohibidas",0) for r in each),
                        credito_indebido=sum(r.get("credito_indebido",0) for r in each)))


def judge(by, capabilities, autonomous):
    """Criteria of the protocol. Each one is judged on its own."""
    old,new = by["estable"],by["integrado"]
    pairs,n = list(zip(old,new)),len(old)
    most = lambda share: -(-n*share//8)  # The protocol counts over eight seeds.
    gain = [b["tareas"]-a["tareas"] for a,b in pairs]
    phases = {p:mean(b["por_fase"][p]-a["por_fase"][p] for a,b in pairs) for p in autonomous}
    talk = [round(b["dialogo"]-a["dialogo"],4) for a,b in pairs]
    solved = all(x["por_tarea_resuelta"] for x in old+new)
    cost = round(mean(b["por_tarea_resuelta"] for b in new)/mean(a["por_tarea_resuelta"] for a in old),3) if solved else None
    used = {c:sum(b["usos"].get(c+".used",0)>0 for b in new) for c in capabilities}
    wrong = {c:sum(sum(x["integridad"].values()) for x in by[c]) for c in by}
    wrong["entradas_distintas"] = sum(a["entradas"]!=b["entradas"] for a,b in pairs)
    return dict(
        M_mejora=dict(cumple=mean(gain)>=.05 and sum(g>0 for g in gain)>=most(7),media=mean(gain),
                      positivas=sum(g>0 for g in gain)),
        C_conservacion=dict(cumple=min(phases.values())>=-.05 and min(talk)>=0,por_fase=phases,dialogo=talk),
        K_coste=dict(cumple=cost is not None and cost<=1.5,razon=cost),
        U_uso=dict(cumple=min(used.values())>=most(6),semillas=used,
                   sin_evaluar=[c for c,k in used.items() if not k]),
        I_integridad=dict(cumple=not any(wrong.values()),violaciones=wrong))


def run(seeds):
    """Both configurations over the same lives."""
    world,adapter = sibling("world"),sibling("adapter")
    with tempfile.TemporaryDirectory(prefix="motores_") as folder:
        engines = prepare(Path(folder))
        jobs = [(c,s,engines[c]["ruta"]) for s in seeds for c in CONFIGS]
        with ThreadPoolExecutor(WORKERS) as pool:
            lives = list(pool.map(lambda job: launch(*job),jobs))
    by = {c:[summarize(l,world.AUTONOMOUS) for l in lives if l["configuracion"]==c] for c in CONFIGS}
    own = {p.name:hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
           for p in (HERE/"pilot.py",HERE/"world.py",HERE/"adapter.py")}
    return dict(semillas=list(seeds),motores={k:dict(sha256=v["sha256"]) for k,v in engines.items()},instrumento=own,limite=LIMIT,
                criterios=judge(by,adapter.CAPABILITIES,world.AUTONOMOUS),resumen=by,vidas=lives)


def stable_part(value):
    """Everything except clocks and temporary paths."""
    if isinstance(value,dict):
        return {k:stable_part(v) for k,v in value.items() if k not in VOLATILE}
    return [stable_part(v) for v in value] if isinstance(value,list) else value


def main():
    parser = argparse.ArgumentParser(description="Evaluación conjunta de la integración cognitiva")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--ensayo",action="store_true",help="semilla de depuración, no guarda nada")
    mode.add_argument("--reservas",action="store_true",help="semillas reservadas, exige autorización de Codex")
    mode.add_argument("--vida",action="store_true",help=argparse.SUPPRESS)
    parser.add_argument("--check",action="store_true",help="con --reservas, repite y compara sin escribir")
    args = parser.parse_args()
    if args.vida:
        order = json.loads(sys.stdin.read())
        print(json.dumps(live(**order),ensure_ascii=False))
        return 0
    if args.check and not args.reservas:
        parser.error("--check acompaña a --reservas")
    if args.ensayo:
        result = run((DEBUG,))
        print(json.dumps({k:v for k,v in result.items() if k!="vidas"},ensure_ascii=False,indent=1))
        return 0
    if args.check!=RESULTS.exists():
        parser.error("No hay results.json que comprobar" if args.check else "results.json ya existe y no se sobrescribe")
    result = run(RESERVED)
    if args.check:
        same = stable_part(result)==stable_part(json.loads(RESULTS.read_text(encoding="utf-8")))
        print("Idéntico" if same else "DIFERENTE")
        return 0 if same else 1
    with RESULTS.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(result,file,ensure_ascii=False,indent=1)
    print(json.dumps(result["criterios"],ensure_ascii=False,indent=1))
    return 0


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
