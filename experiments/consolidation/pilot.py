"""Can the engine learn when, and where, it needs to reorganize what it knows?

Protocol in PROTOCOL.md. Run with: py -3.12 experiments/consolidation/pilot.py [--check|--ensayo]
Neither the engine nor the recurrence pilot is modified. Not intervening is always possible.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import importlib.util
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def _previous():
    """A private copy of the previous pilot: its world and its team are replaced below."""
    name = "recurrence_for_consolidation"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,HERE.parent/"recurrence"/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.Before,module.before = module.Mind,module.scenario
    return sys.modules[name]


rc = _previous()
rp,ip,lp,tr = rc.rp,rc.ip,rc.lp,rc.tr
from micro_cognitive_engine.associative import Meter
from micro_cognitive_engine.metacognition import MEMORY, WORK

SEEDS,DEBUG = tuple(range(80,88)),103
WORKERS,SECONDS = 4,360
TASKS,PHASES = 512,(0,128,256,384,448)   # `continuo`: A, A inverted, B, A again, both.
NOISY,CONTRADICTS = 64,1/16
NEAR,HORIZON = 16,rp.HORIZON
SETTLE,FIRST = rc.SETTLE,rc.FIRST
ALL = ("todo","")
ACTIONS = ("prescindir","aplazar","consolidar")

BASES = {"vigilia":"sin_sueno","global":"completa"}  # Arms of the previous pilot, as they were.
REFERENCE = ("vigilia","global","local","global_regulada","local_siempre","local_azar","global_foco")
ARMS = (*((a,"referencia") for a in REFERENCE),("vigilia","explicita"),("local","explicita"))
STRICT = tuple((a,"referencia") for a in REFERENCE[:3])
FLOWS = dict(continuo=ARMS,redundante=ARMS,estricta=STRICT,estricta_ingenua=STRICT)
LONG = ("continuo","redundante")


# --- Worlds: ground truth. An arm only receives the scene and the operations. ---

def scenario(seed, flow):
    if flow not in LONG:
        return rc.before(seed,flow)
    rng = Random(f"consolidacion/{seed}/{flow}")
    a,b = (rc.Domain(seed,f"{flow}/{n}",shape,"familia") for n,shape in
           (("A",(seed%2,1-seed%2)),("B",(1-seed%2,seed%2))))
    stream,pool = [],[]  # `pool`: scenes whose law is still in force.
    for t in range(TASKS):
        phase = sum(t>=p for p in PHASES)-1 if flow=="continuo" else 0
        again = t>=(NOISY if flow=="redundante" else PHASES[4]) and rng.random()<.5
        if again:
            x,task = rng.choice(pool)
        else:
            world = b if phase==2 or phase==4 and rng.random()<.5 else a
            x,task = world.make(rc.HALF if phase==1 else 0)
            if phase!=1 and (flow=="redundante" or phase>=2):
                pool.append((x,task))
        if t>=NOISY and rng.random()<CONTRADICTS:
            world = a if task.ops[0]==a.steps[0] else b
            task = replace(task,ops=(*task.ops[:2],world.variants[not task.fits],*task.ops[3:]),
                           kinds=(*task.kinds[:2],"contradicha",*task.kinds[3:]))
        stream.append((x,replace(task,t=t)))
    return stream


# --- One region at a time, and only if experience says that it pays. ---

class Local(rc.Before):
    """The waking arm, plus a decision about the region that asks for more attention."""

    def __init__(self, operator, log):
        super().__init__("sin_sueno",log)
        self.operator,self.rng = operator,Random(f"consolidacion/{log.form.seed}")
        self.loads = Counter()
        self.visits = defaultdict(list)       # Region -> (right, work) of every real visit.
        self.needs,self.open,self.choices = {},{},[]
        self.asking = False
        self.arm.engine.db.execute("""CREATE TABLE p_decision(id INTEGER PRIMARY KEY,tarea INTEGER,region TEXT,
            senales TEXT,accion TEXT,episodios INTEGER,coste INTEGER,inmediato INTEGER,futuro INTEGER)""")

    def predict(self, signals, ops):
        before,work = self.events["por_forma"],self.cost.total()
        result = super().predict(signals,ops)
        self.source = rc.ROLES if self.events["por_forma"]>before else rc.NAMES
        self.step_work = self.cost.total()-work
        return result

    def guess(self, level, signals, ops):
        n = len(self.asked)
        op,sure = super().guess(level,signals,ops)
        if len(self.asked)>n:
            self.asked[-1].update(duda=not sure)
        return op,sure

    def observe(self, ops, op, episode):
        super().observe(ops,op,episode)
        for turn in self.asked:
            if turn["group"][0]!=self.source:
                continue
            truth = rc.target(turn["group"][0],ops,op)
            right = turn["value"]==truth
            need = bool(turn["questions"]) or not right
            self.asking = self.asking or need
            if self.operator!="global_regulada":
                self.visit(turn["group"],right,self.step_work,turn["duda"],need,(turn["here"],truth))

    def visit(self, region, right, work, doubt, need, case=None):
        """A real visit settles what was decided before it, and may show a new need."""
        seen = self.visits[region]
        load = bool(seen) and work*len(seen)>self.loads[region]
        self.loads[region] += work
        seen.append((right,work))
        self.cost["control"] += 1
        if region in self.open:
            self.repay(region)
        dismissed = region in self.open and self.open[region]["accion"]=="prescindir"
        if need and not dismissed:
            score = self.needs[region][0] if region in self.needs else 0
            self.needs[region] = score+(not right)+work/WORK,dict(sorpresa=not right,duda=doubt,carga=load),case

    def repay(self, region):
        """Two disjoint horizons. The intervention is charged once, where it should pay back."""
        d,seen = self.open[region],self.visits[region]
        start,n = d["inicio"],len(seen)-d["inicio"]
        if n not in (1,HORIZON):
            return
        after,before = seen[start:start+1] if n==1 else seen[start+1:],seen[max(0,start-HORIZON):start]
        mean = lambda rows,i: sum(r[i] for r in rows)/len(rows)
        work = mean(after,1)+(0 if n==1 else d["coste"]/len(after))
        paid = mean(after,0)>=mean(before,0) and work<=mean(before,1)
        name = "inmediato" if n==1 else "futuro"
        d[name] = paid
        self.write(f"UPDATE p_decision SET {name}=? WHERE id=?",[(paid,d["id"])])
        if d["eleccion"]:
            initial = self.arm.control.second.work
            self.arm.control.learn(d["eleccion"],paid,int(work))
            self.cost["control"] += 1+self.arm.control.second.work-initial
            if n==1:  # The same decision, now waiting for its future.
                d["eleccion"] = self.ask(d["senales"],(d["accion"],))
        if n==HORIZON:
            del self.open[region]

    def ask(self, signals, actions):
        control = self.arm.control
        before = control.second.work
        choice = control.choose("sleep",signals,actions)
        self.cost["control"] += choice["work"]+control.second.work-before
        return choice

    def decide(self, signals):
        if self.operator=="local_siempre":
            return None,"consolidar",False
        if self.operator=="local_azar":
            return None,self.rng.choice(ACTIONS),False
        state = json.dumps(signals)
        new = [a for a in ACTIONS if (state,a) not in self.tried][:1]
        choice = self.ask(signals,tuple(new) or ACTIONS)
        self.tried.add((state,choice["action"]))
        return choice,choice["action"],bool(new)

    def close(self, right, work):
        super().close(right,work)
        if self.operator=="global_regulada":
            self.visit(ALL,right,work,self.doubt,self.asking)
        self.asking = False
        ready = {g:n[0] for g,n in self.needs.items() if g not in self.open}
        if not ready:
            return
        meter = Meter(WORK)
        region = tr.attend(ready,meter)[0].key
        self.cost["control"] += meter.used
        _,signals,case = self.needs[region]
        choice,action,explored = self.decide(signals)
        before,sizes = Counter(self.cost),[]
        if action=="consolidar":
            sizes = self.consolidate(region,case)
        spent = self.cost.total()-before.total()  # Whatever it reads or writes is consolidation.
        self.cost.clear()
        self.cost.update(before)
        self.cost["sueno"] += spent
        if action!="aplazar":
            del self.needs[region]
        d = dict(id=len(self.choices)+1,tarea=self.tasks,region=region,senales=signals,accion=action,explora=explored,
                 eleccion=choice,inicio=len(self.visits[region]),coste=spent,vecindarios=sizes)
        self.open[region] = d
        self.choices.append(d)
        self.write("INSERT INTO p_decision VALUES(?,?,?,?,?,?,?,NULL,NULL)",
                   [(d["id"],self.tasks,json.dumps(region),json.dumps(signals),action,sum(sizes),spent)])

    def consolidate(self, region, case):
        """The least that explains the case that asked for it. Returns the episodes reviewed."""
        if region==ALL or self.operator=="global_foco":
            sizes = [sum(min(MEMORY,len(self.log.after[g])) for g in self.dirty)]
            self.sleep()
            return sizes
        here,truth = case
        size,sizes,whole = NEAR,[],min(MEMORY,len(self.log.after[region]))
        while True:
            self.nearby(region,size)
            sizes.append(min(size,whole))
            self.cost["sueno"] += len(self.active[region])
            found = rc.pick(self.active[region],here)
            if size>=whole or found and found.value==truth and region not in self.dirty:
                return sizes
            size *= 2

    def nearby(self, region, size):
        """The previous sleep, seeing only the latest episodes of one region."""
        log,dirty,active = self.log,self.dirty,[(o,o.status) for o in self.active[region]]
        rows = log.after[region][-size:]
        self.log,self.dirty = SimpleNamespace(after={region:rows}),{region}
        try:
            self.sleep()
        finally:
            self.log,self.dirty = log,(dirty-{region})|self.dirty
        lost = [(o,s) for o,s in active if not any(o is k for k in self.active[region])]
        if not lost:
            return
        # What these episodes say nothing about stays as it was.
        shown = [h for h,_,_ in self.seen(rows)]
        self.cost["sueno"] += len(rows)*len(lost)
        for o,status in lost:
            if not any(o.conditions.items()<=h.items() for h in shown):
                o.status = status
                self.active[region].append(o)
                self.events["comprimidas"] -= 1
                self.save(o)


def mind(operator, log):
    m = rc.Before(BASES[operator],log) if operator in BASES else Local(operator,log)
    close,sleep,seen = m.close,m.sleep,m.seen
    m.horizons,m.widths = {},[]
    def record(right,work):
        close(right,work)
        if m.tasks in (1,8,64,128,256,512):
            m.horizons[m.tasks] = m.cost.total()+m.log.form.cost.total()
    def trace():
        sizes = []
        def count(rows):
            sizes.append(len(rows))
            return seen(rows)
        m.seen = count
        try:
            sleep()
        finally:
            m.seen = seen
        m.widths.append((len(sizes),sum(sizes)))
    m.close,m.sleep = record,trace
    return m


rc.Mind,rc.scenario = mind,lambda seed,flow: scenario(seed,flow)  # Only in the private copy.


# --- Measures. ---

def measure(flow, tasks, rows):
    if flow not in LONG:
        found = rc.measure(flow,tasks,rows)
        return {k:found[k] for k in ("tarea","inedita","variacion","excepcion","inmediata")}
    starts = PHASES if flow=="continuo" else (0,)
    settled = lambda k: k.t-max(p for p in starts if p<=k.t)>=SETTLE
    data,known = [],set()
    for k,r in zip(tasks,rows):
        data.append((k,[a==b for a,b in zip(r["dice"],k.ops)],k.scene not in known))
        known.add(k.scene)
    fair = [(k,ok,new) for k,ok,new in data if "contradicha" not in k.kinds]
    steps = lambda kind,test: [(o,k.fits) for k,ok,_ in fair if test(k) for o,s in zip(ok,k.kinds) if s==kind]
    out = dict(tarea=lp.rate(all(ok) for k,ok,_ in fair if settled(k)),
               inedita=lp.rate(all(ok) for k,ok,new in fair if settled(k) and new),
               variacion=ip.balanced(steps("variacion",settled)),
               excepcion=lp.rate(o for o,_ in steps("excepcion",lambda k: k.t>=SETTLE)))
    if flow=="continuo":
        after = lambda k: any(p<=k.t<p+SETTLE for p in (PHASES[1],PHASES[3]))
        out.update(tras_cambio=ip.balanced(steps("variacion",after)),
                   inmediata=lp.rate(o for k,ok,_ in data if PHASES[2]<=k.t<PHASES[2]+FIRST for o in ok))
    return out


def interventions(m):
    """How often, how much and where. The previous arm only tells how often it slept."""
    if not isinstance(m,Local):
        return dict(suenos=int(m.events["suenos"]))
    done = [d for d in m.choices if d["accion"]=="consolidar"]
    free = [d for d in m.choices if not d["explora"]]
    late = lambda d: d["tarea"]>TASKS//2
    return dict(suenos=int(m.events["suenos"]),decisiones=len(m.choices),libres=len(free),
                **{a:sum(d["accion"]==a for d in m.choices) for a in ACTIONS},
                consolidar_libre=sum(d["accion"]=="consolidar" for d in free),
                proporcion=lp.rate(d["accion"]=="consolidar" for d in free),
                segunda_mitad=sum(map(late,done)),
                episodios=round(sum(d["vecindarios"][-1] for d in done)/len(done),3) if done else None,
                ampliaciones=sum(len(d["vecindarios"])-1 for d in done),
                regiones=len({d["region"] for d in done}),regiones_vistas=len(m.visits),
                **{f"{a}_{h}":lp.rate(d[h] for d in m.choices if d["accion"]==a and h in d)
                   for a in ACTIONS for h in ("inmediato","futuro")})


def play(job):
    (seed,flow),clock = job,perf_counter()
    run = rc.simulate(seed,flow,FLOWS[flow])
    measures = {n:dict(measure(flow,run["tareas"],rows),coste=run["coste"][n],memoria=run["memoria"][n],
                       por_objeto=int(run["mentes"][n].events["por_objeto"]),
                       intervencion=interventions(run["mentes"][n])) for n,rows in run["filas"].items()}
    for n,m in run["mentes"].items():
        rows = run["filas"][n]
        ok = [tuple(r["dice"])==tuple(t.ops) for r,t in zip(rows,run["tareas"])]
        measures[n]["acumulado"] = {str(k):dict(coste=v,aciertos=sum(ok[:k])) for k,v in m.horizons.items()}
        measures[n]["intervencion"].update(regiones_leidas=sum(x for x,y in m.widths),
                                           episodios_leidos=sum(y for x,y in m.widths))
    seconds = {n:m.seconds for n,m in run["mentes"].items()}
    rc.finish(run)
    return dict(semilla=seed,flujo=flow,medidas=measures,segundos=seconds,proceso=perf_counter()-clock)


def judge(by):
    """Criteria of the protocol, written before any run. Each one is judged on its own."""
    ref = lambda name: f"{name}/referencia"
    get = lambda flow,arm,name: [m[name] for m in by[flow][arm]]
    x,w = ref("local"),ref("vigilia")
    keeps = lambda flow,one,other,name,margin: rp.keeps(get(flow,one,name),get(flow,other,name),margin)
    beats = lambda flow,one,other,name,margin: ip.advantage(get(flow,one,name),get(flow,other,name),margin)

    def cheaper(flow, one, other):
        ratios = [a["total"]/b["total"] for a,b in zip(get(flow,one,"coste"),get(flow,other,"coste"))]
        value = sum(ratios)/len(ratios)
        return dict(abre=value<=.95 and sum(r<1 for r in ratios)>=rp.most(ratios),razon=round(value,3))

    def saves(flow, other):
        cost,kept = cheaper(flow,x,other),keeps(flow,x,other,"tarea",.03)
        return dict(abre=cost["abre"] and kept["abre"],razon=cost["razon"],diferencia=kept["diferencia"])

    def improves(flow, other):
        cost,better = saves(flow,other),beats(flow,x,other,"tarea",.03)
        return dict(cost,abre=cost["abre"] or better["abre"],supera=better["abre"])
    size = lambda flow,arm: ip.mean([m["bytes"] for m in get(flow,arm,"memoria")])
    chosen = lambda flow,name: [m[name] for m in get(flow,x,"intervencion")]
    extra = cheaper("redundante",x,w)["razon"]
    named = dict(
        C_capacidad=dict(
            **{f"{f}_{m}":keeps(f,x,w,m,.05 if m=="excepcion" else .03) for f in LONG
               for m in ("tarea","inedita","variacion","excepcion")},
            continuo_tras_cambio=keeps("continuo",x,w,"tras_cambio",.05),
            **{f"{f}_{m}_explicita":keeps(f,"local/explicita","vigilia/explicita",m,.03) for f in LONG
               for m in ("tarea","variacion")}),
        T_transferencia=dict(conserva=keeps("estricta",x,w,"inmediata",.05),
                             fuente_ayuda=ip.advantage(get("estricta",x,"inmediata"),
                                                       get("estricta_ingenua",x,"inmediata"),.05)),
        V_vigilia=dict(continuo=improves("continuo",w),redundante=dict(abre=extra<=1.05,razon=extra)),
        G_global={f:saves(f,ref("global")) for f in LONG},
        L_localidad={f:saves(f,ref("global_regulada")) for f in LONG},
        A_cuando={a:improves("continuo",ref(a)) for a in ("local_siempre","local_azar")},
        N_necesidad=dict(elige=(lambda n: dict(abre=sum(v>0 for v in n)>=rp.most(n),media=ip.mean(n)))(
                             chosen("continuo","consolidar_libre")),
                         distingue=ip.advantage(chosen("continuo","proporcion"),chosen("redundante","proporcion"),.05)),
        B_bytes={f:dict(abre=size(f,x)<=size(f,w),razon=round(size(f,x)/size(f,w),3)) for f in LONG})
    out = {k:dict(abre=all(v["abre"] for v in c.values()),criterios=c) for k,c in named.items()}
    positive = all(out[k]["abre"] for k in ("C_capacidad","T_transferencia","V_vigilia"))
    learned = positive and out["A_cuando"]["abre"] and out["N_necesidad"]["abre"]
    return dict(out,lectura=dict(positivo=positive,necesidad_aprendida=learned))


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
    return dict(semillas=list(seeds),criterios=judge(by),
                media={f:{a:ip.mean(v) for a,v in arms.items()} for f,arms in by.items()},por_semilla=by,
                medidas=dict(segundos_total=round(seconds,2),dentro_de_presupuesto=seconds<=SECONDS,
                             segundos_de_proceso=round(sum(r["proceso"] for r in runs),2),
                             segundos={f:{a:round(sum(r["segundos"][a] for r in rs),2) for a in rs[0]["segundos"]}
                                       for f,rs in of.items()}))


def main(argv):
    path = HERE/"results.json"
    if "--ensayo" in argv:  # Debug the instrument on a seed that is never measured.
        report = run((DEBUG,),2)
        for name,value in report["criterios"].items():
            print(name,json.dumps(value))
        for flow,arms in report["media"].items():
            for arm,value in arms.items():
                print(flow,arm,json.dumps(value))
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
