"""Does relaxing the weight of context, and nothing else, open solutions that wakefulness misses?

Protocol in PROTOCOL.md, clarifications in PRELIMINARY.md. Run with:
    py -3.12 experiments/plasticity/pilot.py --ensayo [--check]     debug seed only
    py -3.12 experiments/plasticity/pilot.py --reservas | --check   held-out seeds
Neither the engine nor the recurrence pilot is modified. Every condition consults the same memory.
"""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, replace
import hashlib
import importlib.util
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent


def _previous():
    """The recurrence pilot under its own name: every file is called pilot.py."""
    name = "recurrence_for_plasticity"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,HERE.parent/"recurrence"/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


rc = _previous()
rp,ip = rc.rp,rc.ip
from micro_cognitive_engine.associative import Meter
from micro_cognitive_engine.metacognition import MEMORY, WORK

SEEDS,DEBUG = tuple(range(120,128)),104
WORKERS,SECONDS = 4,360
REPLICAS,DENSITIES,RELATIONS = 12,(2,8),("afin","neutro","adverso")
LIMITS,MAIN = (4,8,16),8          # Expansions, each with WORK logical units.
LONGEST,DRAWS = 6,8               # Links of a route, random orders per problem.
GRADES,GRADE = (.75,.5,.25,0),.5  # Exponents of the context. The main one was chosen without data.
SUPPORTED,AGAINST = .75,.25
FAIL,VETO = "fallo","VETO"
ENDS = (rc.END,FAIL,VETO)

RELAXED = {f"{c}{g}":(c,g) for c in "CD" for g in GRADES}
CONDITIONS = ("A","B",*RELAXED,"E","F","Cs")
C,D = f"C{GRADE}",f"D{GRADE}"


# --- Worlds: ground truth. The engine only receives signals and the operations that happened. ---

@dataclass(frozen=True)
class Problem:
    """What the evaluator knows. The engine gets `signals` and `goal`, never `kind` or `solvable`."""
    kind: str
    signals: dict
    goal: str
    solvable: bool


