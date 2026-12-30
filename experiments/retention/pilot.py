"""Can the engine learn which relations to keep and which to do without, at no loss?

Protocol in PROTOCOL.md. Run with: py -3.12 experiments/retention/pilot.py [--check|--ensayo]
The engine is not modified. Pruning only inhibits access: no evidence or reference is ever
deleted. Rehearsals asleep only propose; every credit comes from an observed outcome.
"""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
import importlib.util
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

HERE = Path(__file__).resolve().parent


def _previous():
    """The previous pilot under its own name: every file is called pilot.py."""
    name = "invariance_pilot"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,HERE.parent/"invariance"/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


ip = _previous()
lp,tr = ip.lp,ip.tr
from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine.associative import Exhausted, Meter
from micro_cognitive_engine.metacognition import WORK, Regulation

SEEDS,DEBUG = tuple(range(40,48)),101
USES,CHANGE = ip.USES,ip.CHANGE
WORKERS,SECONDS = 4,360
HORIZON = 8           # Real uses, before and after, that judge one decision about sleeping.
SLEEP = 4*WORK        # Work of one sleep.
FIXED = 16            # Period of the scheduled control. No other arm has a schedule.
BACK = (96,176)       # `retorno`: A decides, then C, then A again.
TAIL = 40             # Settled uses at the end of each phase.
RARE = 1/8
SLEEPING = ("defer","sleep")

# Arm -> what it lacks. Each ablation removes one piece of `retencion`.
PIECES = dict(retencion={},sin_abstraccion=dict(abstract=False),sin_sueno=dict(sleeps=None),
              sueno_fijo=dict(sleeps="fijo"),sin_expansion=dict(openings=0),
              sin_reactivacion=dict(reversible=False),sin_proteccion=dict(protect=False),
              sin_consecuencia=dict(consequence=False))
CONTROLS = (("estable","explicita"),("estable","referencia"),
            *((a,f) for a in ("contextual","sin_arbitro") for f in ip.FORMS))
MAIN = tuple(("retencion",f) for f in ip.FORMS)
ABLATIONS = tuple((a,"referencia") for a in PIECES if a!="retencion")
ARMS = (*CONTROLS,*MAIN,*ABLATIONS)
FLOWS = dict(fuerza=ARMS,retorno=ARMS,**{f:(*CONTROLS,*MAIN) for f in ("anterior","estricta","estricta_ingenua")})
PROBED = tuple(f"{a}/{f}" for a in ("sin_arbitro","retencion") for f in ("explicita","referencia"))


# --- Worlds. The previous ones are untouched; `retorno` is new. ---

@dataclass(frozen=True)
class Case(ip.Case):
    rara: bool = False   # The infrequent signal is present: the outcome is negative.
    senal: str = ""
    decisive_rare: bool = False  # Evaluator only: changing just the rare flag changes validity.


class Return(ip.Shift):
    """What decides stops mattering and later matters again. A rare signal always decides."""

    def found(self):
        super().found()
        rng = self.rng
        self.rare = ip.ref.label(rng)
        places = rng.sample(range(ip.REGIONS),3)
        self.roles = [(i,rng.randrange(2),rng.random()<.5) for i in places]  # A, C, distractor.

    def make(self, t):
        rng = self.rng
        a,c,distractor = self.roles
        decisive = a if phase(t)!=1 else c
        flags = [[rng.random()<.5 for _ in range(2)] for _ in range(ip.REGIONS)]
        fits,usual,rare = rng.random()>=ip.FAILS,rng.random()<ip.FREQUENT,rng.random()<RARE
        for (i,j,value),holds in ((decisive,fits),(distractor,usual)):
            flags[i][j] = value is holds
        long = rng.random()<.5
        regions = tuple(tuple(self.leaf(self.traits[i][j%2],flags[i][j%2])
                              for j in range(16 if long else 2)) for i in range(ip.REGIONS))
        exterior = {**dict(zip(self.context,self.code[rng.randrange(2)])),self.length:long,
                    self.noise:rng.random()<.5,self.rare:rare}
        x = lp.Trajectory("retorno",exterior,regions,fits and not rare,1,long)
        where = lambda p: (self.traits[p[0]][p[1]],p[0])
        return x,Case(t,fits and not rare,True,x.kind,False,usual,where(decisive),
                      where(distractor),rare,self.rare,rare and fits)


