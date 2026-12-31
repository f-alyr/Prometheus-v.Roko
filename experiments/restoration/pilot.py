"""Does the restored integrated engine recover what the diagnosis found lost, at a fair cost?

Protocol in PROTOCOL.md. Run with:
    py -3.12 experiments/restoration/pilot.py --ensayo              debug seed, stores nothing
    py -3.12 experiments/restoration/pilot.py --reservas            held-out seeds, creates results.json
    py -3.12 experiments/restoration/pilot.py --reservas --check    repeats and compares, stores nothing

World, adapter and controller are those of experiments/integration, unmodified. Both engines
use the same `Integrated` adapter. Every life runs in its own process, watched from outside.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
from math import comb
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent/"integration"
RESULTS = HERE/"results.json"
REFERENCE = "0339d467bf35b5255c22c58424a8a2f73b014c4c"
DEBUG,RESERVED = 109,tuple(range(180,188))
CONFIGS = ("referencia","restaurado")
WINDOW = 64  # Rows per context and family that the reference engine keeps.
BOUNDED = ("m13_object","m13_task")  # Also windowed, besides every table with a family.
BACK = ("retorno_A","retencion_A")
ROUTES = ("autonoma_R","cambio_R")
FIXED = ("comun","variacion","excepcion","bloqueo")  # Steps whose number is set by the world.
SLEEP = {"associative.py":("sleep","needs_sleep","_consolidate"),
         "regulator.py":("_consolidate","after_lesson","require_model"),"cycle.py":("start","reply")}


def load_source():
    """A private copy of the published controller: other tests may hold their own."""
    name = "restoration_source"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,SOURCE/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


source = load_source()


# --- Engines and what they are allowed to change. Nothing is imported. ---

def prepare(folder):
    """The published `prepare`, with another commit as its archived engine."""
    source.STABLE = REFERENCE  # Only in this private copy.
    engines = source.prepare(folder)
    return dict(referencia=dict(engines["estable"],commit=REFERENCE),restaurado=engines["integrado"])


def numeric(node):
    """The numbers of a constant, or None if it holds anything else."""
    try:
        value = ast.literal_eval(node)
    except ValueError:
        return ast.unparse(node) if not any(isinstance(n,ast.Constant) and isinstance(n.value,str) or
                                            isinstance(n,(ast.Call,ast.Dict)) for n in ast.walk(node)) else None
    parts = value if isinstance(value,(tuple,list)) else (value,)
    return value if parts and all(type(x) in (int,float) for x in parts) else None


def constants(folder):
    """Module-level numbers of an engine, by file and name."""
    found = {}
    for path in sorted(folder.rglob("*.py")):
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if not isinstance(node,ast.Assign):
                continue
            for target in node.targets:
                names,values = [target],[node.value]
                if isinstance(target,ast.Tuple) and isinstance(node.value,ast.Tuple):
                    names,values = target.elts,node.value.elts
                for name,value in zip(names,values):
                    if isinstance(name,ast.Name) and name.id.isupper() and (n := numeric(value)) is not None:
                        found[f"{path.relative_to(folder).as_posix()}:{name.id}"] = n
    return found


def sleeping(folder):
    """The code of sleep, without comments or layout."""
    return {f"{file}:{node.name}":ast.dump(node) for file,names in SLEEP.items()
            for node in ast.walk(ast.parse((folder/file).read_text(encoding="utf-8")))
            if isinstance(node,ast.FunctionDef) and node.name in names}


def scope(engines):
    """What differs between both engines, read from their sources."""
    old,new = (Path(engines[c]["ruta"])/"micro_cognitive_engine" for c in CONFIGS)
    files = [{p.relative_to(f).as_posix():p.read_bytes().replace(b"\r\n",b"\n") for p in f.rglob("*.py")} for f in (old,new)]
    differ = lambda a,b: sorted(k for k in a.keys()|b.keys() if a.get(k)!=b.get(k))
    one,other,asleep = constants(old),constants(new),(sleeping(old),sleeping(new))
    return dict(archivos=differ(*files),sueno=differ(*asleep),
                constantes_cambiadas={k:[v,other.get(k)] for k,v in one.items() if other.get(k)!=v},
                constantes_nuevas={k:v for k,v in other.items() if k not in one})


# --- Observer of one life, in its own process. ---

class Watch:
    """Judges each decision with the truth of the world. It returns nothing to the agent."""

    def __init__(self, path):
        self.path,self.rows,self.sizes = path,[],{}
        self.phase = self.task = self.row = None
        self.number,self.taught,self.tried = -1,False,()

    def begin_phase(self, phase):
        self.phase,self.number = phase,-1
        self.measure()

    def begin_task(self, task, taught):
        self.task,self.taught,self.row = task,taught,None
        self.number += 1

    def decided(self, choice):
        if self.taught:
            return
        task,joint,action = self.task,choice["integration"],choice["action"]
        right,vetoed,place = task.correct(),joint["vetoed"],(self.phase,self.number,len(task.prefix))
        fresh = self.row is None or self.row["lugar"]!=place
        self.tried = () if fresh else (*self.tried,self.row["accion"])
        self.row = dict(lugar=place,tipo=task.kind(),clave=json.dumps(task.key()),primero=fresh,accion=action,
                        valida=action in right,ejecutada=False,abstiene=bool(joint["abstain"]),
                        repetida=action in self.tried,veto_erroneo=right<=vetoed.keys(),
                        motivos=sorted({vetoed[a] for a in right if a in vetoed}),
                        vetos=len(vetoed),vetos_acertados=len(vetoed.keys()-right),nodo=getattr(task,"at",None))
        self.rows.append(self.row)

    def observed(self):
        if not self.taught:
            self.row["ejecutada"] = True

    def measure(self):
        """Most rows that each table has held for one context and family between phases."""
        if not self.path.exists():
            return
        db = sqlite3.connect(self.path.as_uri()+"?mode=ro",uri=True)
        try:
            for table in source.tables(db,"ctx"):
                keys = "ctx,family" if table in source.tables(db,"family") else "ctx"
                most = db.execute(f"SELECT COALESCE(max(n),0) FROM (SELECT count(*) n FROM {table} GROUP BY {keys})").fetchone()[0]
                self.sizes[table] = max(most,self.sizes.get(table,0))
            self.windowed = {*source.tables(db,"ctx","family"),*(t for t in BOUNDED if t in self.sizes)}
        finally:
            db.close()

    def dump(self):
        """Identity of everything stored at the end of the life."""
        db = sqlite3.connect(self.path.as_uri()+"?mode=ro",uri=True)
        try:
            return hashlib.sha256("\n".join(db.iterdump()).encode()).hexdigest()
        finally:
            db.close()


def offered(life, phases):
    """Every step of each solution of the procedures, whoever solves them: (phase, kind, condition)."""
    steps = []
    for phase in phases:
        if phase in ROUTES:
            continue
        for task in life.tasks(phase):
            while not task.result:
                steps.append((phase,task.kind(),json.dumps(task.key())))
                task.act(min(task.correct()))
    return steps


def report(watch, steps):
    """Only counts leave the process, plus the few places where a right action was vetoed."""
    rows,first = watch.rows,[r for r in watch.rows if r["primero"]]
    hit = lambda r: r["valida"] and r["ejecutada"]
    attempts = {}
    for phase in dict.fromkeys(r["lugar"][0] for r in rows):
        here = [r for r in first if r["lugar"][0]==phase]
        attempts[phase] = {}
        for kind in sorted({r["tipo"] for r in here}|{k for p,k,_ in steps if p==phase}):
            mine = [r for r in here if r["tipo"]==kind]
            attempts[phase][kind] = dict(ofrecidos=sum((p,k)==(phase,kind) for p,k,_ in steps) if kind in FIXED else len(mine),
                                         alcanzados=len(mine),aciertos=sum(map(hit,mine)))
    again = {}
    for phase in BACK:
        met = {}
        for r in first:
            if r["lugar"][0]==phase:
                met.setdefault(r["clave"],hit(r))
        asked = {c for p,_,c in steps if p==phase}
        if not met.keys()<=asked:
            raise RuntimeError("Condición alcanzada sin ofrecerse")
        again[phase] = dict(condiciones=len(asked),alcanzadas=len(met),aciertos=sum(met.values()))
    wrong = [r for r in rows if r["veto_erroneo"]]
    places = {}
    for r in wrong:
        place = places.setdefault(r["lugar"],dict(lugar=list(r["lugar"]),tipo=r["tipo"],motivos=r["motivos"],decisiones=0))
        place["decisiones"] += 1
    done = [r for r in rows if r["ejecutada"]]
    return dict(
        primer_intento=attempts,reencuentro=again,
        vetos=dict(llegadas=len(first),llegadas_erroneas=len(places),decisiones_erroneas=len(wrong),
                   al_llegar=sum(r["primero"] for r in wrong),por_tipo=dict(Counter(p["tipo"] for p in places.values())),
                   por_motivo=dict(Counter("+".join(p["motivos"]) for p in places.values())),
                   emitidos=sum(r["vetos"] for r in rows),acertados=sum(r["vetos_acertados"] for r in rows),
                   lugares=list(places.values())),
        ejecucion=dict(decisiones=len(rows),ejecutadas=len(done),errores=sum(not r["valida"] for r in done),
                       repetidas=sum(r["repetida"] for r in done),abstenciones=sum(r["abstiene"] for r in rows)),
        rutas={"|".join(map(str,(*r["lugar"],r["nodo"]))):hit(r) for r in first if r["lugar"][0] in ROUTES},
        filas=dict(watch.sizes),con_ventana=sorted(watch.windowed),base_sha256=watch.dump())


def recount(life, seen):
    """The observer must agree with what the published controller counted by itself."""
    for phase,data in life["fases"].items():
        total = sum((Counter({k:v for k,v in r.items() if type(v) is int}) for r in data.get("tareas",())),Counter())
        for kind,mine in seen["primer_intento"].get(phase,{}).items():
            if mine["aciertos"]!=total[f"primero_bien_{kind}"] or not (
                    0<=mine["alcanzados"]-total[f"primero_{kind}"]<=total["abstenciones"]+total["sin_ejecutar"]):
                raise RuntimeError(f"Recuento distinto en {phase}, {kind}")
    rows = [r for f in life["fases"].values() for r in f.get("tareas",())]
    if seen["ejecucion"]["ejecutadas"]!=sum(r.get("decisiones",0) for r in rows):
        raise RuntimeError("Decisiones sin observar")


def observe_life(order):
    """`live`, unmodified, with observers around it. They only exist in this process."""
    world,adapter = source.sibling("world"),source.sibling("adapter")
    watch = Watch(Path(order["folder"])/"vida.sqlite")
    steps = offered(world.Life(order["seed"]),world.AUTONOMOUS)  # A separate copy of the world.
    agent,perform,tasks = adapter.Integrated,source.perform,world.Life.tasks
    decide,observe = agent.decide,agent.observe
    adapter.AGENTS.update(dict.fromkeys(CONFIGS,agent))

    def phased(life, phase):
        watch.begin_phase(phase)
        return tasks(life,phase)

    def performed(task, this, ledger, evaluator, capabilities, taught, inputs):
        watch.begin_task(task,taught)
        return perform(task,this,ledger,evaluator,capabilities,taught,inputs)

    def decided(this, view, only=None):
        choice = decide(this,view,only)
        watch.decided(choice)
        return choice

    def observed(this, choice, outcome):
        watch.observed()
        return observe(this,choice,outcome)
    source.perform,world.Life.tasks,agent.decide,agent.observe = performed,phased,decided,observed
    life = source.live(**order)
    watch.measure()
    seen = report(watch,steps)
    recount(life,seen)
    return dict(life,observado=seen)


def launch(config, seed, engine):
    """As the published `launch`, with this file as the child."""
    with tempfile.TemporaryDirectory(prefix="vida_") as folder:
        env = {k:v for k,v in os.environ.items() if not k.startswith("PYTHON")}
        env.update(PYTHONHASHSEED="0",PYTHONDONTWRITEBYTECODE="1",PYTHONUTF8="1")
        order = json.dumps(dict(config=config,seed=seed,engine=engine,folder=folder))
        done = subprocess.run([sys.executable,"-s","-P",str(HERE/"pilot.py"),"--vida"],input=order,cwd=folder,
                              env=env,capture_output=True,text=True,encoding="utf-8",timeout=source.SECONDS)
        if done.returncode:
            raise RuntimeError(f"{config}, semilla {seed}:\n{done.stderr[-3000:]}")
        return json.loads(done.stdout)


# --- Measures and criteria. ---

def pooled(life, kinds, phases=None):
    """First attempts of some kinds, over the steps that the world offered."""
    cells = [c for p,group in life["observado"]["primer_intento"].items() if phases is None or p in phases
             for k,c in group.items() if k in kinds]
    count = {k:sum(c[k] for c in cells) for k in ("ofrecidos","alcanzados","aciertos")}
    return dict(count,tasa=source.ratio(count["aciertos"],count["ofrecidos"]))


def summarize(life, autonomous):
    """The published summary, and what the observer adds."""
    seen,base = life["observado"],source.summarize(life,autonomous)
    veto,again = seen["vetos"],seen["reencuentro"]
    return dict(
        base,primer_intento={k:pooled(life,(k,)) for k in (*FIXED,"tramo","sin_solucion")},
        reencuentro={p:dict(c,tasa=source.ratio(c["aciertos"],c["condiciones"])) for p,c in again.items()},
        transferencia={p:dict(tareas=base["por_fase"][p],primeras=base["primeras"][p],primer_intento=pooled(life,FIXED,(p,))["tasa"])
                       for p in ("autonoma_B","autonoma_C")},
        vetos=dict({k:v for k,v in veto.items() if k!="lugares"},tasa=source.ratio(veto["llegadas_erroneas"],veto["llegadas"])),
        ejecucion=seen["ejecucion"],trabajo_rutas=sum(life["fases"][p]["trabajo"] for p in ROUTES),
        filas=seen["filas"],excedidas=[t for t in seen["con_ventana"] if seen["filas"][t]>WINDOW])


def signs(values):
    """One-sided sign test. Ties say nothing, so they are left out."""
    ups,n = sum(v>0 for v in values),sum(v!=0 for v in values)
    return round(sum(comb(n,k) for k in range(ups,n+1))/2**n,4)


def margin(values, floor):
    """A mean difference that is large enough and points the same way in most seeds."""
    values = [round(v,4) for v in values]
    mean,p = source.mean(values),signs(values)
    return dict(cumple=mean>=floor and p<=.05,media=mean,margen=floor,p=p,por_semilla=values)


def quotient(old, new):
    return round(sum(new)/sum(old),3) if sum(old) else None


def shrink(old, new, ceiling, rates=None):
    """A total that falls enough, in most seeds. `rates` replaces the values in the sign test."""
    ratio,(one,other) = quotient(old,new),rates or (old,new)
    p = signs([a-b for a,b in zip(one,other)])
    return dict(cumple=ratio is not None and ratio<=ceiling and p<=.05,razon=ratio,margen=ceiling,p=p,
                referencia=old,restaurado=new)


def judge(by, scoped, capabilities, autonomous):
    """Criteria of the protocol. Each one is judged on its own, and none names a cause."""
    old,new = (by[c] for c in CONFIGS)
    column = lambda get: ([get(x) for x in old],[get(x) for x in new])
    gain = lambda get: [b-a for a,b in zip(*column(get))]
    first = lambda kind: gain(lambda x: x["primer_intento"][kind]["tasa"])
    most = -(-len(old)*6//8)
    phases = {p:source.mean(gain(lambda x: x["por_fase"][p])) for p in autonomous}
    whole,talk = source.mean(gain(lambda x: x["tareas"])),[round(v,4) for v in gain(lambda x: x["dialogo"])]
    moved = {p:{k:source.mean(gain(lambda x: x["transferencia"][p][k])) for k in ("tareas","primer_intento")}
             for p in ("autonoma_B","autonoma_C")}
    # Both lives have the same tasks, so the share solved stands for their number.
    each = lambda name: [quotient([a[name]/a["tareas"]],[b[name]/b["tareas"]]) if a["tareas"] and b["tareas"] else None
                         for a,b in zip(old,new)]
    cost = {k:source.mean(v) if None not in v else None for k,v in
            dict(trabajo=each("trabajo"),sql=each("sql_miles")).items()}
    cost["bytes"] = quotient(*column(lambda x: x["bytes"]))
    used = {c:sum(b["usos"].get(c+".used",0)>0 for b in new) for c in capabilities}
    goals = sum(b["metas"].get("reevaluada.held",0)>0 and b["metas"].get("con_peso",0)>0 for b in new)
    wrong = {c:sum(sum(x["integridad"].values()) for x in by[c]) for c in CONFIGS}
    wrong["entradas_distintas"] = sum(a["entradas"]!=b["entradas"] for a,b in zip(old,new))
    over = sorted({t for x in old+new for t in x["excedidas"]})
    retained = margin(gain(lambda x: x["por_fase"]["retencion_A"]),.15)
    again = margin(gain(lambda x: x["reencuentro"]["retencion_A"]["tasa"]),.10)
    limits = dict(trabajo=1.10,sql=1.25,bytes=1.25)
    return dict(
        R_retencion=dict(cumple=retained["cumple"] and again["cumple"],tareas=retained,reencuentro=again),
        V_variacion=margin(first("variacion"),.05),E_excepcion=margin(first("excepcion"),.10),
        W_vetos=shrink(*column(lambda x: x["vetos"]["llegadas_erroneas"]),.5,column(lambda x: x["vetos"]["tasa"])),
        T_rutas_aciertos=margin(first("tramo"),.03),
        Q_rutas_coste=shrink(*column(lambda x: x["trabajo_rutas"]),.9),
        C_conservacion=dict(cumple=whole>=0 and min(phases.values())>=-.05 and min(talk)>=0,tareas=whole,
                            por_fase=phases,dialogo=talk),
        X_transferencia=dict(cumple=min(v for d in moved.values() for v in d.values())>=-.05,**moved),
        K_coste=dict(cumple=all(cost[k] is not None and cost[k]<=limits[k] for k in limits),razones=cost,margenes=limits),
        U_capacidades=dict(cumple=min(used.values())>=most and goals>=most,semillas=used,metas_con_peso=goals),
        I_integridad=dict(cumple=not any(wrong.values()),violaciones=wrong),
        A_alcance=dict(cumple=not (over or scoped["constantes_cambiadas"] or scoped["sueno"]),ventanas_excedidas=over,
                       constantes=scoped["constantes_cambiadas"],sueno=scoped["sueno"]))


def paired_routes(lives):
    """The same position and node in both lives of a seed."""
    say,pairs = {True:"bien",False:"mal",None:"no_alcanzado"},Counter()
    routes = {(l["semilla"],l["configuracion"]):l["observado"]["rutas"] for l in lives}
    for seed in sorted({s for s,_ in routes}):
        one,other = (routes[seed,c] for c in CONFIGS)
        for step in one.keys()|other.keys():
            pairs[f"referencia {say[one.get(step)]}, restaurado {say[other.get(step)]}"] += 1
    return dict(sorted(pairs.items()))


def normal_hash(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def instrument():
    """Identity of all that measures. The borrowed part must be the published one."""
    known = json.loads(source.RESULTS.read_text(encoding="utf-8"))["instrumento"]
    if known!={name:normal_hash(SOURCE/name) for name in known}:
        raise RuntimeError("El instrumento de experiments/integration no es el publicado")
    return dict({f"integration/{k}":v for k,v in known.items()},
                **{f"restoration/{n}":normal_hash(HERE/n) for n in ("pilot.py","PROTOCOL.md")})


def run(seeds):
    """Both engines over the same lives."""
    own,world,adapter = instrument(),source.sibling("world"),source.sibling("adapter")
    with tempfile.TemporaryDirectory(prefix="motores_") as folder:
        engines = prepare(Path(folder))
        scoped = scope(engines)
        jobs = [(c,s,engines[c]["ruta"]) for s in seeds for c in CONFIGS]
        with ThreadPoolExecutor(source.WORKERS) as pool:
            lives = list(pool.map(lambda job: launch(*job),jobs))
    by = {c:[summarize(l,world.AUTONOMOUS) for l in lives if l["configuracion"]==c] for c in CONFIGS}
    return json.loads(json.dumps(dict(
        semillas=list(seeds),motores={c:{k:v for k,v in e.items() if k!="ruta"} for c,e in engines.items()},
        instrumento=own,limite=source.LIMIT,alcance=scoped,criterios=judge(by,scoped,adapter.CAPABILITIES,world.AUTONOMOUS),
        rutas_pareadas=paired_routes(lives),resumen=by,vidas=lives)))


def main():
    parser = argparse.ArgumentParser(description="Restauración de invariantes, evaluación pareada")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--ensayo",action="store_true",help="semilla de depuración, no guarda nada")
    mode.add_argument("--reservas",action="store_true",help="semillas reservadas, exige orden expresa del usuario")
    mode.add_argument("--vida",action="store_true",help=argparse.SUPPRESS)
    parser.add_argument("--check",action="store_true",help="con --reservas, repite y compara sin escribir")
    args = parser.parse_args()
    if args.check and not args.reservas:
        parser.error("--check acompaña a --reservas")
    if args.vida:
        print(json.dumps(observe_life(json.loads(sys.stdin.read())),ensure_ascii=False))
        return 0
    if args.ensayo:
        result = run((DEBUG,))
        print(json.dumps({k:v for k,v in result.items() if k!="vidas"},ensure_ascii=False,indent=1))
        return 0
    if args.check!=RESULTS.exists():
        parser.error("No hay results.json que comprobar" if args.check else "results.json ya existe y no se sobrescribe")
    result = run(RESERVED)
    if args.check:
        same = source.stable_part(result)==source.stable_part(json.loads(RESULTS.read_text(encoding="utf-8")))
        print("Idéntico" if same else "DIFERENTE")
        return 0 if same else 1
    with RESULTS.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(result,file,ensure_ascii=False,indent=1)
    print(json.dumps(result["criterios"],ensure_ascii=False,indent=1))
    return 0


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
