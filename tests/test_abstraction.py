"""Schemas shared by disjoint domains support, and question, partial operations."""
from dataclasses import asdict
import json
from pathlib import Path

import pytest

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine import abstraction as ab
from micro_cognitive_engine.associative import Exhausted, Meter


def teach(m,*facts,source="input"):
    for a,role,b in facts:
        m.teach(f"ask {role} {a}",f"{a} {role} {b}",source)


def triangle(d,i,skip=()):
    """goal = left then right, with names private to domain `d` and episode `i`."""
    x,y,z = (f"{d}{n}{i}" for n in "xyz")
    facts = dict(goal=(x,d+"goal",z),left=(x,d+"left",y),right=(y,d+"right",z))
    return [fact for name,fact in facts.items() if name not in skip]


def frames(m,*roles):
    """Teach how to ask about a relation without completing any composition."""
    for role in roles:
        teach(m,*[(f"{role}p{i}",role,f"{role}q{i}") for i in range(2)])


def third(m,sources="ab",witnesses=1):
    for d in sources:
        for i in range(2):
            teach(m,*triangle(d,i),source=d)
    frames(m,"cgoal","cleft","cright")
    for i in range(witnesses):
        teach(m,*triangle("c",i))


SCENE = ("fresh cleft mid","mid cright end")


def memory(m):
    return [m.db.execute(f"SELECT * FROM {t}").fetchall()
            for t in ("m8_memory","m9_local","m9_policy","m9_recognition","m9_trial")]


def test_two_disjoint_domains_support_a_single_witness_in_a_third():
    with AssociativeEngine() as m:
        third(m)
        state = m.sleep()
        assert (state["schemas"],state["transfers"],state["schemas_ready"])==(1,1,True)
        assert m.inspect()["schemas"][0]["shape"]==[[0,1,2]]
        answer = m.ask("ask cgoal fresh",context=SCENE)
        assert (answer.state,answer.text)==("hypothesis","fresh cgoal end")
        assert answer.proof[0]=="schema" and answer.decisions[answer.proof[-1]].kind=="schema"
        origin, = answer.provenance
        assert [role.split()[1] for role in origin["operation"]]==["cgoal","cleft","cright"]
        assert origin["support"]==2 and len(origin["witnesses"])==3
        learned = {motif[0]["operation"][0].split()[1]:motif[0]["episodes"]
                   for motif in origin["grounds"][0]["sources"]}
        assert learned.keys()=={"agoal","bgoal"} and all(len(e)==6 for e in learned.values())
        json.dumps(asdict(answer))


@pytest.mark.parametrize("options",(dict(sources="a"),dict(witnesses=0)))
def test_one_source_or_no_local_witness_is_not_enough(options):
    with AssociativeEngine() as m:
        third(m,**options)
        m.sleep()
        assert not m.inspect()["transfers"]
        assert m.ask("ask cgoal fresh",context=SCENE).state=="unknown"
        assert m.initiative().state=="unknown"


def test_a_counterexample_vetoes_the_transfer():
    with AssociativeEngine() as m:
        third(m)
        teach(m,("cx9","cgoal","other"),*triangle("c",9,skip=("goal",)))
        m.sleep()
        assert not m.inspect()["transfers"]
        assert m.ask("ask cgoal fresh",context=SCENE).state=="unknown"


def test_operations_of_one_domain_are_a_single_source():
    with AssociativeEngine() as m:
        third(m,sources="a")
        # A second operation without shared episodes, linked to the first by a relation.
        for i in range(2):
            teach(m,(f"k{i}","kgoal",f"n{i}"),(f"k{i}","aright",f"l{i}"),(f"l{i}","kright",f"n{i}"))
        assert m.sleep()["rules"]==2
        assert not m.inspect()["schemas"]


@pytest.mark.parametrize("option",(dict(strict=True),dict(jumps=False),dict(analogy=False)))
def test_modes_without_jumps_do_not_transfer(option):
    with AssociativeEngine() as m:
        third(m)
        m.sleep()
        answer = m.ask("ask cgoal fresh",context=SCENE,**option)
        assert answer.state=="unknown" and answer.question is None


def nested(d,i,skip=()):
    """goal = left then right, where right = in then out."""
    x,y,w,z = (f"{d}{n}{i}" for n in "xywz")
    facts = dict(goal=(x,d+"goal",z),left=(x,d+"left",y),right=(y,d+"right",z),
                 inner=(y,d+"in",w),outer=(w,d+"out",z))
    return [fact for name,fact in facts.items() if name not in skip]


