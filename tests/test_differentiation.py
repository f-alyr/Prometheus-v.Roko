"""Differences between observed states come first. Only outcomes say what they mean."""
from itertools import count, product

import pytest

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine import integration as it
from micro_cognitive_engine.associative import Meter
from micro_cognitive_engine.metacognition import WORK, Regulation

# Names of the tests, with the traits that each imposed operation touches. The engine never receives them.
BACK,ELSEWHERE,STILL,ONCE,BOTH = "vuelve","otro","quieto","una","ambos"
TOUCHED = {BACK:((0,),(0,)),ELSEWHERE:((0,),(1,)),STILL:((),()),ONCE:((0,),()),BOTH:((0,1),(0,))}
LAW = {BACK:0,ELSEWHERE:1}


@pytest.fixture
def r():
    with AssociativeEngine() as m:
        yield Regulation(m,integrated=True)


class World:
    """Every scene can rename everything: traits, region and operations."""

    def __init__(self, r):
        self.r,self.serial = r,count()

    def names(self, n):
        return [f"n{next(self.serial)}" for _ in range(n)]

    def open(self, kind, names=None, flip=False):
        """Two imposed operations. Returns the task, the state reached and the operations."""
        x,y,still,region,a,b = names or self.names(6)
        s = {x:flip,y:not flip}
        t = self.r.begin()
        for action,touched in zip((a,b),TOUCHED[kind]):
            choice = self.r.choose("query",dict(s),(action,),task=t,regions={region:{still:True}})
            self.r.learn(choice,False,1,local=True)
            for i in touched:
                s[(x,y)[i]] = not s[(x,y)[i]]
        return t,dict(signals=s,task=t,regions={region:{still:True}}),(a,b)

    def live(self, kind, *answers, names=None, flip=False, wrong=True):
        """In each position the wrong operation fails, and the right one works."""
        t,now,ops = self.open(kind,names,flip)
        for answer in answers:
            for i in (1-answer,answer) if wrong else (answer,):
                choice = self.r.choose("query",now["signals"],(ops[i],),task=t,regions=now["regions"])
                self.r.learn(choice,i==answer,1,local=i==answer)
        self.r.finish(t,True)

    def course(self, times=6, law=LAW):
        for n in range(times):
            for kind in law:
                self.live(kind,law[kind],flip=n%2==0)

    def ask(self, kind, order=(0,1), names=None, extra=(), past=()):
        t,now,ops = self.open(kind,names)
        for i in past:
            self.r.learn(self.r.choose("query",now["signals"],(ops[i],),task=t,regions=now["regions"]),False,1,local=True)
        choice = self.r.choose("query",now["signals"],(*(ops[i] for i in order),*extra),task=t,regions=now["regions"])
        self.r.discard(choice)
        self.r.finish(t,None)
        role = ops.index(choice["action"]) if choice["action"] in ops else None
        return role,{ops.index(a):x for a,x in choice["integration"]["relations"].items() if x},choice


# --- Perception, before any meaning. ---

def test_comparison_applies_to_its_own_results():
    assert it.undergone([True,True])=="=" and it.undergone([True,False])=="!"
    assert it.undergone([True,False,True])=="!=" and it.undergone([True,True,False])=="!!"
    assert it.undergone([True,False,True,False])=="!=="


def test_not_being_shown_is_not_a_value():
    seen,_ = it.differ([{"x":True,"before":True},{"x":False,"after":True}],Meter(WORK))
    assert seen["1"]=={"=":False,"!":True,"?!":True}


def test_the_courses_do_not_depend_on_names_order_or_polarity():
    states = [dict(x=True,y=True),dict(x=False,y=True),dict(x=False,y=False)]
    other = [dict(zeta=s["x"] is False,alfa=s["y"] is False) for s in states]
    (levels,names),(same,theirs) = it.differ(states,Meter(WORK)),it.differ(other,Meter(WORK))
    assert levels==same and names.keys()!=theirs.keys()
    assert sorted(names.values())==sorted(theirs.values())
    assert max(map(len,levels.values()))<=it.TRAITS


