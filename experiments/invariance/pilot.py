"""Does contextual relevance, unlike associative strength, survive a change of resolution?

Protocol in PROTOCOL.md. Run with: py -3.12 experiments/invariance/pilot.py [--check|--ensayo]
The engine is not modified. Every arm reads the same recorded episodes, answers before the
outcome is known and has the same logical budget per use. Only `Case` holds the truth.
"""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
import importlib.util
import json
from math import comb, log
from pathlib import Path
from random import Random
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent


def _previous():
    """The previous pilot under its own name: every file is called pilot.py."""
    name = "localized_pilot"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,HERE.parent/"localized"/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


lp = _previous()
ref = lp.ref
from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine import trajectory as tr
from micro_cognitive_engine.associative import Exhausted, Meter
from micro_cognitive_engine.metacognition import WORK, Regulation, predict

SEEDS,DEBUG = tuple(range(20,28)),100
USES,CHANGE,SETTLED,REGIONS = lp.USES,lp.CHANGE,64,lp.REGIONS
WORKERS,SECONDS = 4,180
DEPTH,OPEN = 4,2   # Conditions chained in one answer, regions opened in one answer.
EXPLORE = 8        # One use in eight tries an access mode without consulting its record.
MODES = ("fuerza","pertinencia")
FORMS = ("explicita","referencia","opaca")
RECENT = "reciente"
# Arm -> what it lacks. Each ablation removes one piece of `contextual`.
OPERATORS = dict(contextual={},sin_contexto=dict(depth=1),sin_irrelevancia=dict(gate=False),
                 sin_revision=dict(revise=False),sin_arbitro={},sin_apertura=dict(openings=0))
ARMS = (*(("estable",f) for f in FORMS),*(("contextual",f) for f in FORMS),
        *((a,"explicita") for a in ("sin_contexto","sin_irrelevancia","sin_revision","sin_arbitro")),
        ("sin_apertura","referencia"))
FLOWS = ("anterior","fuerza","estricta","estricta_ingenua")
FREQUENT,FAILS = .9,.3  # Usual value of the distractor, failing value of the decisive trait.


# --- Worlds: ground truth. Nothing here reaches an arm except through `Form.encode`. ---

class Shift(lp.World):
    """Two contexts and two traits. In each context one decides and the other is a
    frequent distractor, so both have the same standing outside their context.

    `fuerza` exchanges their roles halfway. `estricta` replaces every identifier, position
    and law halfway, without telling any correspondence. Each trajectory is used once.
    """

    def __init__(self, seed: int, kind: str):
        self.rng,self.kind = Random(f"invariancia/{kind}/{seed}"),kind
        self.stream,self.cases = [],[]
        self.found()
        for t in range(USES):
            if t==CHANGE and kind=="estricta":
                self.found()
            x,case = self.make(t)
            self.stream.append((x,True))
            self.cases.append(case)

    def found(self):
        rng = self.rng
        name = lambda: ref.label(rng)
        self.context,self.length,self.noise = (name(),name()),name(),name()
        self.traits = [(name(),name()) for _ in range(REGIONS)]
        self.code = rng.sample([(a,b) for a in (False,True) for b in (False,True)],2)
        # Two (region, trait, value that usually appears), always in different regions.
        self.pair = [(i,rng.randrange(2),rng.random()<.5) for i in rng.sample(range(REGIONS),2)]

    def make(self, t):
        rng,context = self.rng,self.rng.randrange(2)
        swapped = self.kind=="fuerza" and t>=CHANGE
        decisive,distractor = self.pair if context==swapped else self.pair[::-1]
        flags = [[rng.random()<.5 for _ in range(2)] for _ in range(REGIONS)]
        valid,usual = rng.random()>=FAILS,rng.random()<FREQUENT
        for (i,j,value),holds in ((decisive,valid),(distractor,usual)):
            flags[i][j] = value is holds
        long = rng.random()<.5
        regions = tuple(tuple(self.leaf(self.traits[i][j%2],flags[i][j%2])
                              for j in range(16 if long else 2)) for i in range(REGIONS))
        exterior = {**dict(zip(self.context,self.code[context])),self.length:long,
                    self.noise:rng.random()<.5}
        x = lp.Trajectory(f"contexto{context}",exterior,regions,valid,1,long)
        where = lambda p: (self.traits[p[0]][p[1]],p[0])
        return x,Case(t,valid,True,x.kind,False,usual,where(decisive),where(distractor))


