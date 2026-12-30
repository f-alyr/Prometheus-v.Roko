"""Context-specific access to recombined operations. No domain vocabulary."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace
from fractions import Fraction
from heapq import nsmallest
from itertools import takewhile
import json
from math import exp


@dataclass(frozen=True)
class Jump:
    kind: str
    origin: str
    destination: str
    support: int
    score: float
    threshold: float
    accepted: bool
    policy: str
    node: str = ""
    reconsidered: bool = False
    familiarity: float = 0.  # Only measured when inhibited jumps compete.


@dataclass(frozen=True)
class Focus:
    """One attended register: its score and its share of a unit resource."""
    key: str
    score: float
    share: float
    familiarity: float = 0.


DEPTH = 8  # Deepest search a query may request.
CAPACITY = 4
TEMPERATURE = .25
# Threshold distance covered by one fully focused recognition of a relation of weight 1.
# A tenth of the .45 span of `cutoff`: one error is recoverable on the second recognition.
RECURRENCE = .045


def _smooth_score(weights: list[float]) -> float:
    """Bounded noisy-or, ported unchanged from the original LocalSemanticReasoner."""
    product = 1.0
    for weight in sorted((max(0.0, min(item, 1.0)) for item in weights), reverse=True)[:8]:
        product *= 1.0 - weight
    return round(1.0 - product, 3)


def attend(scores,meter,capacity=CAPACITY,temperature=TEMPERATURE):
    """Select at most `capacity` registers and normalize among them. Ties are stable."""
    if capacity<1 or temperature<=0:
        raise ValueError("Atención fuera de rango")
    meter.take(len(scores))
    chosen = nsmallest(capacity,scores.items(),key=lambda item: (-item[1],item[0]))
    if not chosen:
        return ()
    top = chosen[0][1]
    mass = [exp((score-top)/temperature) for _,score in chosen]
    total = sum(mass)
    return tuple(Focus(key,score,m/total) for (key,score),m in zip(chosen,mass))


def activation(cues,overlay,edges,meter):
    """Attend to current observations, then propagate that share one step.

    Direct and propagated signals combine without exceeding full activation.
    """
    meter.take(len(cues)+len(overlay))
    signal = {node:1. for node in cues}
    total = sum(len(roles) for roles in overlay.values()) or 1
    for node,roles in overlay.items():
        signal[node] = signal.get(node,0.)+len(roles)/total
    signals = defaultdict(list)
    for focus in attend(signal,meter):
        signals[focus.key].append(focus.share)
        ends = set()
        for graph in (edges,overlay):
            for values in graph.get(focus.key,{}).values():
                meter.take(len(values))
                ends.update(values)
        for end in ends:
            signals[end].append(focus.share/len(ends))
    return defaultdict(float,{node:_smooth_score(parts) for node,parts in signals.items()})


def familiarity(decisions,model,overlay,meter,depth=1):
    """Share of the learned directed paths that is observed from each jump's node.

    Learned paths are the two steps of the induced rules the jump leads into and the
    divergences crystallized by sleep. An unobserved step unfolds through the rules
    that compose it. Routes have at most `depth`+1 steps, as in a proof of that depth.
    Each distinct observed route contributes its best share, so a new divergence keeps
    partial familiarity. Routes are identified by their episodes: equivalent paths and
    prefixes add nothing. Revisited nodes and contradictions stop a route. Names of
    nodes never matter.
    """
    rules = model.get("rules",())
    meter.take(len(decisions))
    by_goal,by_start = model.get("index"),model.get("starts")
    if by_goal is None or by_start is None:
        # Older snapshots remain readable without modifying their memory.
        meter.take(len(rules))
        by_goal,by_start = defaultdict(list),defaultdict(list)
        for i,(goal,left,_,_) in enumerate(rules):
            by_goal[goal].append(i)
            by_start[left].append(i)

    def paths(jump):
        if jump.kind=="schema":
            yield json.loads(jump.policy)[4]  # The two steps of the transferred operation.
            return
        if jump.kind=="join":
            chosen = by_goal.get(jump.destination,())
            starts = dict.fromkeys(rules[i][1] for i in chosen)
        else:
            starts = (jump.destination,)
            if jump.kind=="bridge":
                # A bridge policy records the roles shared by both nodes.
                starts = json.loads(jump.policy)[4]
                meter.take(len(starts))
            chosen = (i for role in starts for i in by_start.get(role,()))
        for i in chosen:
            yield rules[i][1:3]
        for role in starts:
            yield from model.get("divergences",{}).get(role,())

    def follow(trail,route,pending,shares):
        """Record the share of every observed prefix. True if the path is complete."""
        if not pending:
            return True
        if len(route)>depth:
            return False
        role,*rest = pending
        saved = model["edges"].get(trail[-1],{}).get(role,{})
        current = overlay.get(trail[-1],{}).get(role,{})
        meter.take(1+len(saved)+len(current))
        ends = {**saved,**current}
        if len(ends)==1:
            end,ref = next(iter(ends.items()))
            if end in trail or ref in route:
                return False
            route = (*route,ref)
            shares[route] = max(shares.get(route,0.),len(route)/(len(route)+len(rest)))
            return follow((*trail,end),route,rest,shares)
        return (not ends and len(route)+len(pending)<=depth and
                any(follow(trail,route,[*rules[i][1:3],*rest],shares)
                    for i in by_goal.get(role,())))

    result = {}
    for jump in decisions:
        key = jump.policy,jump.node
        if key in result:
            continue
        shares = {}
        if any(follow((jump.node,),(),path,shares) for path in paths(jump)):
            result[key] = 1.
            continue
        inner = {route[:-1] for route in shares}
        result[key] = _smooth_score([max(shares[route[:n]] for n in range(1,len(route)+1))
                                     for route in shares if route not in inner])
    return result


def reconsider(db,ctx,decisions,field,meter,familiar=None):
    """Accumulate contextual activation of inhibited jumps until it crosses their threshold.

    `seen` holds activation, in units of one fully focused recognition. Jumps compete
    for it: each gains its activation scaled by its share relative to the leader's.
    Familiarity f only tilts that competition: a drive d becomes d+f*d*(1-d), which is
    neutral at f=0, stays within 1 and cannot lift a much weaker jump past its rival.
    A first recognition stays inhibited, and a jump without activation gains nothing.
    Recognition never touches pos/neg. It only buys one exploratory access, and
    none while an earlier exploration of the same jump awaits its outcome.
    """
    familiar = familiar or {}
    meter.take(len(decisions))
    candidates = {}
    for jump in decisions:
        active = min(1.,field.get(jump.node,0.))
        if active>0 and NEUTRAL<=jump.score<jump.threshold:
            drive = active*jump.score
            if jump.policy not in candidates or drive>candidates[jump.policy][0]:
                candidates[jump.policy] = drive,active,jump
    # One read and one write each. Nothing is written until every charge is paid.
    meter.take(2*len(candidates))
    past = {}
    for key in candidates:
        seen,waiting = db.execute("""SELECT r.seen,t.id IS NOT NULL AND t.actual IS NULL
            FROM m9_recognition r LEFT JOIN m9_trial t ON t.id=r.trial
            WHERE r.ctx=? AND r.policy=?""",(ctx,key)).fetchone() or (0.,0)
        if not waiting:
            past[key] = seen
    known = {key:familiar.get((key,candidates[key][2].node),0.) for key in past}
    drives = {key:candidates[key][0] for key in past}
    # The same bounded combination used for direct and propagated activation.
    rivals = attend({key:_smooth_score([d,known[key]*d]) if known[key] else d
                     for key,d in drives.items()},meter)
    trace = {}
    margins = {}
    for rival in rivals:
        _,active,jump = candidates[rival.key]
        seen = past[rival.key]
        trace[rival.key] = seen+active*rival.share/rivals[0].share
        margin = jump.score+RECURRENCE*jump.score*trace[rival.key]-jump.threshold
        if seen>0 and margin>=0:
            margins[rival.key] = margin
    focus = tuple(replace(f,familiarity=known[f.key]) for f in attend(margins,meter))
    db.executemany("""INSERT INTO m9_recognition(ctx,policy,seen) VALUES(?,?,?)
        ON CONFLICT(ctx,policy) DO UPDATE SET seen=excluded.seen""",
        [(ctx,key,seen) for key,seen in trace.items()])
    return focus


def spend(db,ctx,key,trial=None):
    """An exploration uses up its accumulated recognition, whatever it finds."""
    db.execute("UPDATE m9_recognition SET seen=0,trial=COALESCE(?,trial) WHERE ctx=? AND policy=?",
               (trial,ctx,key))


def baseline(db,ctx,situation):
    row = db.execute("SELECT pos,neg FROM m9_policy WHERE ctx=? AND scene=?",
                     (ctx,situation)).fetchone()
    pos,neg = row or (0.,0.)
    weight = (1+pos)/(2+pos+neg)
    return .5+.45*(1-weight)


def projections(graph,meter):
    """Replay common inputs. One inconsistent co-observation vetoes an alignment."""
    equal = defaultdict(list)
    incompatible = set()
    for node,roles in graph.items():
        for a,x in roles.items():
            for b,y in roles.items():
                meter.take()
                if a>=b:
                    continue
                if len(x)!=1 or x.keys()!=y.keys():
                    incompatible.add((a,b))
                    continue
                end = next(iter(x))
                equal[a,b].append([node,end,x[end],y[end]])
    result = defaultdict(list)
    for (a,b),proof in sorted(equal.items()):
        meter.take(len(proof))
        if (a,b) not in incompatible and len({x[1] for x in proof})>=2:
            result[a].append([b,proof])
            result[b].append([a,proof])
    return result


def crystallize(graph,rules,meta,meter):
    """Reify operations and nested operations, with observation IDs as leaves."""
    index = defaultdict(list)
    starts = defaultdict(list)
    objects = []
    for i,(target,left,right,rows) in enumerate(rules):
        meter.take(len(rows))
        index[target].append(i)
        starts[left].append(i)
        objects.append({"output":target,"steps":[left,right],"support":len(rows),
                        "episodes":[w[3:] for w in rows]})
    # Canonical plans use references to operations rather than copying their data.
    plans = []
    for i,(goal,left,right,outer) in enumerate(rules):
        for j,(inner,_,_,witnesses) in enumerate(rules):
            meter.take()
            if i==j or inner not in (left,right):
                continue
            for side,slot in enumerate((left,right)):
                if slot==inner:
                    plans.append([i,j,side,min(len(outer),len(witnesses))])
    postings = defaultdict(lambda: defaultdict(list))
    for node,roles in graph.items():
        for role,values in roles.items():
            meter.take(len(values))
            for value in values:
                postings[role][value].append(node)
    return dict(version=9,index=index,starts=starts,objects=objects,plans=plans,postings=postings,
                projections=projections(graph,meter))


def divergences(graph,meter):
    """Index the recurrent directed paths that lead to a branching of continuations.

    The graph only holds stored episodes, never predictions. A path recurs when two
    of its walks share neither nodes nor episodes. For each first step and length,
    only the CAPACITY most supported paths grow, up to DEPTH+1 steps.
    """
    def grow(path,nodes,refs,into):
        for role,ends in graph.get(nodes[-1],{}).items():
            meter.take()
            if len(ends)!=1:
                continue
            end,ref = next(iter(ends.items()))
            if end not in nodes and ref not in refs:
                into[*path,role].append(((*nodes,end),(*refs,ref)))

    def support(walks):
        used,count = set(),0
        for nodes,refs in walks:
            meter.take(len(nodes))
            if used.isdisjoint(nodes) and used.isdisjoint(refs):
                used.update(nodes,refs)
                count += 1
        return count

    level = defaultdict(list)
    for node in graph:
        grow((),(node,),(),level)
    recurrent = []
    after = defaultdict(set)
    for _ in range(DEPTH):
        grown = defaultdict(list)
        for path,walks in level.items():
            for nodes,refs in walks:
                grow(path,nodes,refs,grown)
        ranked = defaultdict(list)
        for path,walks in grown.items():
            count = support(walks)
            if count>=2:
                ranked[path[0]].append((-count,path))
        level = {path:grown[path] for rows in ranked.values()
                 for _,path in nsmallest(CAPACITY,rows)}
        if not level:
            break
        recurrent.extend(level)
        for path in level:
            after[path[-2]].add(path[-1])
    # Only paths ending in a branch tell routes apart. Longer ones contain their prefixes.
    meter.take(sum(map(len,recurrent)))
    ends = [path for path in recurrent if len(after[path[-2]])>1]
    inner = {path[:n] for path in ends for n in range(2,len(path))}
    result = defaultdict(list)
    for path in ends:
        if path not in inner:
            result[path[0]].append(path)
    return result


def install(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS m9_local(
            ctx TEXT, policy TEXT, pos REAL, neg REAL, PRIMARY KEY(ctx,policy));
        CREATE TABLE IF NOT EXISTS m9_policy(
            ctx TEXT, scene TEXT, pos REAL, neg REAL, PRIMARY KEY(ctx,scene));
        CREATE TABLE IF NOT EXISTS m9_trial(
            id INTEGER PRIMARY KEY, ctx TEXT, scene TEXT, question TEXT, prediction TEXT,
            trace TEXT, actual TEXT, correct INTEGER, revised REAL);
        CREATE TABLE IF NOT EXISTS m9_recognition(
            ctx TEXT, policy TEXT, seen REAL, trial INTEGER, PRIMARY KEY(ctx,policy));
    """)


