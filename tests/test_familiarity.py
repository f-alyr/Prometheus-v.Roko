"""Familiar directed paths tilt the competition between inhibited jumps."""
import pytest

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine import trajectory as tr
from micro_cognitive_engine.associative import Exhausted, Meter

LIVES = "¿Dónde vive {}?"
VERBS = ("reside","habita")


def seed(m,familiar=None):
    """Two equally supported projections. Only `familiar` starts a learned path."""
    for name,city in (("Ada","Vigo"),("Zoe","Lima")):
        for verb in ("vive",*VERBS):
            m.teach(f"¿Dónde {verb} {name}?",f"{name} {verb} en {city}")
    for i in range(2):
        m.teach(f"ask s b{i}",f"b{i} s c{i}")
        m.teach(f"ask t a{i}",f"a{i} t c{i}")
        if familiar:
            m.teach(f"¿Dónde {familiar} a{i}?",f"a{i} {familiar} en b{i}")
    m.sleep()
    for verb in VERBS:
        trial = m.ask(LIVES.format(verb+"0"),context=[f"{verb}0 {verb} en Quito"],
                      acceptance=0,record=True)
        m.resolve(trial.trial,"otro resultado")


def scene(name="Leo",city="Quito",end="norte"):
    return [f"{name} reside en {city}",f"{name} habita en {city}",f"{city} s {end}"]


def ask(m,name="Leo",context=None,**options):
    return m.ask(LIVES.format(name),context=context or scene(name),record=True,**options)


def signals(answer):
    return {verb:d.familiarity for d in answer.decisions for verb in VERBS
            if verb in d.destination}


def opened(answer):
    return [verb for d in answer.decisions if d.reconsidered for verb in VERBS
            if verb in d.destination]


def evidence(m):
    return [m.db.execute(f"SELECT * FROM {table}").fetchall() for table in ("m9_local","m9_policy")]


@pytest.mark.parametrize("familiar,rival",[VERBS,VERBS[::-1]])
def test_familiar_path_wins_and_the_rival_can_still_diverge(familiar,rival):
    with AssociativeEngine() as m:
        seed(m,familiar)
        before = evidence(m)
        first = ask(m)
        assert first.state=="unknown" and signals(first)=={familiar:1.,rival:0.}
        probe = ask(m)
        assert (probe.state,probe.text)==("hypothesis","leo vive en quito")
        assert opened(probe)==[familiar] and signals(probe)=={familiar:1.,rival:0.}
        assert probe.attention[0].familiarity==1
        assert evidence(m)==before
        # The pending trial frees the competition for the unfamiliar path.
        assert [rival] in [opened(ask(m)) for _ in range(3)]


def test_new_names_keep_the_signal_and_a_reversed_path_loses_it():
    with AssociativeEngine() as m:
        seed(m,"reside")
        for args in (("Leo","Quito","norte"),("Mia","Tokio","sur")):
            assert signals(ask(m,args[0],scene(*args)))=={"reside":1.,"habita":0.}
        for last in ("este s Oslo","Oslo t este"):  # Reversed, then a new divergence.
            context = scene("Noa","Oslo")[:2]+[last]
            assert signals(ask(m,"Noa",context))=={"reside":.5,"habita":0.}


def test_without_learned_paths_the_competition_is_unchanged(monkeypatch):
    def run():
        with AssociativeEngine() as m:
            seed(m)
            answers = [ask(m) for _ in range(4)]
            assert all(set(signals(a).values())=={0.} for a in answers)
            return [(a.state,a.text,opened(a),a.attention) for a in answers]
    actual = run()
    monkeypatch.setattr(tr,"familiarity",lambda *args: {})
    assert run()==actual


def test_familiarity_does_not_settle_contradictions():
    with AssociativeEngine() as m:
        seed(m,"reside")
        for _ in range(4):
            assert ask(m,context=scene()+["Leo reside en Roma"]).state=="conflict"
        rivals = ["Leo reside en Quito","Leo habita en Roma","Quito s norte"]
        assert ask(m,context=rivals,acceptance=0).state=="conflict"
        # A contradictory continuation is not a familiar one.
        assert signals(ask(m,context=scene()+["Quito s sur"]))["reside"]==.5


def test_familiarity_only_decides_comparable_competition():
    def jump(key):
        return tr.Jump("join","a","b",2,.75,tr.cutoff(0,1),False,key,key)

    def leader(field):
        with AssociativeEngine() as m:
            for _ in range(10):
                focus = tr.reconsider(m.db,"",[jump("a"),jump("b")],field,Meter(100),{("b","b"):1.})
                if focus:
                    return focus[0].key

    assert leader({"a":1.,"b":1.})=="b"
    assert leader({"a":1.,"b":.9})=="b"
    assert leader({"a":1.,"b":.3})=="a"
    assert leader({"a":1.})=="a"


def test_join_path_coverage_is_graded_local_and_charged():
    jump = tr.Jump("join","w","t",2,.75,.8,False,"k","x")
    model = dict(rules=[["t","r","s",[]]],edges={})
    full = {"x":{"r":{"y":1}},"y":{"s":{"z":2}}}
    cases = [({},0.),({"x":{"r":{"y":1}}},.5),(full,1.),
             ({"y":{"r":{"x":1}},"z":{"s":{"y":1}}},0.)]
    for overlay,expected in cases:
        assert tr.familiarity([jump],model,overlay,Meter(20))=={("k","x"):expected}
    costs = []
    for size in (0,500):
        meter = Meter(20)
        far = {f"n{i}":{"r":{"m":1}} for i in range(size)}
        tr.familiarity([jump],{**model,"edges":far},full,meter)
        costs.append(meter.used)
    assert costs[0]==costs[1]
    for budget in range(costs[0]):
        with pytest.raises(Exhausted):
            tr.familiarity([jump],model,full,Meter(budget))


def test_bridge_uses_the_shared_roles():
    policy = '["", "w", "bridge", "v", ["p", "r"]]'
    jump = tr.Jump("bridge","x","other",2,.75,.8,False,policy,"x")
    overlay = {"x":{"r":{"y":1}},"y":{"s":{"z":2}}}
    model = dict(rules=[["t","r","s",[]]],edges={})
    assert tr.familiarity([jump],model,overlay,Meter(20))=={(policy,"x"):1.}


def test_exhausted_competition_leaves_no_recognition():
    with AssociativeEngine() as m:
        seed(m,"reside")
        for budget in range(1,512):
            answer = ask(m,budget=budget)
            assert answer.cost<=budget
            if m.db.execute("SELECT * FROM m9_recognition").fetchall():
                break
        assert budget<511 and answer.cost==budget


def test_indexed_prefix_matches_old_snapshot_without_scanning_unrelated_rules():
    rules = [["goal","left","right",[]]] + [[str(i),str(i),"r",[]] for i in range(500)]
    model = dict(edges={},rules=rules)
    jump = tr.Jump("projection","goal","left",2,.75,.8,False,"k","x")
    context = {"x":{"left":{"y":1}},"y":{"right":{"z":2}}}
    old = tr.familiarity([jump],model,context,Meter(1000))
    indexed = dict(model,index={"goal":[0]},starts={"left":[0]})
    assert tr.familiarity([jump],indexed,context,Meter(6))==old=={("k","x"):1.}