@dataclass(frozen=True)
class Case:
    """What the evaluator knows about one use. No arm receives it."""
    t: int
    vale: bool
    nuevo: bool
    tipo: str
    alarma: bool
    usual: bool = False             # The distractor shows its frequent value.
    decisivo: tuple | None = None   # (trait, region)
    distractor: tuple | None = None


def scenario(seed: int, flow: str):
    """Stream and evaluator cases of a flow, at most `USES` uses."""
    if flow=="anterior":
        world,seen,cases = lp.World(seed),set(),[]
        for t,(x,_) in enumerate(world.stream):
            where = world.where.get(x.kind)
            trait = where is not None and (world.traits[where][world.which[x.kind][0]],where)
            cases.append(Case(t,world.valid(x,t),id(x) not in seen,x.kind,x.exterior[world.alarm],
                              decisivo=trait or None))
            seen.add(id(x))
        return world.stream,cases
    world = Shift(seed,flow.split("_")[0])
    first = CHANGE if flow=="estricta_ingenua" else 0
    return world.stream[first:],world.cases[first:]


# --- Contextual relevance over recorded episodes. Read only. ---

def mass(hits: int, n: int) -> float:
    """Log evidence of a neighbourhood under the prior the engine uses: alpha = beta = 1."""
    return -log((n+1)*comb(n,hits))


def smooth(hits: int, n: int) -> float:
    return (1+hits)/(2+n)