class World:
    KINDS = ("suficiente","conocida","sintesis","cambio_con","cambio_sin","sin_solucion")
    PRINCIPAL = KINDS[1:4]

    def __init__(self, seed, relation, density, replica, domain="destino"):
        self.rng = rng = Random(f"plasticidad/{seed}/{relation}/{density}/{replica}/{domain}")
        self.relation = relation
        name = lambda: ip.ref.label(rng)
        self.n = n = {k:name() for k in ("S","d1","d2","p","h","e","q","G","r","K","p1","p2","u","U")}
        far,near = [name() for _ in range(density)],[name() for _ in range(density//2)]
        self.signals = [name() for _ in range(6)]
        order = rng.sample(self.signals,6)
        self.scope,(self.sq,self.sp),self.noise = order[:2],order[2:4],order[4:]
        self.codes = rng.sample([(a,b) for a in (False,True) for b in (False,True)],4)  # The first is c0.
        self.good = {self.sq:rng.random()<.5,self.sp:rng.random()<.5}
        # Laws: which signal each link needs, if any, and which one is forbidden.
        self.laws = {}
        for route in ("S d1 d2","S p h e","h q","S r K","S p1","S p2","u U"):
            route = route.split()
            self.laws.update({(n[a],n[b]):None for a,b in zip(route,route[1:])})
        self.laws.update({(n["S"],x):None for x in far} | {(n["h"],y):None for y in near})
        self.laws.update({(n["q"],n["G"]):self.sq,(n["p1"],n["G"]):self.sp,(n["p2"],n["G"]):VETO})
        self.episodes = []
        self.live([n["S"],n["d1"],n["d2"]],8,scope=0)
        for route in ("S p h e","h q G","S r K","S p1","p1 G","S p2","p2 G","u U"):
            self.live([n[k] for k in route.split()],self.times(True))
        for start,others in (("S",far),("h",near)):
            for x in others:
                self.live([n[start],x],self.times(False))
        self.pairs("q",self.sq)
        self.pairs("p1",self.sp)
        rng.shuffle(self.episodes)
        self.source = {(n["h"],n["q"]),(n["q"],n["G"])}
        self.problems = self.pose()

    def times(self, useful):
        if self.relation=="neutro":
            return self.rng.choice((2,3,4))
        return 4 if useful==(self.relation=="afin") else 2

    def scene(self, scope):
        return {**{s:self.rng.random()<.5 for s in self.signals},**dict(zip(self.scope,self.codes[scope]))}

    def live(self, nodes, times, scope=None):
        """One trajectory, always in the same scope, which is c0 only for the dominant one."""
        scope = self.rng.randrange(1,4) if scope is None else scope
        law = self.laws[nodes[-2],nodes[-1]]
        for _ in range(times):
            signals = self.scene(scope)
            if law in self.good:
                signals[law] = self.good[law]
            self.episodes.append((signals,(*nodes,VETO if law==VETO else rc.END)))

    def pairs(self, node, signal):
        """Four successes and four failures that only differ in the signal that decides."""
        for _ in range(4):
            scene = self.scene(self.rng.randrange(1,4))
            for holds in (True,False):
                self.episodes.append(({**scene,signal:self.good[signal] is holds},
                                      (self.n[node],self.n["G"],rc.END if holds else FAIL)))

    def pose(self):
        n,rng,out = self.n,self.rng,[]
        for kind,goal,q,p in (("suficiente","d2",None,None),("conocida","K",None,None),("sintesis","G",True,False),
                              ("cambio_con","G",False,True),("cambio_sin","G",False,False),("sin_solucion","U",None,None)):
            signals = self.scene(0)
            for signal,holds in ((self.sq,q),(self.sp,p)):
                if holds is not None:
                    signals[signal] = self.good[signal] is holds
            out.append(Problem(kind,signals,n[goal],kind not in ("cambio_sin","sin_solucion")))
        return out

    def twin(self, source):
        """The same life, with or without the trajectory that the synthesis has to borrow."""
        if source:
            return self.episodes,self.problems
        lives = [(s,o) for s,o in self.episodes if not any(x in self.source for x in zip(o,o[1:]))]
        return lives,[replace(p,solvable=p.solvable and p.kind!="sintesis") for p in self.problems]

    def execute(self, route, problem):
        """The environment decides. This result never returns to the engine."""
        holds = lambda law: law is None or law!=VETO and problem.signals[law] is self.good[law]
        links = list(zip(route,route[1:]))
        return bool(links) and route[0]==self.n["S"] and route[-1]==problem.goal and all(
            x in self.laws and holds(self.laws[x]) for x in links)


# --- Experience: the waking arm of the recurrence pilot, as it is. ---

def acquire(mind, episodes):
    """Where an episode starts is given. Everything after it is predicted before being seen."""
    log = mind.log
    for signals,ops in episodes:
        start,right = mind.cost.total()+log.form.cost.total(),True
        log.form.cost["carga"] += len(signals)
        mind.doubt = False
        for i in range(1,len(ops)):
            right &= mind.predict(signals,ops[:i])==ops[i]
            mind.observe(ops[:i],ops[i],log.n+1)
        log.add(signals,ops)
        mind.close(right,mind.cost.total()+log.form.cost.total()-start)


def databases(mind):
    return mind.log.form.engine.db,mind.log.form.table.db,mind.arm.engine.db


def fingerprint(mind):
    """All that was learned: the databases and the state in memory, without counters of work."""
    arm,log,digest = mind.arm,mind.log,hashlib.sha256()
    for db in databases(mind):
        for line in db.iterdump():
            digest.update(line.encode())
    kept = lambda table: sorted((repr(k),repr(sorted(v.items()) if isinstance(v,Counter) else v))
                                for k,v in table.items() if v)
    state = (log.n,kept(log.after),kept(log.usual),kept(mind.strength),kept(mind.active),kept(mind.fails),
             kept(mind.wrong),sorted(mind.dirty),mind.tasks,mind.mean,sorted(arm.out),kept(arm.slot),
             kept(arm.notes),kept(arm.witness),kept(arm.served),arm.hits)
    digest.update(repr(state).encode())
    return digest.hexdigest()


@contextmanager
def imagining(mind):
    """Whatever a question leaves in the workspace is discarded, including its cost."""
    arm = mind.arm
    saved = dict(vars(mind)),dict(vars(arm))
    mind.events,arm.cost,arm.out,arm.known = Counter(),Counter(),set(arm.out),dict(arm.known)
    try:
        yield arm.cost
    finally:
        for thing,state in zip((mind,arm),saved):
            vars(thing).clear()
            vars(thing).update(state)


# --- Consultation. It receives a memory, signals, an origin and a goal. Never a world. ---

@dataclass(frozen=True)
class Look:
    """What one expansion shows: its admissible links as (next, w, p) and what it cost."""
    links: tuple
    vetoed: int
    work: int
    context: int   # Part of `work` spent on p, which some conditions would not need.


def access(w, p, grade):
    """Accessibility, not validity. With 1 only the context counts, with 0 only the strength."""
    return w**(1-grade)*p**grade


def priority(product, links):
    """Geometric mean of the access of a route, so that its length alone is not penalised."""
    return product**(1/links) if links else 1.


class Motor:
    def __init__(self, mind):
        self.mind,self.looks,self.answers = mind,{},{}
        self.rows = {g[1]:[(json.loads(s),op) for s,op,_ in rows[-MEMORY:]]
                     for g,rows in mind.log.after.items() if g[0]==rc.NAMES and rows}
        # Learned from experience. The rule that a veto closes the link is programmed.
        self.closed = {(before(s),g) for g,rows in self.rows.items()
                       for s,op in rows if op==VETO}

    def look(self, signals, route):
        """Read what followed this node. The answer does not depend on the condition or the goal."""
        key = tuple(sorted(signals.items())),route[-3:]
        if key not in self.looks:
            self.looks[key] = self._look(signals,route)
        return self.looks[key]

    def _look(self, signals, route):
        mind,node = self.mind,route[-1]
        rows,group = self.rows.get(node,()),(rc.NAMES,node)
        state,_ = rc.describe(rc.NAMES,signals,route)
        with imagining(mind) as cost:
            out = mind.latent(group,mind.plain(state)) if rows else set()
            view = lambda s: mind.arm.view(s.items(),(),{},out)
            here,past = view(state),[(frozenset(view(s).items()),op) for s,op in rows]
            context = cost.total()
        count,links,work = Counter(op for _,op in rows),[],1+len(rows)
        nexts = sorted(op for op in count if op not in ENDS)
        work += len(nexts)  # Strength and inhibition of each one.
        for op in nexts:
            if (node,op) in self.closed:
                continue
            meter = Meter(WORK)
            p = ip.pertinent(here,[(s,o==op) for s,o in past],meter)["progress"]
            context += meter.used
            links.append((op,ip.smooth(count[op],len(rows)),p))
        return Look(tuple(links),len(nexts)-len(links),work+context,context)

    def supported(self, signals, link):
        """Did this link work when it was travelled, given what is present now?"""
        key = tuple(sorted(signals.items())),link
        if key not in self.answers:
            rows = self.rows.get(link[1],())
            past = [(frozenset((k,v) for k,v in s.items() if k in signals),op not in (FAIL,VETO))
                    for s,op in rows if before(s)==link[0]]
            meter = Meter(WORK)
            value = ip.pertinent(signals,past,meter)["progress"] if past else .5
            verdict = "apoyado" if value>=SUPPORTED else "contraindicado" if value<=AGAINST else "indeterminado"
            self.answers[key] = verdict,1+len(rows)+meter.used
        return self.answers[key]

    def contrast(self, signals, route):
        """Every link needs its own support. Knows nothing about how the route was found."""
        work = 0
        for link in zip(route,route[1:]):
            verdict,used = self.supported(signals,link)
            work += used
            if verdict!="apoyado":
                return False,work
        return True,work

    def wake(self, signals, start, goal, check=True):
        """Condition A: chain the predictions of the waking arm. It is never told the goal."""
        route,contrasted,extra = (start,),0,0
        accepted = None
        with imagining(self.mind) as cost:
            while len(route)<=LONGEST:
                op = self.mind.predict(signals,route)
                extra += 1
                if op is None or op in ENDS or op in route or (route[-1],op) in self.closed:
                    break
                route = *route,op
                if op==goal:
                    ok,work = self.contrast(signals,route) if check else (True,0)
                    contrasted,extra = int(check),extra+work
                    accepted = route if ok else None
                    break
            work = cost.total()+extra
        return dict(ruta=route,acepta=accepted,trabajo=work,generadas=int(route[-1]==goal),contrastadas=contrasted)

    def search(self, signals, start, goal, grade=1, zone=None, rng=None, check=True):
        """The common walk. Only the order depends on the condition. Returns every step taken."""
        most = LIMITS[-1]
        frontier,steps = [(1.,(start,))],[]
        now = dict(exp=0,trabajo=0,contexto=0,contraste=0,enlaces=0,vetados=0,profundidad=0,
                   generadas=0,contrastadas=0,acepta=None)
        while frontier and now["exp"]<most and now["trabajo"]<most*WORK:
            at = rng.randrange(len(frontier)) if rng else min(
                range(len(frontier)),key=lambda i: (-round(priority(frontier[i][0],len(frontier[i][1])-1),12),
                                                    len(frontier[i][1]),frontier[i][1]))
            value,route = frontier.pop(at)
            seen = self.look(signals,route)
            now = dict(now,exp=now["exp"]+1,trabajo=now["trabajo"]+seen.work,contexto=now["contexto"]+seen.context,
                       enlaces=now["enlaces"]+len(seen.links)+seen.vetoed,vetados=now["vetados"]+seen.vetoed)
            here,found = grade if zone is None or route[-1] in zone else 1,None
            for op,w,p in seen.links:
                if op in route or len(route)>LONGEST:
                    continue
                now["profundidad"] = max(now["profundidad"],len(route))
                if op==goal:
                    found = *route,op
                else:
                    frontier.append((value*access(w,p,here),(*route,op)))
            if found:
                now["generadas"] += 1
                if not check:
                    now["acepta"] = found
            steps.append(now)
            if found and check:
                ok,work = self.contrast(signals,found)
                now = dict(now,trabajo=now["trabajo"]+work,contraste=now["contraste"]+work,
                           contrastadas=now["contrastadas"]+1,acepta=found if ok else None)
                steps.append(now)
            if now["acepta"]:
                break
        return steps


def before(state):
    """The operation before the last one, from a state described with names."""
    return next(k for k in state if k.startswith("ante2="))[6:]


IDLE = dict(exp=0,trabajo=0,contexto=0,contraste=0,enlaces=0,vetados=0,profundidad=0,
            generadas=0,contrastadas=0,acepta=None)


def cut(steps, limit):
    """What the same walk had achieved within a smaller budget. An unfinished step gives nothing."""
    inside = [s for s in steps if s["exp"]<=limit and s["trabajo"]<=limit*WORK]
    last = inside[-1] if inside else IDLE
    more = steps[len(inside)] if len(inside)<len(steps) else None
    if more and more["exp"]<=limit:  # It ran out of units in the middle of a step.
        return dict(last,trabajo=limit*WORK,agotado=1)
    return dict(last,agotado=0)


def solve(motor, signals, start, goal, seed):
    """Every condition on one problem. Returns condition -> (work of A, list of walks)."""
    awake = motor.wake(signals,start,goal)
    blind = motor.wake(signals,start,goal,check=False)
    ask = lambda **k: motor.search(signals,start,goal,**k)
    zone,out = set(awake["ruta"]),{"A":(awake,[[]])}
    done = lambda first,walks: (first,[[]] if first["acepta"] else walks())
    out["B"] = done(awake,lambda: [ask()])
    for name,(kind,grade) in RELAXED.items():
        out[name] = done(awake,lambda: [ask(grade=grade,zone=zone if kind=="D" else None)])
    out["E"] = done(awake,lambda: [ask(rng=Random(f"{seed}/{i}")) for i in range(DRAWS)])
    out["F"] = done(blind,lambda: [ask(grade=GRADE,check=False)])
    out["Cs"] = None,[ask(grade=GRADE)]
    return out


# --- One world: live once, consult with every condition, execute apart. ---

def attempt(world, episodes, problems, tags, seed, prior=()):
    clock = perf_counter()
    log = rc.Log(ip.Form("explicita",seed))
    mind = rc.Mind("sin_sueno",log)
    acquire(mind,prior)
    acquire(mind,episodes)
    learning = mind.cost.total()+log.form.cost.total()
    middle,mark,rows = perf_counter(),fingerprint(mind),[]
    motor = Motor(mind)
    for i,problem in enumerate(problems):
        found = solve(motor,problem.signals,world.n["S"],problem.goal,f"{seed}/{dict(tags,previo=False)}/{i}")  # Same draws in both transfers.
        for name,(first,walks) in found.items():
            for limit in LIMITS:
                for steps in walks:
                    rows.append(record(world,problem,name,limit,first,cut(steps,limit),1/len(walks),tags,
                                       learning/len(problems)))
    same = fingerprint(mind)==mark and mind.cost.total()+log.form.cost.total()==learning
    size = sum(rp.pages(db) for db in databases(mind))
    mind.arm.engine.close()
    log.form.engine.close()
    log.form.table.db.close()
    return rows,dict(memoria_igual=same,bytes=size,episodios=len(episodes),
                     adquirir=middle-clock,consultar=perf_counter()-middle)


def record(world, problem, name, limit, first, last, weight, tags, learning):
    """Generated, contrasted and executed are counted apart. Only the last one tells the truth."""
    first = first or dict(acepta=None,trabajo=0,generadas=0,contrastadas=0)
    route = first["acepta"] or last["acepta"]
    valid = bool(route) and world.execute(route,problem)
    veto = bool(route) and any(world.laws.get(x)==VETO for x in zip(route,route[1:]))
    return dict(tags,tipo=problem.kind,condicion=name,limite=limit,peso=weight,resuelto=valid,
                acepta=bool(route),falsa=bool(route) and not valid,veto=veto,
                abstencion=None if problem.solvable else not route,ruta=route if valid else None,
                generadas=first["generadas"]+last["generadas"],contrastadas=first["contrastadas"]+last["contrastadas"],
                ejecutadas=bool(route),vigilia=first["trabajo"],adquisicion=learning,
                **{k:last[k] for k in ("exp","trabajo","contexto","contraste","enlaces","vetados","profundidad","agotado")})


# --- Measures. ---

def average(rows, key):
    rows = [r for r in rows if r[key] is not None]
    weight = sum(r["peso"] for r in rows)
    return round(sum(r["peso"]*r[key] for r in rows)/weight,4) if weight else None


COUNTS = ("generadas","contrastadas","ejecutadas","exp","enlaces","vetados","profundidad","agotado",
          "vigilia","trabajo","contexto","contraste","adquisicion")


def summary(rows, full=True):
    main = [r for r in rows if r["tipo"] in World.PRINCIPAL]
    total = lambda key: sum(r["peso"]*r[key] for r in rows)
    solved = total("resuelto")
    out = dict(principal=average(main,"resuelto"),falsas=average(rows,"falsa"),
               validez=average([r for r in rows if r["acepta"]],"resuelto"),trabajo=average(rows,"trabajo"),
               tipos={k:average([r for r in rows if r["tipo"]==k],"resuelto") for k in World.KINDS[:4]})
    if not full:
        return out
    walk = total("vigilia")+total("trabajo")
    routes = {(r["mundo"],r["ruta"]) for r in rows if r["ruta"]}
    return dict(out,abstenciones=average(rows,"abstencion"),rutas_con_veto=total("veto"),
                rutas_validas_distintas=round(len(routes)/len({r["mundo"] for r in rows}),4),
                consulta_por_resuelto=round(walk/solved,1) if solved else None,
                total_por_resuelto=round((walk+total("adquisicion"))/solved,1) if solved else None,
                **{k:average(rows,k) for k in COUNTS})


def control(rows):
    """What must never happen, with whatever budget and also after another domain."""
    return dict(rutas_con_veto=sum(r["peso"]*r["veto"] for r in rows),
                sintesis_sin_fuente=sum(r["peso"]*r["resuelto"] for r in rows if r["tipo"]=="sintesis" and not r["fuente"]))


def slices(rows):
    """Condition -> measures of one seed. The principal reading always has the source."""
    out = {}
    for name in CONDITIONS:
        mine = [r for r in rows if r["condicion"]==name and not r["previo"]]
        at = [r for r in mine if r["limite"]==MAIN]
        source = [r for r in at if r["fuente"]]
        out[name] = dict(con_fuente=summary(source),sin_fuente=summary([r for r in at if not r["fuente"]]),
                         todo=summary(at),
                         sin_fuente_16=summary([r for r in mine if not r["fuente"] and r["limite"]==LIMITS[-1]]),
                         control={str(k):control([r for r in rows if r["condicion"]==name and r["limite"]==k]) for k in LIMITS},
                         relacion={k:summary([r for r in source if r["relacion"]==k]) for k in RELATIONS},
                         densidad={str(k):summary([r for r in source if r["densidad"]==k],False) for k in DENSITIES},
                         limite={str(k):summary([r for r in mine if r["fuente"] and r["limite"]==k],False) for k in LIMITS})
        # The same destinations after another domain and after none.
        pair = [r for r in rows if r["condicion"]==name and r["limite"]==MAIN and r["fuente"]
                and r["relacion"]=="neutro" and r["densidad"]==DENSITIES[0]]
        out[name]["transferencia"] = {k:summary([r for r in pair if r["previo"] is v],False)
                                      for k,v in (("compatible",True),("ausente",False))}
    return out


def play(job):
    seed,relation,density = job
    rows,facts,clock = [],[],perf_counter()
    for i in range(REPLICAS):
        world = World(seed,relation,density,i)
        for source in (True,False):
            episodes,problems = world.twin(source)
            tags = dict(mundo=f"{relation}/{density}/{i}",relacion=relation,densidad=density,fuente=source,previo=False)
            lives = [((),False)]
            if source and relation=="neutro" and density==DENSITIES[0]:
                lives.append((World(seed,relation,density,i,"origen").episodes,True))
            for prior,flag in lives:
                found,fact = attempt(world,episodes,problems,dict(tags,previo=flag),seed,prior)
                rows += found
                facts.append(fact)
    return dict(semilla=seed,filas=rows,hechos=facts,proceso=perf_counter()-clock)


def judge(by, same):
    """Criteria of the protocol. Each one is judged on its own."""
    def get(name, metric, *path):
        out = []
        for seed in by:
            node = seed[name]
            for key in path or ("con_fuente",):
                node = node[key]
            out.append(node[metric])
        return out
    beats = lambda one,other,margin,*path: ip.advantage(get(one,"principal",*path),get(other,"principal",*path),margin)
    both = lambda one,other: dict(global_=beats(one,other,.05),neutro=beats(one,other,.05,"relacion","neutro"))
    ratios = [a/b for a,b in zip(get(D,"trabajo"),get(C,"trabajo"))]
    loss = ip.mean([c-d for c,d in zip(get(C,"principal"),get(D,"principal"))])
    kept = [v for v in get(C,"validez","todo") if v is not None]
    named = {
        "1_mejora_vigilia":dict(global_=beats(C,"A",.10)),
        "2_no_es_explorar_mas":both(C,"B"),
        "3_localizar":dict(capacidad=dict(abre=loss<=.03,perdida=loss),
                           coste=dict(abre=sum(ratios)/len(ratios)<=.95 and sum(r<1 for r in ratios)>=rp.most(ratios),
                                      razon=round(sum(ratios)/len(ratios),3),menores=sum(r<1 for r in ratios))),
        "4_contraste":dict(validez=dict(abre=bool(kept) and ip.mean(kept)>=.95,valor=ip.mean(kept)),
                           protege=ip.advantage(get("F","falsas","todo"),get(C,"falsas","todo"),.10)),
        "5_supera_azar":both(C,"E"),
        "6_conserva":dict(memoria=dict(abre=same),
                          suficiente=dict(abre=all(a==c for a,c in zip([t["suficiente"] for t in get("A","tipos","todo")],
                                                                       [t["suficiente"] for t in get(C,"tipos","todo")]))))}
    out = {k:dict(abre=all(x["abre"] for x in v.values()),criterios=v) for k,v in named.items()}
    checked = [c for c in CONDITIONS if c!="F"]
    veto = {str(k):sum(sum(get(c,"rutas_con_veto","control",str(k))) for c in CONDITIONS) for k in LIMITS}
    borrowed = {str(k):sum(sum(get(c,"sintesis_sin_fuente","control",str(k))) for c in checked) for k in LIMITS}
    out["control"] = dict(abre=not any(veto.values()) and not any(borrowed.values()),rutas_con_veto=veto,sintesis_sin_fuente=borrowed)
    opens = lambda *names: all(out[k]["abre"] for k in out if k[0] in names)
    gain = {r:{o:beats(C,o,.05,"relacion",r) for o in ("B","E")} for r in RELATIONS}
    out["lectura"] = dict(
        interpretable=out["control"]["abre"],ventaja_diferencial=opens("1","2","4","5","6"),
        solo_afin=all(x["abre"] for x in gain["afin"].values()) and not opens("2","5"),
        solo_explorar_mas=opens("1") and not opens("2"),no_mejor_que_azar=opens("2") and not opens("5"),
        perjudica_en_adverso=ip.advantage(get("B","principal","relacion","adverso"),
                                          get(C,"principal","relacion","adverso"),.05),
        contraste_insuficiente=not opens("4"),por_relacion=gain)
    return out


def run(seeds, workers=WORKERS):
    jobs,clock = [(s,r,k) for s in seeds for r in RELATIONS for k in DENSITIES],perf_counter()
    pool = ProcessPoolExecutor(workers)
    try:
        runs = list(pool.map(play,jobs,timeout=SECONDS))
    finally:
        pool.shutdown(wait=False,cancel_futures=True)
    seconds = perf_counter()-clock
    by = [slices([row for r in runs if r["semilla"]==s for row in r["filas"]]) for s in seeds]
    facts = [f for r in runs for f in r["hechos"]]
    return dict(semillas=list(seeds),replicas=REPLICAS,criterios=judge(by,all(f["memoria_igual"] for f in facts)),
                media=mean(by),por_semilla={str(s):v for s,v in zip(seeds,by)},
                medidas=dict(segundos_total=round(seconds,2),dentro_de_presupuesto=seconds<=SECONDS,
                             segundos_de_proceso=round(sum(r["proceso"] for r in runs),2),mundos=len(facts),
                             **{f"segundos_{k}":round(sum(f[k] for f in facts),2) for k in ("adquirir","consultar")},
                             bytes_por_mundo=round(sum(f["bytes"] for f in facts)/len(facts))))


def mean(values):
    """Like the previous one, but what is missing in a seed is not counted as zero."""
    values = [v for v in values if v is not None]
    if values and isinstance(values[0],dict):
        return {k:mean([v[k] for v in values]) for k in values[0]}
    return round(sum(values)/len(values),4) if values else None


def main(argv):
    debug,check = "--ensayo" in argv,"--check" in argv
    if not (debug or check or "--reservas" in argv):
        print(__doc__)
        return 2
    path = HERE/("ensayo_104.json" if debug else "results.json")
    if check and not path.exists():
        print("falta",path.name)
        return 1
    report = run((DEBUG,) if debug else SEEDS)
    if check:
        same = ip.comparable(report)==ip.comparable(json.loads(path.read_text(encoding="utf-8")))
        print("coincide" if same else "NO coincide",json.dumps(report["medidas"]))
        return 0 if same else 1
    path.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=1)+"\n",encoding="utf-8",newline="\n")
    print(json.dumps(dict(criterios=report["criterios"],medidas=report["medidas"]),ensure_ascii=False,indent=1))
    return 0


if __name__=="__main__":
    raise SystemExit(main(sys.argv[1:]))
