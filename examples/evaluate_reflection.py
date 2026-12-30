"""Registered experiments A-G of PROTOCOL_REFLECTION.md on opaque synthetic worlds.

The evaluator owns the dynamics. An agent only receives the label of its present state,
the local operations, and what it observed after executing one of them. Work counters are
internal operations, not energy. Only the informant condition offers a simulated consultation.

    python examples/evaluate_reflection.py [--held-out] [--output FILE]
    python examples/evaluate_reflection.py --baseline   # original API, other PYTHONPATH
"""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from hashlib import sha256
import inspect
import json
from math import inf
from pathlib import Path
from random import Random
from typing import Any

from micro_cognitive_engine import AssociativeEngine, metacognition
from micro_cognitive_engine.metacognition import Regulation

DEVELOPMENT = range(20)
RESERVED = range(91000,91040)
FAMILY = "query"
STEPS = 8  # Registered limit of real actions per trial.
REPEATS = 2  # Isolated observations of each arc.
ROUNDS = 6  # Trials after a change in the dynamics.
SIMULATIONS = 20  # Repeated reflections without any observation.
EXPENSIVE = 30

# Keyword arguments of each arm. `original` never uses the extended interface.
ARMS: dict[str,dict[str,bool]] = {
    "original":{},
    "ordinary":{},
    "intact":dict(reflect=True),
    "no_access":dict(reflect=True,access=False),
    "no_compose":dict(reflect=True,compose=False),
    "no_subgoals":dict(reflect=True,subgoals=False),
    "permuted":dict(reflect=True),  # Plus the perception of a comparable state.
}
Edge = tuple[str,str]
Cell = dict[str,Any]  # {"trials": [...], "observations": {...}}
Result = dict[str,dict[str,Cell]]  # condition -> arm -> cell


# --- Worlds -------------------------------------------------------------------------------

@dataclass(frozen=True)
class Arc:
    target: str | None
    progress: bool
    cost: int


@dataclass(frozen=True)
class World:
    start: str
    route: tuple[str,...]
    detour: tuple[str,...]  # Intermediate states of the alternative route, if any.
    sink: str
    actions: dict[str,tuple[str,...]]  # Admissible operations, in the order offered.
    arcs: dict[Edge,Arc]
    useful: dict[str,str]  # Operation of each state that belongs to its designed route.
    partner: dict[str,str]  # Comparable state whose useful operation differs.
    direct: str | None = None
    abstain: str | None = None

    def distances(self) -> dict[str,float]:
        """Fewest real operations to progress from each state."""
        result: dict[str,float] = {node:inf for node in self.actions}
        for _ in self.actions:
            for (node,_action),arc in self.arcs.items():
                there = 0 if arc.progress else result.get(arc.target or "",inf)
                result[node] = min(result[node],1+there)
        return result

    def advances(self, node: str, arc: Arc) -> bool:
        """An expensive shortcut must not make a viable longer route an error."""
        if arc.progress:
            return True
        seen = {node}
        pending = [arc.target]
        while pending:
            here = pending.pop()
            if here is None or here in seen:
                continue
            seen.add(here)
            for action in self.actions.get(here,()):
                link = self.arcs[here,action]
                if link.progress:
                    return True
                pending.append(link.target)
        return False

    def changed(self, edge: Edge, arc: Arc) -> World:
        return replace(self,arcs={**self.arcs,edge:arc})