def contrast(now, pool, meter, revise=True):
    """How much better is the outcome anticipated by telling each present trait apart?

    Frequency does not count, only the difference between having the trait and lacking it.
    The recent half of the evidence competes as one more trait.
    """
    hits,n = sum(p for _,p in pool),len(pool)
    found = {}
    splits = [(name,None) if name==RECENT else (name,(name,value)) for name,value in sorted(now.items())]
    for name,pair in splits:
        if name==RECENT and not revise:
            continue
        meter.take(n)
        same = pool[n//2:] if pair is None else [row for row in pool if pair in row[0]]
        if not 0<len(same)<n:
            continue
        h,m = sum(p for _,p in same),len(same)
        gain = mass(h,m)+mass(hits-h,n-m)-mass(hits,n)
        relation = "apoya" if smooth(h,m)>smooth(hits-h,n-m) else "contradice"
        found[name] = gain,relation,same
    return found


def pertinent(now, rows, meter, *, depth=DEPTH, gate=True, revise=True):
    """Chain the traits that matter in the neighbourhood left by the previous ones.

    A trait is irrelevant when its evidence does not pay for having looked among all the
    candidates and "none of them". Attention only orders them. Nothing is written.
    """
    pool,path,loose = rows,[],{}
    now = {**now,RECENT:True}
    try:
        while len(path)<depth and 0<sum(p for _,p in pool)<len(pool):
            left = {k:v for k,v in now.items() if k not in {name for name,_ in path}}
            found = contrast(left,pool,meter,revise)
            for name,(gain,_,_) in found.items():
                loose[name] = max(gain,loose.get(name,gain))
            focus = tr.attend({name:gain for name,(gain,_,_) in found.items()},meter)
            if not focus or gate and focus[0].score<=log(1+len(found)):
                break
            _,relation,pool = found[focus[0].key]
            path.append((focus[0].key,relation))
    except Exhausted:
        pass  # The neighbourhood reached within the budget still answers.
    return dict(progress=smooth(sum(p for _,p in pool),len(pool)),path=path,loose=loose)


# --- Representation: shared evidence, at three resolutions. ---

class Form:
    """One encoding of the same episodes, stored by the engine's own `Regulation`."""

    def __init__(self, kind: str, seed: int):
        self.kind,self.seed = kind,seed
        self.engine = AssociativeEngine()
        self.memory = Regulation(self.engine)
        self.table = ref.Arm("referencia",seed)
        self.held,self.names,self.nodes,self.serial = {},{},0,0
        self.cost = Counter()

    def encode(self, x, keep=True) -> dict[str,bool]:
        """What an arm can see of a trajectory: its exterior and its content or references."""
        if self.kind=="explicita":
            self.cost["carga"] += x.size
            return x.exterior | lp.traits(ref.decode(leaf) for region in x.regions for leaf in region)
        self.cost["carga"] += REGIONS
        tokens = self.held.get(id(x)) if keep else None
        if tokens is None:
            tokens = self.fold(x,keep)
            if keep:
                self.held[id(x)] = tokens
        return x.exterior | {token:True for token in tokens}

    def fold(self, x, keep):
        """Name each region. Equal contents share a name, except for the opaque control."""
        before,tokens = self.table.cost["construccion"],[]
        for i,region in enumerate(x.regions):
            parts = [self.table.refer(leaf=leaf) for leaf in region]
            self.nodes += keep*len(parts)
            if len(parts)>4:
                parts = [self.table.refer(parts[k:k+4]) for k in range(0,len(parts),4)]
                self.nodes += keep*len(parts)
            name = self.table.refer(parts)
            self.nodes += keep
            if self.kind=="opaca":
                self.serial += 1
                key = f"opaca/{self.serial}"
            else:
                key = json.dumps(sorted(lp.traits(ref.decode(leaf) for leaf in region).items()))
            # The name depends on nothing that happened before, and says nothing readable.
            token = f"s{i}:{ref.label(Random(f'{self.seed}/{i}/{key}'))}"
            self.names.setdefault(token,name)
            tokens.append(token)
        self.cost["construccion"] += self.table.cost["construccion"]-before
        return tokens

    def evidence(self):
        """The episodes `Regulation.choose` would load, in its order."""
        return self.engine.db.execute("""SELECT signals,progress,cost FROM (
            SELECT *,ROW_NUMBER() OVER(PARTITION BY action,signals ORDER BY id DESC) AS age
            FROM m10_episode WHERE ctx=? AND family='query') WHERE age<=? ORDER BY id""",
            (self.engine.ctx,tr.CAPACITY)).fetchall()

    def record(self, signals, outcome: bool):
        """The same trial for every arm: the equivalence is always tried and observed."""
        before = self.memory.second.work
        choice = self.memory.choose("query",signals,("vale",))
        self.memory.learn(choice,outcome,0)
        self.cost["registro"] += 1+choice["work"]+self.memory.second.work-before


def stored(db) -> int:
    """Rows kept by an engine, whatever the table."""
    names = [n for n, in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    return sum(db.execute(f"SELECT COUNT(*) FROM {n}").fetchone()[0] for n in names)


def strength(now, evidence, meter):
    """The stable operator: `predict` over the same episodes, as `Regulation.choose` calls it."""
    meter.take(len(evidence))
    episodes = {}
    for past,progress,cost in evidence:
        hits,total,n = episodes.get(past,(0,0,0))
        episodes[past] = hits+progress,total+cost,n+1
    return dict(progress=predict(now,episodes,meter)["progress"],path=[])


class Arm:
    def __init__(self, operator: str, form: Form):
        self.operator,self.form = operator,form
        self.options = dict(OPERATORS.get(operator,{}))
        self.openings = self.options.pop("openings",OPEN)
        self.known: dict[str,dict] = {}  # References already opened by this arm.
        self.cost,self.choice,self.wrong = Counter(),None,False
        self.free = operator not in ("estable","sin_arbitro")
        self.engine = AssociativeEngine() if self.free else None
        self.control = Regulation(self.engine) if self.free else None
        self.seconds = 0.

    def read(self, token):
        """Open a reference. The opaque one costs the same and reveals nothing."""
        if token not in self.known:
            table = self.form.table
            before = table.cost["expansion"]
            leaves = table.open(self.form.names[token],lp.DEPTH)
            self.cost["contenido"] += table.cost["expansion"]-before
            self.known[token] = {} if self.form.kind=="opaca" else lp.traits(leaves)
        else:
            self.cost["contenido"] += 1
        return self.known[token]

    def view(self, state, slots, seen):
        """The same state with some regions at full resolution. Memory keeps the references."""
        out = {}
        for name,value in state:
            if slots and name[:3] in slots:
                if name not in seen:
                    seen[name] = self.read(name)
                out |= seen[name] or {name:value}
            else:
                out[name] = value
        return out

    def answer(self, now, evidence, mode):
        meter,slots = Meter(WORK),[]
        if mode=="fuerza":
            result = strength(now,evidence,meter)
        else:
            meter.take(len(evidence))
            past = [(json.loads(s).items(),p) for s,p,_ in evidence]
            seen = {}
            while True:
                here = self.view(now.items(),slots,seen)
                rows = [(frozenset(self.view(s,slots,seen).items() if slots else s),p) for s,p in past]
                result = pertinent(here,rows,meter,**self.options)
                # Resolution only changes when unsure, and only where something stands out.
                offers = {k:g for k,g in result["loose"].items() if ":" in k and k in here
                          and k[:3] not in slots and g>0}
                sure = max(result["progress"],1-result["progress"])>=lp.SURE
                if sure or not offers or len(slots)>=self.openings or meter.used>=WORK-len(offers):
                    break
                slots.append(tr.attend(offers,meter)[0].key[:3])
        self.cost["logica"] += meter.used
        return dict(vale=result["progress"]>=.5,path=result["path"],abre=len(slots),modo=mode)

    def decide(self, t, now, evidence):
        """Which access to use is learned from its own outcomes, with signals without names."""
        self.choice = None
        if not self.free:
            return "pertinencia" if self.operator=="sin_arbitro" else "fuerza"
        state = json.dumps(now,sort_keys=True,ensure_ascii=False)
        signals = dict(repetida=any(s==state for s,_,_ in evidence),sorpresa=self.wrong)
        actions = (MODES[t//EXPLORE%2],) if t%EXPLORE==EXPLORE-1 else MODES
        before = self.control.second.work
        self.choice = self.control.choose("orientation",signals,actions)
        self.cost["control"] += len(evidence)+self.choice["work"]+self.control.second.work-before
        return self.choice["action"]

    def use(self, t, now, evidence):
        clock,before = perf_counter(),self.cost["logica"]
        self.last = self.answer(now,evidence,self.decide(t,now,evidence))
        self.last["trabajo"] = self.cost["logica"]-before
        self.seconds += perf_counter()-clock
        return self.last

    def learn(self, outcome: bool):
        """The only feedback: whether the equivalence held."""
        self.wrong = self.last["vale"]!=outcome
        if self.choice:
            before = self.control.second.work
            self.control.learn(self.choice,not self.wrong,self.last["trabajo"])
            self.cost["control"] += 1+self.control.second.work-before

    def probe(self, x):
        """Answer to an altered copy with the access just used. Leaves no trace."""
        form = self.form
        form.table.db.execute("SAVEPOINT diagnostic")
        counters = form.serial,form.table.opened,form.table.deepest
        saved = self.cost.copy(),dict(self.known),form.cost.copy(),form.table.cost.copy(),dict(form.names)
        try:
            return self.answer(form.encode(x,keep=False),form.evidence(),self.last["modo"])["vale"]
        finally:
            form.table.db.execute("ROLLBACK TO diagnostic")
            form.table.db.execute("RELEASE diagnostic")
            form.serial,form.table.opened,form.table.deepest = counters
            self.cost,self.known,form.cost,form.table.cost,form.names = saved

    def memory(self):
        return dict(evidencia=stored(self.form.engine.db),control=stored(self.engine.db) if self.free else 0,
                    nodos=self.form.nodes,abiertas=len(self.known))


def flip(x, trait):
    """The same trajectory with one inner trait inverted. Built by the evaluator."""
    return replace(x,regions=tuple(tuple((*leaf[:6],str(int(leaf[6]=="0")),*leaf[7:]) if leaf[5]==trait
                                         else leaf for leaf in region) for region in x.regions))


def late(case):
    """Second part of each stage, once there was time to learn its law."""
    return SETTLED<=case.t%CHANGE


def simulate(seed: int, flow: str, arms=ARMS, spoil=None):
    """Every arm on the same evidence. `spoil` only serves the tests to alter outcomes."""
    stream,cases = scenario(seed,flow)
    forms = {f:Form(f,seed) for f in dict.fromkeys(f for _,f in arms)}
    team = {f"{o}/{f}":Arm(o,forms[f]) for o,f in arms}
    rows,probes,memory = {a:[] for a in team},{a:[] for a in team},{}
    for (x,_),case in zip(stream,cases):
        t,outcome = case.t,case.vale if spoil is None else spoil(case)
        signals = {f:form.encode(x) for f,form in forms.items()}
        evidence = {f:form.evidence() for f,form in forms.items()}
        for name,arm in team.items():
            rows[name].append(arm.use(t,signals[arm.form.kind],evidence[arm.form.kind]))
        if flow=="fuerza" and late(case) and t%4==0:
            for name in ("estable/explicita","contextual/explicita","contextual/referencia"):
                if name in team:
                    plain = team[name].last["vale"]
                    probes[name].append((team[name].probe(flip(x,case.decisivo[0]))!=plain,
                                         team[name].probe(flip(x,case.distractor[0]))==plain))
        for arm in team.values():
            arm.learn(outcome)
        for f,form in forms.items():
            form.record(signals[f],outcome)
        if t in (CHANGE-1,USES-1):
            memory[str(t+1)] = {name:arm.memory() for name,arm in team.items()}
    size = {f:sum(db.execute("PRAGMA page_count").fetchone()[0]*db.execute("PRAGMA page_size").fetchone()[0]
                  for db in (form.engine.db,form.table.db)) for f,form in forms.items()}
    for name,arm in team.items():
        registration = arm.form.cost["registro"]
        content = sum(arm.form.cost.values())-registration+arm.cost["contenido"]
        arm.total = dict(registro=registration,contenido=content,logica=arm.cost["logica"],control=arm.cost["control"])
        arm.total["total"] = sum(arm.total.values())
    result = dict(casos=cases,filas=rows,sondas=probes,memoria=memory,
                  coste={n:a.total for n,a in team.items()},
                  segundos={n:a.seconds for n,a in team.items()},sqlite_bytes=size)
    for arm in team.values():
        if arm.engine:
            arm.engine.close()
    for form in forms.values():
        form.engine.close()
        form.table.db.close()
    return result


# --- Measures. ---

def balanced(pairs):
    """Mean accuracy over both truths: answering always the same gives 0.5."""
    sides = [[ok for ok,truth in pairs if truth is side] for side in (False,True)]
    return round(sum(sum(s)/len(s) for s in sides)/2,3) if all(sides) else None


def used(row, target):
    """Whether the answer relied on a trait, or on the folded region that contains it."""
    return any(name==target[0] or name.startswith(f"s{target[1]}:") for name,_ in row["path"])


def measure(flow, cases, rows):
    data = [(c,r,r["vale"]==c.vale) for c,r in zip(cases,rows)]
    def score(test, balance=True):
        chosen = [(ok,c.vale) for c,_,ok in data if test(c)]
        return balanced(chosen) if balance else lp.rate(ok for ok,_ in chosen)
    second = lambda c: c.t>=CHANGE
    out = dict(modo_pertinencia=lp.rate(r["modo"]=="pertinencia" for r in rows),
               regiones_abiertas=round(sum(r["abre"] for r in rows)/len(rows),3))
    if flow=="anterior":
        visible = lambda c: c.tipo!="oculto" or c.t<CHANGE
        alarm = [c.t for c in cases if c.alarma][1:]
        hidden = [c.t for c in cases if c.tipo=="oculto" and second(c)][1:]
        return dict(out,precision=score(visible,False),
                    rasgos_comunes=score(lambda c: c.nuevo and second(c) and c.tipo.startswith("local")),
                    casos_rasgos_comunes=sum(c.nuevo and second(c) and c.tipo.startswith("local") for c in cases),
                    conserva=score(lambda c: second(c) and c.tipo=="libre" and c.vale,False),
                    contradiccion_visible=score(lambda c: c.t in alarm,False),
                    contradiccion_oculta=score(lambda c: c.t in hidden,False))
    if flow=="fuerza":
        settled = [(c,r) for c,r,_ in data if late(c)]
        return dict(out,precision=score(lambda c: True,False),asentada=score(late),
                    critico=score(lambda c: late(c) and not c.vale and c.usual,False),
                    congruente=score(lambda c: late(c) and c.vale and c.usual,False),
                    raro_irrelevante=score(lambda c: late(c) and c.vale and not c.usual,False),
                    casos_criticos=sum(late(c) and not c.vale and c.usual for c in cases),
                    adaptacion=score(lambda c: second(c) and not late(c)),
                    usa_decisivo=lp.rate(used(r,c.decisivo) for c,r in settled),
                    usa_distractor=lp.rate(used(r,c.distractor) for c,r in settled))
    return dict(out,precision=score(second,False),inmediata=score(lambda c: second(c) and not late(c)),
                asentada=score(lambda c: second(c) and late(c)))


def compare(cases, rows):
    """Paired reading of one operator at three resolutions, on settled uses."""
    names = [f"contextual/{f}" for f in FORMS]
    triples = [tuple(rows[n][i]["vale"]==c.vale for n in names) for i,c in enumerate(cases) if late(c)]
    count = Counter(triples)
    either = [e and r for e,r,_ in triples if e or r]
    beyond = [e and r for e,r,o in triples if (e or r) and not o]
    return dict(tabla={"".join("ERO"[i] if hit else "-" for i,hit in enumerate(k)):v for k,v in sorted(count.items())},
                acuerdo=lp.rate(e==r for e,r,_ in triples),acierto_conjunto=lp.rate(either),
                conjunto_sin_opaca=lp.rate(beyond),fallo_comun=lp.rate(not e and not r for e,r,_ in triples))


def play(job):
    seed,flow = job
    if flow.startswith("previa"):  # The previous pilot as it was, with its own evidence.
        arm = flow.split("/")[1]
        run = lp.play((seed,arm))
        rows = [r for r in run["filas"] if r["nuevo"] and r["t"]>=CHANGE and r["tipo"].startswith("local")]
        return dict(semilla=seed,flujo=flow,medidas={arm:dict(
            precision=lp.measure(run)["precision"],
            rasgos_comunes=balanced([(r["correcta"],r["vale"]) for r in rows]),coste=run["coste"])},
            segundos={arm:run["segundos"]},sqlite_bytes={})
    run = simulate(seed,flow)
    out = dict(semilla=seed,flujo=flow,segundos=run["segundos"],sqlite_bytes=run["sqlite_bytes"],
               medidas={a:dict(measure(flow,run["casos"],rows),coste=run["coste"][a],
                               memoria={t:m[a] for t,m in run["memoria"].items()})
                        for a,rows in run["filas"].items()})
    if flow=="fuerza":
        out["pareada"] = compare(run["casos"],run["filas"])
        out["sondas"] = {a:dict(cambia_con_decisivo=lp.rate(p for p,_ in v),
                                resiste_distractor=lp.rate(p for _,p in v),casos=len(v))
                         for a,v in run["sondas"].items() if v}
    return out


def mean(values):
    """Average numbers through equal nested structures. Missing measures are skipped."""
    values = [v for v in values if v is not None]
    if values and isinstance(values[0],dict):
        return {k:mean([v.get(k,0) for v in values]) for k in sorted({k for v in values for k in v})}
    return round(sum(values)/len(values),3) if values else None


def advantage(one, other, margin):
    """Paired difference by seed: enough on average, and positive in seven of every eight."""
    gaps = [a-b for a,b in zip(one,other) if a is not None and b is not None]
    most = -(-7*len(one)//8)
    value = round(sum(gaps)/len(gaps),3) if gaps else None
    return dict(abre=bool(gaps) and value>=margin and sum(g>0 for g in gaps)>=most,
                diferencia=value,positivas=sum(g>0 for g in gaps),semillas=len(gaps))


def judge(by, paired, probes):
    """Criteria of the protocol. Written before the measurement, each judged on its own."""
    get = lambda flow,arm,key: [m[key] for m in by[flow][arm]]
    avg = lambda flow,arm,key: mean(get(flow,arm,key))
    e,r,o,s = "contextual/explicita","contextual/referencia","contextual/opaca","estable/explicita"
    p = dict(supera_a_estable=advantage(get("fuerza",e,"asentada"),get("fuerza",s,"asentada"),.1),
             critico_supera_a_estable=advantage(get("fuerza",e,"critico"),get("fuerza",s,"critico"),.1),
             conserva_congruentes=dict(abre=avg("fuerza",e,"congruente")>=.7))
    g = dict(supera_a_estable=advantage(get("anterior",e,"rasgos_comunes"),get("anterior",s,"rasgos_comunes"),.05),
             supera_a_opaca=advantage(get("anterior",e,"rasgos_comunes"),get("anterior",o,"rasgos_comunes"),.15))
    joint,seen = mean(paired),mean(probes)
    gap = round(abs(avg("fuerza",e,"asentada")-avg("fuerza",r,"asentada")),3)
    i = dict(explicita_supera_a_opaca=advantage(get("fuerza",e,"asentada"),get("fuerza",o,"asentada"),.1),
             referencia_supera_a_opaca=advantage(get("fuerza",r,"asentada"),get("fuerza",o,"asentada"),.1),
             diferencia_pequena=dict(abre=gap<=.05,diferencia=gap),
             aciertan_juntas=dict(abre=(joint["conjunto_sin_opaca"] or 0)>=.8,valor=joint["conjunto_sin_opaca"]),
             mismas_consecuencias=dict(abre=all(seen[a]["cambia_con_decisivo"]>=.6 and
                                                seen[a]["resiste_distractor"]>=.8 for a in (e,r))))
    t = dict(experiencia_ayuda=advantage(get("estricta",e,"inmediata"),get("estricta_ingenua",e,"inmediata"),.05))
    a = dict(tras_intercambio=advantage(get("fuerza",e,"adaptacion"),get("fuerza",s,"adaptacion"),.05),
             cambio_oculto=dict(abre=avg("anterior",e,"contradiccion_oculta")>=avg("anterior",s,"contradiccion_oculta")),
             conserva_validas=dict(abre=avg("anterior",e,"conserva")>=.9))
    c = {flow:dict(abre=lp.wins(*(mean([dict(precision=m["precision"],coste=m["coste"]) for m in by[flow][x]])
                                  for x in (e,s)))) for flow in ("anterior","fuerza")}
    named = dict(P_pertinencia=p,G_rasgos_comunes=g,I_invariancia=i,T_estricta=t,A_adaptacion=a,C_coste=c)
    pieces = {name:advantage(get("fuerza",f"contextual/{form}","asentada"),get("fuerza",f"{name}/{form}","asentada"),.03)
              for name,form in ARMS if name.startswith("sin_")}
    return dict({k:dict(abre=all(x["abre"] for x in v.values()),criterios=v) for k,v in named.items()},
                piezas_que_aportan=pieces)


def run(seeds=SEEDS, workers=WORKERS):
    flows = (*FLOWS,"previa/explicita","previa/aprendida")
    jobs,clock = [(s,f) for f in flows for s in seeds],perf_counter()
    if workers>1:
        pool = ProcessPoolExecutor(workers)
        try:
            runs = list(pool.map(play,jobs,timeout=SECONDS))
        finally:
            pool.shutdown(wait=False,cancel_futures=True)
    else:
        runs = list(map(play,jobs))
    seconds = perf_counter()-clock
    of = {f:[r for r in runs if r["flujo"]==f] for f in flows}
    by = {f:{a:[r["medidas"][a] for r in rs] for a in rs[0]["medidas"]} for f,rs in of.items()}
    paired,probes = ([r[k] for r in of["fuerza"]] for k in ("pareada","sondas"))
    return dict(semillas=list(seeds),usos=USES,cambio=CHANGE,criterios=judge(by,paired,probes),
                media={f:{a:mean(v) for a,v in arms.items()} for f,arms in by.items()},
                pareada=dict(media=mean(paired),por_semilla=paired),
                sondas=dict(media=mean(probes),por_semilla=probes),por_semilla=by,
                medidas=dict(segundos_total=round(seconds,2),dentro_de_presupuesto=seconds<=SECONDS,
                    segundos={f:{a:round(sum(r["segundos"][a] for r in rs),2) for a in rs[0]["segundos"]}
                              for f,rs in of.items()},
                    sqlite_bytes={f:{k:max(r["sqlite_bytes"][k] for r in rs) for k in rs[0]["sqlite_bytes"]}
                                  for f,rs in of.items() if rs[0]["sqlite_bytes"]}))


def comparable(report):
    """Everything except time and memory in bytes."""
    return {k:v for k,v in json.loads(json.dumps(report)).items() if k!="medidas"}


def main(argv):
    target = HERE/"results.json"
    if "--ensayo" in argv:  # Debug the instrument on a seed that is never measured.
        print(json.dumps(run((DEBUG,),1),ensure_ascii=False,indent=1))
        return 0
    if "--check" in argv and not target.exists():
        print("falta results.json")
        return 1
    report = run()
    if "--check" in argv:
        same = comparable(report)==comparable(json.loads(target.read_text(encoding="utf-8")))
        print("coincide" if same else "NO coincide")
        return 0 if same else 1
    target.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=1)+"\n",
                      encoding="utf-8",newline="\n")
    print(json.dumps(dict(criterios=report["criterios"],segundos=report["medidas"]["segundos_total"]),
                     ensure_ascii=False,indent=1))
    return 0


if __name__=="__main__":
    raise SystemExit(main(sys.argv[1:]))