def test_a_difference_is_kept_before_its_outcome_and_without_one(r):
    w = World(r)
    t,now,ops = w.open(BACK)
    choice = r.choose("query",now["signals"],ops,task=t,regions=now["regions"])
    seen = choice["integration"]["differences"]
    assert seen["levels"]["1"]==["=","!"] or set(seen["levels"]["1"])=={"=","!"}
    assert set(seen["names"].values())=={"!=","=="}
    stored, = r.engine.db.execute("SELECT change FROM m13_step WHERE choice=? AND local IS NULL",(choice["id"],)).fetchone()
    assert it.json.loads(stored)==seen["refs"]
    assert not r.inspect()["integration"]["relations"]
    assert all(x["reading"] is None for x in choice["integration"]["relations"].values())


def test_equal_transformations_share_a_reference_under_total_renaming(r):
    w = World(r)
    w.course(1)  # A reference lasts as long as something that names it.
    refs = lambda kind: w.ask(kind)[2]["integration"]["differences"]["refs"]
    assert refs(BACK)==refs(BACK)!=refs(ELSEWHERE)==refs(ELSEWHERE)


def test_without_a_task_there_is_no_sequence(r):
    for value in (True,False):
        r.learn(r.choose("query",{"x":value},("a",)),True,1)
    seen = r.choose("query",{"x":True},("a",))["integration"]["differences"]
    assert not seen["refs"] and not seen["names"]


# --- Meaning, by outcomes alone. ---

@pytest.mark.parametrize("law",[LAW,{BACK:1,ELSEWHERE:0}])
def test_the_law_reaches_names_never_seen_and_neither_law_is_built_in(r,law):
    w = World(r)
    w.course(law=law)
    for kind,order in product(law,((0,1),(1,0))):
        role,told,choice = w.ask(kind,order)
        assert role==law[kind]
        assert told[law[kind]]["state"]=="recognized" and told[law[kind]]["reading"]["progress"]>=it.SURE
    assert not {n for x in r.inspect()["integration"]["relations"] for n in x["conditions"]
                if not n.startswith(("p.","r.","d."))}


