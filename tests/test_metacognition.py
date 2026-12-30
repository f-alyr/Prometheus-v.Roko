"""Preferences among internal operations come only from their observed outcomes."""
import json

import pytest

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine import metacognition as mc
from micro_cognitive_engine import trajectory as tr
from micro_cognitive_engine.metacognition import Regulation

AB = ("a","b")


def practice(r,signals,action,progress,cost=1,times=1,family="query"):
    """Give evidence about one action by making it the only admissible one."""
    for _ in range(times):
        r.learn(r.choose(family,signals,(action,)),progress,cost)


def pick(r,signals,actions=AB,family="query"):
    return r.choose(family,signals,actions)["action"]


def test_without_evidence_the_caller_order_decides_and_the_result_is_json():
    with AssociativeEngine() as m:
        r = Regulation(m)
        choice = r.choose("query",{"x":True},AB)
        assert choice["action"]=="a" and pick(r,{"x":True},("b","a"))=="b"
        assert choice["predictions"]["b"]==dict(progress=.5,rate=None,cost=None,attention=[])
        assert json.loads(json.dumps(choice))==choice


@pytest.mark.parametrize("good,bad",[AB,AB[::-1]])
def test_opposite_evidence_inverts_the_same_decision(good,bad):
    with AssociativeEngine() as m:
        r = Regulation(m)
        practice(r,{"x":True},good,True)
        practice(r,{"x":True},bad,False)
        assert pick(r,{"x":True})==pick(r,{"x":True},AB[::-1])==good


@pytest.mark.parametrize("when",[True,False])
def test_a_relevant_trait_generalizes_to_unseen_combinations(when):
    with AssociativeEngine() as m:
        r = Regulation(m)
        for x in (True,False):
            for n in ((True,False),(False,True),(True,True)):
                for action in AB:
                    practice(r,dict(x=x,n=n[0],o=n[1]),action,(action=="a")==(x==when))
        for x in (True,False):
            choice = r.choose("query",dict(x=x,n=False,o=False),AB)
            assert choice["action"]==("a" if x==when else "b")
            lead = choice["predictions"][choice["action"]]["attention"][0]
            assert lead["traits"]=={"x":x} and lead["states"]==3 and lead["progress"]==3


def test_conjunctions_are_learned_when_no_single_trait_decides():
    with AssociativeEngine() as m:
        r = Regulation(m)
        states = [dict(x=x,y=y) for x in (True,False) for y in (True,False)]
        for s in states:
            for action in AB:
                practice(r,s,action,(action=="a")==(s["x"]!=s["y"]),times=2)
        assert [pick(r,s) for s in states]==["b","a","a","b"]


def test_a_state_without_shared_traits_is_new():
    with AssociativeEngine() as m:
        r = Regulation(m)
        practice(r,{"x":True},"a",False,times=3)
        assert pick(r,{"x":True})=="b"
        assert pick(r,{"x":False})==pick(r,{"z":True})==pick(r,{})=="a"


def test_progress_comes_before_economy_and_economy_breaks_equality():
    with AssociativeEngine() as m:
        r = Regulation(m)
        s = {"x":True}
        practice(r,s,"a",True,cost=90,times=4)
        practice(r,s,"b",True,cost=5)
        assert pick(r,s)=="b"  # Fewer trials, but no evidence of less progress.
        practice(r,s,"b",False,cost=5)
        assert pick(r,s)=="a"


def test_economy_ignores_failures_of_the_same_action_elsewhere():
    with AssociativeEngine() as m:
        r = Regulation(m)
        practice(r,dict(x=True,n=True),"a",True,cost=2,times=2)
        practice(r,dict(x=False,n=True),"a",False,cost=2,times=2)
        practice(r,dict(x=True,n=True),"b",True,cost=9,times=2)
        assert pick(r,dict(x=True,n=True))=="a"


def test_failures_are_not_economized_and_untried_actions_are_explored():
    with AssociativeEngine() as m:
        r = Regulation(m)
        practice(r,{"x":True},"a",False,cost=0,times=3)
        practice(r,{"x":True},"b",False,cost=9)
        assert pick(r,{"x":True})=="b"
        assert pick(r,{"x":True},("a","b","c"))=="c"


def test_a_long_success_is_revised_after_few_failures():
    with AssociativeEngine() as m:
        r = Regulation(m)
        s = {"x":True}
        practice(r,s,"a",True,times=30)
        failures = 0
        while pick(r,s)=="a":
            practice(r,s,"a",False)
            failures += 1
            assert failures<=tr.CAPACITY
        practice(r,s,"b",True)
        assert pick(r,s)=="b"


