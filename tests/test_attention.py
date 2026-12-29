"""Bounded attention and evidence-based recovery of inhibited jumps."""
import pytest

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine import trajectory as tr
from micro_cognitive_engine.associative import Exhausted, Meter

CHAIN = ["x r y","y s z","z v end"]
Q = "ask w x"
LIVES = "¿Dónde vive {}?"


def seed(m):
    for i in range(2):
        for a,r,b in (("a","r","b"),("b","s","c"),("a","t","c"),
                      ("d","t","e"),("e","v","f"),("d","w","f")):
            m.teach(f"ask {r} {a}{i}",f"{a}{i} {r} {b}{i}")
    m.sleep()


def seed_homes(m):
    for name,city in (("Ada","Vigo"),("Zoe","Lima")):
        for verb in ("vive","reside","habita"):
            m.teach(f"¿Dónde {verb} {name}?",f"{name} {verb} en {city}")
    m.sleep()


def refute(m,question,context,**options):
    trial = m.ask(question,context=context,acceptance=0,record=True,**options)
    m.resolve(trial.trial,"otro resultado")


def evidence(m):
    return m.db.execute("SELECT * FROM m9_local ORDER BY ctx,policy").fetchall()


def test_attention_is_bounded_normalized_and_stable():
    focus = tr.attend(dict(d=0.,c=1.,b=1.,a=.5),Meter(4),capacity=3)
    assert [f.key for f in focus]==["b","c","a"]
    assert sum(f.share for f in focus)==pytest.approx(1)
    assert focus[0].share==focus[1].share>focus[2].share
    assert tr.attend({},Meter(1))==()
    with pytest.raises(Exhausted):
        tr.attend(dict(a=1.,b=1.),Meter(1))


def test_activation_favours_current_observations():
    overlay = {"x":{"r":{"y":"context:0"}},"far":{"r":{"off":"context:1"}}}
    field = tr.activation({"x"},overlay,{},Meter(50))
    assert field["x"]>field["far"] and field["y"]>field["off"]


def test_contextual_activation_decides_between_equal_recognitions():
    with AssociativeEngine() as m:
        jumps = [tr.Jump("join","a","b",2,.75,.8,False,key,node)
                 for key,node in (("a","quiet"),("b","active"))]
        assert tr.reconsider(m.db,"",jumps,{"active":.6},Meter(50))==()
        assert tr.reconsider(m.db,"",jumps,{"active":.6},Meter(50))==()
        focus = tr.reconsider(m.db,"",jumps,{"active":.6},Meter(50))
        assert [f.key for f in focus]==["b"]


def test_recognition_opens_access_and_only_evidence_restores_confidence(tmp_path):
    path = tmp_path/"memory.sqlite"
    with AssociativeEngine(path) as m:
        seed(m)
        refute(m,Q,CHAIN)
        before = evidence(m)
        assert m.ask(Q,context=CHAIN,record=True).state=="unknown"
    with AssociativeEngine(path) as m:
        probe = m.ask(Q,context=CHAIN,record=True)
        assert (probe.state,probe.text)==("hypothesis","x w end")
        jump = next(d for d in probe.decisions if d.reconsidered)
        assert jump.accepted and jump.score<jump.threshold
        assert probe.attention[0].key==jump.policy
        # Access changed, plasticity did not. The open trial blocks further access.
        assert evidence(m)==before
        for _ in range(6):
            assert not m.ask(Q,context=CHAIN,record=True).text
        assert evidence(m)==before
        assert not m.ask(Q,context=CHAIN).text
        assert m.resolve(probe.trial,"x w end")["correct"]
        answer = m.ask(Q,context=CHAIN)
        assert answer.text=="x w end" and not any(d.reconsidered for d in answer.decisions)


