"""Variable-length learned paths guide which inhibited jump is explored first."""
import json

import pytest

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine import trajectory as tr
from micro_cognitive_engine.associative import Exhausted, Meter

FIRST = ("ra","rb")
LAST = ("tail","other")


def teach(m,*facts,source="input"):
    for a,role,b in facts:
        m.teach(f"ask {role} {a}",f"{a} {role} {b}",source)


def chain(name,roles):
    return [(f"{name}x{i}",role,f"{name}x{i+1}") for i,role in enumerate(roles)]


def middle(length):
    return [f"mid{i}" for i in range(length-2)]


def seed(m,length,preferred=0,episodes=2,budget=50000):
    """Both branches share their middle steps. Only the last one tells them apart."""
    for branch,first in enumerate(FIRST):
        last = LAST[branch!=preferred]
        for i in range(2):  # Equal support for both projections.
            teach(m,(f"n{branch}{i}x0","goal",f"n{branch}{i}x1"),(f"n{branch}{i}x0",first,f"n{branch}{i}x1"))
        for i in range(episodes):
            teach(m,*chain(f"n{branch}{i}",[first,*middle(length),last])[1:],source=f"path{i}")
        for i in range(2):  # Every relation is known, even without recurrent paths.
            teach(m,*[(f"{r}{branch}{i}",r,f"{r}{branch}{i}z") for r in (*middle(length),*LAST)])
    state = m.sleep(budget)
    for first in FIRST:
        trial = m.ask("ask goal fresh",context=[f"fresh {first} v1"],record=True)
        m.resolve(trial.trial,"wrong")
    return state


def scene(length,connected=True):
    facts = [("fresh",first,"v1") for first in FIRST]
    facts += [(f"v{i}",role,f"v{i+1}") for i,role in enumerate(middle(length),1)]
    facts.append((f"v{length-1}" if connected else "away","tail","unseen"))
    return [" ".join(fact) for fact in facts]


def ask(m,length,connected=True,**options):
    return m.ask("ask goal fresh",context=scene(length,connected),record=True,**options)


def signals(answer):
    return tuple(next(d.familiarity for d in answer.decisions if first in d.destination)
                 for first in FIRST)


def opened(answer):
    return [d.destination.split()[1] for d in answer.decisions if d.reconsidered]


def confidence(m):
    return [m.db.execute(f"SELECT * FROM {t}").fetchall() for t in ("m9_local","m9_policy","m8_memory")]


@pytest.mark.parametrize("preferred",(0,1))
@pytest.mark.parametrize("length",(3,4,5))
def test_a_distant_divergence_decides_which_jump_is_explored(length,preferred):
    with AssociativeEngine() as m:
        seed(m,length,preferred)
        before = confidence(m)
        partial = round((length-1)/length,3)
        expected = (1.,partial) if preferred==0 else (partial,1.)
        first = ask(m,length)
        assert first.state=="unknown" and signals(first)==expected
        probe = ask(m,length)
        assert probe.state=="hypothesis" and opened(probe)==[FIRST[preferred]]
        assert confidence(m)==before


def test_disconnected_or_single_episodes_do_not_tilt_the_competition():
    with AssociativeEngine() as m:
        seed(m,4)
        assert signals(ask(m,4,connected=False))==(.75,.75)
    with AssociativeEngine() as m:
        seed(m,4,episodes=1)
        assert not m.inspect()["divergences"]
        assert signals(ask(m,4))==(0.,0.)


def test_depth_limits_the_observed_route():
    with AssociativeEngine() as m:
        seed(m,5)
        assert signals(ask(m,5,depth=2))==(.6,.6)
        assert signals(ask(m,5,depth=4))==(1.,.8)


def test_predictions_never_become_episodes():
    with AssociativeEngine() as m:
        seed(m,3,episodes=1)
        for _ in range(12):
            trial = ask(m,3).trial
            if trial:
                m.resolve(trial,"fresh goal v1")  # Even a confirmed prediction.
        rows = m.db.execute("SELECT count(*) FROM m8_memory").fetchone()
        m.teach("unrelated","unrelated reply")
        m.sleep()
        assert not m.inspect()["divergences"]
        assert m.db.execute("SELECT count(*) FROM m8_memory").fetchone()==(rows[0]+1,)


def test_retracting_an_episode_forgets_the_divergence():
    with AssociativeEngine() as m:
        seed(m,3)
        assert m.inspect()["divergences"]
        m.retract("path1")
        m.sleep()
        assert not m.inspect()["divergences"]