def phase(t):
    return sum(t>=b for b in BACK)


def settled(t):
    return t>=(*BACK,USES)[phase(t)]-TAIL


def scenario(seed, flow):
    if flow!="retorno":
        return ip.scenario(seed,flow)
    world = Return(seed,flow)
    return world.stream,world.cases


# --- Retention: one modulation for every object, whatever it is. ---

def key(name):
    """What is kept or inhibited: a trait, or a region through its reference."""
    return name[:3] if ":" in name else name


def unsure(result):
    return max(result["progress"],1-result["progress"])<lp.SURE


class Keep(ip.Arm):
    """`sin_arbitro` plus learned preservation, reversible inhibition and optional sleep."""

    def __init__(self, operator, form):
        super().__init__("sin_arbitro",form)
        piece = PIECES[operator]
        self.operator,self.free = operator,True  # `free`: it has a memory of its own.
        self.openings = piece.get("openings",self.openings)
        self.abstract,self.reversible = piece.get("abstract",True),piece.get("reversible",True)
        self.protect,self.consequence = piece.get("protect",True),piece.get("consequence",True)
        self.sleeps = piece.get("sleeps","aprendido")
        self.engine = AssociativeEngine()
        self.control = Regulation(self.engine)
        self.out: set[str] = set()          # Inhibited. Still stored, no longer compared.
        self.slot: dict[str,str] = {}       # Inner relation once preserved -> its region.
        self.notes: dict[str,dict] = {}     # Reference -> relations preserved when it was built.
        self.witness: dict[str,list] = {}   # Key -> latest uses it got right against the default answer.
        self.served,self.events = Counter(),Counter()
        self.hits: list[bool] = []
        self.pending: list[tuple] = []
        self.tried: set[tuple] = set()
        self.log: list[tuple] = []
        for table in ("r_estado(clave TEXT PRIMARY KEY,estado TEXT,region TEXT)",
                      "r_testigo(clave TEXT,senales TEXT,resultado INTEGER,activo INTEGER DEFAULT 1)",
                      "r_nota(ref TEXT,clave TEXT,valor INTEGER)","r_evento(t INTEGER,clase TEXT,clave TEXT)"):
            self.engine.db.execute("CREATE TABLE "+table)

    def write(self, sql, *values):
        with self.engine.db:
            self.engine.db.execute(sql,values)
        self.cost["retencion"] += 1

    def mark(self, event, name, status):
        self.events[event] += 1
        self.log.append((len(self.hits),event,name))
        self.write("INSERT INTO r_evento VALUES(?,?,?)",len(self.hits),event,name)
        self.write("INSERT OR REPLACE INTO r_estado VALUES(?,?,?)",name,status,self.slot.get(name))

    # Reading. Nothing here changes what is remembered.

    def recall(self, token, wanted, seen):
        """Preserved relations of a reference, or all of its content if they are not enough."""
        got,whole = seen.get(token,({},False))
        if not whole and (wanted is None or token not in seen or any(k not in got for k in wanted)):
            note = self.notes.get(token,{})
            if wanted is not None and all(k in note for k in wanted):
                got = note
                self.cost["contenido"] += 1
            else:
                got,whole = self.read(token),True
            seen[token] = got,whole
        return got

    def view(self, state, slots, seen, out):
        shown = {}
        for name,value in state:
            k,region = key(name),":" in name
            if region and k in slots:
                inner = self.recall(name,None,seen)
                shown |= {n:v for n,v in inner.items() if self.reversible or n not in self.out} or {name:value}
                continue
            if k not in out:
                shown[name] = value
            if region:
                kept = [n for n,s in self.slot.items() if s==k and n not in out]
                if kept:
                    got = self.recall(name,kept,seen)
                    shown |= {n:got[n] for n in kept if n in got}
        return shown

    def answer(self, now, evidence, mode="pertinencia"):
        meter,slots,seen,lit = Meter(WORK),[],{},set()
        meter.take(len(evidence))
        past = [(json.loads(s).items(),p) for s,p,_ in evidence]
        rows = lambda out: [(frozenset(self.view(s,slots,seen,out).items()),p) for s,p in past]

        def ask():
            here = self.view(now.items(),slots,seen,self.out-lit)
            return here,ip.pertinent(here,rows(self.out-lit),meter,**self.options)
        here,result = ask()
        first,size = result,len(here)
        if self.reversible and self.out and (unsure(result) or self.wrong):
            # The same contrast looks among the inhibited. What stands out competes again.
            hidden = {n:v for n,v in self.view(now.items(),(),seen,()).items() if key(n) in self.out}
            try:
                found = ip.contrast(hidden,rows(()),meter,revise=False)
                lit = {key(f.key) for f in tr.attend({n:g for n,(g,_,_) in found.items() if g>0},meter)}
            except Exhausted:
                pass
            if lit:
                here,result = ask()
        while unsure(result) and len(slots)<self.openings:
            offers = {n:g for n,g in result["loose"].items() if ":" in n and n in here
                      and key(n) not in slots and g>0}
            if not offers or meter.used>=WORK-len(offers):
                break
            slots.append(key(tr.attend(offers,meter)[0].key))
            here,result = ask()
        self.cost["logica"] += meter.used
        inside = {n:key(name) for name in now if key(name) in slots for n in seen[name][0]}
        return dict(vale=result["progress"]>=.5,path=result["path"],abre=len(slots),modo=mode,
                    defecto=2*sum(p for _,p in past)>=len(past),  # What the evidence says of any case.
                    antes=first["progress"]>=.5,duda=unsure(first),enciende=sorted(lit),
                    dentro=inside,claves=size)

    def decide(self, t, now, evidence):
        return "pertinencia"

    def build(self, tokens):
        """While a trajectory is being folded, keep the relations that proved useful."""
        kept = {n:s for n,s in self.slot.items() if n not in self.out}
        for token in tokens:
            wanted = [n for n,s in kept.items() if s==key(token)]
            if not wanted or token in self.notes and all(n in self.notes[token] for n in wanted):
                continue
            table = self.form.table
            before = table.cost["expansion"]  # `fold` has just read and charged this content.
            leaves = {} if self.form.kind=="opaca" else lp.traits(table.open(self.form.names[token],lp.DEPTH))
            self.cost["retencion"] += table.cost["expansion"]-before
            table.cost["expansion"] = before
            for n in wanted:
                self.cost["retencion"] += 1
                if n in leaves:
                    self.notes.setdefault(token,{})[n] = leaves[n]
                    self.write("INSERT INTO r_nota VALUES(?,?,?)",token,n,leaves[n])

    def use(self, t, now, evidence):
        self.spent = sum(self.cost.values())
        self.now,self.evidence = json.dumps(now,sort_keys=True,ensure_ascii=False),evidence
        self.cost["contenido"] += sum(n not in self.out for n in self.slot)
        self.away = frozenset(self.out)
        last = super().use(t,now,evidence)
        last["fuera"] = self.away
        return last

    # Learning. Only with the observed outcome.

    def learn(self, outcome):
        clock,last = perf_counter(),self.last
        hit = last["vale"]==outcome
        path = {key(n) for n,_ in last["path"] if n!=ip.RECENT}
        expanded = bool(last["enciende"] or last["abre"])
        # Both answers were given before the outcome, and the outcome judges both.
        useful,harmful = (expanded and last["antes"]!=last["vale"] and hit is side for side in (True,False))
        self.events["encendidos"] += bool(last["enciende"])
        self.events["expansion_util"] += useful
        self.events["expansion_danina"] += harmful
        relit = bool(path & set(last["enciende"]))
        self.events["recuperacion_util"] += useful and relit
        self.events["recuperacion_danina"] += harmful and relit
        last["recupera"] = useful and relit
        if useful or expanded and not self.consequence:
            for k in sorted(path):
                if k in last["dentro"] and k not in self.slot and self.abstract:
                    self.slot[k] = last["dentro"][k]
                    self.mark("conserva",k,"conservada")
                if k in self.out and (k in last["enciende"] or k in last["dentro"]):
                    self.out.remove(k)
                    self.mark("restaura",k,"activa")
        if hit:
            for k in sorted(path):
                if k in last["dentro"] and k not in self.slot:
                    continue
                self.served[k] += 1
                if outcome==last["defecto"]:
                    continue  # Right without looking at anything: it proves no need.
                self.witness[k] = [*self.witness.get(k,()),(self.now,outcome)][-tr.CAPACITY:]
                self.write("INSERT INTO r_testigo(clave,senales,resultado) VALUES(?,?,?)",k,self.now,outcome)
                self.write("""UPDATE r_testigo SET activo=0 WHERE activo=1 AND clave=? AND rowid NOT IN (SELECT rowid FROM
                    r_testigo WHERE activo=1 AND clave=? ORDER BY rowid DESC LIMIT ?)""",k,k,tr.CAPACITY)
        self.wrong = not hit
        self.hits.append(hit)
        self.consider(sum(self.cost.values())-self.spent)
        self.seconds += perf_counter()-clock

    def consider(self, work):
        """Settle old decisions about sleeping with real uses, and take a new one."""
        t = len(self.hits)
        self.works = getattr(self,"works",0)+work
        rate = lambda part: sum(part)/len(part)
        before = self.control.second.work
        while self.pending and self.pending[0][1]+HORIZON<=t:
            choice,start,spent = self.pending.pop(0)
            kept = rate(self.hits[start:start+HORIZON])>=rate(self.hits[max(0,start-HORIZON):start])
            self.control.learn(choice,kept,(sum(self.cost.values())-spent)//HORIZON)
            self.cost["control"] += 1
        if self.sleeps=="fijo":
            if t%FIXED==0:
                self.sleep()
        elif self.sleeps:
            signals = dict(sorpresa=self.wrong,duda=self.last["duda"],carga=work*t>self.works)
            state = json.dumps(signals)
            new = [a for a in SLEEPING if (state,a) not in self.tried][:1]  # Curiosity, not a clock.
            choice = self.control.choose("sleep",signals,tuple(new) or SLEEPING)
            self.tried.add((state,choice["action"]))
            self.cost["control"] += choice["work"]
            self.pending.append((choice,t,sum(self.cost.values())))
            if choice["action"]=="sleep":
                self.events["suenos_elegidos"] += not new
                self.sleep()
        self.cost["control"] += self.control.second.work-before

    def rehearse(self, state, outcome, past, out):
        """Answer a remembered use again without its own episode. Never recorded as an outcome."""
        meter,seen = Meter(WORK),{}
        own = next((i for i,(s,_,p) in enumerate(past) if s==state and p==outcome),None)
        rows = [(frozenset(self.view(items,(),seen,out).items()),p)
                for i,(_,items,p) in enumerate(past) if i!=own]
        here = self.view(json.loads(state).items(),(),seen,out)
        found = ip.pertinent(here,rows,meter,**self.options)
        self.cost["sueno"] += meter.used
        return found["progress"]>=.5

    def sleep(self):
        """Try to do without what served least. A remembered need, however rare, prevents it."""
        self.events["suenos"] += 1
        start,read = self.cost["sueno"],self.cost["contenido"]
        past = [(s,json.loads(s).items(),p) for s,p,_ in self.evidence]
        live = ({key(n) for _,items,_ in past for n,_ in items} | set(self.slot))-self.out
        meter = Meter(WORK)
        meter.take(len(past))
        focus = tr.attend({k:-self.served[k] for k in live},meter)
        self.cost["sueno"] += meter.used
        for k in [f.key for f in focus]:
            spare = True
            for state,outcome in self.witness.get(k,())[:] if self.protect else ():
                if self.cost["sueno"]-start+2*WORK>SLEEP:
                    spare = False
                elif self.rehearse(state,outcome,past,self.out|{k})==outcome:
                    continue
                elif self.rehearse(state,outcome,past,set())==outcome:
                    spare = False  # It may need company that is inhibited: that is no reason to lose it.
                else:  # It would not help today even with everything in sight.
                    self.witness[k].remove((state,outcome))
                    self.write("""UPDATE r_testigo SET activo=0 WHERE rowid=(SELECT MIN(rowid) FROM r_testigo
                        WHERE activo=1 AND clave=? AND senales=? AND resultado=?)""",k,state,outcome)
                if not spare:
                    break
            if spare:
                self.out.add(k)
                self.mark("inhibe",k,"comprimida" if k in self.slot else "inhibida")
        self.served = Counter({k:n//2 for k,n in self.served.items()})
        self.cost["sueno"] += self.cost["contenido"]-read  # Content inspected while asleep.
        self.cost["contenido"] = read

    def active(self, evidence):
        """Relations that remain in play in the retained episodes. Measuring is free."""
        saved = self.cost.copy(),dict(self.known)
        try:
            return sum(len(self.view(json.loads(s).items(),(),{},self.out)) for s,_,_ in evidence)
        finally:
            self.cost,self.known = saved


def pages(db):
    return db.execute("PRAGMA page_count").fetchone()[0]*db.execute("PRAGMA page_size").fetchone()[0]


def on_disk(db):
    """Bytes of the real file that this database occupies."""
    db.commit()
    with TemporaryDirectory() as folder:
        path = Path(folder)/"copia.sqlite"
        copy = sqlite3.connect(path)
        try:
            db.backup(copy)
        finally:
            copy.close()
        return path.stat().st_size


def snapshot(arm, evidence):
    form,own = arm.form,isinstance(arm,Keep)
    return dict(arm.memory(),episodios=len(evidence),
                elementos_guardados=sum(len(json.loads(s)) for s,_,_ in evidence),
                elementos_activos=arm.active(evidence) if own else sum(len(json.loads(s)) for s,_,_ in evidence),
                inhibidas=len(arm.out) if own else 0,
                conservadas=sum(k not in arm.out for k in arm.slot) if own else 0,
                sqlite_paginas_bytes=pages(form.engine.db)+pages(form.table.db)+(pages(arm.engine.db) if arm.engine else 0))


def simulate(seed, flow, arms=None, spoil=None):
    """Every arm on the same evidence. `spoil` only serves the tests to alter outcomes."""
    stream,cases = scenario(seed,flow)
    arms = arms or FLOWS[flow]
    forms = {f:ip.Form(f,seed) for f in dict.fromkeys(f for _,f in arms)}
    team = {f"{o}/{f}":(Keep if o in PIECES else ip.Arm)(o,forms[f]) for o,f in arms}
    rows,probes,memory = {a:[] for a in team},{a:[] for a in PROBED if a in team},{}
    for (x,_),case in zip(stream,cases):
        t,outcome = case.t,case.vale if spoil is None else spoil(case)
        new = {f for f,form in forms.items() if f!="explicita" and id(x) not in form.held}
        signals = {f:form.encode(x) for f,form in forms.items()}
        evidence = {f:form.evidence() for f,form in forms.items()}
        for name,arm in team.items():
            kind = arm.form.kind
            if isinstance(arm,Keep) and kind in new:
                arm.build([n for n in signals[kind] if ":" in n])
            rows[name].append(arm.use(t,signals[kind],evidence[kind]))
            rows[name][-1].setdefault("claves",len(signals[kind]))
        if flow=="fuerza" and ip.late(case) and t%4==0:
            for name,found in probes.items():
                arm,plain = team[name],team[name].last["vale"]
                found.append((arm.probe(ip.flip(x,case.decisivo[0]))!=plain,
                              arm.probe(ip.flip(x,case.distractor[0]))==plain))
        for arm in team.values():
            arm.learn(outcome)
        for f,form in forms.items():
            form.record(signals[f],outcome)
        if (t+1)%64==0:
            memory[str(t+1)] = {n:snapshot(a,a.form.evidence()) for n,a in team.items()}
    shared = {f:on_disk(form.engine.db)+on_disk(form.table.db) for f,form in forms.items()}
    cost,files = {},{}
    for name,arm in team.items():
        registration = arm.form.cost["registro"]
        parts = dict(registro=registration,contenido=sum(arm.form.cost.values())-registration+arm.cost["contenido"],
                     **{k:arm.cost[k] for k in ("logica","control","retencion","sueno")})
        cost[name] = dict(parts,total=sum(parts.values()))
        files[name] = shared[arm.form.kind]+(on_disk(arm.engine.db) if arm.engine else 0)
    result = dict(casos=cases,filas=rows,sondas=probes,memoria=memory,coste=cost,archivo_bytes=files,
                  segundos={n:a.seconds for n,a in team.items()},
                  eventos={n:dict(a.events) for n,a in team.items() if isinstance(a,Keep)},
                  registro={n:a.log for n,a in team.items() if isinstance(a,Keep)})
    for db in [a.engine for a in team.values() if a.engine]+[f.engine for f in forms.values()]:
        db.close()
    for form in forms.values():
        form.table.db.close()
    return result


# --- Measures. ---

EVENTS = ("suenos","suenos_elegidos","inhibe","conserva","restaura","encendidos","expansion_util",
          "expansion_danina","recuperacion_util","recuperacion_danina")


def measure(flow, cases, rows):
    if flow!="retorno":
        return ip.measure(flow,cases,rows)
    data = [(c,r,r["vale"]==c.vale) for c,r in zip(cases,rows)]
    score = lambda test: ip.balanced([(ok,c.vale) for c,_,ok in data if test(c)])
    plain = lambda test: lp.rate(ok for c,_,ok in data if test(c))
    # Report the broader rare subgroup separately from the discriminating subset.
    fits = lambda c: c.decisive_rare and c.t>=BACK[0]-TAIL
    return dict(precision=plain(lambda c: True),equilibrada=score(lambda c: True),
                **{f"fase{i+1}":score(lambda c: phase(c.t)==i and settled(c.t)) for i in range(3)},
                vuelta=score(lambda c: phase(c.t)==2 and not settled(c.t)),
                rara_presente=plain(lambda c: c.rara and c.t>=BACK[0]-TAIL),
                rara=plain(fits),casos_raros=sum(map(fits,cases)),
                rara_inhibida=lp.rate(c.senal in r.get("fuera",()) for c,r,_ in data),
                usa_decisivo=lp.rate(ip.used(r,c.decisivo) for c,r,_ in data if settled(c.t)),
                regiones_abiertas=round(sum(r["abre"] for r in rows)/len(rows),3))


def play(job):
    (seed,flow),clock = job,perf_counter()
    run = simulate(seed,flow)
    change = BACK[0] if flow=="retorno" else CHANGE
    measures = {}
    for a,rows in run["filas"].items():
        measures[a] = m = dict(measure(flow,run["casos"],rows),coste=run["coste"][a],
                               memoria={t:v[a] for t,v in run["memoria"].items()},
                               claves_por_uso=round(sum(r["claves"] for r in rows)/len(rows),3))
        if a in run["eventos"]:
            m["eventos"] = {k:int(run["eventos"][a].get(k,0)) for k in EVENTS}
            m["eventos"]["recuperacion_util_tras_cambio"] = sum(
                bool(r.get("recupera")) for c,r in zip(run["casos"],rows) if c.t>=change)
    out = dict(semilla=seed,flujo=flow,medidas=measures,segundos=run["segundos"],archivo_bytes=run["archivo_bytes"])
    if flow=="fuerza":
        # `ip.compare` reads three resolutions of one operator under the name `contextual`.
        out["pareada"] = {op:ip.compare(run["casos"],{f"contextual/{f}":run["filas"][f"{op}/{f}"] for f in ip.FORMS})
                          for op in ("contextual","sin_arbitro","retencion")}
        out["sondas"] = {a:dict(cambia_con_decisivo=lp.rate(p for p,_ in v),
                                resiste_distractor=lp.rate(p for _,p in v)) for a,v in run["sondas"].items()}
    out["proceso"] = perf_counter()-clock
    return out


def keeps(one, other, margin):
    """Not worse: on average within the margin, and within twice in seven of every eight seeds."""
    gaps = [a-b for a,b in zip(one,other) if a is not None and b is not None]
    value = round(sum(gaps)/len(gaps),3) if gaps else None
    return dict(abre=bool(gaps) and value>=-margin and sum(g>=-2*margin for g in gaps)>=most(one),
                diferencia=value,semillas=len(gaps))


def most(seeds):
    return -(-7*len(seeds)//8)


def judge(by, paired):
    """Criteria of the protocol, written before any run. Each one is judged on its own."""
    get = lambda flow,arm,name: [m[name] for m in by[flow][arm]]
    total = lambda flow,arm: ip.mean([m["coste"]["total"] for m in by[flow][arm]])
    event = lambda flow,arm,name: [m["eventos"][name] for m in by[flow][arm]]
    active = lambda flow,arm: ip.mean([m["memoria"][str(USES)]["elementos_activos"]/
                                       max(1,m["memoria"][str(USES)]["episodios"]) for m in by[flow][arm]])
    main = {"anterior":"precision","fuerza":"asentada","retorno":"equilibrada"}
    r,e,b,x = "retencion/referencia","retencion/explicita","sin_arbitro/referencia","sin_arbitro/explicita"
    ab = lambda name: f"{name}/referencia"

    def cheaper(flow, one, other):
        a,c = total(flow,one),total(flow,other)
        return dict(abre=a<c,razon=round(a/c,3))

    def lighter(flow, one, other):
        a,c = active(flow,one),active(flow,other)
        return dict(abre=a<=.8*c,razon=round(a/c,3))
    named = dict(
        C_capacidad={f"{f}_{k}":keeps(get(f,one,m),get(f,base,m),.03) for f,m in main.items()
                     for k,one,base in (("referencia",r,b),("explicita",e,x))},
        P_prescinde={f"{f}_{k}":lighter(f,one,base) for f in ("fuerza","retorno")
                     for k,one,base in (("referencia",r,b),("explicita",e,x))},
        A_abstraccion=dict(aprende_que_conservar=ip.advantage(get("fuerza",r,"asentada"),
                                                             get("fuerza",ab("sin_abstraccion"),"asentada"),.03),
                           supera_a_base=ip.advantage(get("fuerza",r,"asentada"),get("fuerza",b,"asentada"),.03)),
        I_resoluciones=dict(cerca=(lambda gap: dict(abre=gap<=.05,diferencia=gap))(
                                round(abs(ip.mean(get("fuerza",e,"asentada"))-ip.mean(get("fuerza",r,"asentada"))),3)),
                            juntas=(lambda v: dict(abre=(v or 0)>=.8,valor=v))(
                                ip.mean([p["retencion"]["conjunto_sin_opaca"] for p in paired])),
                            supera_a_opaca=ip.advantage(get("fuerza",r,"asentada"),
                                                       get("fuerza","retencion/opaca","asentada"),.1)),
        S_sueno=dict(**{f"abarata_{f}":cheaper(f,r,ab("sin_sueno")) for f in ("fuerza","retorno")},
                     **{f"conserva_{f}":keeps(get(f,r,main[f]),get(f,ab("sin_sueno"),main[f]),.03)
                        for f in ("fuerza","retorno")},
                     elegido=(lambda n: dict(abre=sum(v>0 for v in n)>=most(n),media=ip.mean(n)))(
                         event("retorno",r,"suenos_elegidos")),
                     no_peor_que_horario=keeps(get("retorno",r,"equilibrada"),
                                              get("retorno",ab("sueno_fijo"),"equilibrada"),.03),
                     mas_barato_que_horario=cheaper("retorno",r,ab("sueno_fijo"))),
        R_raras=dict(conserva=keeps(get("retorno",r,"rara"),get("retorno",ab("sin_sueno"),"rara"),.05),
                     por_proteccion=ip.advantage(get("retorno",r,"rara"),get("retorno",ab("sin_proteccion"),"rara"),.05)),
        V_reactivacion=dict(vuelve_mejor=ip.advantage(get("retorno",r,"fase3"),
                                                     get("retorno",ab("sin_reactivacion"),"fase3"),.05),
                            recupera=(lambda n: dict(abre=sum(v>0 for v in n)>=most(n),media=ip.mean(n)))(
                                event("retorno",r,"recuperacion_util_tras_cambio")),
                            mas_util_que_danina=(lambda u,d: dict(abre=u>d,util=u,danina=d))(
                                *(sum(event("retorno",r,k)) for k in ("recuperacion_util","recuperacion_danina")))),
        T_estricta=dict(experiencia_ayuda=ip.advantage(get("estricta",r,"inmediata"),
                                                      get("estricta_ingenua",r,"inmediata"),.05)),
        E_coste={f"{f}_{k}":dict(cheaper(f,r,base),conserva=keeps(get(f,r,m),get(f,base,m),.03)["abre"])
                 for f,m in main.items() for k,base in (("base",b),("f6fbd42",ab("contextual")))})
    for row in named["E_coste"].values():
        row["abre"] = row["abre"] and row["conserva"]
    pieces = {a:{f:ip.advantage(get(f,r,main[f]),get(f,ab(a),main[f]),.03) for f in ("fuerza","retorno")}
              for a in PIECES if a!="retencion"}
    return dict({k:dict(abre=all(v["abre"] for v in c.values()),criterios=c) for k,c in named.items()},
                piezas_que_aportan=pieces)


def run(seeds=SEEDS, workers=WORKERS):
    jobs,clock = [(s,f) for f in FLOWS for s in seeds],perf_counter()
    if workers>1:
        pool = ProcessPoolExecutor(workers)
        try:
            runs = list(pool.map(play,jobs,timeout=SECONDS))
        finally:
            pool.shutdown(wait=False,cancel_futures=True)
    else:
        runs = list(map(play,jobs))
    seconds = perf_counter()-clock
    of = {f:[r for r in runs if r["flujo"]==f] for f in FLOWS}
    by = {f:{a:[r["medidas"][a] for r in rs] for a in rs[0]["medidas"]} for f,rs in of.items()}
    paired,probes = ([r[k] for r in of["fuerza"]] for k in ("pareada","sondas"))
    worst = lambda name,join: {f:{a:join(r[name][a] for r in rs) for a in rs[0][name]} for f,rs in of.items()}
    return dict(semillas=list(seeds),usos=USES,criterios=judge(by,paired),
                media={f:{a:ip.mean(v) for a,v in arms.items()} for f,arms in by.items()},
                pareada=dict(media=ip.mean(paired),por_semilla=paired),
                sondas=dict(media=ip.mean(probes),por_semilla=probes),por_semilla=by,
                medidas=dict(segundos_total=round(seconds,2),dentro_de_presupuesto=seconds<=SECONDS,
                             segundos_de_proceso=round(sum(r["proceso"] for r in runs),2),
                             segundos=worst("segundos",lambda v: round(sum(v),2)),
                             archivo_bytes_max=worst("archivo_bytes",max)))


def main(argv):
    target = HERE/"results.json"
    if "--ensayo" in argv:  # Debug the instrument on a seed that is never measured.
        report = run((DEBUG,))
        for name,value in report["criterios"].items():
            print(name,json.dumps(value))
        for flow,arms in report["media"].items():
            for arm,value in arms.items():
                print(flow,arm,json.dumps(dict(value,memoria=value["memoria"][str(USES)])))
        for name in ("pareada","sondas","medidas"):  # Time and bytes go last.
            print(name,json.dumps(report[name].get("media",report[name])))
        return 0
    if "--check" in argv and not target.exists():
        print("falta results.json")
        return 1
    report = run()
    if "--check" in argv:
        same = ip.comparable(report)==ip.comparable(json.loads(target.read_text(encoding="utf-8")))
        print("coincide" if same else "NO coincide")
        return 0 if same else 1
    target.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=1)+"\n",
                      encoding="utf-8",newline="\n")
    print(json.dumps(dict(criterios=report["criterios"],segundos=report["medidas"]["segundos_total"]),
                     ensure_ascii=False,indent=1))
    return 0


if __name__=="__main__":
    raise SystemExit(main(sys.argv[1:]))