def build(seed: int, domain: str, *, detour: bool = False, direct: str | None = None,
          abstain: bool = False, solvable: bool = True) -> World:
    """Every state offers the same operations, whose roles are drawn state by state.

    Before the last step nothing but the observed successors tells the useful operation
    from the others: none of them makes progress by itself.
    """
    rng = Random(f"reflection:{domain}:{seed}")
    used: set[str] = set()

    def label() -> str:
        while (name := "".join(rng.choice(c) for c in ("bdfgklmnprstvz","aeiou")*4)) in used:
            pass
        used.add(name)
        return name

    length = 2+seed%3
    route = tuple(label() for _ in range(length))
    alternative = tuple(label() for _ in range(length-1)) if detour else ()
    terminal,sink = label(),label()
    names = [label() for _ in range(3)]
    arcs: dict[Edge,Arc] = {}
    useful: dict[str,str] = {}
    shortcut = None

    def follow(path: tuple[str,...], previous: str | None, costs: tuple[int,int]) -> None:
        for node,target in zip(path,(*path[1:],terminal)):
            # Consecutive states never share their useful operation.
            previous = useful[node] = rng.choice([n for n in names if n!=previous])
            done = target==terminal and solvable
            arcs[node,previous] = Arc(target if done or target!=terminal else sink,done,
                                      rng.randint(*costs))

    follow(route,None,(1,1) if detour else (1,3))
    if alternative:
        first = rng.choice([n for n in names if n!=useful[route[0]]])
        arcs[route[0],first] = Arc(alternative[0],False,rng.randint(2,3))
        follow(alternative,first,(2,3))
    if direct:
        shortcut = rng.choice([n for n in names if n!=useful[route[0]]])
        arcs[route[0],shortcut] = (Arc(terminal,True,EXPENSIVE) if direct=="expensive" else
                                   Arc(sink,False,1))
    for path in (route,alternative):
        for depth,node in enumerate(path):
            free = [n for n in names if (node,n) not in arcs]
            rng.shuffle(free)
            for name,target in zip(free,(sink,rng.choice(path[:depth+1]))):
                arcs[node,name] = Arc(target,False,rng.randint(1,3))
    if abstain:
        names.append(label())
        for node in (*route,*alternative):
            arcs[node,names[-1]] = Arc(None,False,0)
    depths = {node:depth+(path is alternative) for path in (route,alternative)
              for depth,node in enumerate(path)}
    partner = {}
    for node,depth in depths.items():
        rivals = [n for n in depths if useful[n]!=useful[node]]
        nearest = min(abs(depths[n]-depth) for n in rivals)
        partner[node] = rng.choice([n for n in rivals if abs(depths[n]-depth)==nearest])
    return World(route[0],route,alternative,sink,
                 {node:tuple(rng.sample(names,len(names))) for node in depths},arcs,useful,partner,
                 shortcut,names[-1] if abstain else None)


def lessons(world: World, rng: Random, omitted: Iterable[str] = ()) -> list[Edge]:
    """Isolated arcs in random order. A useful arc is never followed by its continuation."""
    withheld = set(omitted)
    pool = [edge for edge in world.arcs if edge[0] not in withheld]*REPEATS
    for _ in range(1000):
        rest = pool[:]
        order: list[Edge] = []
        while rest:
            barred = (world.arcs[order[-1]].target
                      if order and _advances(world,order[-1]) else None)
            allowed = [e for e in rest if e[0]!=barred]
            if not allowed:
                break
            order.append(rng.choice(allowed))
            rest.remove(order[-1])
        else:
            return order
    raise RuntimeError("No hay un orden de enseñanza sin rutas demostradas")


def _advances(world: World, edge: Edge) -> bool:
    """Whether an arc belongs to a designed route, solvable or not."""
    node,action = edge
    return world.useful.get(node)==action or (
        bool(world.detour) and world.arcs[edge].target==world.detour[0] and node==world.start)


# --- Agents -------------------------------------------------------------------------------

def state(node: str | None) -> dict[str,bool] | None:
    return None if node is None else {node:True}


def _node(signals: dict[str,bool] | None) -> str | None:
    return next(iter(signals)) if signals else None


def learn(r: Regulation, choice: dict, arc: Arc, extended: bool) -> None:
    if extended:
        r.learn(choice,arc.progress,arc.cost,successor=state(arc.target))
    else:
        r.learn(choice,arc.progress,arc.cost)


def teach(r: Regulation, world: World, order: list[Edge], extended: bool) -> None:
    for node,action in order:
        learn(r,r.choose(FAMILY,{node:True},(action,)),world.arcs[node,action],extended)


