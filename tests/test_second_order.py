"""A written criterion about its own activity changes what the regulator does next."""
import json

import pytest

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine import metacognition as mc
from micro_cognitive_engine import trajectory as tr
from micro_cognitive_engine.metacognition import Regulation

AB = ("a","b")
X = {"x":True}


def practice(r,action,progress,cost=1,signals=X,family="query"):
    r.learn(r.choose(family,signals,(action,)),progress,cost)


def works(previous,action):
    """Hidden from the signals: `b` only works right after a successful `a`."""
    return previous==("a",True) if action=="b" else previous[0]!="a"


def train(r,cycles=3,**options):
    """End with a completed first step. Every action was tried in every situation."""
    previous = (None,False)
    for action in "abbaab"*cycles+"a":
        previous = action,works(previous,action)
        practice(r,*previous,**options)


def run(r,turns,world=works):
    previous,wins = ("a",True),0
    for _ in range(turns):
        choice = r.choose("query",X,AB)
        previous = choice["action"],world(previous,choice["action"])
        r.learn(choice,previous[1],1)
        wins += previous[1]
    return wins


def tables(m):
    return m.db.execute("SELECT * FROM m11_criterion").fetchall()


def test_writing_a_criterion_changes_the_action_and_both_controls_remove_it():
    arms = {}
    for name in ("intact","blocked","permuted"):
        with AssociativeEngine() as m:
            r = Regulation(m,write_enabled=name!="blocked")
            train(r)
            before = tables(m)
            reading = dict(progress=False) if name=="permuted" else None
            choice = r.choose("query",X,AB,reading=reading)
            assert json.loads(json.dumps(choice))==choice
            arms[name] = choice,tables(m)==before
    intact,blocked,permuted = (arms[k][0] for k in ("intact","blocked","permuted"))
    assert intact["intervention"]["proposal"]==blocked["intervention"]["proposal"]!=None
    assert intact["predictions"]==blocked["predictions"]==permuted["predictions"]
    assert [c["intervention"]["base_action"] for c in (intact,blocked,permuted)]==["a"]*3
    assert [c["action"] for c in (intact,blocked,permuted)]==["b","a","a"]
    assert [c["intervention"]["applied"] for c in (intact,blocked,permuted)]==[True,False,False]
    assert intact["intervention"]["criterion"]["status"]=="active"
    assert blocked["intervention"]["criterion"] is permuted["intervention"]["proposal"] is None
    assert [arms[k][1] for k in arms]==[False,True,True]


def test_regulating_the_criterion_improves_the_observed_return():
    wins = []
    for enabled in (True,False):
        with AssociativeEngine() as m:
            r = Regulation(m,write_enabled=enabled)
            train(r)
            wins.append(run(r,12))
    assert wins[0]>wins[1]


def test_inversion_retires_the_criterion_and_only_new_evidence_restores_it():
    with AssociativeEngine() as m:
        r = Regulation(m)
        train(r)
        failures = 0
        while (choice := r.choose("query",X,AB))["intervention"]["applied"]:
            r.learn(choice,False,1)
            failures += 1
            assert failures<=tr.CAPACITY
            practice(r,"a",True)
        r.learn(choice,True,1)
        criterion, = r.inspect()["criteria"]
        assert criterion["status"]=="retired" and criterion["misses"]==failures>0
        practice(r,"a",True)
        practice(r,"b",True)  # A single success does not restore it.
        assert not [x for x in r.inspect()["macros"] if x["steps"]==["a","b"]]
        practice(r,"a",True)
        practice(r,"b",True)
        macro, = [x for x in r.inspect()["macros"] if x["steps"]==["a","b"]]
        assert macro["effect"]["support"]==2


def test_success_is_credited_to_the_criterion_after_reopening(tmp_path):
    path = tmp_path/"m.db"
    with AssociativeEngine(path) as m:
        r = Regulation(m)
        train(r)
        choice = r.choose("query",X,AB)
    with AssociativeEngine(path) as m:
        r = Regulation(m)
        r.learn(choice,True,1)
        criterion, = r.inspect()["criteria"]
        assert (criterion["hits"],criterion["misses"],criterion["status"])==(1,0,"active")


def test_objects_are_inspectable_and_trace_back_to_real_episodes():
    with AssociativeEngine() as m:
        r = Regulation(m)
        train(r)
        found = r.inspect()
        assert json.loads(json.dumps(found))==found
        episodes = {e["id"]:e for e in r.history()}
        for o in found["operations"]:
            assert o["goal"]=="query" and o["traits"]==X
            assert all(episodes[i]["action"]==o["action"] and
                       episodes[i]["progress"]==o["effect"]["progress"] for i in o["provenance"])
        macro, = [x for x in found["macros"] if x["steps"]==["a","b"]]
        assert macro["guard"]["self"]["progress"] is True and macro["guard"]["signals"]==X
        assert macro["effect"]["progress"]==macro["effect"]["support"]==3 and macro["cost"]==2
        assert all([episodes[i]["action"] for i in pair]==["a","b"] for pair in macro["provenance"])


