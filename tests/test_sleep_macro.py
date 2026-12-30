"""Relational macros transfer a first step without copying names or writing evidence."""
import json

import pytest

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine.associative import Exhausted, Meter
from micro_cognitive_engine.examples.sleep_macro import Macro
from micro_cognitive_engine.metacognition import Regulation

X,Y = {"zorro":False},{"zorro":True}
SOURCE = ("abrir","cerrar")
P = {"u":False,"v":True,"w":False}
TARGET = ("m","n","o")


def observe(r,start,action,end,progress=False):
    r.learn(r.choose("query",start,(action,)),progress,1,successor=end)


def source(m,pairs=2):
    r = Regulation(m)
    for _ in range(2):
        observe(r,X,"abrir",Y)
        observe(r,Y,"cerrar",None,True)
    for _ in range(pairs):
        for start,end,done in ((X,Y,False),(Y,None,True)):
            r.learn(r.choose("query",start,SOURCE,reflect=True),done,1,successor=end)
    return r


def target(m):
    r = Regulation(m)
    observe(r,P,"m",dict(P,v=False))
    observe(r,P,"n",dict(P,u=True))
    return r


@pytest.fixture
def agent():
    with AssociativeEngine() as a, AssociativeEngine() as b:
        macro = Macro()
        macro.sleep(source(a),Meter(1000))
        yield macro,target(b)


def test_transfer_is_relational_and_read_only():
    with AssociativeEngine() as a, AssociativeEngine() as b:
        old,new,macro = source(a),target(b),Macro()
        before = old.inspect(),new.inspect()
        meter = Meter(1000)
        macro.sleep(old,meter)
        rule, = macro.rules
        assert rule["effect"]["support"]==2 and meter.used>0
        assert len({i for pair in rule["provenance"] for i in pair})==4
        assert not any(name in json.dumps(macro.rules) for name in (*X,*SOURCE))
        meter = Meter(1000)
        assert macro.propose(new,P,TARGET,meter)=="n" and meter.used>0
        assert macro.propose(new,P,("m",),Meter(1000)) is None
        assert (old.inspect(),new.inspect())==before


def test_one_success_is_not_a_rule():
    with AssociativeEngine() as m:
        macro = Macro()
        macro.sleep(source(m,pairs=1),Meter(1000))
        assert macro.rules==[]


@pytest.mark.parametrize("action,end",[
    ("o",dict(P,w=True)),    # Another action with the same effect.
    ("n",dict(P,v=False))])  # Another outcome of the candidate.
def test_ambiguity_and_contradiction_block(agent,action,end):
    macro,r = agent
    observe(r,P,action,end)
    assert macro.propose(r,P,TARGET,Meter(1000)) is None


def test_failed_proposal_is_retired_even_after_sleeping_again(agent):
    macro,r = agent
    assert macro.propose(r,P,TARGET,Meter(1000))=="n"
    macro.feedback(True)
    assert macro.propose(r,P,TARGET,Meter(1000))=="n"
    macro.feedback(False)
    assert macro.propose(r,P,TARGET,Meter(1000)) is None
    with AssociativeEngine() as m:
        macro.sleep(source(m),Meter(1000))
    assert macro.rules==[]


def test_work_is_bounded(agent):
    macro,r = agent
    with pytest.raises(Exhausted):
        macro.propose(r,P,TARGET,Meter(1))