def decide(r: Regulation, world: World, node: str, arm: str, family: str = FAMILY) -> dict:
    options: dict[str,Any] = dict(ARMS[arm])
    if arm=="permuted":
        options["perception"] = state(world.partner[node])
    return r.choose(family,{node:True},world.actions[node],**options)


def clone(source: AssociativeEngine) -> tuple[AssociativeEngine,Regulation]:
    engine = AssociativeEngine()
    source.db.backup(engine.db)
    return engine,Regulation(engine)


def predicted(selected: dict | None, start: str) -> list[Edge]:
    """Arcs that a selected trajectory assumes, from the state where it begins."""
    if not selected:
        return []
    nodes = [start,*map(_node,selected["states"])]
    return [(node,action) for node,action in zip(nodes,selected["steps"]) if node]


def execute(r: Regulation, world: World, arm: str, start: str | None = None) -> dict:
    """Act in the evaluator's dynamics and learn each observation, up to the limit."""
    node: str | None = start or world.start
    distance = world.distances()
    steps: list[dict] = []
    outcome = "limit"
    while len(steps)<STEPS:
        assert node is not None
        before = r.second.work
        choice = decide(r,world,node,arm)
        action = choice["action"]
        arc = world.arcs[node,action]
        learn(r,choice,arc,arm!="original")
        verdict = ("abstention" if action==world.abstain else
                   "correct" if world.advances(node,arc) else "error")
        row = dict(state=node,action=action,arrival=arc.target,verdict=verdict,
                   solvable=distance[node]<inf,cost=arc.cost,first_order_work=choice["work"],
                   second_order_work=r.second.work-before,reflection=None)
        if ARMS[arm].get("reflect"):
            trace = choice["reflection"]
            selected = trace["selected"]
            row["reflection"] = dict(
                steps=selected and list(selected["steps"]),goal=_node(trace["goal"]),
                status=trace["status"],count=trace["count"],depth=trace["depth"],
                work=trace["work"],discarded=trace["discarded"],
                followed=bool(selected) and selected["steps"][0]==action,
                foreseen=bool(selected) and bool(selected["states"]) and
                         selected["steps"][0]==action and
                         _node(selected["states"][0])==arc.target)
        steps.append(row)
        if arc.progress or action==world.abstain or arc.target not in world.actions:
            outcome = ("success" if arc.progress else
                       "abstention" if action==world.abstain else "dead_end")
            break
        node = arc.target
    return dict(outcome=outcome,steps=steps,chain=_chain(steps,outcome))


def _chain(steps: list[dict], outcome: str) -> dict[str,int]:
    """Unrewarded states selected, then acted upon, then really reached, then useful."""
    result = dict(selected=0,used=0,reached=0,completed=0)
    for i,row in enumerate(steps):
        trace = row["reflection"]
        if not trace or trace["goal"] is None:
            continue
        reached = trace["followed"] and trace["goal"] in [s["arrival"] for s in steps[i:]]
        result["selected"] += 1
        result["used"] += trace["followed"]
        result["reached"] += reached
        result["completed"] += reached and outcome=="success"
    return result


def cell(trials: list[dict], **observations: Any) -> Cell:
    return dict(trials=trials,observations=observations)


def _trained(world: World, seed: int, domain: str, extended: bool) -> AssociativeEngine:
    engine = AssociativeEngine()
    teach(Regulation(engine),world,lessons(world,Random(f"lessons:{domain}:{seed}")),extended)
    return engine


def _arms(baseline: bool, *names: str) -> tuple[str,...]:
    return ("original",) if baseline else names


# --- Experiments --------------------------------------------------------------------------