def resolve(db,ctx,trial,actual,rho):
    if not 0<=rho<=1:
        raise ValueError("Descuento fuera de rango")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("""SELECT scene,prediction,trace FROM m9_trial
                      WHERE id=? AND ctx=? AND actual IS NULL""",(trial,ctx)).fetchone()
        if not row:
            raise ValueError("Predicción inexistente o ya resuelta")
        scene,prediction,trace = row
        policies = json.loads(trace).get("credit",[])
        if len(policies)!=1:
            raise ValueError("El ensayo carece de una atribución única")
        ok = int(prediction==actual)
        db.execute("""INSERT INTO m9_policy VALUES(?,?,?,?)
            ON CONFLICT(ctx,scene) DO UPDATE SET
                pos=?*pos+excluded.pos,neg=?*neg+excluded.neg""",(ctx,scene,ok,1-ok,rho,rho))
        db.execute("""INSERT INTO m9_local VALUES(?,?,?,?)
            ON CONFLICT(ctx,policy) DO UPDATE SET
                pos=?*pos+excluded.pos,neg=?*neg+excluded.neg""",(ctx,policies[0],ok,1-ok,rho,rho))
        spend(db,ctx,policies[0])
        threshold = local_threshold(db,ctx,policies[0])
        db.execute("UPDATE m9_trial SET actual=?,correct=?,revised=? WHERE id=?",
                   (actual,ok,threshold,trial))
        return dict(correct=bool(ok),threshold=threshold)