@pytest.mark.parametrize("known",("goal","right"))
def test_nested_schema_completes_a_partial_domain_in_both_directions(known):
    """The third domain learned one operation. Its neighbour was seen only once."""
    def seed(m,sources):
        for d in sources:
            for i in range(2):
                teach(m,*nested(d,i))
        frames(m,"cgoal","cleft","cright","cin","cout")
        teach(m,*nested("c",0))
        teach(m,*nested("c",1,("inner","outer") if known=="goal" else ("goal","left")))
        m.sleep()

    scene = ["fresh cleft p","p cin q","q cout end"]
    with AssociativeEngine() as m:
        seed(m,"ab")
        assert [[0,1,2],[2,3,4]] in [s["shape"] for s in m.inspect()["schemas"]]
        answer = m.ask("ask cgoal fresh",context=scene)
        assert (answer.state,answer.text)==("hypothesis","fresh cgoal end")
        assert {g["anchor"][0].split()[1] for g in answer.provenance[0]["grounds"]
                if g["anchor"]}=={"c"+known}
    with AssociativeEngine() as m:
        seed(m,"a")
        assert m.ask("ask cgoal fresh",context=scene).state=="unknown"


def test_missing_premise_becomes_a_learned_question():
    with AssociativeEngine() as m:
        third(m)
        m.sleep()
        before = memory(m)
        answer = m.ask("ask cgoal fresh",context=SCENE[:1])
        assert answer.state=="unknown" and not answer.text
        assert (answer.question.text,answer.question.reason)==("ask cright mid","gap")
        assert answer.question.operations[0]["support"]==2
        assert m.ask("ask cgoal fresh").question.text=="ask cleft fresh"
        assert m.ask("ask cgoal fresh",context=SCENE[:1],inquiry=False).question is None
        assert memory(m)==before


def rivals(m):
    """Two transferred operations share their goal and have one witness each."""
    third(m)
    frames(m,"dleft","dright")
    teach(m,("dx","cgoal","dz"),("dx","dleft","dy"),("dy","dright","dz"))


def test_divergence_asks_about_another_case_that_separates_both_operations():
    with AssociativeEngine() as m:
        rivals(m)
        teach(m,("u","cleft","u1"),("u1","cright","one"),("u","dleft","u2"),("u2","dright","two"))
        m.sleep()
        scene = [*SCENE,"fresh dleft n","n dright rival"]
        answer = m.ask("ask cgoal fresh",context=scene)
        assert answer.state=="conflict" and not answer.text
        question = answer.question
        assert (question.text,question.reason)==("ask cgoal u","divergence")
        assert question.options==("u cgoal one","u cgoal two") and len(question.operations)==2
        assert m.initiative().question==question
        m.teach(question.text,"u cgoal one")
        m.sleep()
        answer = m.ask("ask cgoal fresh",context=scene)  # One was confirmed, one refuted.
        assert (answer.text,answer.proof[0])==("fresh cgoal end","compose")


def test_stored_contradictions_are_not_presented_as_a_choice():
    with AssociativeEngine() as m:
        third(m)
        m.sleep()
        answer = m.ask("ask cgoal fresh",context=[*SCENE,"mid cright other"])
        assert answer.state=="conflict" and answer.question is None and not answer.text


@pytest.mark.parametrize("skip,asked,reply",(("goal","ask cgoal cx5","cx5 cgoal cz5"),
                                             ("right","ask cright cy5","cy5 cright cz5")))
def test_initiative_tests_a_transfer_and_only_the_reply_teaches(skip,asked,reply):
    with AssociativeEngine() as m:
        third(m)
        teach(m,*triangle("c",5,(skip,)))
        m.sleep()
        before,model = memory(m),m.inspect()
        for _ in range(5):
            answer = m.initiative()
            assert (answer.state,answer.text)==("question","")
            assert (answer.question.text,answer.question.reason)==(asked,"test")
            assert answer.question.options==(reply,)
        assert memory(m)==before and m.inspect()==model
        assert m.sleep()["state"]=="current"
        m.teach(asked,reply)
        m.sleep()
        assert m.ask("ask cgoal fresh",context=SCENE).proof[0]=="compose"
        assert m.initiative().question is None


def test_a_refuting_reply_removes_the_transfer():
    with AssociativeEngine() as m:
        third(m)
        teach(m,*triangle("c",5,("goal",)))
        m.sleep()
        m.teach(m.initiative().question.text,"cx5 cgoal other")
        m.sleep()
        assert m.initiative().question is None
        assert m.ask("ask cgoal fresh",context=SCENE).state=="unknown"