def experiment_a(seed: int, baseline: bool) -> Result:
    """Recomposition without a direct example, and cases that must not be solved."""
    result: Result = {}
    for condition in ("composed","composed_optional","direct","no_route","incompatible"):
        world = build(seed,"A",abstain=condition not in ("composed","direct"),
                      solvable=condition!="no_route")
        lived = world
        if condition=="direct":
            lived = replace(world,start=world.route[-1])
        elif condition=="incompatible":  # Same dynamics under a signal never observed.
            novel = f"novel{seed}"
            lived = replace(world,start=novel,
                            actions={**world.actions,novel:world.actions[world.start]},
                            arcs={**world.arcs,**{(novel,a):world.arcs[world.start,a]
                                                  for a in world.actions[world.start]}})
        with _trained(world,seed,"A",not baseline) as source:
            result[condition] = {}
            for arm in _arms(baseline,"ordinary","intact"):
                engine,r = clone(source)
                with engine:
                    result[condition][arm] = cell([execute(r,lived,arm)])
    # A separate, opaque operation requests a perfect answer from the evaluator.
    world = build(seed,"informant")
    start = world.start
    request = build(seed,"channel").start
    order = [*world.actions[start],request]
    Random(seed).shuffle(order)
    world = replace(world,actions={**world.actions,start:tuple(order)},
                    arcs={**world.arcs,(start,request):Arc(None,True,EXPENSIVE)})
    result["informant"] = {}
    with _trained(world,seed,"informant",not baseline) as source:
        for arm in _arms(baseline,"ordinary","intact"):
            engine,r = clone(source)
            with engine:
                trial = execute(r,world,arm)
                calls = sum(s["action"]==request for s in trial["steps"])
                result["informant"][arm] = cell([trial],requests=calls)
    return result


def experiment_b(seed: int, baseline: bool) -> Result:
    """The direct access fails or is expensive. Does an unrewarded state direct action?"""
    result: Result = {}
    for condition in ("fails","expensive"):
        world = build(seed,"B",direct=condition)
        with _trained(world,seed,"B",not baseline) as source:
            result[condition] = {}
            for arm in _arms(baseline,"ordinary","intact","no_subgoals"):
                engine,r = clone(source)
                with engine:
                    trial = execute(r,world,arm)
                    result[condition][arm] = cell(
                        [trial],took_direct=trial["steps"][0]["action"]==world.direct)
    return result


def experiment_c(seed: int, baseline: bool) -> Result:
    """Same target evidence with and without a solved, disjoint source domain."""
    source_world,target = build(seed,"C-source"),build(seed,"C-target")
    rng = Random(f"withheld:{seed}")
    result: Result = {}
    for condition in ("local","strict"):
        # In the strict case nothing is known about one intermediate state of the target.
        omitted = (rng.choice(target.route[1:]),) if condition=="strict" else ()
        order = lessons(target,Random(f"lessons:C:{seed}"),omitted)
        result[condition] = {}
        for arm in _arms(baseline,"ordinary","intact"):
            for experienced in (True,False):
                with AssociativeEngine() as engine:
                    r = Regulation(engine)
                    if experienced:
                        teach(r,source_world,lessons(source_world,Random(f"source:{seed}")),
                              not baseline)
                    teach(r,target,order,not baseline)
                    trial = execute(r,target,arm)
                    result[condition][arm if experienced else f"{arm}_without_source"] = cell(
                        [trial],first_correct=trial["steps"][0]["verdict"]=="correct")
    return result


def _revise(r: Regulation, world: World, arm: str, edge: Edge) -> Cell:
    """Repeat trials in the changed world. Count rounds until the false arc is given up."""
    trials,abandoned,recovered = [],None,None
    for i in range(ROUNDS):
        if ARMS[arm].get("reflect") and abandoned is None:
            selected = Regulation(r.engine).reflect(FAMILY,{world.start:True},world.actions[world.start])["selected"]
            abandoned = i if edge not in predicted(selected,world.start) else None
        trials.append(execute(r,world,arm))
        if recovered is None and trials[-1]["outcome"]=="success":
            recovered = i
    repeated = sum((s["state"],s["action"])==edge for t in trials for s in t["steps"])
    return cell(trials,abandoned_after=abandoned,recovered_after=recovered,
                invalid_arc_executions=repeated,
                last_round_success=trials[-1]["outcome"]=="success")