def cutoff(pos=0.,neg=0.):
    return .5+.45*(1-(1+pos)/(2+pos+neg))


# Jumps below this were never admissible, so no recognition can reopen them.
NEUTRAL = cutoff()


def local_threshold(db,ctx,key):
    pos,neg = db.execute("SELECT pos,neg FROM m9_local WHERE ctx=? AND policy=?",
                         (ctx,key)).fetchone() or (0.,0.)
    return cutoff(pos,neg)


def credit(proof,decisions):
    if proof[0]=="fact":
        return set()
    if proof[0] in ("compose","schema"):
        keys = credit(proof[2],decisions) | credit(proof[3],decisions)
    else:
        keys = set()
    if proof[-1] is not None:
        keys.add(decisions[proof[-1]].policy)
    return keys


def strength(n):
    return (1+n)/(2+n)


def admit(score,threshold,key,opened):
    return score>=threshold or (key==opened and score>=NEUTRAL)


def accept(decisions,kind,origin,destination,n,threshold,node="",opened=None):
    score = strength(n)
    threshold,key = threshold(kind,origin,destination)
    allowed = admit(score,threshold,key,opened)
    if not isinstance(destination,str):
        destination = " + ".join(destination)
    decisions.append(Jump(kind,origin,destination,n,score,threshold,allowed,key,node,
                          allowed and score<threshold))
    return allowed


