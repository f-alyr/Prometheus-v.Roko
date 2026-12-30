"""Can the existing categorical induction crystallize validated trajectories?

Protocol in results/category-pilot.md. Run with: py -3.12 examples/category_pilot.py
Only the encoding of observed transitions and the policy that uses answers live here.
"""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha1
import json
from pathlib import Path
from random import Random
import sys

ROOT = Path(__file__).resolve().parents[1]
if __name__=="__main__":
    sys.path.insert(0,str(ROOT.parent))

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine.examples.sleep_macro import _is_pair
from micro_cognitive_engine.metacognition import Regulation
from micro_cognitive_engine.second_order import shared

ARMS = ("trayectoria","explorar","sin_fuentes","sueno","veto")
CASES = ("estable","observable","oculto","ambiguo","falso")
SEEDS,TASKS,CHANGE = 16,64,8
HORIZONS,WEIGHTS = (4,16,64),(1,10,100)
ATTEMPTS = 4
BUDGET = 50000
WORKERS = 4


class World:
    """Ground truth. Agents only see random names and executed transitions."""

    def __init__(self, seed: int, domain: str, case: str = "estable"):
        rng = Random(f"{seed}/{domain}")
        def label():
            return f"k{rng.getrandbits(48):012x}"
        self.case,self.flag = case,label()
        self.a,self.b,self.c,self.d = (label() for _ in range(4))
        self.order = tuple(rng.sample([self.a,self.c,self.d],3))
        self.names = [[label() for _ in range(4)] for _ in range(6)]
        self.places = {}
        for i in range(6):
            for kind in range(4):
                self.places[self.key(self.state(i,kind))] = i,kind

    @staticmethod
    def key(state):
        return json.dumps(state,sort_keys=True)

    def state(self, i, kind=0):  # Kinds: start, middle, end, dead end.
        return {self.names[i][kind]:kind!=0,self.flag:self.case=="observable" and i in (2,3)}

    def actions(self, state):
        return self.order if self.places[self.key(state)][1]==0 else (self.b,)

    def valid(self, i, t):
        if i>3 or t<0:  # States 4 and 5 hold the local evidence.
            return True
        return not (self.case=="falso" or self.case=="oculto" and t>=CHANGE or
                    self.case=="observable" and i in (2,3))

    def move(self, state, action, t):
        i,kind = self.places[self.key(state)]
        if kind==0:
            to = 1 if action==self.a else 2 if action==self.c and self.valid(i,t) else 3
        else:
            to = 2
        return self.state(i,to),to==2


class Agent:
    def __init__(self, engine, world, cost):
        self.r,self.w,self.cost,self.t = Regulation(engine),world,cost,-1

    def step(self, state, actions, phase, reflect=False):
        before = self.r.second.work
        choice = self.r.choose("query",state,actions,reflect=reflect)
        action = choice["action"]
        end,done = self.w.move(state,action,self.t)
        return self.settle(choice,before,end,done,phase)

    def settle(self, choice, before, end, done, phase):
        self.r.learn(choice,done,1,successor=end)
        self.cost[phase] += (choice["work"]+choice.get("reflection",{}).get("work",0)+
                             self.r.second.work-before)
        self.cost["acciones"] += 1
        return choice["action"],end,done

    def run(self, state, reflect, phase):
        """One attempt from the start. Returns whether it reached progress."""
        for _ in range(2):
            action,end,done = self.step(state,self.w.actions(state),phase,reflect)
            if done or action!=self.w.a:
                return done
            state = end
        return False


def token(state):
    return "s"+sha1(World.key(state).encode()).hexdigest()[:12]


def encode(engine, name, rows):
    """Each distinct observed transition as a question and its answer. Returns its work."""
    seen = set()
    for row in rows:
        start,end = token(row["start"]),token(row["end"])
        if (start,row["action"],end) not in seen:
            seen.add((start,row["action"],end))
            engine.teach(f"{row['action']} {start}",f"{start} r{row['action']} {end}",
                         f"{name}:{row['id']}")
    return len(rows)


def source(seed, n, cost):
    """Live one domain. Keep executed direct operations and credited trajectories only."""
    w = World(seed,f"fuente{n}")
    with AssociativeEngine() as engine:
        agent = Agent(engine,w,cost)
        for i in range(3):
            for _ in range(2):
                _,mid,_ = agent.step(w.state(i),(w.a,),"fuentes")
                agent.step(mid,(w.b,),"fuentes")
            for action in (w.c,w.d):
                agent.step(w.state(i),(action,),"fuentes")
        credited = set()
        for i in range(3):
            assert agent.run(w.state(i),True,"fuentes")
            two,one = agent.r.traces()[:2]
            if _is_pair(one,two):
                credited |= {one["outcome"]["episode"],two["outcome"]["episode"]}
        rows = agent.r._observations("query")
    steps = {r["action"] for r in rows if r["id"] in credited}
    return [r for r in rows if r["id"] in credited or r["action"] not in steps],len(credited)//2