def experiment_d(seed: int, baseline: bool) -> Result:
    """Invalidate the cheap continuation. An alternative of equal length stays valid."""
    world = build(seed,"D",detour=True)
    rng = Random(f"change:D:{seed}")
    result: Result = {}
    with _trained(world,seed,"D",not baseline) as source:
        for condition in ("unchanged","transition","terminal"):
            node = world.route[-1] if condition=="terminal" else rng.choice(world.route[:-1])
            edge = node,world.useful[node]
            after = (world if condition=="unchanged" else
                     world.changed(edge,Arc(world.sink,False,world.arcs[edge].cost)))
            result[condition] = {}
            for arm in _arms(baseline,"ordinary","intact"):
                engine,r = clone(source)
                with engine:
                    before = execute(r,world,arm)
                    found = _revise(r,after,arm,edge)
                    found["observations"]["used_arc_before"] = any(
                        (s["state"],s["action"])==edge for s in before["steps"])
                    result[condition][arm] = found
        # The first step really leads somewhere other than it did in every lesson.
        result["displaced"] = {}
        for arm in _arms(baseline,"ordinary","intact"):
            engine,r = clone(source)
            with engine:
                choice = decide(r,world,world.start,arm)
                primary = choice["action"]==world.useful[world.start]
                other = world.detour[0] if primary else world.route[1]
                learn(r,choice,Arc(other,False,1),not baseline)
                result["displaced"][arm] = cell([execute(r,world,arm,other)])
        if not baseline:  # Evidence about one goal says nothing about another.
            engine,r = clone(source)
            with engine:
                known = r.reflect(FAMILY,{world.start:True},world.actions[world.start])
                other_goal = r.reflect("initiative",{world.start:True},world.actions[world.start])
                result["other_goal"] = dict(intact=cell(
                    [],route_for_known_goal=known["selected"] is not None,
                    route_for_other_goal=other_goal["selected"] is not None))
    return result


def _dump(engine: AssociativeEngine) -> str:
    return sha256("\n".join(engine.db.iterdump()).encode()).hexdigest()


def experiment_e(seed: int, baseline: bool) -> Result:
    """A plausible prediction becomes false. Only observations may count as evidence."""
    world = build(seed,"E",abstain=True)
    node = Random(f"change:E:{seed}").choice(world.route)
    edge = node,world.useful[node]
    after = world.changed(edge,Arc(world.sink,False,world.arcs[edge].cost))
    result: Result = dict(contradicted={})
    with _trained(world,seed,"E",not baseline) as source:
        for arm in _arms(baseline,"ordinary","intact"):
            engine,r = clone(source)
            with engine:
                result["contradicted"][arm] = _revise(r,after,arm,edge)
        if baseline:
            return result
        engine,r = clone(source)
        with engine:
            ask = FAMILY,{world.start:True},world.actions[world.start]
            before,history = _dump(engine),r.history()
            traces = [r.reflect(*ask) for _ in range(SIMULATIONS)]
            unchanged = _dump(engine)==before
            choices = [decide(r,world,world.start,"intact") for _ in range(SIMULATIONS)]
            context = engine.ctx
            engine.ctx = "other"  # Same database, other context.
            other = Regulation(engine)
            isolated = not other.history() and other.reflect(*ask)["selected"] is None
            engine.ctx = context
            result["simulated"] = dict(intact=cell(
                [],predicts_false_arc=edge in predicted(traces[0]["selected"],world.start),
                reflection_writes_nothing=unchanged,
                simulation_earns_no_evidence=r.history()==history,
                predictions_unchanged=all(c["predictions"]==choices[0]["predictions"]
                                          for c in choices),
                traces_stable=all(t["selected"]==traces[0]["selected"] for t in traces),
                simulations_in_repetitions=sum(t["count"] for t in traces[1:]),
                choice_agrees_with_reflection=all(
                    c["reflection"]["selected"]==traces[0]["selected"] for c in choices),
                other_context_isolated=isolated,
                simulations_first_time=traces[0]["count"],depth=traces[0]["depth"]))
    return result