def test_failed_reconsideration_demands_more_recognition():
    with AssociativeEngine() as m:
        seed(m)
        refute(m,Q,CHAIN)
        waits = []
        for _ in range(3):
            for count in range(1,10):
                probe = m.ask(Q,context=CHAIN,record=True)
                if probe.trial:
                    break
            waits.append(count)
            m.resolve(probe.trial,"x w other")
        assert waits==[2,3,4]


def test_unrecorded_questions_are_read_only():
    with AssociativeEngine() as m:
        seed(m)
        refute(m,Q,CHAIN)
        changes = m.db.total_changes
        for _ in range(8):
            assert not m.ask(Q,context=CHAIN).text
        assert changes==m.db.total_changes


def test_inhibited_jumps_compete_for_one_reconsideration():
    with AssociativeEngine() as m:
        seed_homes(m)
        for verb,times in (("reside",2),("habita",1)):
            for i in range(times):
                refute(m,LIVES.format(f"{verb}{i}"),[f"{verb}{i} {verb} en Quito"])
        both = ["Leo reside en Quito","Leo habita en Quito"]
        # reside: 3 recognitions against 2 failures. habita: 2 against 1.
        m.ask(LIVES.format("Eva"),context=["Eva reside en Roma"],record=True)
        m.ask(LIVES.format("Leo"),context=both,record=True)
        first = m.ask(LIVES.format("Leo"),context=both,record=True)
        assert first.text=="leo vive en quito" and len(first.attention)==2
        assert first.attention[0].share>first.attention[1].share
        opened = [d for d in first.decisions if d.reconsidered]
        assert len(opened)==1 and "habita" in opened[0].destination
        second = m.ask(LIVES.format("Leo"),context=both,record=True)
        opened = [d for d in second.decisions if d.reconsidered]
        assert len(opened)==1 and "reside" in opened[0].destination


def test_recognition_is_isolated_by_context_and_situation(tmp_path):
    path = tmp_path/"shared.sqlite"
    with AssociativeEngine(path,"one") as one, AssociativeEngine(path,"two") as two:
        for m in (one,two):
            seed(m)
            refute(m,Q,CHAIN,situation="A")
        refute(one,Q,CHAIN,situation="B")
        assert not one.ask(Q,context=CHAIN,situation="A",record=True).text
        assert not one.ask(Q,context=CHAIN,situation="B",record=True).text
        assert not two.ask(Q,context=CHAIN,situation="A",record=True).text
        probe = one.ask(Q,context=CHAIN,situation="A",record=True)
        assert probe.text
        with pytest.raises(ValueError):
            two.resolve(probe.trial,probe.text)
        one.resolve(probe.trial,probe.text)
        assert one.ask(Q,context=CHAIN,situation="A").text
        assert not one.ask(Q,context=CHAIN,situation="B").text
        assert not two.ask(Q,context=CHAIN,situation="A").text


def test_reconsideration_respects_every_budget():
    with AssociativeEngine() as m:
        seed(m)
        refute(m,Q,CHAIN)
        plain = m.ask(Q,context=CHAIN).cost
        m.ask(Q,context=CHAIN,record=True)
        for budget in range(1,512):
            with m.db:
                m.db.execute("UPDATE m9_recognition SET seen=5,trial=NULL")
            answer = m.ask(Q,context=CHAIN,record=True,budget=budget)
            assert answer.cost<=budget
            if answer.trial:
                break
            assert m.db.execute("SELECT seen FROM m9_recognition").fetchone()==(5,)
            assert answer.state==("budget" if budget<plain else "unknown")
        assert answer.trial and budget>plain


def test_conflicting_or_strict_queries_are_not_reopened():
    with AssociativeEngine() as m:
        seed(m)
        refute(m,Q,CHAIN)
        for _ in range(5):
            assert not m.ask(Q,context=CHAIN,record=True,strict=True).text
            assert m.ask(Q,context=CHAIN+["x r other"],record=True).state=="conflict"
        assert not m.db.execute("SELECT * FROM m9_recognition").fetchall()