def test_attention_is_the_shared_mechanism(monkeypatch):
    with AssociativeEngine() as m:
        r = Regulation(m)
        practice(r,dict(x=True,n=True),"a",True)
        practice(r,dict(x=True,n=False),"a",False)
        calls = []
        real = tr.attend
        monkeypatch.setattr(tr,"attend",lambda *a: calls.append(a) or real(*a))
        found = r.choose("query",dict(x=True,n=True),AB)["predictions"]["a"]["attention"]
        assert len(calls)==3 and 1<len(found)<=tr.CAPACITY
        assert set(calls[-1][0])=={"0","1"}  # competition of operations
        assert sum(f["share"] for f in found)==pytest.approx(1)
        monkeypatch.setattr(tr,"attend",lambda *a: ())
        assert r.choose("query",dict(x=True,n=True),AB)["predictions"]["a"]["progress"]==.5


def test_outcomes_are_credited_once_and_invalid_ones_change_nothing():
    with AssociativeEngine() as m:
        r = Regulation(m)
        choice = r.choose("query",{"x":True},AB)
        for bad in (dict(choice,action="b"),dict(choice,signals={"x":False}),dict(choice,id=99)):
            with pytest.raises(ValueError):
                r.learn(bad,True,1)
        for progress,cost in ((1,1),(True,-1),(True,True),(True,1.5)):
            with pytest.raises(ValueError):
                r.learn(choice,progress,cost)
        assert r.history()==[]
        r.learn(json.loads(json.dumps(choice)),True,3)
        with pytest.raises(ValueError):
            r.learn(choice,True,3)
        episode, = r.history()
        assert (episode["action"],episode["progress"],episode["cost"],episode["predicted"])==("a",True,3,.5)


@pytest.mark.parametrize("args",[
    ("other",{},AB),("query",{"x":1},AB),("query",{},()),("query",{},("a","a")),
    ("query",{"":True},AB),("query",{str(i):True for i in range(mc.TRAITS+1)},AB)])
def test_invalid_requests_are_rejected(args):
    with AssociativeEngine() as m:
        with pytest.raises(ValueError):
            Regulation(m).choose(*args)


def test_contexts_and_families_are_isolated(tmp_path):
    path = tmp_path/"m.db"
    with AssociativeEngine(path,"one") as one, AssociativeEngine(path,"two") as two:
        a,b = Regulation(one),Regulation(two)
        practice(a,{"x":True},"a",False,times=3)
        assert pick(a,{"x":True})=="b" and pick(b,{"x":True})=="a"
        assert pick(a,{"x":True},family="sleep")=="a" and b.history()==[]
        with pytest.raises(ValueError):
            b.learn(a.choose("query",{"x":True},AB),True,1)


def test_evidence_and_open_choices_survive_reopening(tmp_path):
    path = tmp_path/"m.db"
    with AssociativeEngine(path) as m:
        r = Regulation(m)
        practice(r,{"x":True},"a",False)
        pending = r.choose("query",{"x":True},AB)
    with AssociativeEngine(path) as m:
        r = Regulation(m)
        r.learn(pending,True,2)
        assert [e["action"] for e in r.history()]==["b","a"]
        assert pick(r,{"x":True})=="b"


def test_knowledge_is_untouched_and_the_callers_transaction_is_respected():
    with AssociativeEngine() as m:
        m.teach("ask r a","a r b")
        m.sleep()
        def knowledge():
            return [m.db.execute(f"SELECT * FROM {t}").fetchall() for t in
                    ("m8_memory","m8_state","m9_local","m9_policy","m9_recognition","m9_trial")]
        before = knowledge()
        r = Regulation(m)
        practice(r,{"x":True},"a",True)
        assert knowledge()==before and not m.db.in_transaction
        m.db.execute("BEGIN")
        Regulation(m)
        practice(r,{"x":True},"a",True)
        with pytest.raises(ValueError):
            r.learn(dict(id=0),True,1)
        assert m.db.in_transaction and len(r.history())==2
        m.db.rollback()
        assert len(r.history())==1


def test_memory_and_work_are_bounded_and_repetition_keeps_rare_evidence():
    with AssociativeEngine() as m:
        r = Regulation(m)
        rare = dict(rare=True)
        practice(r,rare,"a",False,times=3)
        practice(r,{"x":True},"a",True,times=2*mc.MEMORY)
        assert len(r.history())==mc.MEMORY and pick(r,rare)=="b"
        for i in range(2*mc.MEMORY):  # Distinct states, and choices that are never resolved.
            s = {f"t{j}":bool(i>>j & 1) for j in range(8)}
            practice(r,s,"a",bool(i%3))
            assert r.choose("query",s,AB)["work"]<=mc.WORK
        for table in ("m10_episode","m10_choice"):
            assert m.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]==mc.MEMORY
        ids = [e["id"] for e in r.history()]
        assert ids==sorted(ids,reverse=True)