def target(agent, case):
    w,phase = agent.w,"aprendizaje"
    _,mid,_ = agent.step(w.state(4),(w.a,),phase)
    agent.step(mid,(w.b,),phase)
    for i in (4,5):
        for action in (w.c,w.d):
            agent.step(w.state(i),(action,),phase)
    if case=="ambiguo":  # The same operation also failed in the only complete witness.
        before = agent.r.second.work
        choice = agent.r.choose("query",w.state(4),(w.c,))
        agent.settle(choice,before,w.state(4,3),False,phase)
    for i in range(4):
        for _ in range(2):
            _,mid,_ = agent.step(w.state(i),(w.a,),phase)
            agent.step(mid,(w.b,),phase)


def expand(proof):
    """The original trajectory, read from the leaves of the proof."""
    if proof[0]=="fact":
        return [proof[2].split()[1][1:]]
    return expand(proof[2])+expand(proof[3])


def jump(mind, agent, state, cost):
    """An operation predicted, but not observed, to end where progress was observed."""
    rows = agent.r._observations("query")
    cost["guardia"] += len(rows)
    goals = {token(r["end"]) for r in rows if r["progress"]}
    ends = [r["end"] for r in rows if r["start"]==state]
    situation = World.key(shared([state,*ends]))
    for action in agent.w.actions(state):
        answer = mind.ask(f"{action} {token(state)}",budget=BUDGET,situation=situation,record=True)
        cost["guardia"] += answer.cost
        if answer.state=="hypothesis" and answer.text.split()[-1] in goals:
            return action,answer
    return None


def trial(seed, case, arm, lessons):
    cost = Counter(dict.fromkeys(("fuentes","aprendizaje","sueno","guardia","deliberacion","acciones"),0))
    rows,fed = lessons
    cost.update(fed)
    w = World(seed,"destino",case)
    log = []
    with AssociativeEngine() as body, AssociativeEngine() as mind:
        agent = Agent(body,w,cost)
        target(agent,case)
        sleeps = arm in ("sin_fuentes","sueno","veto")

        def consolidate():
            result = mind.sleep(BUDGET)
            assert result["state"]=="ready"
            cost["sueno"] += result["cost"]

        if sleeps:
            if arm!="sin_fuentes":
                for n,known in enumerate(rows):
                    cost["sueno"] += encode(mind,f"fuente{n}",known)
            cost["sueno"] += encode(mind,"destino",agent.r._observations("query"))
            consolidate()
        names = {x for known in rows for r in known for x in (r["action"],*r["start"],*r["end"])}
        assert names.isdisjoint([w.a,w.b,w.c,w.d,w.flag,*sum(w.names,[])])
        base = dict(cost)
        for t in range(TASKS):
            agent.t = t
            i = t%(2 if case=="observable" and t<CHANGE else 4)
            state = w.state(i)
            found = jump(mind,agent,state,cost) if sleeps else None
            done,first,recovered = False,None,None
            if found:
                action,answer = found
                _,end,done = agent.step(state,(action,),"deliberacion")
                first = done
                if answer.trial is not None:
                    mind.resolve(answer.trial,f"{token(state)} r{action} {token(end)}")
                    cost["guardia"] += 1
                if not done:
                    place = state
                    for op in expand(answer.proof):
                        _,place,recovered = agent.step(place,(op,),"deliberacion")
                    done = recovered
                    if arm=="veto":
                        cost["sueno"] += encode(mind,"destino",[dict(
                            id=f"t{t}",start=state,action=action,end=end)])
                        consolidate()
            tries = 0
            while not done and tries<ATTEMPTS:
                done = agent.run(state,arm!="explorar","deliberacion")
                first = done if first is None else first
                tries += 1
            log.append(dict(i=i,jump=bool(found),first=first,done=done,recovered=recovered,
                            cost=dict(cost)))
    return dict(base=base,log=log)


def total(cost, weight, sources=True):
    return (sum(v for k,v in cost.items() if k!="acciones" and (sources or k!="fuentes"))+
            weight*cost["acciones"])


def lessons(seed):
    """Shared experience. Its actions are counted as such, so weights reach them too."""
    cost = Counter()
    known = [source(seed,n,cost) for n in range(2)]
    assert all(pairs==3 for _,pairs in known)
    return [rows for rows,_ in known],cost


def mean(values):
    values = list(values)
    return round(sum(values)/len(values),2)


