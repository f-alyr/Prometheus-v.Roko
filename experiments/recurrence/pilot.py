"""Do procedures, heuristics and self-regulation emerge from forming objects recurrently?

Protocol in PROTOCOL.md. Run with: py -3.12 experiments/recurrence/pilot.py [--check|--ensayo]
The engine is not modified. The control is `sin_sueno` of the retention pilot, as it is. The
engine sees scenes and the operations executed in them, and predicts each one beforehand.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
import importlib.util
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent


def _previous():
    """The previous pilot under its own name: every file is called pilot.py."""
    name = "retention_pilot"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,HERE.parent/"retention"/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


rp = _previous()
ip,lp,tr = rp.ip,rp.lp,rp.tr
from micro_cognitive_engine.associative import Meter
from micro_cognitive_engine.metacognition import MEMORY, WORK

SEEDS,DEBUG = tuple(range(60,68)),102
TASKS,HALF,BACK = rp.USES,rp.CHANGE,rp.BACK  # As in the retention pilot.
SETTLE,FIRST = 16,8      # Tasks after each change left apart, and first ones in a new domain.
WORKERS,SECONDS = 4,240
END,NEW = "fin","nueva"  # A boundary, and an operation not seen before in this task.
NAMES,ROLES = "nombres","roles"

PIECES = dict(control="",provisional="P",latencia="L",sueno="S",relacional="R",completa="PLSR",
              sin_provisional="LSR",sin_latencia="PSR",sin_sueno="PLR",sin_relacional="PLS",
              sueno_siempre="PLRZ")  # Z: sleeps after every task.
ARMS = (("estable","referencia"),*((a,"referencia") for a in PIECES),
        ("control","explicita"),("completa","explicita"),("completa","opaca"))
STRICT = (*((a,"referencia") for a in ("control","relacional","completa","sin_relacional")),("completa","explicita"))
FLOWS = dict(familia=ARMS,retorno=ARMS,estricta=STRICT,estricta_ajena=STRICT,estricta_ingenua=STRICT)


# --- Worlds: ground truth. An arm only receives the scene and the operations. ---

@dataclass(frozen=True)
class Task:
    """What the evaluator knows. `kinds` says what each step was."""
    t: int
    ops: tuple
    kinds: tuple
    fits: bool       # Value of the decisive trait: which variation applies.
    usual: bool      # The distractor shows its frequent value.
    rare: bool
    scene: str       # Full content, to know whether it was seen before.


class Domain(lp.World):
    """One procedure family: a skeleton with repetitions, a variation and an exception."""

    def __init__(self, seed, name, shape, flow=""):
        self.rng,self.shape,self.flow = Random(f"recurrencia/{seed}/{name}"),shape,flow
        rng,label = self.rng,lambda: ip.ref.label(self.rng)
        self.context,self.length,self.noise,self.rare = (label(),label()),label(),label(),label()
        self.traits = [(label(),label()) for _ in range(ip.REGIONS)]
        self.code = rng.sample([(a,b) for a in (False,True) for b in (False,True)],2)
        self.pair = [(i,rng.randrange(2),rng.random()<.5) for i in rng.sample(range(ip.REGIONS),2)]
        self.steps,self.variants,self.exception = (label(),label()),(label(),label()),label()

    def make(self, t):
        rng = self.rng
        context = rng.randrange(2)
        second = sum(t>=b for b in BACK)==1 if self.flow=="retorno" else context==(t>=HALF)
        decisive,distractor = self.pair[::-1] if second else self.pair
        flags = [[rng.random()<.5 for _ in range(2)] for _ in range(ip.REGIONS)]
        fits,usual,rare = rng.random()>=.5,rng.random()<ip.FREQUENT,rng.random()<rp.RARE
        for (i,j,value),holds in ((decisive,fits),(distractor,usual)):
            flags[i][j] = value is holds
        long = rng.random()<.5
        regions = tuple(tuple(self.leaf(self.traits[i][j%2],flags[i][j%2])
                              for j in range(16 if long else 2)) for i in range(ip.REGIONS))
        exterior = {**dict(zip(self.context,self.code[context])),self.length:long,
                    self.noise:rng.random()<.5,self.rare:rare}
        x = lp.Trajectory("",exterior,regions,fits,1,long)
        rest = (self.exception,) if rare else tuple(self.steps[i] for i in self.shape)
        ops = (*self.steps,self.variants[fits],*rest,END)
        kinds = ("comun","comun","variacion",*(("excepcion","comun") if rare else ("comun",)*3))
        return x,Task(t,ops,kinds,fits,usual,rare,json.dumps([exterior,flags],sort_keys=True))


def scenario(seed, flow):
    shapes = [(0,1),(1,0)]
    if not flow.startswith("estricta"):
        world = Domain(seed,flow,shapes[seed%2],flow)
        return [world.make(t) for t in range(TASKS)]
    # The destination is the same whatever came before it, if anything did.
    shape = shapes[seed%2]
    source = Domain(seed,"origen",shape[::-1] if flow=="estricta_ajena" else shape)
    target = Domain(seed,"destino",shape)
    before = [] if flow=="estricta_ingenua" else [source.make(t) for t in range(HALF)]
    return before+[target.make(t) for t in range(HALF,TASKS)]


# --- One description of a step, with names or only with what repeats. ---

def describe(level, signals, ops):
    """State before the next operation, and the operation it follows."""
    if level==ROLES:
        order = list(dict.fromkeys(ops))
        signals,ops = {},[f"r{order.index(o)}" for o in ops]
    past = {f"ante{k}={ops[-k] if len(ops)>=k else ''}":True for k in (2,3)}  # The start is also seen.
    return {**signals,**past},ops[-1] if ops else ""


def target(level, ops, op):
    if level==NAMES or op==END:
        return op
    order = list(dict.fromkeys(ops))
    return f"r{order.index(op)}" if op in order else NEW


class Log:
    """Every experience, stored once per representation and never deleted."""

    def __init__(self, form):
        self.form,self.after,self.usual,self.n = form,defaultdict(list),defaultdict(Counter),0
        form.engine.db.execute("CREATE TABLE p_episodio(id INTEGER PRIMARY KEY,senales TEXT,operaciones TEXT)")

    def add(self, signals, ops):
        self.n += 1
        with self.form.engine.db as db:
            db.execute("INSERT INTO p_episodio VALUES(?,?,?)",(self.n,json.dumps(signals),json.dumps(ops)))
        self.form.cost["registro"] += 1+len(signals)+len(ops)
        for level in (NAMES,ROLES):
            for i,op in enumerate(ops):
                state,group = describe(level,signals,ops[:i])
                self.after[level,group].append((json.dumps(state,sort_keys=True),target(level,ops[:i],op),self.n))
                self.usual[level,group].update(state.items())


def reliable(outcomes):
    return (1+sum(outcomes))/(2+len(outcomes))>=lp.SURE


@dataclass(eq=False)
class Object:
    """What was common to several experiences of one step, and how far it was seen to hold."""
    id: int
    group: tuple
    conditions: dict
    value: str
    status: str = "provisional"
    hits: int = 0
    misses: int = 0
    recent: list = field(default_factory=list)
    border: set = field(default_factory=set)  # Values present when it was right.


def pick(objects, here):
    """The most specific that applies. Two equally specific that disagree say nothing."""
    fits = [o for o in objects if o.conditions.items()<=here.items()]
    size = max((len(o.conditions) for o in fits),default=0)
    top = [o for o in fits if len(o.conditions)==size]
    return top[-1] if len({o.value for o in top})==1 else None


class Mind:
    """The same question at every level, plus the pieces under test."""

    def __init__(self, operator, log):
        self.pieces,self.log = PIECES.get(operator,""),log
        self.arm = (ip.Arm if operator=="estable" else rp.Keep)("estable" if operator=="estable" else "sin_sueno",log.form)
        self.active,self.index = defaultdict(list),{}
        self.strength = {}                    # (group, trait, value) -> [right, wrong] when it was used.
        self.fails,self.dirty,self.wrong = Counter(),set(),{}
        self.pending,self.tried,self.mean,self.doubt = None,set(),0.,False
        self.events,self.decisions,self.seconds,self.tasks = Counter(),[],0.,0
        if self.pieces:
            for table in ("p_objeto(id INTEGER PRIMARY KEY,nivel TEXT,tras TEXT,condiciones TEXT,sigue TEXT,"
                          "estado TEXT,aciertos INTEGER,fallos INTEGER,ultimos TEXT,frontera TEXT)",
                          "p_procedencia(objeto INTEGER,episodio INTEGER,acierto INTEGER,PRIMARY KEY(objeto,episodio,acierto))",
                          "p_fuerza(nivel TEXT,tras TEXT,rasgo TEXT,valor INTEGER,aciertos INTEGER,fallos INTEGER,"
                          "PRIMARY KEY(nivel,tras,rasgo,valor))"):
                self.arm.engine.db.execute("CREATE TABLE "+table)

    @property
    def cost(self):
        return self.arm.cost

    def write(self, sql, rows):
        with self.arm.engine.db as db:
            db.executemany(sql,rows)
        self.cost["registro"] += len(rows)

    def plain(self, state):
        """What is visible of a state without opening anything new."""
        return self.arm.view(state.items(),(),{},set()) if isinstance(self.arm,rp.Keep) else state

    # Awake: predict one step.

    def predict(self, signals, ops):
        self.asked = []
        op,sure = self.guess(NAMES,signals,ops)
        if "R" in self.pieces and not sure:
            role,firm = self.guess(ROLES,signals,ops)
            if firm and role!=NEW:
                op = role if role==END else list(dict.fromkeys(ops))[int(role[1:])]
                self.events["por_forma"] += 1
        self.doubt = self.doubt or not sure
        return op

    def guess(self, level, signals, ops):
        """Of all that followed this operation, what comes now? One question at a time."""
        state,last = describe(level,signals,ops)
        group = level,last
        rows = self.log.after[group][-MEMORY:]
        self.cost["logica"] += 1
        if not rows:
            return None,False
        here = self.plain(state)
        turn = dict(group=group,here=here,questions=[],object=None,rows=rows,out=set())
        self.asked.append(turn)
        if self.active[group]:
            self.cost["logica"] += sum(1+len(o.conditions) for o in self.active[group])+len(here)
            found = pick(self.active[group],here)
            if found and reliable(found.recent) and here.items()<=found.border:
                turn.update(object=found,value=found.value)
                self.events["por_objeto"] += 1
                return found.value,True
        count = Counter(n for _,n,_ in rows)
        options = sorted(count,key=lambda n: (-count[n],n))
        self.cost["logica"] += len(rows)
        if len(options)==1:
            turn["value"] = options[0]
            return options[0],reliable([True]*len(rows))
        if "L" in self.pieces:
            turn["out"] = self.latent(group,here)
        sure = True
        for option in options[:-1]:
            if isinstance(self.arm,rp.Keep):
                self.arm.out = set(turn["out"])
            self.arm.wrong = self.wrong.get(group,False)  # Its last error after this same operation.
            answer = self.arm.use(self.tasks,state,[(s,int(n==option),0) for s,n,_ in rows])
            turn["questions"].append((option,answer,getattr(self.arm,"now",None)))
            sure = sure and not answer.get("duda",False)
            if answer["vale"]:
                break
        else:
            option = options[-1]
        turn["value"] = option
        return option,sure

    def latent(self, group, here):
        """Usual values that never served here are not compared now. Nothing stored changes."""
        self.cost["logica"] += len(here)
        served = {n for n,v in here.items() if (s:=self.strength.get((group,n,v))) and s[0]>s[1]}
        total,usual = len(self.log.after[group]),self.log.usual[group]
        out = {rp.key(n) for n,v in here.items() if n not in served and 2*usual[n,v]>total} if served else set()
        self.events["latentes"] += len(out)
        return out

    def observe(self, ops, op, episode):
        """The operation that really followed judges everything that was asked about it."""
        for turn in self.asked:
            level = turn["group"][0]
            truth,right = target(level,ops,op),turn["value"]==target(level,ops,op)
            path = {n for _,a,_ in turn["questions"] for n,_ in a["path"] if n!=ip.RECENT}
            for option,answer,now in turn["questions"]:
                self.arm.last,self.arm.now = answer,now
                if isinstance(self.arm,rp.Keep):
                    self.arm.out = set(turn["out"])
                    self.arm.spent = sum(self.cost.values())
                self.arm.learn(option==truth)
            if isinstance(self.arm,rp.Keep):
                self.arm.out = set()
            self.wrong[turn["group"]] = not right
            self.dirty.add(turn["group"])
            self.fails[turn["group"]] += not right
            if "L" in self.pieces:
                self.credit(turn,path,right)
            if turn["object"]:
                self.settle(turn,right,episode)
            elif "P" in self.pieces and right and path<=turn["here"].keys():
                self.shape(turn["group"],{n:turn["here"][n] for n in sorted(path)},truth,"provisional",
                           self.seen(turn["rows"]),(turn["here"],episode))

    def credit(self, turn, path, right):
        changed = []
        for n in sorted(path & turn["here"].keys()):
            key = turn["group"],n,turn["here"][n]
            record = self.strength.setdefault(key,[0,0])
            record[not right] += 1
            changed.append((*turn["group"],n,turn["here"][n],*record))
        if changed:
            self.write("INSERT OR REPLACE INTO p_fuerza VALUES(?,?,?,?,?,?)",changed)

    # Objects: the same structure awake and asleep.

    def seen(self, rows):
        return [(self.plain(json.loads(s)),n,e) for s,n,e in rows]

    def shape(self, group, conditions, value, status, rows, now=None):
        """Create or renew an object from the observations that it covers."""
        self.cost["registro"] += len(rows)
        covered = [(h,n==value,e) for h,n,e in rows if conditions.items()<=h.items()]
        if now:
            covered.append((now[0],True,now[1]))
        key = group,json.dumps(conditions,sort_keys=True),value
        o = self.index.get(key)
        if o is None:
            o = self.index[key] = Object(len(self.index)+1,group,conditions,value)
        if o not in self.active[group]:
            self.active[group].append(o)
            o.status = status
        elif status=="fijada":
            o.status = status
        o.hits,o.misses = (max(a,sum(ok is side for _,ok,_ in covered)) for a,side in ((o.hits,True),(o.misses,False)))
        o.recent = [ok for _,ok,_ in covered][-tr.CAPACITY:]
        o.border = o.border.union(*(h.items() for h,ok,_ in covered if ok))
        self.save(o)
        self.write("INSERT OR IGNORE INTO p_procedencia VALUES(?,?,?)",[(o.id,e,ok) for _,ok,e in covered])
        return o

    def save(self, *objects):
        self.write("INSERT OR REPLACE INTO p_objeto VALUES(?,?,?,?,?,?,?,?,?,?)",
                   [(o.id,*o.group,json.dumps(o.conditions),o.value,o.status,o.hits,o.misses,
                     json.dumps(o.recent),json.dumps(sorted(o.border))) for o in objects])

    def settle(self, turn, right, episode):
        o = turn["object"]
        o.hits += right
        o.misses += not right
        o.recent = [*o.recent,right][-tr.CAPACITY:]
        if right:
            o.border |= turn["here"].items()
        self.events["objeto_falla"] += not right
        self.save(o)
        self.write("INSERT OR IGNORE INTO p_procedencia VALUES(?,?,?)",[(o.id,episode,right)])

    # Asleep: what is common first, and differences only where it fails.

    def sleep(self):
        """Contrast and compress. Rehearsals never count as outcomes."""
        self.events["suenos"] += 1
        before = Counter(self.cost)
        for group in sorted(self.dirty,key=lambda g: (-self.fails[g],g)):
            if self.cost.total()-before.total()+WORK>rp.SLEEP:
                break
            rows = self.seen(self.log.after[group][-MEMORY:])
            sets = [(frozenset(h.items()),n) for h,n,_ in rows]
            count = Counter(n for _,n in sets)
            family = [Object(0,group,{},min(count,key=lambda n: (-count[n],n)))]

            def errors(objects):
                self.cost["sueno"] += len(rows)
                return [i for i,(h,n,_) in enumerate(rows) if (o:=pick(objects,h)) is None or o.value!=n]
            wrong,tried,whole = errors(family),set(),True
            while left:=[i for i in wrong if i not in tried]:
                if self.cost.total()-before.total()+WORK>rp.SLEEP:
                    whole = False
                    break
                here,value,_ = rows[left[-1]]
                tried.add(left[-1])
                meter = Meter(WORK)
                path = ip.pertinent(here,[(s,n==value) for s,n in sets],meter)["path"]
                self.cost["sueno"] += meter.used
                conditions = {n:here[n] for n,_ in path if n!=ip.RECENT}
                if not conditions:
                    continue
                more = [*family,Object(0,group,conditions,value)]
                if len(now:=errors(more))<len(wrong):
                    family,wrong = more,now
            if whole:
                self.dirty.discard(group)
                self.fails[group] = 0
            if len(wrong)<=len(errors(self.active[group])):
                kept = [self.shape(group,o.conditions,o.value,"fijada",rows) for o in family]
                old = [o for o in self.active[group] if not any(o is k for k in kept)]
                for o in old:
                    o.status = "inactiva"  # Still stored, with its provenance.
                self.save(*old)
                self.active[group] = kept
                self.events["fijadas"] += len(kept)
                self.events["comprimidas"] += len(old)
        spent = self.cost.total()-before.total()  # Reading and writing while asleep is sleep.
        self.cost.clear()
        self.cost.update(before)
        self.cost["sueno"] += spent

    def close(self, right, work):
        """Natural end of a task: judge the previous decision with it, and take another."""
        self.tasks += 1
        signals = dict(sorpresa=not right,duda=self.doubt,carga=work>self.mean)
        self.mean += (work-self.mean)/self.tasks
        if "Z" in self.pieces:
            return self.sleep()
        if "S" not in self.pieces:
            return
        control = self.arm.control
        before = control.second.work
        if self.pending:
            choice,start,explored = self.pending
            control.learn(choice,right,int(self.cost.total()+self.log.form.cost.total()-start))
            self.cost["control"] += 1
            self.decisions.append((choice["action"],right,explored))
        state = json.dumps(signals)
        new = [a for a in rp.SLEEPING if (state,a) not in self.tried][:1]
        start = self.cost.total()+self.log.form.cost.total()
        choice = control.choose("sleep",signals,tuple(new) or rp.SLEEPING)
        self.tried.add((state,choice["action"]))
        self.cost["control"] += choice["work"]+control.second.work-before
        self.pending = choice,start,bool(new)
        if choice["action"]=="sleep":
            self.sleep()


def simulate(seed, flow, arms=None, spoil=None):
    """Every arm lives the same tasks. `spoil` only serves the tests to alter operations."""
    stream,arms = scenario(seed,flow),arms or FLOWS[flow]
    logs = {f:Log(ip.Form(f,seed)) for f in dict.fromkeys(f for _,f in arms)}
    team = {f"{o}/{f}":Mind(o,logs[f]) for o,f in arms}
    rows = {a:[] for a in team}
    for x,task in stream:
        ops = task.ops if spoil is None else spoil(task)
        start = {a:m.cost.total()+m.log.form.cost.total() for a,m in team.items()}
        signals = {f:log.form.encode(x) for f,log in logs.items()}
        for name,mind in team.items():
            clock,form = perf_counter(),mind.log.form
            if isinstance(mind.arm,rp.Keep) and form.kind!="explicita":
                mind.arm.build([n for n in signals[form.kind] if ":" in n])
            guesses,opened,formed,mind.doubt = [],0,[],False
            for i,op in enumerate(ops):
                guesses.append(mind.predict(signals[form.kind],ops[:i]))  # Before knowing `op`.
                opened += sum(a["abre"] for turn in mind.asked for _,a,_ in turn["questions"])
                formed.append(any(turn["object"] and turn["group"][0]==NAMES for turn in mind.asked))
                if "R" in mind.pieces:
                    mind.cost["registro"] += 1  # Describing the step without names.
                mind.observe(ops[:i],op,mind.log.n+1)
            rows[name].append(dict(dice=guesses,abre=opened,objeto=formed))
            mind.seconds += perf_counter()-clock
        for f,log in logs.items():
            log.add(signals[f],ops)
        # No arm can see the current observations before predicting. Sleep can.
        for name,mind in team.items():
            clock = perf_counter()
            work = mind.cost.total()+mind.log.form.cost.total()-start[name]
            mind.close(rows[name][-1]["dice"]==list(ops),work)
            mind.seconds += perf_counter()-clock
    shared = {f:rp.on_disk(log.form.engine.db)+rp.on_disk(log.form.table.db) for f,log in logs.items()}
    cost,store = {},{}
    for name,mind in team.items():
        form = mind.log.form
        teaching = form.cost["registro"]
        parts = dict(ensenanza=teaching,contenido=form.cost.total()-teaching+mind.cost["contenido"],
                     registro=mind.cost["registro"]+mind.cost["retencion"],
                     **{k:mind.cost[k] for k in ("logica","control","sueno")})
        cost[name] = dict(parts,total=sum(parts.values()))
        own = mind.arm.engine
        size = lambda table: own.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] if mind.pieces else 0
        store[name] = dict(bytes=shared[form.kind]+(rp.on_disk(own.db) if own else 0),objetos=size("p_objeto"),
                           activos=sum(map(len,mind.active.values())),procedencias=size("p_procedencia"))
    return dict(tareas=[t for _,t in stream],filas=rows,coste=cost,memoria=store,mentes=team,logs=logs)


def finish(run):
    for mind in run["mentes"].values():
        if mind.arm.engine:
            mind.arm.engine.close()
    for log in run["logs"].values():
        log.form.engine.close()
        log.form.table.db.close()


# --- Measures. ---

def measure(flow, tasks, rows):
    changes = (0,*BACK) if flow=="retorno" else (0,HALF) if not flow.endswith("ingenua") else (HALF,)
    since = lambda t: t-max(c for c in changes if c<=t)
    settled = lambda k: since(k.t)>=SETTLE
    data,known = [],set()
    for k,r in zip(tasks,rows):
        data.append((k,[a==b for a,b in zip(r["dice"],k.ops)],k.scene not in known))
        known.add(k.scene)
    whole = lambda test: lp.rate(all(ok) for k,ok,new in data if test(k,new))
    steps = lambda kind,test: [(o,k.fits) for k,ok,_ in data if test(k) for o,s in zip(ok,k.kinds) if s==kind]
    plain = lambda kind,test: lp.rate(o for o,_ in steps(kind,test))
    out = dict(tarea=whole(lambda k,_: settled(k)),inedita=whole(lambda k,new: settled(k) and new),
               variacion=ip.balanced(steps("variacion",settled)),comun=plain("comun",settled),
               critico=plain("variacion",lambda k: settled(k) and k.usual and not k.fits),
               excepcion=plain("excepcion",lambda k: k.t-changes[0]>=SETTLE),
               objeto_en={kind:lp.rate(o for k,r in zip(tasks,rows) if settled(k)
                                       for o,s in zip(r["objeto"],k.kinds) if s==kind)
                          for kind in ("comun","variacion","excepcion")},
               aperturas=round(sum(r["abre"] for r in rows)/len(rows),3))
    after = lambda start: ip.balanced(steps("variacion",lambda k: start<=k.t<start+SETTLE))
    if flow=="familia":
        out["tras_cambio"] = after(HALF)
    elif flow=="retorno":
        out["vuelta"] = after(BACK[1])
    else:
        first = [o for k,ok,_ in data if HALF<=k.t<HALF+FIRST for o in ok]
        out.update(repeticiones_inmediatas=lp.rate(o for k,ok,_ in data if HALF<=k.t<HALF+FIRST
                                                 for i,o in enumerate(ok) if k.ops[i] in k.ops[:i]),
                   inmediata=lp.rate(first),pasos_destino=lp.rate(o for k,ok,_ in data if k.t>=HALF for o in ok))
    return out


EVENTS = ("suenos","fijadas","comprimidas","por_objeto","objeto_falla","por_forma","latentes")


def play(job):
    (seed,flow),clock = job,perf_counter()
    run = simulate(seed,flow)
    measures = {}
    for name,rows in run["filas"].items():
        mind = run["mentes"][name]
        after = lambda action: lp.rate(ok for a,ok,_ in mind.decisions if a==action)
        measures[name] = dict(measure(flow,run["tareas"],rows),coste=run["coste"][name],memoria=run["memoria"][name],
                              eventos=dict({k:int(mind.events[k]) for k in EVENTS},
                                           elegidos=sum(a=="sleep" and not e for a,_,e in mind.decisions)),
                              tras_dormir=after("sleep"),tras_aplazar=after("defer"))
    seconds = {n:m.seconds for n,m in run["mentes"].items()}
    finish(run)
    return dict(semilla=seed,flujo=flow,medidas=measures,segundos=seconds,proceso=perf_counter()-clock)


def judge(by):
    """Criteria of the protocol, written before any run. Each one is judged on its own."""
    get = lambda flow,arm,name: [m[name] for m in by[flow][arm]]
    total = lambda flow,arm: ip.mean([m["coste"]["total"] for m in by[flow][arm]])
    size = lambda flow,arm: ip.mean([m["memoria"]["bytes"] for m in by[flow][arm]])
    ref = lambda name: f"{name}/referencia"
    beats = lambda flow,one,other,name,margin: ip.advantage(get(flow,one,name),get(flow,other,name),margin)
    holds = lambda flow,one,other,name,margin: rp.keeps(get(flow,one,name),get(flow,other,name),margin)

    def less(value, flow, one, other):
        a,b = value(flow,one),value(flow,other)
        return dict(abre=a<b,razon=round(a/b,3))

    def pays(flow, one, other):
        row,kept = less(total,flow,one,other),holds(flow,one,other,"tarea",.03)
        return dict(abre=row["abre"] and kept["abre"],razon=row["razon"],diferencia=kept["diferencia"])
    both,c,b = ("familia","retorno"),ref("completa"),ref("control")
    named = dict(
        G_generaliza={f:beats(f,c,ref("estable"),"inedita",.1) for f in both},
        A_anade={f:beats(f,c,b,"tarea",.03) for f in both},
        C_conserva={f"{f}_{k}_{m}":holds(f,f"completa/{k}",f"control/{k}",m,.03)
                    for f in both for k in ("referencia","explicita") for m in ("tarea","variacion")},
        X_excepcion=dict(**{f:holds(f,c,b,"excepcion",.05) for f in both},vuelta=holds("retorno",c,b,"vuelta",.05)),
        T_transfiere=dict(
            sin_fuente=ip.advantage(get("estricta",c,"inmediata"),get("estricta_ingenua",c,"inmediata"),.05),
            fuente_ajena=ip.advantage(get("estricta",c,"inmediata"),get("estricta_ajena",c,"inmediata"),.05),
            sin_relacional=beats("estricta",c,ref("sin_relacional"),"inmediata",.05)),
        S_sueno={f"{f}_{k}":v for f in both for k,v in dict(
            elegido=(lambda n: dict(abre=sum(x>0 for x in n)>=rp.most(n),media=ip.mean(n)))(
                [m["eventos"]["elegidos"] for m in by[f][c]]),
            frente_a_no_dormir=pays(f,c,ref("sin_sueno")),frente_a_siempre=pays(f,c,ref("sueno_siempre"))).items()},
        K_coste={f:pays(f,c,b) for f in both},
        B_bytes={f:dict(abre=size(f,c)<=size(f,b),razon=round(size(f,c)/size(f,b),3)) for f in both})
    invariant = dict(conserva=dict(abre=all(x["abre"] for x in named["C_conserva"].values())))
    for flow in both:
        explicit = "completa/explicita"
        for metric in ("variacion","tarea"):
            gap = round(abs(ip.mean(get(flow,c,metric))-ip.mean(get(flow,explicit,metric))),4)
            invariant[flow+"_"+metric] = dict(abre=gap<=.05,diferencia=gap)
        for arm in (c,explicit):
            invariant[flow+"_"+arm] = beats(flow,arm,"completa/opaca","variacion",.05)
    named["I_resolucion"] = invariant
    pieces = {}
    for one,without in (("provisional","sin_provisional"),("latencia","sin_latencia"),("sueno","sin_sueno"),
                        ("relacional","sin_relacional")):
        pieces[one] = {f"{f}_{k}":dict(aporta=beats(f,x,y,"tarea",.03),abarata=pays(f,x,y))
                       for f in both for k,x,y in (("sola",ref(one),b),("en_completa",c,ref(without)))}
    return dict({k:dict(abre=all(x["abre"] for x in v.values()),criterios=v) for k,v in named.items()},piezas=pieces)


def run(seeds=SEEDS, workers=WORKERS):
    jobs,clock = [(s,f) for f in FLOWS for s in seeds],perf_counter()
    pool = ProcessPoolExecutor(workers)
    try:
        runs = list(pool.map(play,jobs,timeout=SECONDS))
    finally:
        pool.shutdown(wait=False,cancel_futures=True)
    seconds = perf_counter()-clock
    of = {f:[r for r in runs if r["flujo"]==f] for f in FLOWS}
    by = {f:{a:[r["medidas"][a] for r in rs] for a in rs[0]["medidas"]} for f,rs in of.items()}
    return dict(semillas=list(seeds),tareas=TASKS,criterios=judge(by),
                media={f:{a:ip.mean(v) for a,v in arms.items()} for f,arms in by.items()},por_semilla=by,
                medidas=dict(segundos_total=round(seconds,2),dentro_de_presupuesto=seconds<=SECONDS,
                             segundos_de_proceso=round(sum(r["proceso"] for r in runs),2),
                             segundos={f:{a:round(sum(r["segundos"][a] for r in rs),2) for a in rs[0]["segundos"]}
                                       for f,rs in of.items()}))


def brief(value):
    """Only what is not zero, to read a rehearsal."""
    if isinstance(value,dict):
        return {k:v for k,v in ((k,brief(v)) for k,v in value.items()) if v}
    return int(value) if isinstance(value,float) and value==int(value) else value


def main(argv):
    path = HERE/"results.json"
    if "--ensayo" in argv:  # Debug the instrument on a seed that is never measured.
        report = run((DEBUG,))
        for name,value in report["criterios"].items():
            print(name,json.dumps(value))
        for flow,arms in report["media"].items():
            for arm,value in arms.items():
                print(flow,arm,json.dumps(brief(value)))
        print("medidas",json.dumps(report["medidas"]))  # Time goes last.
        return 0
    if "--check" in argv and not path.exists():
        print("falta results.json")
        return 1
    report = run()
    if "--check" in argv:
        same = ip.comparable(report)==ip.comparable(json.loads(path.read_text(encoding="utf-8")))
        print("coincide" if same else "NO coincide")
        return 0 if same else 1
    path.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=1)+"\n",encoding="utf-8",newline="\n")
    print(json.dumps(dict(criterios=report["criterios"],segundos=report["medidas"]["segundos_total"]),
                     ensure_ascii=False,indent=1))
    return 0


if __name__=="__main__":
    raise SystemExit(main(sys.argv[1:]))