def test_without_a_law_nothing_is_claimed(r):
    w = World(r)
    for n in range(12):  # The answer does not depend on the transformation.
        w.live((BACK,ELSEWHERE)[n%2],n//2%2,flip=n%4==0)
    for kind in LAW:
        assert not any(x["reading"] for x in w.ask(kind)[1].values())


# --- Known, approximate, unknown and exceptional. ---

def general(w, times=6):
    """Three transformations and two answers: something wider than each of them decides."""
    for n in range(times):
        for kind,answer in ((BACK,0),(ONCE,0),(ELSEWHERE,1)):
            w.live(kind,answer,flip=n%2==0)


def test_new_combinations_are_approximate_and_new_parts_are_unknown(r):
    w = World(r)
    general(w)
    role,told,_ = w.ask(BOTH,(1,0))
    assert role==0 and told[0]["state"]=="approximate" and told[0]["reading"]["progress"]>=it.SURE


def test_new_parts_are_unknown_and_unknown_is_not_failure(r):
    w = World(r)
    w.course()
    role,told,choice = w.ask(STILL,(1,0))
    assert {x["state"] for x in told.values()}=={"unknown"} and told[0]["residue"]
    assert told[0]["silent"] and not any(x["reading"] for x in told.values())
    assert all(x["progress"]==.5 for x in choice["integration"]["readings"].values())  # Ignorance, not failure.


def test_an_exception_restricts_its_own_transformation_only(r):
    w = World(r)
    general(w)
    for _ in range(2):
        w.live(BACK,1)
    role,told,_ = w.ask(BACK)
    assert role==1 and told[0]["state"]==told[1]["state"]=="exception"
    assert told[0]["reading"]["progress"]<=it.AGAINST and told[1]["reading"]["progress"]>=it.SURE
    role,told,_ = w.ask(ONCE,(1,0))
    assert role==0 and told[0]["state"]=="recognized"


def test_outcomes_revise_the_law_and_the_law_comes_back(r):
    w,other = World(r),{BACK:1,ELSEWHERE:0}
    w.course(5)
    for law in (other,LAW):
        w.course(8,law)
        assert [w.ask(kind)[0] for kind in law]==list(law.values())
    assert any(x["misses"] for x in r.inspect()["integration"]["relations"])


# --- Difference before discrimination. ---

def test_a_habit_does_not_close_the_question_after_another_transformation(r):
    """Same names and same visible state. Only the way here differs."""
    w,law = World(r),{BACK:0,STILL:1}
    w.course(5,law)
    mine = w.names(6)
    for _ in range(4):
        w.live(BACK,0,names=mine,wrong=False)
    habit,other = w.ask(BACK,names=mine),w.ask(STILL,names=mine)
    assert habit[2]["signals"]==other[2]["signals"] and habit[0]==0 and other[0]==1
    assert not habit[2]["integration"]["doubtful"] and other[2]["integration"]["doubtful"]==[mine[4]]
    assert not habit[1]  # What is known here does not pay for the wider question.


# --- Relations as conditions of others. ---

def test_a_relation_becomes_a_condition_of_another(r):
    w = World(r)
    for first in (BACK,ONCE):
        for _ in range(5):
            w.live(first,0)
            w.live(ELSEWHERE,1)
    for _ in range(8):
        w.live(BACK,0,1)
        w.live(ONCE,0,0)
        w.live(ELSEWHERE,1)
    for kind,answer in ((BACK,1),(ONCE,0)):
        role,told,choice = w.ask(kind,past=(0,))
        assert role==answer and choice["integration"]["differences"]["held"]
        assert any(k.startswith((f"r.{it.HELD}#",f"d.{it.HELD}.")) for k in told[answer]["conditions"])
        assert told[answer]["object"]  # Stabilized, not only contrasted.


# --- Same limits, same storage. ---

def test_relations_survive_a_restart_and_their_episodes(tmp_path):
    with AssociativeEngine(tmp_path/"m") as m:
        w = World(Regulation(m,integrated=True))
        w.course()
    with AssociativeEngine(tmp_path/"m") as m:
        r = Regulation(m,integrated=True)
        for n in range(it.MEMORY+1):
            r.learn(r.choose("query",{f"o{n}":True},("fuera",)),False,1)
        assert not m.db.execute("SELECT 1 FROM m13_step WHERE action<>'fuera'").fetchone()
        after = World(r)
        after.serial = count(10**6)
        for kind,answer in LAW.items():
            role,told,_ = after.ask(kind,(1-answer,answer))
            assert role==answer and told[answer]["object"]


def test_an_older_store_is_extended_and_its_steps_claim_nothing(tmp_path):
    with AssociativeEngine(tmp_path/"m") as m:
        World(Regulation(m,integrated=True)).course(2)
        with m.db:
            m.db.execute("DELETE FROM m13_object")
            for name in ("change","relation","held"):
                m.db.execute(f"ALTER TABLE m13_step DROP COLUMN {name}")
    with AssociativeEngine(tmp_path/"m") as m:
        w = World(Regulation(m,integrated=True))
        w.serial = count(10**6)
        assert {x["state"] for x in w.ask(BACK)[1].values()}=={"unknown"}


def test_the_budget_and_the_limits_are_the_same(r):
    w = World(r)
    w.course(20)
    state = r.inspect()["integration"]
    assert len(state["steps"])<=it.MEMORY and len(state["objects"])+len(state["relations"])<=it.MEMORY
    t,now,ops = w.open(BACK)
    for budget in (1,40,200,WORK):
        choice = r.choose("query",now["signals"],ops,task=t,regions=now["regions"],integration_budget=budget)
        joint = choice["integration"]
        assert joint["incomplete"] or budget>40
        # Selecting and writing are never optional, and one reading can exceed its part once.
        r.discard(choice)
    assert joint["work"]["total"]<=WORK and joint["work"]["difference"] and joint["work"]["relation"]


def test_frozen_criteria_freeze_relations_too():
    with AssociativeEngine() as m:
        w = World(Regulation(m,write_enabled=False,integrated=True))
        w.course()
        role,told,_ = w.ask(ELSEWHERE)
        assert role==1 and told[1]["object"] is None
        assert not m.db.execute("SELECT 1 FROM m13_object").fetchone()


def test_a_name_for_every_operation_among_the_signals_does_not_hide_the_difference(r):
    """Worlds that show the previous operations change some names in every step."""
    w,choose = World(r),r.choose
    def shown(family, signals, actions, *, task, **options):
        past = next(t["prefix"] for t in r.tasks() if t["id"]==task)
        return choose(family,{**signals,f"tras={past[-1] if past else ''}":True},actions,task=task,**options)
    r.choose = shown
    w.course()
    assert [w.ask(kind)[0] for kind in LAW]==list(LAW.values())