def bridge(node, role, model, overlay, meter, decisions, threshold, opened=None):
    """Propose a cross-node continuation using other roles only."""
    def profile(x):
        saved = model["edges"].get(x,{})
        temp = overlay.get(x,{})
        meter.take(len(saved)+len(temp))
        facts = {}
        for key in saved.keys() | temp.keys():
            base = saved.get(key,{})
            observed = temp.get(key,{})
            meter.take(len(base)+len(observed))
            values = {**base,**observed}
            if len(values)==1:
                facts[key] = next(iter(values.items()))
            else:
                return {}
        return facts

    original = profile(node)
    if len(original)<2:
        return {}
    candidates = set()
    for key,(value,_) in original.items():
        bucket = model.get("postings",{}).get(key,{}).get(value,())
        meter.take(len(bucket))
        candidates.update(bucket)
    meter.take(len(overlay))
    candidates.update(overlay)
    paths = {}
    for other in sorted(candidates-{node}):
        alternate = profile(other)
        if role not in alternate:
            continue
        destination,ref = alternate.pop(role)
        common = original.keys() & alternate.keys()
        if len(common)<2 or any(original[k][0]!=alternate[k][0] for k in common):
            continue
        coverage = len(common)/len(original.keys() | alternate.keys())
        n = len(common)
        score = coverage*(1+n)/(2+n)
        limit,key = threshold("bridge",role,sorted(common))
        allowed = admit(score,limit,key,opened)
        decisions.append(Jump("bridge",node,other,n,score,limit,allowed,key,node,
                              allowed and score<limit))
        if allowed:
            evidence = [(k,original[k],alternate[k]) for k in sorted(common)]
            paths[destination] = ("bridge",node,other,role,destination,ref,evidence,len(decisions)-1)
    return paths


