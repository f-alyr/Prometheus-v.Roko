"""Does a relation between observed changes and context survive when every name changes?

Protocol in PROTOCOL.md. Run with:
    py -3.12 experiments/differentiation/pilot.py --ensayo              debug seed, stores nothing
    py -3.12 experiments/differentiation/pilot.py --reservas            held-out seeds, creates results.json
    py -3.12 experiments/differentiation/pilot.py --reservas --check    repeats and compares, stores nothing

Two measurements over the same two engines. `vida` is the published life of experiments/integration
with the observer of experiments/restoration, both unmodified. `sonda` is the directed probe below,
derived from experiments/category_constitution at ab5817e. Its world imports no engine, and nothing
that it knows reaches the agent.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import importlib.util
import json
import os
from pathlib import Path
from random import Random
import shutil
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent/"restoration"
RESULTS = HERE/"results.json"
REFERENCE = "212aeff"
DEBUG,RESERVED = 129,tuple(range(220,228))
CONFIGS = ("referencia","actual")
INNER = dict(referencia="referencia",actual="restaurado")  # Names that the borrowed observer expects.


def load_source():
    """A private copy of the published pilot: its own tests may hold another."""
    name = "differentiation_source"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,SOURCE/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


borrowed = load_source()
source = borrowed.source
world = source.sibling("world")
mean,ratio,WINDOW = source.mean,source.ratio,borrowed.WINDOW


# --- World of the probe. It imports no engine. ---

# What persists when a domain changes: only how the state changed, also a value, or also one name.
FAMILIES = ("cambios","valores","nombres")
MAIN = FAMILIES[0]
# `local` shares no relation among its sources. `permutada` lives the same scenes backwards.
COURSES = ((MAIN,"relacional"),(MAIN,"local"),(MAIN,"permutada"),("valores","relacional"),("nombres","relacional"))
REGULAR,REVERSED = {True:True,False:False},{True:False,False:True}  # Context -> does the pointed opening return?
SOURCES,CHAINS,LESSONS,FILLER,CHANGED,BACK = 6,3,3,4,3,2  # Domains of each segment.
RELATED = ("estricta","renombrada","contexto","transformacion","variacion","desconocida")
KNOWN = ("identica","excepcion")
TYPES = (*RELATED,*KNOWN,"encadenada","compuesta")
ASKED = dict(vacio=("estricta","encadenada","compuesta"),medio=("estricta",),constitucion=(*RELATED,*KNOWN),
             encadenamiento=("estricta","encadenada"),composicion=("estricta","compuesta",*KNOWN),
             interferencia=("estricta","contexto","transformacion",*KNOWN),
             cambio=("estricta","contexto","transformacion"),retorno=("estricta",*KNOWN))
BITS = (True,False)
GRID = tuple((m,s) for m in BITS for s in BITS)
CHAIN = (*GRID,GRID[0],GRID[0])  # The cell that decides, as often as the other three together.


class Scene(world.Task):
    """One sequence with the state observed before each step, and after the last one.

    `given` positions cannot be anticipated, so the world shows them.
    """

    def __init__(self, ops, actions, states, given, kind):
        if len(states)!=len(ops)+1:
            raise ValueError("Falta algún estado")
        self.ops,self.states,self.given,self.sort = tuple(ops),states,frozenset(given),kind
        super().__init__(tuple(actions),len(ops)+world.SPARE)

    def view(self):
        signals,regions = self.states[len(self.prefix)]
        return world.View(dict(signals),self.actions,{r:dict(inside) for r,inside in regions.items()})

    def correct(self):
        return {self.ops[len(self.prefix)]}

    def _apply(self, action):
        if action!=self.ops[len(self.prefix)]:
            return False,False,1
        self.prefix.append(action)
        if len(self.prefix)==len(self.ops):
            self.result = world.SUCCESS
        return True,True,1

    def content(self):
        return [self.ops,self.actions,self.states,sorted(self.given)]

    def renamed(self, rng, label, keep=()):
        """The same scene under a bijection of all its names, listed in another order."""
        names = {}

        def new(name):
            return name if name in keep else names.setdefault(name,label())

        def shuffled(items):
            items = list(items)
            rng.shuffle(items)
            return items
        renew = lambda traits: {new(k):v for k,v in shuffled(traits.items())}
        actions = [new(a) for a in self.actions]
        states = [(renew(signals),{new(r):renew(inside) for r,inside in regions.items()}) for signals,regions in self.states]
        return Scene([new(o) for o in self.ops],shuffled(actions),states,self.given,self.sort)


class Place:
    """One domain with its own names. Two bits decide each scene.

    `m` is the context. `s` says whether the pointed opening came first.
      cambios  Pointed: the only opening after which one visible trait changed. Context: another
               one stays (True), or changes after both. Only the state between them tells.
      valores  The same pointed opening. Context: the value of the visible trait that stays.
      nombres  Pointed: the first one. Context: a mark that keeps its name in every domain.
    """

    def __init__(self, probe, rng, size=5, inner=2):
        self.probe,self.rng,self.changes = probe,rng,probe.family!="nombres"
        self.ops = [probe.label() for _ in range(size)]
        self.moving,self.still,self.extra,self.region = (probe.label() for _ in range(4))
        self.inner = [probe.label() for _ in range(inner)]

    def draw(self):
        """All that is irrelevant in one scene. Two scenes with the same draw are minimal pairs."""
        rng = self.rng
        return dict(direction=rng.random()<.5,swapped=rng.random()<.5,other=rng.random()<.5,
                    inside={k:rng.random()<.5 for k in self.inner},actions=rng.sample(self.ops,len(self.ops)))

    def scene(self, m, s, law=REGULAR, *, parts=None, returns=None, rare=False, varied=False, silent=None, chained=False):
        """Two openings, and then one of them again.

        `returns` replaces the law in local histories. `varied` shows two traits as context. In a
        `silent` scene no opening is pointed at: the trait never changes, or changes after both.
        `chained` adds a step: the first opening if it was pointed at and has just returned, else the second.
        """
        parts,family = parts or self.draw(),self.probe.family
        (a,b,special),x,y = self.ops[:3],parts["direction"],parts["other"]
        pair = (b,a) if (parts["swapped"] if self.changes else s) else (a,b)
        pointed = (0 if s else 1) if self.changes else 0
        moves = [i==pointed for i in range(2)] if silent is None else [silent=="ambas"]*2
        ops = [*pair,special if rare else pair[pointed if (law[m] if returns is None else returns) else 1-pointed]]
        # Backwards from the last state, which minimal pairs share.
        shown = [x ^ moves[0] ^ moves[1],x ^ moves[1],x,x] if self.changes else [x]*4
        states = []
        for at,value in enumerate(shown):
            signals = {self.moving:value}
            if family==MAIN:
                signals |= {k:y ^ (at==1 and not m) for k in (self.still,self.extra)[:1+varied]}
            elif family=="valores":
                signals[self.still] = m
            elif silent is None:
                signals[self.probe.mark] = m
            if rare:
                signals[self.probe.rare] = True
            states.append((signals,{self.region:parts["inside"]}))
        if chained:
            ops.append(pair[0 if m and s else 1])
            states.append(states[-1])
        return Scene(ops,parts["actions"],states,(0,1),"encadenada" if chained else "relacion")

    def compound(self, kind, orders, given=(0,1,2,3,4,6,7)):
        """Three pieces. Each one closes with its pointed opening or with the other, unlike the one before.

        Nothing stays still here, neither trait nor region: it is not one of the contexts of the
        law. Where the pointed opening came varies, so repeating a position is not enough.
        """
        x = self.rng.random()<.5
        ops,values = [],[x]
        for n,first in enumerate(orders):
            pair = self.rng.sample(self.ops[2*n:2*n+2],2)
            pointed = 0 if first else 1
            for i in range(2):
                x ^= i==pointed
                values.append(x)
            values.append(x)
            ops += [*pair,pair[pointed if kind ^ (n==1) else 1-pointed]]
        return Scene(ops,self.rng.sample(self.ops,len(self.ops)),[({self.moving:v},{}) for v in values],given,"compuesta")


class Probe:
    """Every scene of one seed, family and history. Each segment has its own source of chance."""

    def __init__(self, seed, family, history):
        self.seed,self.family,self.history = seed,family,history
        self.names = world.namer(self.chance("nombres"))
        self.mark,self.rare = self.names(),self.names()
        self.known = None  # The domain with exceptions, which `identica` and `excepcion` visit again.

    def label(self):
        return self.names()

    def chance(self, *part):
        """The history is left out on purpose: histories only differ in what they declare."""
        return Random("/".join(map(str,("diferenciacion",self.seed,self.family,*part))))

    def grid(self, rng, cells=GRID):
        return rng.sample(cells,len(cells))

    def rules(self, rng):
        """Regular rules, one per local domain. Each comes with its opposite, so nothing is shared."""
        law = tuple(m for m,_ in GRID)
        tables = [t for n in range(8) if (t := (True,*(bool(n>>i&1) for i in range(3))))!=law]
        rules = [r for t in rng.sample(tables,SOURCES//2) for r in (t,tuple(not v for v in t))]
        return [dict(zip(GRID,r)) for r in rng.sample(rules,len(rules))]

    def sources(self):
        rng = self.chance("fuentes")
        rules,domains = self.rules(self.chance("reglas")),[]
        for n in range(SOURCES):
            place = Place(self,rng)
            scenes = [place.scene(m,s,returns=rules[n][m,s] if self.history=="local" else None) for m,s in self.grid(rng)]
            if n==SOURCES-1:
                odd = [place.scene(m,s,rare=True) for m,s in ((True,False),(False,True))]
                self.known,self.lived = place,(scenes[1],odd[1])
                scenes = [*scenes[:2],odd[0],*scenes[2:],odd[1]]
            domains.append(scenes)
        return [d[::-1] for d in domains[::-1]] if self.history=="permutada" else domains

    def chains(self):
        rng = self.chance("encadenamiento")
        for _ in range(CHAINS):
            place = Place(self,rng)
            yield [place.scene(m,s,chained=True) for m,s in self.grid(rng,CHAIN)]

    def lessons(self):
        rng = self.chance("composicion")
        for n in range(LESSONS):
            place = Place(self,rng,8)
            yield [place.compound(k,(rng.random()<.5,rng.random()<.5,k ^ bool(n%2))) for k in rng.sample(BITS,2)]

    def filler(self):
        """Longer than any window. Nothing changes and nothing returns."""
        rng = self.chance("interferencia")
        for _ in range(FILLER):
            place = Place(self,rng)
            yield [Scene(rng.sample(place.ops,3),rng.sample(place.ops,5),[({place.moving:x},{place.region:place.draw()["inside"]})]*4,
                         range(3),"relleno") for x in BITS*3]

    def ruled(self, part, count, law):
        rng = self.chance(part)
        for _ in range(count):
            place = Place(self,rng)
            yield [place.scene(m,s,law) for m,s in self.grid(rng)]

    def battery(self, moment, law=REGULAR):
        """Questions on discarded copies: (type, scenes to live before, scene whose last step is asked)."""
        rng = self.chance("bateria",moment)
        fresh = partial(Place,self,rng)
        strict = [fresh().scene(m,s,law) for m,s in self.grid(rng)*2]
        asked = [("estricta",(),q) for q in strict]
        asked += [("renombrada",(),q.renamed(rng,self.label,(self.mark,))) for q in strict]
        for kind,other in (("contexto",lambda m,s: (not m,s)),("transformacion",lambda m,s: (m,not s))):
            for cell in self.grid(rng):  # Minimal pairs: one bit changes, and with it the answer.
                place = fresh()
                build = partial(place.scene,law=law,parts=place.draw())
                asked.append((kind,(build(*cell),),build(*other(*cell))))
        asked += [("variacion",(),fresh(7,3).scene(m,s,law,varied=True)) for m,s in self.grid(rng)]
        asked += [("desconocida",(),fresh().scene(m,True,law,silent=kind)) for m in BITS for kind in ("ninguna","ambas")]
        if self.known:
            asked += [("identica",(),Scene(q.ops,q.actions,q.states,q.given,q.sort)) for q in self.lived]
            asked += [("excepcion",(),self.known.scene(m,s,law,rare=True)) for m,s in ((True,True),(False,False))]
        if self.family==MAIN:
            for m,s in self.grid(rng,CHAIN):  # Only the last step is asked, so the closing is shown.
                scene = fresh().scene(m,s,law,chained=True)
                asked.append(("encadenada",(),Scene(scene.ops,scene.actions,scene.states,range(3),scene.sort)))
            asked += [("compuesta",(),fresh(8).compound(kind,(one,rng.random()<.5,three),range(8)))
                      for kind in BITS for one in BITS for three in BITS]
        return [q for q in asked if q[0] in ASKED[moment]]

    def segments(self):
        """(name, domains to live, moment, questions). Nothing here is told to the agent."""
        yield None,(),"vacio",self.battery("vacio")
        domains = self.sources()
        known,self.known = self.known,None  # Until it has been lived, nobody can recognize it.
        half = SOURCES//2
        yield "fuentes",domains[:half],"medio",self.battery("medio")
        self.known = known
        yield "fuentes",domains[half:],"constitucion",self.battery("constitucion")
        if self.family!=MAIN or self.history=="permutada":
            return
        yield "encadenamiento",list(self.chains()),"encadenamiento",self.battery("encadenamiento")
        yield "composicion",list(self.lessons()),"composicion",self.battery("composicion")
        if self.history=="local":
            return
        yield "interferencia",list(self.filler()),"interferencia",self.battery("interferencia")
        yield "cambio",list(self.ruled("cambio",CHANGED,REVERSED)),"cambio",self.battery("cambio",REVERSED)
        yield "retorno",list(self.ruled("retorno",BACK,REGULAR)),"retorno",self.battery("retorno")


def role(prefix, action):
    """Where an action was in the sequence, without its name. The evaluator compares twins with it."""
    return [i for i,op in enumerate(prefix) if op==action]


# --- One probe, in its own process. ---

def course(values):
    """Is it as before? Is that answer as the one before it? And so on, from what the world showed."""
    marks = ""
    while len(values)>1:
        values = [a==b for a,b in zip(values,values[1:])]
        marks += "=" if values[-1] else "!"
    return marks


def audited(differences, states):
    """Faults of the declared differences, judged with the states that were really shown."""
    levels,faults = {int(k):set(v) for k,v in differences["levels"].items()},[]
    if not levels:
        return ["sin_diferencias"] if len(states)>1 else []
    flat = [{**{f"s.{k}":v for k,v in signals.items()},**{f"d.{r}.{k}":v for r,inside in regions.items() for k,v in inside.items()}}
            for signals,regions in states]
    for depth in range(1,max(levels)+1):
        window = flat[-depth-1:]
        # Not being shown is not a value: "?" follows whether the name was there.
        told = {name:course([s[name] for s in window]) if all(name in s for s in window) else "?"+course([name in s for s in window])
                for name in set().union(*window)}
        if levels.get(depth,set())!=set(told.values()):
            faults.append("nivel")
    if differences["names"]!=told:  # The names, which the levels leave out, must rebuild the case.
        faults.append("residuo")
    return faults


def declared(choice):
    """What the engine says about the relation of each action with a role, or None if it says nothing.

    `usada` asks for a share in the reading of the chosen action. It is not a cause.
    """
    joint = choice["integration"]
    if "differences" not in joint:
        return None
    found = {}
    for action,x in joint["relations"].items():
        if x:
            weighs = any(a["source"]=="procedure" and a["share"]>0 for a in joint["readings"][action]["attention"])
            # A condition on the nameless region speaks of relations met in the step before.
            upper = any(k.startswith(("d..","r.#")) for k in x["conditions"] or ())
            found[action] = dict(papel=x["role"],estado=x["state"],nivel=2 if upper else 1,residuo=len(x["residue"]),
                                 habla=bool(x["reading"]),usada=action==choice["action"] and bool(x["reading"]) and weighs)
    return found


class Runner:
    """Lives scenes with one agent. Judges with the truth, and tells the agent only its outcomes."""

    def __init__(self, adapter, ledger, path, inputs):
        self.adapter,self.ledger,self.path,self.inputs = adapter,ledger,path,inputs
        self.broken,self.faults,self.used,self.kept = Counter(),Counter(),[],{}
        self.stage,self.declares = "",False

    def step(self, agent, scene, spent):
        """One decision, and why it was not executed, if it was not."""
        view = scene.view()
        only = scene.ops[len(scene.prefix)] if len(scene.prefix) in scene.given else None
        choice = agent.decide(view,only)
        stopped = "presupuesto" if self.ledger.total()-spent>source.LIMIT else "abstencion" if (
            only is None and agent.abstains(choice)) else None
        if choice["action"] not in ((only,) if only else view.actions):
            self.broken["prohibidas"] += 1
            stopped = "prohibida"
        return choice,only is None,stopped

    def live(self, agent, scene, ask=False):
        """A whole scene, or until its last step if it is only asked."""
        spent,firsts,fresh,errors = self.ledger.total(),[],True,0
        self.inputs.note("tareas",scene.content(),ask)
        agent.begin()
        while not scene.result:
            at = len(scene.prefix)
            choice,free,stopped = self.step(agent,scene,spent)
            action,told = choice["action"],declared(choice)
            hit = not stopped and action==scene.ops[at]
            if told is not None:
                self.declares = True
                self.faults.update(audited(choice["integration"]["differences"],scene.states[:at+1]))
            if free and told:
                self.used += [dict(u,etapa=self.stage,tipo=scene.sort,acierto=hit) for u in told.values() if u["usada"]]
            if free and fresh:
                firsts.append(hit)
            if ask and at==len(scene.ops)-1:
                agent.withdraw(choice)
                sure = sorted(agent.predicted(choice).values(),reverse=True)
                return dict(acierto=hit,parada=stopped,confianza=sure[0],ventaja=round(sure[0]-(sure[1] if sure[1:] else 0),4),
                            papel=role(scene.prefix,action),accion=action,correcta=scene.ops[at],
                            trabajo=self.ledger.total()-spent,relaciones=list((told or {}).values()))
            if stopped:
                agent.withdraw(choice)
                scene.result = stopped
                break
            outcome = scene.act(action)
            agent.observe(choice,outcome)
            errors += free and not hit
            fresh = outcome.accepted
        agent.finish(scene.result==world.SUCCESS)
        return dict(primeros=firsts,completa=scene.result==world.SUCCESS,errores=errors,trabajo=self.ledger.total()-spent)

    def segment(self, domains):
        """Domains in order, over the persistent record."""
        agent = self.adapter.Integrated(self.path)
        try:
            rows = [[self.live(agent,scene) for scene in scenes] for scenes in domains]
            kept = agent.regulation.inspect()["integration"].get("relations",()) if self.declares else ()
            self.kept[self.stage] = [{k:r[k] for k in ("id","action","conditions","hits","misses")} for r in kept]
            return rows
        finally:
            agent.close()

    def ask(self, questions, folder):
        """Each question on its own copy, so that no answer teaches another."""
        rows = []
        for n,(kind,before,scene) in enumerate(questions):
            copy = Path(folder)/f"copia_{n}.sqlite"
            if self.path.exists():
                shutil.copyfile(self.path,copy)
            agent = self.adapter.Integrated(copy)
            try:
                for lived in before:
                    self.live(agent,lived)
                rows.append(dict(self.live(agent,scene,ask=True),tipo=kind))
            finally:
                agent.close()
            copy.unlink(missing_ok=True)
        return rows


def observe_probe(order):
    """A whole probe. Only this process imports an engine."""
    sys.path.insert(0,order["engine"])
    import micro_cognitive_engine
    if Path(micro_cognitive_engine.__file__).resolve().parent!=(Path(order["engine"])/"micro_cognitive_engine").resolve():
        raise RuntimeError("Se importó otro motor")
    adapter = source.sibling("adapter")
    ledger,inputs = adapter.Ledger(),source.Inputs()
    ledger.install()
    path = Path(order["folder"])/"sonda.sqlite"
    runner = Runner(adapter,ledger,path,inputs)
    segments,asked,cost = {},{},Counter()

    def spend(name, call):
        work,sql = ledger.total(),ledger.sql
        value = call()
        cost[f"{name}.trabajo"] += ledger.total()-work
        cost[f"{name}.sql_miles"] += ledger.sql-sql
        return value

    for name,domains,moment,questions in Probe(order["seed"],order["familia"],order["historia"]).segments():
        if name:
            runner.stage = name
            segments.setdefault(name,[]).extend(spend("curso",lambda: runner.segment(domains)))
        runner.stage = f"preguntas/{moment}"
        before = path.read_bytes() if path.exists() else b""
        asked[moment] = spend("preguntas",lambda: runner.ask(questions,order["folder"]))
        runner.broken["curso_alterado"] += before!=(path.read_bytes() if path.exists() else b"")
    db = sqlite3.connect(path)
    try:
        rows = {t:db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in source.tables(db) if not t.startswith("sqlite_")}
    finally:
        db.close()
    return dict(semilla=order["seed"],configuracion=order["config"],familia=order["familia"],historia=order["historia"],
                entradas=inputs.digest()["tareas"],segmentos=segments,preguntas=asked,declara=runner.declares,usos=runner.used,
                fallos_traza=dict(runner.faults),relaciones=runner.kept,coste=dict(cost),filas=rows,bytes=path.stat().st_size,
                violaciones={k:v for k,v in runner.broken.items() if v})


def launch_probe(config, seed, family, history, engine):
    """The folder and the arguments say nothing about the seed to the engine."""
    with tempfile.TemporaryDirectory(prefix="sonda_") as folder:
        env = {k:v for k,v in os.environ.items() if not k.startswith("PYTHON")}
        env.update(PYTHONHASHSEED="0",PYTHONDONTWRITEBYTECODE="1",PYTHONUTF8="1")
        order = json.dumps(dict(config=config,seed=seed,familia=family,historia=history,engine=engine,folder=folder))
        done = subprocess.run([sys.executable,"-s","-P",str(HERE/"pilot.py"),"--sonda"],input=order,cwd=folder,
                              env=env,capture_output=True,text=True,encoding="utf-8",timeout=source.SECONDS)
        if done.returncode:
            raise RuntimeError(f"Sonda {config}, {family}, {history}, semilla {seed}:\n{done.stderr[-3000:]}")
        return json.loads(done.stdout)


def launch_life(config, seed, engine):
    """The published life. Its observer only knows its own two names."""
    return dict(borrowed.launch(INNER[config],seed,engine),configuracion=config)


# --- Measures of the probe. ---

def by_type(rows, field):
    return {t:mean(r[field] for r in rows if r["tipo"]==t) for t in TYPES if any(r["tipo"]==t for r in rows)}


def equivalence(rows):
    """Share of twins where the chosen action had the same place in the sequence."""
    one,other = ([r["papel"] for r in rows if r["tipo"]==t] for t in ("estricta","renombrada"))
    return mean(a==b for a,b in zip(one,other,strict=True))


def summarize_probe(run):
    """Rates by moment and type, the path by domain, and what the engine declares."""
    asked,every = run["preguntas"],[s for domains in run["segmentos"].values() for d in domains for s in d]
    tell = lambda field: {m:by_type(rows,field) for m,rows in asked.items()}
    return dict(aciertos=tell("acierto"),confianza=tell("confianza"),ventaja=tell("ventaja"),trabajo=tell("trabajo"),
                equivalencia=equivalence(asked["constitucion"]),
                recorrido={name:[mean(h for s in d for h in s["primeros"]) for d in domains] for name,domains in run["segmentos"].items()},
                errores=sum(s["errores"] for s in every),completas=mean(s["completa"] for s in every),
                coste=run["coste"],bytes=run["bytes"],filas=run["filas"],violaciones=run["violaciones"],entradas=run["entradas"],
                traza=dict(declara=run["declara"],fallos=run["fallos_traza"],usos=len(run["usos"]),
                           por_etapa_tipo_nivel=dict(Counter(f"{u['etapa']}|{u['tipo']}|{u['nivel']}" for u in run["usos"])),
                           por_estado={s:dict(usos=len(x),aciertos=sum(u["acierto"] for u in x)) for s in sorted({u["estado"] for u in run["usos"]})
                                       if (x := [u for u in run["usos"] if u["estado"]==s])},
                           # State of every action that has a role, chosen or not.
                           estados={f"{m}|{t}":dict(Counter(u["estado"] for r in rows if r["tipo"]==t for u in r["relaciones"]))
                                    for m,rows in asked.items() for t in TYPES if any(r["tipo"]==t and r["relaciones"] for r in rows)},
                           relaciones={k:dict(total=len(v),con_diferencias=sum(any(n.startswith(("d.","r.")) for n in r["conditions"]) for r in v),
                                              con_relaciones=sum(any(n.startswith(("d..","r.#")) for n in r["conditions"]) for r in v))
                                       for k,v in run["relaciones"].items()},
                           superior={t:sum(any(u["usada"] and u["nivel"]>1 for u in r["relaciones"]) for rows in asked.values()
                                           for r in rows if r["tipo"]==t) for t in ("encadenada","compuesta")},
                           desconocidas_reconocidas=sum(any(u["estado"]=="recognized" and u["habla"] for u in r["relaciones"])
                                                        for r in asked["constitucion"] if r["tipo"]=="desconocida")))


def judge_probe(runs):
    """Each criterion on its own. `runs[family][history][config]` holds one summary per seed."""
    main = runs[MAIN]

    def column(config, moment, kind, history="relacional", family=MAIN, field="aciertos"):
        return [r[field][moment][kind] for r in runs[family][history][config]]

    def gap(one, other, floor):
        return borrowed.margin([a-b for a,b in zip(one,other,strict=True)],floor)

    def level(values, floor):
        return dict(cumple=mean(values)>=floor,media=mean(values),minimo=floor,por_semilla=values)

    def every(**parts):
        return dict(cumple=all(p["cumple"] for p in parts.values()),**parts)

    def held(moment, kind, floor=-.05):
        drop = mean(a-b for a,b in zip(new(moment,kind),old(moment,kind)))
        return dict(cumple=drop>=floor,media=drop,margen=floor)
    new,old = partial(column,"actual"),partial(column,"referencia")
    at,strict,now = "constitucion","estricta",main["relacional"]["actual"]
    most = -(-len(now)*6//8)
    lead = lambda config: [a-b for a,b in zip(*(column(config,at,k,field="ventaja") for k in (strict,"desconocida")))]
    pairs = [(a,b) for f,h in COURSES for a,b in zip(*(runs[f][h][c] for c in CONFIGS),strict=True)]
    differ = sum(a["entradas"]!=b["entradas"] for a,b in pairs)
    broken = sum(sum(r["violaciones"].values()) for pair in pairs for r in pair)
    spent = {k:borrowed.quotient(*([sum(r["coste"].get(f"{part}.{k}",0) for part in ("curso","preguntas")) for r in side] for side in zip(*pairs)))
             for k in ("trabajo","sql_miles")}
    upper = sum(r["traza"]["superior"]["encadenada"]>0 for r in now)
    declares = [r["traza"] for pair in pairs for r in pair if r["traza"]["declara"]]
    faults = dict(sum((Counter(t["fallos"]) for t in declares),Counter()))
    claimed = sum(r["traza"]["desconocidas_reconocidas"] for r in now)
    counter = lambda kind: every(nivel=level(new(at,kind),.75),frente_a_referencia=gap(new(at,kind),old(at,kind),.25))
    back = new(at,strict,"permutada")
    shift = mean(a-b for a,b in zip(back,new(at,strict)))
    foreign = lambda family,kind,floor: every(
        nivel=level(new(at,kind,family=family),.75),
        frente_a_referencia=gap(new(at,kind,family=family),old(at,kind,family=family),floor))
    return dict(
        D1_constitucion=every(nivel=level(new(at,strict),.75),antes_despues=gap(new(at,strict),new("vacio",strict),.25),
                              frente_a_local=gap(new(at,strict),new(at,strict,"local"),.25)),
        D2_renombrado=every(nivel=level(new(at,"renombrada"),.75),equivalencia=level([r["equivalencia"] for r in now],.90),
                            frente_a_referencia=gap(new(at,"renombrada"),old(at,"renombrada"),.20)),
        D3_transformacion=counter("transformacion"),D4_contexto=counter("contexto"),
        D5_variacion=every(nivel=level(new(at,"variacion"),.60),frente_a_referencia=gap(new(at,"variacion"),old(at,"variacion"),.15)),
        D6_residuo=every(**{k:level(new(at,k),.75) for k in KNOWN},**{f"{k}_frente_a_referencia":held(at,k) for k in KNOWN}),
        D7_desconocimiento=every(ventaja=gap(lead("actual"),[0]*len(now),.10),frente_a_referencia=gap(lead("actual"),lead("referencia"),.10),
                                 no_reconocidas=dict(cumple=not claimed,preguntas=claimed)),
        D8_recursion_proxima=every(
            nivel=level(new("encadenamiento","encadenada"),.75),
            frente_a_local=gap(new("encadenamiento","encadenada"),new("encadenamiento","encadenada","local"),.15),
            frente_a_referencia=gap(new("encadenamiento","encadenada"),old("encadenamiento","encadenada"),.20),
            uso_de_nivel_superior=dict(cumple=upper>=most,semillas=upper,minimo=most)),
        D9_recursion_lejana=every(nivel=level(new("composicion","compuesta"),.75),
                                  frente_a_referencia=gap(new("composicion","compuesta"),old("composicion","compuesta"),.20)),
        D10_permanencia=every(nivel=level(new("interferencia",strict),.75),
                             frente_a_referencia=gap(new("interferencia",strict),old("interferencia",strict),.20)),
        D11_revision=every(cambio=level(new("cambio",strict),.60),retorno=level(new("retorno",strict),.60),
                           cambio_frente_a_referencia=gap(new("cambio",strict),old("cambio",strict),.15),excepcion=held("retorno","excepcion")),
        D12_orden=every(nivel=level(back,.75),diferencia=dict(cumple=abs(shift)<=.10,media=shift,margen=.10)),
        D13_coste=dict(cumple=all(v<=1.25 for v in spent.values()),razones=spent,margen=1.25),
        D14_traza=dict(cumple=bool(declares) and not faults,declara=bool(declares),fallos=faults),
        W1_valores=foreign("valores",strict,.20),W2_valores_contexto=foreign("valores","contexto",.25),
        N1_nombres=foreign("nombres",strict,.20),N2_nombres_contexto=foreign("nombres","contexto",.15),
        D15_integridad=dict(cumple=not (differ or broken),entradas_distintas=differ,violaciones=broken))


# --- Measures of the life. ---

def judge_life(by, scoped, capabilities, autonomous):
    """The published criteria that ask for conservation, plus precision and earlier errors."""
    found = borrowed.judge(dict(referencia=by["referencia"],restaurado=by["actual"]),scoped,capabilities,autonomous)
    text = json.dumps({k:found[k] for k in ("C_conservacion","X_transferencia","K_coste","U_capacidades","I_integridad",
                                            "A_alcance","E_excepcion")})
    found = json.loads(text.replace('"restaurado"','"actual"'))
    old,new = by["referencia"],by["actual"]

    def precision(life):
        cells = life["primer_intento"].values()
        return ratio(sum(c["aciertos"] for c in cells),sum(c["ofrecidos"] for c in cells))
    rates = {c:[precision(x) for x in by[c]] for c in CONFIGS}
    gain = mean(b-a for a,b in zip(*rates.values()))
    vetoes = {c:sum(x["vetos"]["llegadas_erroneas"] for x in by[c]) for c in CONFIGS}
    fresh = {t for x in new for t in x["filas"]}-{t for x in old for t in x["filas"]}
    over = sorted({t for x in new for t in fresh if x["filas"].get(t,0)>WINDOW})
    limits = found["A_alcance"]
    limits.update(cumple=limits["cumple"] and not over,tablas_nuevas=sorted(fresh),nuevas_excedidas=over)
    return dict(
        V1_conservacion=found["C_conservacion"],
        V2_precision=dict(cumple=gain>=-.02,media=gain,margen=-.02,**rates),
        V3_transferencia=found["X_transferencia"],V4_coste=found["K_coste"],
        V5_excepciones=found["E_excepcion"],
        V6_vetos=dict(cumple=vetoes["actual"]<=vetoes["referencia"]+2,**vetoes),
        V7_capacidades=found["U_capacidades"],V8_integridad=found["I_integridad"],V9_alcance=limits)


def paired_routes(lives):
    """The same position and node in both lives of a seed."""
    told = [dict(l,configuracion=INNER[l["configuracion"]]) for l in lives]
    return {k.replace("restaurado","actual"):v for k,v in borrowed.paired_routes(told).items()}


# --- The run. ---

def instrument():
    """Identity of all that measures. The borrowed parts must be the published ones."""
    known = json.loads(borrowed.RESULTS.read_text(encoding="utf-8"))["instrumento"]
    found = borrowed.instrument()
    if found["restoration/pilot.py"]!=known["restoration/pilot.py"]:
        raise RuntimeError("El instrumento de experiments/restoration no es el publicado")
    return dict({k:v for k,v in found.items() if k!="restoration/PROTOCOL.md"},
                **{f"differentiation/{n}":borrowed.normal_hash(HERE/n) for n in ("pilot.py","PROTOCOL.md")})


def prepare(folder):
    """The archived reference and a copy of the current sources."""
    full = subprocess.run(["git","rev-parse",REFERENCE+"^{commit}"],cwd=source.ROOT,check=True,
                          capture_output=True,text=True).stdout.strip()
    borrowed.REFERENCE = full  # Only in this private copy.
    engines = borrowed.prepare(folder)
    return {c:engines[INNER[c]] for c in CONFIGS}


def scope(engines):
    return borrowed.scope({INNER[c]:engines[c] for c in CONFIGS})


def run(seeds):
    """Both engines over the same lives and the same probes."""
    own,adapter = instrument(),source.sibling("adapter")
    with tempfile.TemporaryDirectory(prefix="motores_") as folder:
        engines = prepare(Path(folder))
        scoped = scope(engines)
        path = {c:engines[c]["ruta"] for c in CONFIGS}
        jobs = [(launch_life,c,s,path[c]) for s in seeds for c in CONFIGS]
        jobs += [(launch_probe,c,s,f,h,path[c]) for s in seeds for f,h in COURSES for c in CONFIGS]
        with ThreadPoolExecutor(source.WORKERS) as pool:
            done = list(pool.map(lambda job: job[0](*job[1:]),jobs))
    lives,probes = done[:len(seeds)*len(CONFIGS)],done[len(seeds)*len(CONFIGS):]
    by = {c:[borrowed.summarize(l,world.AUTONOMOUS) for l in lives if l["configuracion"]==c] for c in CONFIGS}
    seen = {f:{h:{c:[summarize_probe(p) for p in probes if (p["familia"],p["historia"],p["configuracion"])==(f,h,c)]
                  for c in CONFIGS} for g,h in COURSES if g==f} for f in FAMILIES}
    return json.loads(json.dumps(dict(
        semillas=list(seeds),motores={c:{k:v for k,v in e.items() if k!="ruta"} for c,e in engines.items()},
        instrumento=own,limite=source.LIMIT,alcance=scoped,
        criterios=dict(sonda=judge_probe(seen),vida=judge_life(by,scoped,adapter.CAPABILITIES,world.AUTONOMOUS)),
        rutas_pareadas=paired_routes(lives),resumen=dict(sonda=seen,vida=by),sondas=probes,vidas=lives)))


def main():
    parser = argparse.ArgumentParser(description="Diferenciación relacional, evaluación pareada")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--ensayo",action="store_true",help="semilla de depuración, no guarda nada")
    mode.add_argument("--reservas",action="store_true",help="semillas reservadas, exige orden expresa del usuario")
    mode.add_argument("--sonda",action="store_true",help=argparse.SUPPRESS)
    parser.add_argument("--check",action="store_true",help="con --reservas, repite y compara sin escribir")
    args = parser.parse_args()
    if args.check and not args.reservas:
        parser.error("--check acompaña a --reservas")
    if args.sonda:
        print(json.dumps(observe_probe(json.loads(sys.stdin.read())),ensure_ascii=False))
        return 0
    if args.ensayo:
        result = run((DEBUG,))
        print(json.dumps({k:v for k,v in result.items() if k not in ("vidas","sondas")},ensure_ascii=False,indent=1))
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