def test_hypotheses_never_become_evidence_and_errors_inhibit():
    with AssociativeEngine() as m:
        third(m)
        m.sleep()
        before,model = memory(m)[0],m.inspect()
        trial = m.ask("ask cgoal fresh",context=SCENE,record=True)
        assert trial.trial and m.resolve(trial.trial,"fresh cgoal wrong")["correct"] is False
        answer = m.ask("ask cgoal fresh",context=SCENE)
        assert answer.state=="unknown" and [d.accepted for d in answer.decisions]==[False]
        # The existing recognition can reopen it as one recorded exploration.
        m.ask("ask cgoal fresh",context=SCENE,record=True)
        probe = m.ask("ask cgoal fresh",context=SCENE,record=True)
        assert probe.attention and probe.trial and probe.provenance
        m.teach("unrelated","unrelated reply")
        m.sleep()
        assert memory(m)[0][:-1]==before and m.inspect()["transfers"]==model["transfers"]


def test_retraction_forgets_the_schema_and_contexts_stay_isolated(tmp_path):
    path = tmp_path/"m.sqlite"
    with AssociativeEngine(path,"one") as m, AssociativeEngine(path,"two") as other:
        third(m)
        third(other,sources="a")
        m.sleep()
        other.sleep()
        assert m.inspect()["transfers"] and not other.inspect()["schemas"]
        m.retract("b")
        assert m.initiative().state=="unknown"
        m.sleep()
        assert not m.inspect()["schemas"]
        assert m.ask("ask cgoal fresh",context=SCENE).state=="unknown"


def test_old_or_short_snapshots_work_and_are_completed():
    with AssociativeEngine() as m:
        third(m)
        cost = m.sleep()["cost"]
        full = m.inspect()
        old = {k:v for k,v in full.items() if k not in ("schemas","transfers")}
        m.db.execute("UPDATE m8_state SET model=?",(json.dumps(old),))
        m.db.commit()
        m._cache = None
        assert m.ask("ask cgoal fresh",context=SCENE).state=="unknown"
        assert m.initiative().state=="unknown"
        short = m.sleep(cost-1)
        assert short["state"]=="ready" and short["paths_ready"] and not short["schemas_ready"]
        assert m.sleep(cost)["schemas_ready"] and m.inspect()==full


def test_budgets_are_respected():
    with AssociativeEngine() as m:
        third(m)
        teach(m,*triangle("c",5,("goal",)))
        m.sleep()
        full = m.ask("ask cgoal fresh",context=SCENE,budget=5000)
        states = {b:m.ask("ask cgoal fresh",context=SCENE,budget=b) for b in range(1,full.cost+1)}
        assert states[full.cost]==full
        assert all(a.cost<=b and a.state in ("budget","unknown") for b,a in states.items() if b<full.cost)
        cost = m.initiative().cost
        assert m.initiative(cost).question and m.initiative(cost-1).state=="budget"
        with pytest.raises(ValueError):
            m.initiative(0)


def test_spanish_lesson_within_default_budgets():
    lesson = Path(__file__).parents[1]/"examples"/"iniciativa.txt"
    with AssociativeEngine() as m:
        m.educate(lesson.read_text(encoding="utf-8"))
        m.sleep()
        asked = m.initiative()
        assert asked.question.text=="qué instrumento aprende mirta" and asked.cost<=512
        answer = m.ask("¿Qué instrumento aprende Mirta?")
        assert (answer.state,answer.text)==("hypothesis","mirta aprende a tocar el oboe")
        assert answer.proof[0]=="schema" and answer.provenance[0]["support"]==2


def test_shapes_ignore_names_and_induction_is_charged():
    assert ab.shape([("g","r","s"),("s","t","r")])==ab.shape([("a","b","c"),("c","d","b")])
    assert ab.shape([("g","r","s")])!=ab.shape([("g","r","r")])
    rules = [[g,l,r,[["x","y","z",n,n+1,n+2]]] for n,(g,l,r) in ((0,"abc"),(10,"def"))]
    meter = Meter(1000)
    partial = [["g","h","i",[["x","y","z",20,21,22]]]]
    assert ab.induce(rules,partial,[],meter)[1][0]["support"]==2
    with pytest.raises(Exhausted):
        ab.induce(rules,partial,[],Meter(meter.used-1))
    # A record shared by two domains is not independent support.
    rules[1][3][0][3] = 0
    assert ab.induce(rules,partial,[],Meter(1000))==([],[])