GOAL = "progress"  # The only superior objective. States are never labelled as desirable.


def _state(traits):
    if any(type(v) is not bool for v in traits.values()):
        raise ValueError("Los rasgos deben ser booleanos")
    return frozenset(traits.items())


def _observed(rows, meter):
    """Group chronological outcomes by state and operation: progress, successor or neither."""
    meter.take(len(rows))
    groups = defaultdict(list)
    last = None
    for row in rows:
        if last is not None and row["id"]<=last:
            raise ValueError("Los episodios deben ser cronológicos y únicos")
        last = row["id"]
        if type(row["progress"]) is not bool or type(row["cost"]) is not int or row["cost"]<0:
            raise ValueError("Resultado fuera de rango")
        start = _state(row["start"])
        end = None if row["end"] is None else _state(row["end"])
        outcome = GOAL if row["progress"] else None if end==start else end
        groups[start,row["action"]].append((outcome,end,row["id"],row["cost"]))
    return groups


def _describe(arcs):
    """One route as JSON. Each composition holds an operation and the route it continues."""
    def number(x):
        return round(float(x),3)

    rate,cost,score,nested,steps = Fraction(1),Fraction(0),Fraction(1),None,[]
    leaves = []
    for start,action,_,frequency,price,trust,past,run in reversed(arcs):
        ends = {end for _,end,_,_ in run}
        end = ends.pop() if len(ends)==1 else None  # Progress may leave no known state.
        leaf = dict(action=action,start=dict(sorted(start)),
                    end=None if end is None else dict(sorted(end)),
                    support=len(run),observed=len(past),rate=number(frequency),
                    cost=number(price),score=number(trust),provenance=[ref for _,_,ref,_ in run])
        leaves.insert(0,leaf)
        rate,cost,score,steps = rate*frequency,cost+price,score*trust,[action,*steps]
        nested = leaf if nested is None else dict(
            steps=steps,cost=number(cost),score=number(score),parts=[leaf,nested])
    return dict(steps=list(steps),states=[dict(x["end"]) for x in leaves if x["end"] is not None],
                cost=number(cost),rate=number(rate),score=number(score),
                provenance=[list(x["provenance"]) for x in leaves],composition=nested)


