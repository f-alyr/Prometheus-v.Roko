"""Observed transitions are recomposed into routes, which never become evidence."""
from copy import deepcopy
from itertools import permutations
import json
import random

import pytest

from micro_cognitive_engine import trajectory as tr
from micro_cognitive_engine.associative import Exhausted, Meter


def state(name):
    return {"at_"+name:True}


def episodes(*arcs, times=2):
    """Each arc is (start, action, end, cost). An end of "+" is progress without a state."""
    rows = []
    for start,action,end,cost in arcs*times:
        rows.append(dict(id=len(rows)+1,start=state(start),action=action,progress=end=="+",
                         end=None if end in ("+",None) else state(end),cost=cost))
    return rows


def reflect(rows, start="A", actions=("a","b","c","d"), **options):
    meter = Meter(2*options.get("depth",tr.DEPTH)*len(rows)+tr.CAPACITY)  # The documented bound.
    before = deepcopy(rows)
    result = tr.reflect(rows,state(start),actions,meter,**options)
    assert rows==before
    assert json.loads(json.dumps(result))==result
    return result


def reasons(result):
    return {(x["reason"],x["action"]) for x in result["inhibited"]}


CHAIN = (("C","c","+",1),("A","a","B",2),("B","b","C",3))


def test_independent_links_compose_an_auditable_route():
    result = reflect(episodes(*CHAIN),actions=("a",))  # Later steps need no permission now.
    route = result["selected"]
    assert route["steps"]==["a","b","c"]
    assert route["states"]==[state("B"),state("C")]
    assert (route["cost"],route["rate"],route["score"])==(6,1,.422)
    assert route["provenance"]==[[2,5],[3,6],[1,4]]
    first,rest = route["composition"]["parts"]
    assert first["action"]=="a" and first["provenance"]==[2,5]
    assert rest["steps"]==["b","c"] and [x["action"] for x in rest["parts"]]==["b","c"]
    assert (result["depth"],result["count"],result["alternatives"])==(3,3,[])


def test_without_composition_only_a_direct_step_remains():
    blocked = reflect(episodes(*CHAIN),compose=False)
    assert blocked["selected"] is None and ("sin ruta",None) in reasons(blocked)
    rows = episodes(*CHAIN,("A","d","+",50))
    assert reflect(rows,compose=False)["selected"]["steps"]==["d"]


@pytest.mark.parametrize("price,best",[(50,["a","b","c"]),(6,["d"]),(1,["d"])])
def test_equally_reliable_routes_compete_by_cost(price,best):
    result = reflect(episodes(*CHAIN,("A","d","+",price)))
    assert result["selected"]["steps"]==best
    assert len(result["alternatives"])==1


def test_observed_reliability_precedes_cost():
    rows = episodes(("A","a",None,1),("A","a","+",1),("A","a","+",1),("A","b","+",9))
    result = reflect(rows)
    assert result["selected"]["steps"]==["b"]
    assert result["alternatives"][0]["steps"]==["a"] and result["alternatives"][0]["rate"]==.667


@pytest.mark.parametrize("end,reason",[(None,"sin sucesor"),("B","sin cambio"),("D","contradicción")])
def test_a_contrary_outcome_inhibits_until_a_new_recurrence(end,reason):
    rows = episodes(*CHAIN,times=4)

    def observe(end):
        rows.append(dict(id=len(rows)+1,start=state("B"),action="b",progress=False,cost=3,
                         end=None if end is None else state(end)))
        return reflect(rows)

    result = observe(end)
    assert result["selected"] is None and (reason,"b") in reasons(result)
    result = observe("C")
    assert result["selected"] is None and ("contradicción","b") in reasons(result)
    assert observe("C")["selected"]["steps"]==["a","b","c"]


def test_one_observation_or_an_inadmissible_first_step_is_not_enough():
    assert ("sin recurrencia","a") in reasons(reflect(episodes(*CHAIN,times=1)))
    result = reflect(episodes(*CHAIN),actions=("b",))
    assert result["selected"] is None and ("no admisible","a") in reasons(result)


def test_progress_may_vary_its_final_state_or_keep_a_known_one():
    rows = episodes(("A","a","+",1))
    for row in rows:
        row["end"] = state("Z")
    assert reflect(rows)["selected"]["states"]==[state("Z")]
    rows[0]["end"] = None
    assert reflect(rows)["selected"]["states"]==[]


def test_cycles_never_form_a_route():
    loop = (("A","a","B",1),("B","b","C",1),("C","c","B",1),("C","d","A",1))
    assert reflect(episodes(*loop))["selected"] is None
    result = reflect(episodes(*loop,("B","e","+",1)))
    assert result["selected"]["steps"]==["a","e"] and result["alternatives"]==[]
    assert {("ciclo","b"),("ciclo","d")}<=reasons(result)


def test_depth_is_bounded():
    names = "ABCDEFGHI"
    links = [(x,"go",y,1) for x,y in zip(names,names[1:])]
    rows = episodes(*links,("I","go","+",1))
    assert reflect(rows,actions=("go",))["selected"] is None
    longest = reflect(rows,"B",("go",))["selected"]
    assert len(longest["steps"])==longest["cost"]==tr.DEPTH
    assert reflect(rows,"B",("go",),depth=tr.DEPTH-1)["selected"] is None
    for depth in (0,tr.DEPTH+1,True):
        with pytest.raises(ValueError):
            tr.reflect(rows,state("A"),("go",),Meter(1000),depth=depth)


def test_invalid_or_unordered_evidence_and_exhausted_work_are_rejected():
    rows = episodes(*CHAIN)
    for bad in (rows[::-1],rows+rows[-1:],[dict(rows[0],cost=-1)],[dict(rows[0],progress=1)],
                [dict(rows[0],start=dict(x=1))]):
        with pytest.raises(ValueError):
            tr.reflect(bad,state("A"),("a",),Meter(1000))
    with pytest.raises(Exhausted):
        tr.reflect(rows,state("A"),("a",),Meter(len(rows)))


def test_no_evidence_abstains():
    result = reflect([])
    assert (result["selected"],result["alternatives"],result["depth"],result["count"])==(None,[],0,0)


def test_selection_matches_exhaustive_search():
    """Keeping few continuations per state must not lose the best admissible route."""
    rng = random.Random(0)
    solved = 0
    for _ in range(150):
        arcs = {(x,a):(rng.choice("ABCDE+"),rng.randint(0,5))
                for x in "ABCDE" for a in "abc" if rng.random()<.7}
        actions = tuple(rng.sample("abc",2))
        size = rng.randint(1,5)
        costs = []
        for n in range(size):
            for middle in permutations("BCDE",n):
                path = ("A",*middle,"+")
                steps = [[c for (x,a),(y,c) in arcs.items() if (x,y)==pair and
                          (x!="A" or a in actions)] for pair in zip(path,path[1:])]
                if all(steps):
                    costs.append(sum(map(min,steps)))
        rows = episodes(*((x,a,y,c) for (x,a),(y,c) in arcs.items()))
        chosen = reflect(rows,actions=actions,depth=size)["selected"]
        assert (chosen and chosen["cost"])==(min(costs) if costs else None)
        solved += bool(costs)
    assert 0<solved<150