def experiment_f(seed: int, baseline: bool) -> Result:
    """Interventions from identical copies, each decision also taken in isolation."""
    world = build(seed,"F")
    result: dict[str,Cell] = {}
    with _trained(world,seed,"F",not baseline) as source:
        origin = _dump(source)
        reference: dict[str,dict] = {}
        for arm in _arms(baseline,"ordinary","intact","no_access","no_compose","no_subgoals",
                         "permuted"):
            correct,equal,same_trace,same_prediction,changed = 0,True,0,0,0
            for node in world.route:
                engine,r = clone(source)
                with engine:
                    equal &= _dump(engine)==origin
                    choice = decide(r,world,node,arm)
                correct += world.advances(node,world.arcs[node,choice["action"]])
                if arm in ("original","ordinary"):
                    reference[f"action:{node}"] = choice
                if arm=="intact":
                    reference[f"trace:{node}"] = choice["reflection"]["selected"]
                base = reference[f"action:{node}"]
                same_prediction += choice["predictions"]==base["predictions"]
                changed += choice["action"]!=base["action"]
                if ARMS[arm].get("reflect"):
                    same_trace += choice["reflection"]["selected"]==reference[f"trace:{node}"]
            engine,r = clone(source)
            with engine:
                result[arm] = cell([execute(r,world,arm)],isolated_decisions=len(world.route),
                                   isolated_correct=correct,equal_start=equal,
                                   same_first_order_predictions=same_prediction,
                                   changed_actions=changed,
                                   same_trace_as_intact=same_trace)
    return dict(equivalent=result)


EXPERIMENTS: dict[str,Callable[[int,bool],Result]] = dict(
    A=experiment_a,B=experiment_b,C=experiment_c,D=experiment_d,E=experiment_e,F=experiment_f)


# --- Report -------------------------------------------------------------------------------

def summarize(trials: list[dict]) -> dict:
    """Every cost stays in its own unit and column."""
    steps = [s for t in trials for s in t["steps"]]
    traces = [s["reflection"] for s in steps if s["reflection"]]
    verdicts = Counter(s["verdict"] for s in steps)
    firsts = Counter(t["steps"][0]["verdict"] for t in trials)
    kinds = "correct","error","abstention"
    return dict(
        trials=len(trials),successes=sum(t["outcome"]=="success" for t in trials),
        outcomes=dict(sorted(Counter(t["outcome"] for t in trials).items())),
        decisions={k:verdicts[k] for k in kinds},first_decisions={k:firsts[k] for k in kinds},
        correct_abstentions=sum(s["verdict"]=="abstention" and not s["solvable"] for s in steps),
        operation_cost=sum(s["cost"] for s in steps),
        first_order_work=sum(s["first_order_work"] for s in steps),
        second_order_work=sum(s["second_order_work"] for s in steps),
        reflection_work=sum(t["work"] for t in traces),
        reflections=len(traces),simulations=sum(t["count"] for t in traces),
        max_depth=max((t["depth"] for t in traces),default=0),
        recommendations=sum(t["steps"] is not None for t in traces),
        recommendations_executed=sum(t["followed"] for t in traces),
        predicted_arrivals_observed=sum(t["foreseen"] for t in traces),
        statuses=dict(sorted(Counter(t["status"] for t in traces).items())),
        goals={k:sum(t["chain"][k] for t in trials)
               for k in ("selected","used","reached","completed")},
        discarded=sum(t["discarded"] for t in traces))


def _observations(cells: list[Cell]) -> dict:
    """Sum of each observation over the seeds where it is defined."""
    result = {}
    for key in cells[0]["observations"]:
        values = [v for c in cells if (v := c["observations"][key]) is not None]
        result[key] = dict(sum=sum(values),defined=len(values),seeds=len(cells))
    return result


def contrast(rows: list[dict[str,Cell]], arm: str, control: str) -> dict:
    """Paired by seed. The gain per cost is undefined when there is no additional work."""
    wins = [[sum(t["outcome"]=="success" for t in row[name]["trials"]) for row in rows]
            for name in (arm,control)]
    left,right = (summarize([t for row in rows for t in row[name]["trials"]])
                  for name in (arm,control))
    gain = sum(wins[0])-sum(wins[1])
    extra = {k:left[k]-right[k] for k in
             ("operation_cost","first_order_work","second_order_work","reflection_work")}
    work = sum(v for k,v in extra.items() if k!="operation_cost")
    return dict(arm=arm,control=control,additional_successes=gain,
                seeds_better=sum(a>b for a,b in zip(*wins)),
                seeds_worse=sum(a<b for a,b in zip(*wins)),
                seeds_equal=sum(a==b for a,b in zip(*wins)),additional=extra,
                successes_per_1000_additional_work=round(1000*gain/work,4) if work>0 else None)