def test_old_snapshot_is_readable_and_sleep_completes_it():
    with AssociativeEngine() as m:
        seed(m,3)
        model = m.inspect()
        full = model.pop("divergences")
        m.db.execute("UPDATE m8_state SET model=?",(json.dumps(model),))
        m.db.commit()
        m._cache = None
        assert signals(ask(m,3))==(0.,0.)
        assert m.sleep()["state"]=="ready" and m.inspect()["divergences"]==full
        assert signals(ask(m,3))==(1.,.667)
        assert m.sleep()["state"]=="current"


def test_short_sleep_keeps_the_rest_of_the_model():
    with AssociativeEngine() as full, AssociativeEngine() as short:
        cost = seed(full,3)["cost"]
        partial = seed(short,3,budget=cost-1)
        assert partial["state"]=="ready" and not partial["paths_ready"]
        model = full.inspect()
        assert model.pop("divergences") and short.inspect()==model
        assert short.sleep(cost)["state"]=="ready" and short.inspect()["divergences"]


def graph(*facts):
    result = {}
    for ref,(a,role,b) in enumerate(facts):
        result.setdefault(a,{}).setdefault(role,{})[b] = ref
    return result


def test_shared_episodes_cycles_and_contradictions_are_not_recurrence():
    def found(*facts):
        return dict(tr.divergences(graph(*facts),Meter(10000)))

    forks = [fact for i in range(2) for last in "st" for fact in chain(f"{last}{i}","r"+last)]
    assert found(*forks)=={"r":[("r","s"),("r","t")]}
    assert not found(*forks[:4],*forks[6:])  # `r s` recurs, `r t` was seen once.
    shared = [(a,r,"hub" if b.endswith("x1") else b) for a,r,b in forks if a.endswith("x0")]
    assert not found(*shared,("hub","s","c"),("hub","t","d"))
    assert not found(*[(a,r,b.replace("x2","x0")) for a,r,b in forks])
    assert not found(*forks,*[(a,r,b+"z") for a,r,b in forks if r=="r"])


def test_divergence_index_is_bounded_and_charged():
    facts = [fact for i in range(2) for k in range(12) for fact in chain(f"n{k}y{i}",["r",f"s{k:02}"])]
    meter = Meter(100000)
    assert len(tr.divergences(graph(*facts),meter)["r"])==tr.CAPACITY
    with pytest.raises(Exhausted):
        tr.divergences(graph(*facts),Meter(meter.used-1))
    long = [fact for i in range(2) for last in "st" for fact in chain(f"{last}{i}",["r"]*20+[last])]
    index = tr.divergences(graph(*long),Meter(1000000))
    assert max(len(path) for rows in index.values() for path in rows)<=tr.DEPTH+1


def familiar(rules,overlay,depth=4,budget=1000,**model):
    jump = tr.Jump("join","w","t",2,.75,.8,False,"k","x")
    model = dict(rules=[[*rule,[]] for rule in rules],edges={},**model)
    return tr.familiarity([jump],model,overlay,Meter(budget),depth)["k","x"]


def test_unobserved_steps_unfold_through_their_rules_within_depth():
    rules = [("t","r","s"),("s","a","b")]
    facts = [("x","r","y"),("y","a","z"),("z","b","w")]
    assert familiar(rules,graph(*facts[:1]))==.5
    assert familiar(rules,graph(*facts[:2]))==.667
    assert familiar(rules,graph(*facts))==1
    assert familiar(rules,graph(*facts),depth=1)==.5
    assert familiar(rules,graph(*facts[:2],("z","b","x")))==.667  # Back to the origin.
    # A contradictory step is not replaced by its composition.
    assert familiar(rules,graph(*facts,("y","s","p"),("y","s","q")))==.5
    # Mutually recursive rules end.
    assert familiar([("t","r","s"),("s","a","t"),("r","t","a")],graph(facts[1]))==0


def test_only_distinct_routes_are_combined():
    rules = [("t","r","s"),("t","p","q")]
    one,two = ("x","r","y"),("x","p","z")
    assert familiar(rules[:1],graph(one))==.5
    assert familiar(rules,graph(one,two))==tr._smooth_score([.5,.5])==.75
    # The same route, reached by repeated rules, other endings or a divergence.
    repeated = [rules[0],rules[0],("t","r","q")]
    assert familiar(repeated,graph(one),divergences={"r":[["r","v"]]})==.5
    # One episode read under two relations is still one coincidence.
    assert familiar(rules,{"x":{"r":{"y":7},"p":{"y z":7}}})==.5
    # A longer divergence extends its own prefix instead of adding to it.
    longer = {"r":[["r","v","u"]]}
    assert familiar(rules[:1],graph(one,("y","v","w")),divergences=longer)==.667

def test_one_record_cannot_supply_both_steps():
    edges = {"x":{"r":{"y":7}}, "y":{"s":{"z":7}}}
    assert familiar([("t","r","s")],edges)==.5