def reflect(rows,signals,actions,meter,*,depth=DEPTH,compose=True):
    """Compose observed transitions into routes from the present state to progress.

    An operation counts only while its latest outcomes in one exact state agree often
    enough to be admitted by `strength`. Any other outcome inhibits what preceded it.
    Routes grow backwards from progress, each one composed of an operation and a shorter
    route, without repeating states. Each state keeps its CAPACITY best continuations by
    observed success rate, then cost, then support. `actions` only restricts the first
    step. Nothing is stored, and a route is a conjecture, never evidence.

    Uses at most 2*depth*len(rows)+CAPACITY units of `meter`, which raises when exhausted.
    """
    if type(depth) is not int or not 1<=depth<=DEPTH:
        raise ValueError("Profundidad fuera de rango")
    limit = depth if compose else 1
    now = _state(signals)
    inhibited = []

    def inhibit(reason,start,action,refs):
        inhibited.append(dict(reason=reason,action=action,start=dict(sorted(start)),provenance=refs))

    outgoing = defaultdict(list)
    for (start,action),past in _observed(rows,meter).items():
        outcome = past[-1][0]
        run = list(takewhile(lambda x: x[0]==outcome,reversed(past)))[::-1]
        trust = strength(Fraction(len(run)))
        if outcome is None:
            reason = "sin sucesor" if past[-1][1] is None else "sin cambio"
        elif trust<NEUTRAL:  # One outcome is an event; a second one makes it a regularity.
            reason = "contradicción" if len(past)>len(run) else "sin recurrencia"
        elif start==now and action not in actions:
            reason = "no admisible"
        elif outcome==now:
            reason = "ciclo"
        else:
            hits = sum(x[0]==outcome for x in past)
            outgoing[start].append((start,action,outcome,Fraction(hits,len(past)),
                                    Fraction(sum(x[3] for x in run),len(run)),trust,past,run))
            continue
        inhibit(reason,start,action,[x[2] for x in past])

    # Only operations that the present state can lead to are worth composing.
    into = defaultdict(list)
    seen,frontier = {now},[now]
    for _ in range(limit):
        following = []
        for state in frontier:
            arcs = outgoing.get(state,())
            meter.take(len(arcs))
            for arc in arcs:
                into[arc[2]].append(arc)
                if arc[2]!=GOAL and arc[2] not in seen:
                    seen.add(arc[2])
                    following.append(arc[2])
        frontier = following

    # A route sorts by (-rate, cost, -score, steps). Exact fractions keep ties exact.
    routes = defaultdict(list)
    fresh = {GOAL:[(Fraction(-1),Fraction(0),Fraction(-1),(),())]}
    count = deepest = 0
    circular = set()
    for size in range(1,limit+1):
        grown = defaultdict(list)
        for state,continuations in fresh.items():
            for arc in into.get(state,()):
                start,action,_,rate,cost,trust,_,run = arc
                for r,c,s,steps,arcs in continuations:
                    meter.take()
                    if any(start==x[0] for x in arcs):
                        if (start,action) not in circular:
                            circular.add((start,action))
                            inhibit("ciclo",start,action,[x[2] for x in run])
                        continue
                    count += 1
                    grown[start].append((r*rate,c+cost,s*trust,(action,*steps),(arc,*arcs)))
        if not grown:
            break
        deepest = size
        fresh = {}
        for state,new in grown.items():
            routes[state] = nsmallest(CAPACITY,routes[state]+new,key=lambda x: x[:4])
            fresh[state] = [x for x in routes[state] if len(x[3])==size]

    found = routes.get(now,[])
    # Routes are already ordered, so equal rates are attended from the cheapest one.
    focus = attend({str(i):float(-x[0]) for i,x in enumerate(found)},meter)
    ranked = [dict(_describe(found[int(f.key)][4]),share=f.share) for f in focus]
    if not ranked:
        inhibit("sin ruta",now,None,[])
    return dict(selected=ranked[0] if ranked else None,alternatives=ranked[1:],
                inhibited=inhibited,depth=deepest,count=count)