def summarize(trials, control):
    """Accuracy and use after 64 tasks, and costs in every horizon and weight."""
    logs = [x["log"] for x in trials]
    flat = [e for log in logs for e in log]
    jumps = [e for e in flat if e["jump"]]
    failed = [e for e in jumps if not e["first"]]
    late = [e for log in logs for e in log[CHANGE:]]
    crossing = {}
    for weight in WEIGHTS:
        points = []
        for x,y in zip(trials,control):
            ahead = [total(e["cost"],weight)<total(f["cost"],weight) for e,f in zip(x["log"],y["log"])]
            # First task from which it stays cheaper until the last one.
            behind = max((t for t,ok in enumerate(ahead) if not ok),default=-1)
            points.append(behind+2 if behind+1<TASKS else None)
        crossing[weight] = dict(amortizan=sum(p is not None for p in points),
                                tarea=mean(p for p in points if p) if any(points) else None)
    return dict(
        tareas=len(flat),primer_intento=sum(e["first"] for e in flat),
        completadas=sum(e["done"] for e in flat),saltos=len(jumps),
        saltos_correctos=len(jumps)-len(failed),recuperadas=sum(e["recovered"] is True for e in failed),
        saltos_por_estado_tras_cambio={str(i):[sum(e["jump"] for e in late if e["i"]==i),
            sum(e["jump"] and not e["first"] for e in late if e["i"]==i)] for i in range(4)},
        coste={str(h):{str(w):mean(total(log[h-1]["cost"],w) for log in logs) for w in WEIGHTS}
               for h in HORIZONS},
        desglose_64={k:mean(log[-1]["cost"][k] for log in logs) for k in logs[0][-1]["cost"]},
        coste_por_tarea={str(w):mean((total(x["log"][-1]["cost"],w)-total(x["base"],w))/TASKS
                                    for x in trials) for w in WEIGHTS},
        amortizacion={str(w):v for w,v in crossing.items()})


def preference(groups):
    """Learn from half of the seeds whether to sleep. Judge it with the other half."""
    result = {}
    half = SEEDS//2
    modes = dict(defer="trayectoria",sleep="sueno")
    def outcome(group,mode,h,weight):
        log = group[modes[mode]]["log"][:h]
        return all(e["done"] for e in log),total(log[-1]["cost"],weight)
    for case,rows in groups.items():
        for weight in WEIGHTS:
            with AssociativeEngine() as engine:
                r = Regulation(engine)
                train = [g for g in rows if g["seed"]<half]
                test = [g for g in rows if g["seed"]>=half]
                for group in train:
                    for h in HORIZONS:
                        for mode in modes:
                            r.learn(r.choose("sleep",{f"h{h}":True},(mode,)),
                                    *outcome(group,mode,h,weight))
                for h in HORIZONS:
                    chosen = r.choose("sleep",{f"h{h}":True},tuple(modes))["action"]
                    held = {m:mean(outcome(g,m,h,weight)[1] for g in test) for m in modes}
                    result[f"{case}/w{weight}/h{h}"] = dict(
                        elige=chosen,mas_barato=min(held,key=held.get),reservado=held)
    return result


def run_seed(seed):
    known = lessons(seed)
    return {case:dict(seed=seed,**{arm:trial(seed,case,arm,known) for arm in ARMS}) for case in CASES}


def evaluate():
    """Seeds are independent. `map` keeps their order, so the output is deterministic."""
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = list(pool.map(run_seed,range(SEEDS)))
    return {case:[row[case] for row in rows] for case in CASES}


def report():
    groups = evaluate()
    summary = {case:{arm:summarize([g[arm] for g in rows],[g["trayectoria"] for g in rows])
                     for arm in ARMS} for case,rows in groups.items()}
    mixed = dict(groups,mezcla=[g for seed in range(SEEDS) for rows in groups.values()
                                for g in rows if g["seed"]==seed])
    sources = mean(total({k:v for k,v in g["sueno"]["base"].items() if k in ("fuentes",)}|{"acciones":0},1)
                   for g in groups["estable"])
    # Compact raw trials: jump, first attempt and completion per task, and final cost.
    raw = {case:[{arm:dict(
        saltos="".join(".x"[e["jump"]] for e in g[arm]["log"]),
        primero="".join("01"[e["first"]] for e in g[arm]["log"]),
        hecho="".join("01"[e["done"]] for e in g[arm]["log"]),
        coste=g[arm]["log"][-1]["cost"]) for arm in ARMS} for g in rows] for case,rows in groups.items()}
    return dict(semillas=SEEDS,cambio=CHANGE,coste_deliberativo_fuentes=sources,
                resumen=summary,preferencia=preference(mixed),ensayos=raw)


if __name__=="__main__":
    text = json.dumps(report(),ensure_ascii=False,sort_keys=True)
    (ROOT/"results"/"category-pilot.json").write_text(text+"\n",encoding="utf-8",newline="\n")
    print(text)
