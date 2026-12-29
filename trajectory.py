"""Context-specific access to recombined operations. No domain vocabulary."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import json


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
    objects = []
    for i,(target,left,right,rows) in enumerate(rules):
        meter.take(len(rows))
        index[target].append(i)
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
    return dict(version=9,index=index,objects=objects,plans=plans,postings=postings,
                projections=projections(graph,meter))


def install(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS m9_local(
            ctx TEXT, policy TEXT, pos REAL, neg REAL, PRIMARY KEY(ctx,policy));
        CREATE TABLE IF NOT EXISTS m9_policy(
            ctx TEXT, scene TEXT, pos REAL, neg REAL, PRIMARY KEY(ctx,scene));
        CREATE TABLE IF NOT EXISTS m9_trial(
            id INTEGER PRIMARY KEY, ctx TEXT, scene TEXT, question TEXT, prediction TEXT,
            trace TEXT, actual TEXT, correct INTEGER, revised REAL);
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
        threshold = local_threshold(db,ctx,policies[0])
        db.execute("UPDATE m9_trial SET actual=?,correct=?,revised=? WHERE id=?",
                   (actual,ok,threshold,trial))
        return dict(correct=bool(ok),threshold=threshold)


def local_threshold(db,ctx,key):
    pos,neg = db.execute("SELECT pos,neg FROM m9_local WHERE ctx=? AND policy=?",
                         (ctx,key)).fetchone() or (0.,0.)
    return .5+.45*(1-(1+pos)/(2+pos+neg))


def credit(proof,decisions):
    if proof[0]=="fact":
        return set()
    if proof[0]=="compose":
        keys = credit(proof[2],decisions) | credit(proof[3],decisions)
    else:
        keys = set()
    if proof[-1] is not None:
        keys.add(decisions[proof[-1]].policy)
    return keys


def accept(decisions,kind,origin,destination,n,threshold):
    strength = (1+n)/(2+n)
    threshold,key = threshold(kind,origin,destination)
    allowed = strength>=threshold
    decisions.append(Jump(kind,origin,destination,n,strength,threshold,allowed,key))
    return allowed

def bridge(node, role, model, overlay, meter, decisions, threshold):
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
        cutoff,key = threshold("bridge",role,sorted(common))
        decisions.append(Jump("bridge",node,other,n,score,cutoff,score>=cutoff,key))
        if score>=cutoff:
            evidence = [(k,original[k],alternate[k]) for k in sorted(common)]
            paths[destination] = ("bridge",node,other,role,destination,ref,evidence,len(decisions)-1)
    return paths