def test_one_success_or_an_interrupted_sequence_is_not_an_operation():
    with AssociativeEngine() as m:
        r = Regulation(m)
        train(r,cycles=1)
        assert ["a","b"] not in [x["steps"] for x in r.inspect()["macros"]]
        for _ in range(4):
            practice(r,"a",True)
            r.choose("query",X,AB)  # Never resolved: what follows is not consecutive.
            practice(r,"b",True)
        assert ["a","b"] not in [x["steps"] for x in r.inspect()["macros"]]


def test_guards_require_admissible_actions_and_the_same_signals():
    with AssociativeEngine() as m:
        r = Regulation(m)
        train(r)
        assert r.choose("query",{"x":False},AB)["intervention"]["proposal"] is None
    with AssociativeEngine() as m:
        r = Regulation(m)
        train(r)
        choice = r.choose("query",X,("a","c"))
        assert choice["action"] in ("a","c") and choice["intervention"]["proposal"] is None


def test_contexts_and_families_do_not_share_sequences(tmp_path):
    path = tmp_path/"m.db"
    with AssociativeEngine(path,"one") as one, AssociativeEngine(path,"two") as two:
        a,b = Regulation(one),Regulation(two)
        train(a)
        assert b.inspect()["macros"]==b.inspect()["operations"]==[]
        practice(b,"a",True)
        assert b.choose("query",X,AB)["intervention"]["proposal"] is None
        practice(a,"a",True,family="sleep")
        assert a.choose("sleep",X,AB)["intervention"]["proposal"] is None
        assert a.choose("query",X,AB)["intervention"]["applied"]  # Other families do not interrupt.


@pytest.mark.parametrize("reading",[{"progress":1},{"":True},{str(i):True for i in range(mc.TRAITS+1)}])
def test_invalid_readings_are_rejected(reading):
    with AssociativeEngine() as m:
        with pytest.raises(ValueError):
            Regulation(m).choose("query",X,AB,reading=reading)


def test_the_callers_transaction_owns_every_write():
    with AssociativeEngine() as m:
        r = Regulation(m)
        train(r)
        dump = lambda: [m.db.execute(f"SELECT * FROM {t}").fetchall() for t in
                        ("m10_choice","m10_episode","m11_turn","m11_pair","m11_criterion")]
        before = dump()
        m.db.execute("BEGIN")
        choice = r.choose("query",X,AB)
        assert choice["intervention"]["applied"]
        r.learn(choice,True,1)
        assert m.db.in_transaction
        m.db.rollback()
        assert dump()==before


def test_overhead_is_separate_and_memory_and_work_are_bounded():
    with AssociativeEngine() as m:
        r = Regulation(m)
        for i in range(3*mc.MEMORY):
            s = {f"t{j}":bool(i>>j & 1) for j in range(8)}
            practice(r,AB[i%2],bool(i%5),signals=s)
            choice = r.choose("query",s,AB)
            assert choice["work"]<=mc.WORK and choice["intervention"]["work"]<=r.second.limit
            r.learn(choice,bool(i%3),i%7)
        for _ in range(2*mc.MEMORY):
            r.choose("query",X,AB)
        r.inspect()
        assert r.second.work>0
        for table,limit in (("m11_pair",mc.MEMORY),("m11_criterion",mc.MEMORY),("m11_turn",mc.MEMORY+1)):
            assert m.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]<=limit


def test_late_feedback_cannot_retire_a_newer_criterion():
    with AssociativeEngine() as m:
        r = Regulation(m)
        train(r)
        early = r.choose("query",X,AB)
        assert early["intervention"]["applied"]
        practice(r,"a",True)
        late = r.choose("query",X,AB)
        assert late["intervention"]["applied"]
        r.learn(late,True,1)
        before = r.inspect()["criteria"]
        r.learn(early,False,1)
        assert r.inspect()["criteria"] == before


def test_real_sleep_intervention_and_paired_readings():
    from micro_cognitive_engine.examples.evaluate_second_order import replay, workload
    rhythm = (1,)*8+(4,)*6+(1,)*8
    enabled,blocked = (workload(rhythm,write) for write in (True,False))
    assert enabled["changes"] > 0 and not blocked["changes"]
    assert enabled["progress"] > blocked["progress"]
    for seed in (0,1):
        outcomes,reversal = replay(seed)
        for row in outcomes:
            choices = [arm[1] for arm in row.values()]
            assert choices[0]["predictions"] == choices[1]["predictions"] == choices[2]["predictions"]
            assert choices[0]["intervention"]["proposal"] == choices[1]["intervention"]["proposal"]
        assert all(row["intact"][0] for row in outcomes)
        assert not any(row["permuted"][0] for row in outcomes)
        assert sum(row["blocked"][0] for row in outcomes)==1
        assert reversal[0] == (False,True) and reversal[-1] == (True,False)