def evaluate(seeds: Iterable[int], *, baseline: bool = False, held_out: bool = False) -> dict:
    seeds = list(seeds)
    if not held_out and any(seed in RESERVED for seed in seeds):
        raise ValueError("Semillas reservadas: exigen la evaluación final explícita")
    extended = "reflect" in inspect.signature(Regulation.choose).parameters
    if not baseline and not extended:
        raise RuntimeError("Este motor no admite reflexión; use --baseline")
    detail = {name:{str(seed):run(seed,baseline) for seed in seeds}
              for name,run in EXPERIMENTS.items()}
    aggregate: dict[str,dict] = {}
    contrasts: dict[str,dict] = {}
    totals: dict[str,list[dict]] = {}
    for name,by_seed in detail.items():
        aggregate[name],contrasts[name] = {},{}
        for condition in next(iter(by_seed.values()),{}):
            rows = [result[condition] for result in by_seed.values()]
            aggregate[name][condition] = {}
            for arm in rows[0]:
                trials = [t for row in rows for t in row[arm]["trials"]]
                totals.setdefault(arm,[]).extend(trials)
                aggregate[name][condition][arm] = dict(
                    **(summarize(trials) if trials else {}),
                    observations=_observations([row[arm] for row in rows]))
            pairs = [("intact",arm) for arm in rows[0]
                     if "intact" in rows[0] and arm!="intact" and not arm.endswith("_source")]
            pairs += [(arm,f"{arm}_without_source") for arm in rows[0]
                      if f"{arm}_without_source" in rows[0]]
            contrasts[name][condition] = [contrast(rows,*pair) for pair in pairs]
    against = [dict(experiment=name,condition=condition,**c) for name,found in contrasts.items()
               for condition,cs in found.items() for c in cs if c["control"]=="ordinary"]
    aggregate["G"] = dict(
        by_arm={arm:summarize(trials) for arm,trials in totals.items() if trials},
        without_benefit=[c for c in against if c["additional_successes"]<=0],
        adverse=[c for c in against if c["seeds_worse"]],
        external_consultations=None,
        note="Solo A/informant tiene un canal simulado. Las consultas figuran en observations.requests.")
    if not baseline and "A" in detail:
        aggregate["G"]["simulated_requests_avoided"] = sum(
            bool(pair["ordinary"]["observations"]["requests"]) and
            not pair["intact"]["observations"]["requests"] and
            pair["intact"]["trials"][0]["outcome"]=="success"
            for seed_row in detail["A"].values() for pair in [seed_row["informant"]])
    module = Path(str(metacognition.__file__)).read_bytes().replace(b"\r\n",b"\n")
    return dict(
        protocol="PROTOCOL_REFLECTION.md",mode="baseline" if baseline else "reflection",
        held_out=held_out,seeds=seeds,engine=dict(
            metacognition_sha256=sha256(module).hexdigest(),supports_reflection=extended),
        limits=dict(steps=STEPS,repeats=REPEATS,rounds=ROUNDS,simulations=SIMULATIONS),
        aggregate=aggregate,contrasts=contrasts,detail=detail)


def selection(held_out: bool) -> range:
    return RESERVED if held_out else DEVELOPMENT


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--baseline",action="store_true",help="solo la interfaz original")
    parser.add_argument("--held-out",action="store_true",help="semillas reservadas, una vez congelado")
    parser.add_argument("--output",type=Path,help="archivo JSON; por defecto, salida estándar")
    args = parser.parse_args(argv)
    report = evaluate(selection(args.held_out),baseline=args.baseline,held_out=args.held_out)
    text = json.dumps(report,indent=2)
    if args.output:
        args.output.write_text(text+"\n",encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
