"""Structural schemas shared by learned operations. No domain vocabulary.

A schema is the shape of one operation, or of two nested ones, once the names of its
relations become variable roles. It never states a fact: it only lends support to an
operation that another domain has shown too few times to be learned on its own.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import json

from . import trajectory as tr


@dataclass(frozen=True)
class Question:
    """An unobserved relation, worded with its learned frame, and what it would settle."""
    text: str
    node: str
    role: str
    reason: str  # "gap": missing premise. "test": one prediction. "divergence": several.
    options: tuple[str, ...] = ()  # Predictions at stake. They are not observations.
    operations: tuple[dict, ...] = ()


def shape(operations):
    """Rename relations by order of appearance, keeping only which roles coincide."""
    names = {}
    return tuple(tuple(names.setdefault(role,len(names)) for role in operation)
                 for operation in operations)


def domains(rules,meter):
    """Relations linked by some learned operation belong to one domain."""
    home = {}
    for goal,left,right,_ in rules:
        meter.take(1+len(home))
        old = {home.get(role,role) for role in (goal,left,right)}
        new = min(old)
        home.update({role:new for role,at in home.items() if at in old})
        home.update(dict.fromkeys((goal,left,right),new))
    return home


def episodes(rows):
    return {ref for row in rows for ref in row[3:]}


def induce(rules,partial,plans,meter):
    """Find shapes recurring in disjoint domains, and the partial operations they fit.

    `partial` holds operations with some witness and no counterexample, but too few
    witnesses to become rules. Sources share neither relations nor episodes with each
    other or with the domain that receives the schema.
    """
    home = domains(rules,meter)
    groups = defaultdict(list)
    for motif in [(i,) for i in range(len(rules))]+sorted({(i,j) for i,j,_,_ in plans}):
        meter.take(1+sum(len(rules[i][3]) for i in motif))
        groups[shape([rules[i][:3] for i in motif])].append(
            (motif,home[rules[motif[0]][0]],set().union(*(episodes(rules[i][3]) for i in motif))))

    def sources(form,homes=(),refs=()):
        homes,refs,found = set(homes),set(refs),[]
        for motif,at,seen in groups.get(form,()):
            meter.take()
            if at not in homes and refs.isdisjoint(seen):
                homes.add(at)
                refs |= seen
                found.append(list(motif))
        return found

    schemas,number = [],{}
    for form in sorted(groups):
        found = sources(form)
        if tr.strength(len(found))>=tr.NEUTRAL:
            number[form] = len(schemas)
            schemas.append(dict(shape=form,support=len(found),sources=found))
    transfers = []
    if not schemas:
        return schemas,transfers
    by_goal,by_step = defaultdict(list),defaultdict(list)
    for i,(goal,left,right,_) in enumerate(rules):
        meter.take()
        by_goal[goal].append(i)
        for role in {left,right}:
            by_step[role].append(i)
    for goal,left,right,rows in partial:
        meter.take(1+len(rows))
        own,index = (goal,left,right),len(rules)+len(transfers)
        # Alone, or nested with an operation already learned in its domain.
        motifs = [((own,),None)]
        motifs += [((own,rules[i][:3]),i) for role in sorted({left,right}) for i in by_goal[role]]
        motifs += [((rules[i][:3],own),i) for i in by_step[goal]]
        grounds,joins = [],[]
        for operations,anchor in motifs:
            meter.take()
            form = shape(operations)
            if form not in number:
                continue
            refs = episodes(rows) | (episodes(rules[anchor][3]) if anchor is not None else set())
            found = sources(form,{home.get(role,role) for op in operations for role in op},refs)
            if tr.strength(len(found))<tr.NEUTRAL:
                continue
            grounds.append(dict(schema=number[form],anchor=anchor,sources=found))
            if anchor is not None:
                outer,inner = operations
                pair = (index,anchor) if tuple(outer)==own else (anchor,index)
                joins += [[*pair,side] for side,role in enumerate(outer[1:]) if role==inner[0]]
        if grounds:
            transfers.append(dict(rule=list(own),support=max(len(g["sources"]) for g in grounds),
                                  grounds=grounds,joins=joins,witnesses=rows))
    return schemas,transfers


def borrowed(proof):
    """Indices of the transferred operations a proof relies on."""
    if proof[0] not in ("compose","schema"):
        return set()
    own = {proof[1]} if proof[0]=="schema" else set()
    return own | borrowed(proof[2]) | borrowed(proof[3])


def explain(model,indices,meter):
    """Provenance: shapes, source operations with their episodes, and local witnesses."""
    result = []
    for k in sorted(indices):
        item = model["transfers"][k]
        meter.take(len(item["witnesses"]))
        grounds = []
        for ground in item["grounds"]:
            meter.take(1+len(ground["sources"]))
            for motif in ground["sources"]:
                meter.take(sum(len(model["rules"][i][3]) for i in motif))
            anchor = ground["anchor"]
            grounds.append(dict(
                shape=model["schemas"][ground["schema"]]["shape"],
                anchor=None if anchor is None else model["rules"][anchor][:3],
                sources=[[dict(operation=model["rules"][i][:3],
                               episodes=sorted(episodes(model["rules"][i][3]))) for i in motif]
                         for motif in ground["sources"]]))
        result.append(dict(operation=item["rule"],support=item["support"],
                           witnesses=sorted(episodes(item["witnesses"])),grounds=grounds))
    return tuple(result)


def choose(scores,meter):
    """The attention shared by the engine picks one (node, role). Ties are stable."""
    focus = tr.attend({json.dumps(key,ensure_ascii=False):score for key,score in scores.items()},
                      meter,1)
    return tuple(json.loads(focus[0].key)) if focus else None


def compose_question(model,prompts,key,reason,options,indices,meter):
    node,role = key
    return Question(prompts[role].format(node),node,role,reason,
                    tuple(role.format(node,end) for end in sorted(options)),
                    explain(model,indices,meter))


def probe(model,prompts,meter,roles=None):
    """Ask for the one missing side of a stored triangle that tests a transferred operation.

    The question separating most predictions wins. With `roles`, only questions on
    which transferred operations with those goals disagree are considered.
    """
    edges = model["edges"]
    predictions = defaultdict(lambda: defaultdict(set))
    for k,item in enumerate(model.get("transfers",())):
        meter.take()
        goal,left,right = item["rule"]
        if roles is not None and goal not in roles:
            continue
        for mid,nodes in model["postings"].get(left,{}).items():
            ends = edges.get(mid,{}).get(right,{})
            meter.take(1+len(nodes)+len(ends))
            for node in nodes:
                targets = edges[node].get(goal,{})
                if len(edges[node][left])!=1 or len(ends)+len(targets)!=1:
                    continue
                end = next(iter(ends or targets))
                if len({node,mid,end})==3:
                    predictions[(node,goal) if ends else (mid,right)][end].add(k)
    if roles is not None:
        predictions = {key:ends for key,ends in predictions.items() if len(ends)>1}
    key = choose({key:float(len(ends)) for key,ends in predictions.items()},meter)
    if key is None:
        return None
    ends = predictions[key]
    return compose_question(model,prompts,key,"divergence" if len(ends)>1 else "test",
                            ends,set().union(*ends.values()),meter)
