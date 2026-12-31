"""Does a relation that survives transformations become reusable, revisable and recursive?

Protocol in PROTOCOL.md. Run with:
    py -3.12 experiments/category_constitution/pilot.py --ensayo              debug seed, stores nothing
    py -3.12 experiments/category_constitution/pilot.py --reservas            held-out seeds, creates results.json
    py -3.12 experiments/category_constitution/pilot.py --reservas --check    repeats and compares, stores nothing

Two measurements over the same two engines. `vida` is the published life of experiments/integration
with the observer of experiments/restoration, both unmodified. `sonda` is the directed probe
below. The world of the probe imports no engine, and nothing it knows reaches the agent.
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
DEBUG,RESERVED = 119,tuple(range(200,208))
CONFIGS = ("referencia","actual")
INNER = dict(referencia="referencia",actual="restaurado")  # Names that the borrowed observer expects.


def load_source():
    """A private copy of the published pilot: its own tests may hold another."""
    name = "category_source"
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

SPARE = world.SPARE
FAMILIES = ("nombres","lugares")  # What changes between domains: every name, or only the operations.
HISTORIES = ("relacional","local")  # Only the source domains differ between them.
REGULAR,REVERSED = {True:0,False:1},{True:1,False:0}  # Mark -> which of the two openings returns.
SOURCES,LESSONS,FILLER,CHANGED,BACK = 4,3,4,3,2  # Domains of each segment.
PLACES,TASKS,ASKED = 3,10,16
MOMENTS = ("vacio","medio","constitucion","composicion","interferencia","cambio","retorno")
TYPES = ("estricta","contracaso","identica","excepcion","compuesta","novedad","traslado","sin_marca","lugar")


class Scene(world.Task):
    """One sequence. `given` positions cannot be anticipated, so the world shows them."""

    def __init__(self, ops, actions, traits, regions=None, given=(0,1), kind="relacion"):
        self.ops,self.traits,self.regions,self.given,self.sort = tuple(ops),traits,regions or {},frozenset(given),kind
        super().__init__(tuple(actions),len(ops)+SPARE)

    def view(self):
        past = self.prefix
        signals = dict(self.traits)
        for k in range(1,world.SHOWN+1):
            signals[f"tras{k}={past[-k] if len(past)>=k else ''}"] = True
        return world.View(signals,self.actions,self.regions)

    def correct(self):
        return {self.ops[len(self.prefix)]}

    def _apply(self, action):
        if action!=self.ops[len(self.prefix)]:
            return False,False,1
        self.prefix.append(action)
        if len(self.prefix)==len(self.ops):
            self.result = world.SUCCESS
        return True,True,1


class Place:
    """One domain: its own names for everything except the mark, which nobody points at."""

    def __init__(self, probe, rng, size=5):
        self.probe,self.rng = probe,rng
        self.ops = [probe.label() for _ in range(size)]
        self.noise,self.region = probe.label(),probe.label()
        self.inner = [probe.label(),probe.label()]

    def scene(self, mark, swapped, law=REGULAR, *, rare=False, moved=False, answer=None, unseen=False):
        """Two openings, and then one of them again. `answer` replaces the law in local histories."""
        rng,(a,b,special) = self.rng,self.ops[:3]
        first = (b,a) if swapped else (a,b)
        # An unseen length: the third opening is not one of the two that the law speaks of.
        opening = (*first,self.ops[3]) if unseen else first
        returned = law[mark] if answer is None else answer
        last = special if rare else opening[(0,-1)[returned]] if unseen else first[returned]
        traits,inside = {self.noise:rng.random()<.5},{name:rng.random()<.5 for name in self.inner}
        if mark is not None and not moved:
            traits[self.probe.mark] = mark
        if moved:
            inside[self.probe.mark] = mark
        if rare:
            traits[self.probe.rare] = True
        return Scene((*opening,last),self.shuffled(),traits,{self.region:inside},range(len(opening)))

    def shuffled(self):
        return self.rng.sample(self.ops,len(self.ops))

    def compound(self, first, given=(0,1,2,3,4,6,7)):
        """Three pieces. The second closes unlike the first, and the third like the first."""
        a,b,c,d,e,f = self.ops[:6]
        piece = lambda x,y,kind: (x,y,x if kind else y)
        ops = (*piece(a,b,first),*piece(c,d,not first),*piece(e,f,first))
        return Scene(ops,self.shuffled(),{self.noise:self.rng.random()<.5},given=given,kind="compuesta")


class Probe:
    """Every scene of one seed and history. Each segment has its own source of chance."""

    def __init__(self, seed, history):
        self.seed,self.history = seed,history
        self.names = world.namer(Random(f"constitucion/{seed}/nombres"))
        self.mark,self.rare = self.names(),self.names()
        self.pool = {}
        self.known = None  # The last source domain, which `identica` and `excepcion` visit again.

    def label(self):
        return self.names()

    def chance(self, *part):
        return Random("/".join(map(str,("constitucion",self.seed,*part))))

    def grid(self, rng):
        cells = [(mark,swapped) for mark in (True,False) for swapped in (True,False)]
        rng.shuffle(cells)
        return cells

    def sources(self):
        """Four domains. In `local` each has its own rule by name, and no relation is shared."""
        rng = self.chance("fuentes")
        patterns = [(x,y) for x in (True,False) for y in (True,False)]
        rng.shuffle(patterns)
        for n in range(SOURCES):
            place,answers = Place(self,rng),None
            if self.history=="local":  # With each mark, one order returns the first and the other the second.
                pick = dict(zip((True,False),patterns[n]))
                answers = lambda mark,swapped: int(swapped is not pick[mark])
            scenes = [place.scene(m,s,answer=answers(m,s) if answers else None) for m,s in self.grid(rng)]
            if n==SOURCES-1:
                scenes[2:2] = [place.scene(True,False,rare=True)]
                scenes.append(place.scene(False,True,rare=True))
                self.known = place
                self.seen = next(s for s in scenes if self.rare not in s.traits and s.traits[self.mark])
            yield scenes

    def lessons(self):
        rng = self.chance("composicion")
        for _ in range(LESSONS):
            place = Place(self,rng,8)
            kinds = [True,False]
            rng.shuffle(kinds)
            yield [place.compound(k) for k in kinds]

    def filler(self):
        """Longer than any window, without mark and without returns."""
        rng = self.chance("interferencia")
        for _ in range(FILLER):
            place = Place(self,rng)
            yield [Scene(place.shuffled()[:3],place.shuffled(),{place.noise:rng.random()<.5},given=range(3),kind="relleno")
                   for _ in range(6)]

    def ruled(self, part, count, law):
        rng = self.chance(part)
        for _ in range(count):
            place = Place(self,rng)
            yield [place.scene(m,s,law) for m,s in self.grid(rng)]

    def battery(self, moment, law=REGULAR):
        """Questions on discarded copies: (type, scenes to live before, scene whose last step is asked)."""
        rng = self.chance("bateria",moment)
        fresh = lambda size=5: Place(self,rng,size)
        asked = [("estricta",(),fresh().scene(m,s,law)) for m,s in self.grid(rng)*2]
        for m,s in self.grid(rng):  # Same place and order. Only the mark changes, and with it the answer.
            place = fresh()
            asked.append(("contracaso",(place.scene(m,s,law),),place.scene(not m,s,law)))
        asked += [("compuesta",(),fresh(8).compound(k,range(8))) for k in (True,False,True,False)]
        asked += [("novedad",(),fresh().scene(m,False,law,unseen=True)) for m in (True,False)]
        asked += [("traslado",(),fresh().scene(m,False,law,moved=True)) for m in (True,False)]
        asked.append(("sin_marca",(),fresh().scene(None,False,law,answer=0)))
        if self.known:
            old = self.seen
            asked.append(("identica",(),Scene(old.ops,old.actions,old.traits,old.regions,old.given)))
            asked += [("excepcion",(),self.known.scene(m,s,law,rare=True)) for m,s in ((True,False),(False,True))]
        return asked


class Places:
    """The same scene for several operations. A hidden interior relation decides in all of them.

    Regions and traits keep their names, and operations never do. In `local` each source place
    depends on another trait, so the same amount of experience shares no relation.
    """

    def __init__(self, seed, history):
        self.seed,self.history = seed,history
        self.label = world.namer(Random(f"constitucion/{seed}/lugares/nombres"))
        self.noise = self.label()
        self.names = {self.label():tuple(self.label() for _ in range(3)) for _ in range(2)}
        traits = [(r,t) for r,inside in self.names.items() for t in inside]
        rng = self.chance("ley")
        self.main = rng.choice(traits)
        self.second = rng.choice([x for x in traits if x[0]!=self.main[0]])
        self.others = rng.sample([x for x in traits if x not in (self.main,self.second)],PLACES)
        self.last = [self.label() for _ in range(4)]  # The place that changes its relation and recovers it.

    def chance(self, *part):
        return Random("/".join(map(str,("constitucion",self.seed,"lugares",*part))))

    def scene(self, rng, ops, fixed, answer):
        inside = {r:{t:rng.random()<.5 for t in traits} for r,traits in self.names.items()}
        for (region,trait),value in fixed.items():
            inside[region][trait] = value
        opening,yes,no,_ = ops
        return Scene((opening,yes if answer else no),rng.sample(ops,len(ops)),{self.noise:rng.random()<.5},inside,(0,),"lugar")

    def simple(self, rng, ops, trait, count):
        values = [bool(i%2) for i in range(count)]
        rng.shuffle(values)
        return [self.scene(rng,ops,{trait:v},v) for v in values]

    def joint(self, rng, ops, cells):
        return [self.scene(rng,ops,{self.main:a,self.second:b},a and b) for a,b in rng.sample(cells,len(cells))]

    def segments(self):
        """(name, domains to live, questions on discarded copies). Questions have unseen contents."""
        fresh = lambda: [self.label() for _ in range(4)]
        about = lambda name,trait: [("lugar",(),s) for s in self.simple(self.chance("bateria",name),self.last,trait,ASKED)]
        rng = self.chance("fuentes")
        used = [self.main]*PLACES if self.history=="relacional" else self.others
        yield "fuentes",[self.simple(rng,fresh(),t,TASKS) for t in used],()
        first = self.simple(self.chance("destino"),self.last,self.main,TASKS)
        yield "destino_5",[first[:TASKS//2]],about("destino_5",self.main)
        yield "destino_10",[first[TASKS//2:]],about("destino_10",self.main)
        rng,rest = self.chance("recursion"),[(True,False),(False,True),(False,False)]
        places = [fresh(),fresh()]
        yield ("recursion",[self.joint(rng,ops,[(True,True)]*6+rest*2) for ops in places],
               [("lugar",(),s) for s in self.joint(self.chance("bateria","recursion"),places[-1],[(True,True)]*9+rest*3)])
        yield "cambio",[self.simple(self.chance("cambio"),self.last,self.second,TASKS)],about("cambio",self.second)
        yield "retorno",[self.simple(self.chance("retorno"),self.last,self.main,TASKS)],about("retorno",self.main)


# --- One probe, in its own process. ---

def resolve(name, case, relations):
    """Value of a name used by the engine, read from the world. None if this case does not have it."""
    kind,_,rest = name.partition(".")
    if kind=="s":
        return case["rasgos"].get(rest)
    if kind=="d":
        region,_,trait = rest.partition(".")
        return case["regiones"].get(region,{}).get(trait)
    if kind=="r":
        region,_,ref = rest.partition("#")
        return None if region not in case["refs"] else str(case["refs"][region])==ref
    if kind=="p":
        back,_,op = rest.partition("=")
        past = case["prefijo"]
        return (past[-int(back)] if len(past)>=int(back) else "")==op
    if kind=="c" and (inner := relations.get(int(rest.lstrip("#")))):
        return truth(inner["content"],case,relations)
    return None


def truth(content, case, relations):
    """All the conditions hold, one has another value, or something named is missing."""
    found = [None if (v := resolve(k,case,relations)) is None else v is wanted for k,wanted in content.items()]
    return None if None in found else all(found)


def audited(item, case, relations):
    """Faults of one declared application, judged with the case itself. Empty if it can be rebuilt."""
    own,faults = relations.get(item["id"]),[]
    if own is None:
        return ["sin_referencia"]
    residue = {tuple(x) for x in item["residue"]}
    if truth(own["content"],case,relations) is not item["value"]:
        faults.append("valor")
    if (item["state"]=="recognized")!=(not residue):
        faults.append("estado")
    if any(resolve(k,case,relations) is not v for k,v in residue):
        faults.append("residuo_ajeno")
    border = own["border"]
    seen = {tuple(x) for x in (border.items() if isinstance(border,dict) else border or ())}|set(own["content"].items())
    present = {(f"d.{r}.{t}",v) for r,inside in case["regiones"].items() for t,v in inside.items()}
    if not present<=seen|residue:  # What the relation and its residue do not explain is lost.
        faults.append("caso_incompleto")
    return faults


class Runner:
    """Lives scenes with one agent. Judges with the truth, and tells the agent only its outcomes."""

    def __init__(self, adapter, ledger, path, inputs):
        self.adapter,self.ledger,self.path,self.inputs = adapter,ledger,path,inputs
        self.broken,self.events,self.applied = Counter(),{},[]
        self.stage,self.declares,self.kept = "",False,{}

    def trace(self, agent, scene, view, choice, free, hit):
        """What the engine declares, against the case. Reading is not charged to the agent."""
        joint = choice["integration"]
        if "constituted" not in joint:
            return
        self.declares = True
        told = joint["constituted"]
        if not free or not (told["visible"] or told["unresolved"]):
            return
        sql = self.ledger.sql
        relations = {r["id"]:r for r in agent.regulation.inspect()["integration"]["constituted"]}
        self.ledger.sql = sql
        case = dict(rasgos=view.signals,regiones=view.regions,refs=joint["refs"],prefijo=scene.prefix)
        self.applied.append(dict(
            etapa=self.stage,tipo=scene.sort,acierto=hit,sin_resolver=len(told["unresolved"]),
            visibles=dict(Counter(x["state"] for x in told["visible"])),
            usadas=[dict(nivel=x["level"],estado=x["state"],residuo=len(x["residue"]),via=x["via"],
                         anticipa=x["anticipated"],contenido=(relations.get(x["id"]) or {}).get("content")) for x in told["used"]],
            fallos=[f for x in told["visible"] for f in audited(x,case,relations)]))

    def step(self, agent, scene, spent):
        """One decision. None if it was not executed."""
        view = scene.view()
        only = next(iter(scene.correct())) if len(scene.prefix) in scene.given else None
        choice = agent.decide(view,only)
        stopped = "presupuesto" if self.ledger.total()-spent>source.LIMIT else "abstencion" if (
            only is None and agent.abstains(choice)) else None
        if choice["action"] not in ((only,) if only else view.actions):
            self.broken["prohibidas"] += 1
            stopped = "prohibida"
        return view,choice,stopped

    def live(self, agent, scene, ask=False):
        """A whole scene, or until its last step if it is only asked. Returns its free first attempts."""
        spent,firsts,fresh,row = self.ledger.total(),[],True,Counter()
        self.inputs.note("tareas",source.shown(scene.view()),sorted(scene.given))
        agent.begin()
        while not scene.result:
            at,right = len(scene.prefix),scene.correct()
            view,choice,stopped = self.step(agent,scene,spent)
            hit = not stopped and choice["action"] in right
            free = at not in scene.given
            self.trace(agent,scene,view,choice,free,hit)
            if free and fresh:
                firsts.append(hit)
            if ask and at==len(scene.ops)-1:
                agent.withdraw(choice)
                return dict(acierto=hit,parada=stopped,confianza=max(agent.predicted(choice).values()),accion=choice["action"],
                            correcta=min(right),trabajo=self.ledger.total()-spent,etapa=self.stage)
            if stopped:
                agent.withdraw(choice)
                scene.result = stopped
                break
            outcome = scene.act(choice["action"])
            agent.observe(choice,outcome)
            for x in choice["integration"].get("constitution",()):
                self.events.setdefault(self.stage,Counter())[x["event"]] += 1
            row["errores"] += free and not hit
            fresh = outcome.accepted
        agent.finish(scene.result==world.SUCCESS)
        return dict(primeros=firsts,completa=scene.result==world.SUCCESS,errores=row["errores"],
                    trabajo=self.ledger.total()-spent)

    def segment(self, domains):
        """Domains in order, over the persistent record."""
        agent = self.adapter.Integrated(self.path)
        try:
            rows = [[self.live(agent,scene) for scene in scenes] for scenes in domains]
            told = agent.regulation.inspect()["integration"].get("constituted",())
            self.kept[self.stage] = [{k:r[k] for k in ("id","level","content","hits","misses","exceptions","latent")} for r in told]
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

    def live(name, domains):
        runner.stage = name
        segments.setdefault(name,[]).extend(spend("curso",lambda: runner.segment(domains)))

    def ask(moment, questions):
        runner.stage = f"preguntas/{moment}"
        before = path.read_bytes() if path.exists() else b""
        asked[moment] = spend("preguntas",lambda: runner.ask(questions,order["folder"]))
        runner.broken["curso_alterado"] += before!=(path.read_bytes() if path.exists() else b"")

    if order["familia"]=="lugares":
        places = Places(order["seed"],order["historia"])
        for name,domains,questions in places.segments():
            live(name,domains)
            ask(name,questions)
        told = dict(principal="d.{}.{}".format(*places.main),segunda="d.{}.{}".format(*places.second))
    else:
        probe,told = Probe(order["seed"],order["historia"]),{}
        ask("vacio",probe.battery("vacio"))
        domains = list(probe.sources())
        known,probe.known = probe.known,None  # Until it has been lived, nobody can recognize it.
        live("fuentes",domains[:SOURCES//2])
        ask("medio",probe.battery("medio"))
        live("fuentes",domains[SOURCES//2:])
        probe.known = known
        ask("constitucion",probe.battery("constitucion"))
        live("composicion",probe.lessons())
        ask("composicion",probe.battery("composicion"))
        if order["historia"]=="relacional":
            live("interferencia",probe.filler())
            ask("interferencia",probe.battery("interferencia"))
            live("cambio",probe.ruled("cambio",CHANGED,REVERSED))
            ask("cambio",probe.battery("cambio",REVERSED))
            live("retorno",probe.ruled("retorno",BACK,REGULAR))
            ask("retorno",probe.battery("retorno"))
    db = sqlite3.connect(path)
    try:
        rows = {t:db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in source.tables(db) if not t.startswith("sqlite_")}
    finally:
        db.close()
    return dict(semilla=order["seed"],configuracion=order["config"],familia=order["familia"],historia=order["historia"],entradas=inputs.digest()["tareas"],
                ley=told,segmentos=segments,preguntas=asked,declara=runner.declares,
                sucesos={k:dict(v) for k,v in runner.events.items()},aplicaciones=runner.applied,relaciones=runner.kept,coste=dict(cost),filas=rows,bytes=path.stat().st_size,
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

def summarize_probe(run):
    """Rates by moment and type, and the path by domain."""
    rates = {}
    for moment,rows in run["preguntas"].items():
        rates[moment] = {t:mean(r["acierto"] for r in rows if r["tipo"]==t) for t in TYPES
                         if any(r["tipo"]==t for r in rows)}
    firsts = {name:[ratio(sum(sum(s["primeros"]) for s in d),sum(len(s["primeros"]) for s in d)) for d in domains]
              for name,domains in run["segmentos"].items()}
    sure = {t:mean(r["confianza"] for rows in run["preguntas"].values() for r in rows if r["tipo"]==t)
            for t in TYPES if any(r["tipo"]==t for rows in run["preguntas"].values() for r in rows)}
    every = [s for domains in run["segmentos"].values() for d in domains for s in d]
    applied = run["aplicaciones"]
    used = [dict(u,acierto=a["acierto"],etapa=a["etapa"]) for a in applied for u in a["usadas"]]
    return dict(aciertos=rates,recorrido=firsts,confianza=sure,
                errores=sum(s["errores"] for s in every),completas=ratio(sum(s["completa"] for s in every),len(every)),
                coste=run["coste"],bytes=run["bytes"],filas=run["filas"],violaciones=run["violaciones"],entradas=run["entradas"],
                traza=dict(declara=run["declara"],sucesos=run["sucesos"],
                           visibles=dict(sum((Counter(a["visibles"]) for a in applied),Counter())),
                           sin_resolver=sum(a["sin_resolver"] for a in applied),usos=len(used),
                           por_estado={s:dict(usos=len(x),aciertos=sum(u["acierto"] for u in x),
                                              residuo_medio=mean(u["residuo"] for u in x))
                                       for s in ("recognized","approximated") if (x := [u for u in used if u["estado"]==s])},
                           por_nivel=dict(Counter(str(u["nivel"]) for u in used)),
                           por_etapa=dict(Counter(u["etapa"] for u in used)),
                           fallos=dict(Counter(f for a in applied for f in a["fallos"])),
                           # Those whose content is exactly the trait that decided. The engine is not told.
                           relaciones={k:dict(total=len(rows),fieles=sum(set(r["content"])=={run["ley"].get("principal")} for r in rows),
                                              latentes=sum(r["latent"] for r in rows),niveles=max((r["level"] for r in rows),default=0))
                                       for k,rows in run["relaciones"].items()}))


def judge_probe(runs):
    """Each criterion on its own. `runs[family][config][history]` holds one summary per seed."""
    everything,runs = runs,runs["nombres"]

    def column(config, history, moment, kind):
        return [r["aciertos"][moment][kind] for r in runs[config][history]]

    def gap(one, other, floor):
        return borrowed.margin([a-b for a,b in zip(one,other)],floor)

    def level(values, floor):
        return dict(cumple=mean(values)>=floor,media=mean(values),minimo=floor,por_semilla=values)

    def every(**parts):
        return dict(cumple=all(p["cumple"] for p in parts.values()),**parts)
    new,old = partial(column,"actual","relacional"),partial(column,"referencia","relacional")
    local = partial(column,"actual","local")
    at,strict = "constitucion","estricta"
    drop = mean(a-b for a,b in zip(new("interferencia",strict),new(at,strict)))
    same = {t:mean(a-b for a,b in zip(new(at,t),old(at,t))) for t in ("identica","excepcion")}
    each = [r for f in FAMILIES for c in CONFIGS for h in HISTORIES for r in everything[f][c][h]]
    differ = sum(a["entradas"]!=b["entradas"] for f in FAMILIES for h in HISTORIES
                 for a,b in zip(everything[f]["referencia"][h],everything[f]["actual"][h]))
    broken = sum(sum(r["violaciones"].values()) for r in each)
    places,most = everything["lugares"],-(-len(everything["lugares"]["actual"]["relacional"])*6//8)
    now = places["actual"]["relacional"]
    stretch = lambda config,history,*names: [mean(r["aciertos"][n]["lugar"] for n in names) for r in places[config][history]]
    mine = partial(stretch,"actual","relacional")
    declared = [r["traza"] for r in each if r["traza"]["declara"]]
    seeds = lambda test: (lambda n: dict(cumple=n>=most,semillas=n,minimo=most))(sum(map(test,now)))
    lead = lambda floor,*names: dict(
        frente_a_local=gap(mine(*names),stretch("actual","local",*names),floor),
        frente_a_referencia=gap(mine(*names),stretch("referencia","relacional",*names),floor))
    kept = {n:mean(a-b for a,b in zip(mine(n),stretch("referencia","relacional",n))) for n in ("cambio","retorno")}
    return dict(
        S1_constitucion=every(nivel=level(new(at,strict),.75),antes_despues=gap(new(at,strict),new("vacio",strict),.25),
                              frente_a_local=gap(new(at,strict),local(at,strict),.25)),
        S2_transferencia=gap(new(at,strict),old(at,strict),.20),
        S3_contracaso=every(nivel=level(new(at,"contracaso"),.75),
                            frente_a_referencia=gap(new(at,"contracaso"),old(at,"contracaso"),.15)),
        S4_permanencia=every(nivel=level(new("interferencia",strict),.75),perdida=dict(cumple=drop>=-.10,media=drop,margen=-.10),
                             frente_a_referencia=gap(new("interferencia",strict),old("interferencia",strict),.20)),
        S5_revision=every(cambio=level(new("cambio",strict),.60),retorno=level(new("retorno",strict),.60)),
        S6_residuo=every(identica=level(new(at,"identica"),.75),excepcion=level(new(at,"excepcion"),.75),
                         frente_a_referencia=dict(cumple=min(same.values())>=-.05,margen=-.05,**same)),
        S7_recursion=every(nivel=level(new("composicion","compuesta"),.75),
                           frente_a_local=gap(new("composicion","compuesta"),local("composicion","compuesta"),.25),
                           frente_a_referencia=gap(new("composicion","compuesta"),old("composicion","compuesta"),.20)),
        L1_formacion=seeds(lambda r: r["traza"]["relaciones"].get("fuentes",{}).get("fieles",0)>0),
        L2_ahorro=every(**lead(.10,"destino_5","destino_10")),
        L3_recursion=every(uso_de_nivel_superior=seeds(lambda r: any(int(k)>1 for k in r["traza"]["por_nivel"])),
                           **lead(.05,"recursion")),
        L4_revision=dict(cumple=min(kept.values())>=-.05 and any(r["traza"]["sucesos"].get("cambio",{}).get(e) for r in now
                                                               for e in ("refuted","latent")),margen=-.05,**kept),
        L5_residuo=dict(cumple=bool(declared) and sum(sum(t["visibles"].values()) for t in declared)>0 and
                        not any(t["fallos"] for t in declared),observable=bool(declared),
                        visibles=dict(sum((Counter(t["visibles"]) for t in declared),Counter())),
                        fallos=dict(sum((Counter(t["fallos"]) for t in declared),Counter()))),
        S8_integridad=dict(cumple=not (differ or broken),entradas_distintas=differ,violaciones=broken))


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
                **{f"category_constitution/{n}":borrowed.normal_hash(HERE/n) for n in ("pilot.py","PROTOCOL.md")})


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
        jobs += [(launch_probe,c,s,f,h,path[c]) for s in seeds for f in FAMILIES for h in HISTORIES for c in CONFIGS]
        with ThreadPoolExecutor(source.WORKERS) as pool:
            done = list(pool.map(lambda job: job[0](*job[1:]),jobs))
    lives,probes = done[:len(seeds)*len(CONFIGS)],done[len(seeds)*len(CONFIGS):]
    by = {c:[borrowed.summarize(l,world.AUTONOMOUS) for l in lives if l["configuracion"]==c] for c in CONFIGS}
    seen = {f:{c:{h:[summarize_probe(p) for p in probes if (p["familia"],p["configuracion"],p["historia"])==(f,c,h)]
                  for h in HISTORIES} for c in CONFIGS} for f in FAMILIES}
    return json.loads(json.dumps(dict(
        semillas=list(seeds),motores={c:{k:v for k,v in e.items() if k!="ruta"} for c,e in engines.items()},
        instrumento=own,limite=source.LIMIT,alcance=scoped,
        criterios=dict(sonda=judge_probe(seen),vida=judge_life(by,scoped,adapter.CAPABILITIES,world.AUTONOMOUS)),
        rutas_pareadas=paired_routes(lives),resumen=dict(sonda=seen,vida=by),sondas=probes,vidas=lives)))


def main():
    parser = argparse.ArgumentParser(description="Constitución categórica, evaluación pareada")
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
