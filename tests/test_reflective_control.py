import pytest

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine.metacognition import Regulation
from micro_cognitive_engine.regulator import Regulator

X,Y = {"x":False},{"x":True}
OPTIONS = ("a","b")


def train(r):
    for _ in range(2):
        for start,act,end,done in [(X,"a",None,False),(X,"b",Y,False),(Y,"c",None,True)]:
            r.learn(r.choose("query",start,(act,)),done,1,successor=end)


def test_persistence_isolation_and_real_feedback(tmp_path):
    path = tmp_path / "memory"
    with AssociativeEngine(path) as m:
        r = Regulation(m)
        train(r)
        before = r.inspect()
        assert r.reflect("query",X,OPTIONS,reflection_budget=1)["status"]=="budget"
        route = r.reflect("query",X,OPTIONS)
        assert route["selected"]["steps"]==["b","c"]
        route["selected"].clear()
        assert r.reflect("query",X,OPTIONS)["reused"]
        assert r.inspect()==before
        choice = r.choose("query",X,OPTIONS,reflect=True)
        assert choice["reflection"]["goal"]==Y
    with AssociativeEngine(path,context="other") as m:
        r = Regulation(m)
        assert not r.traces() and not r.reflect("query",X,OPTIONS)["selected"]
        with pytest.raises(ValueError):
            r.learn(choice,True,1,successor=None)
    with AssociativeEngine(path) as m:
        r = Regulation(m)
        with pytest.raises(ValueError):
            r.learn(choice,False,1,successor={"x":1})
        assert r.traces()[0]["status"]=="pursuing"
        r.learn(choice,False,1,successor=None)
        assert r.traces()[0]["discarded"]==1
        assert not r.reflect("query",X,OPTIONS)["selected"]
        with pytest.raises(ValueError):
            r.learn(choice,False,1,successor=None)


def test_superseded_intention_cannot_be_reactivated_by_late_feedback():
    with AssociativeEngine() as m:
        r = Regulation(m)
        train(r)
        initial = r.choose("query",X,OPTIONS,reflect=True)
        r.choose("query",Y,("c",))
        r.learn(initial,False,1,successor=Y)
        assert r.traces()[0]["status"]=="superseded"
        assert r.traces()[0]["discarded"]==1


@pytest.mark.parametrize("useful",["reflect","continue","ask","sleep","abstain"])
def test_orientation_is_learned(useful):
    modes = ("continue","reflect","ask","sleep","abstain")
    with AssociativeEngine() as m:
        r = Regulation(m)
        for mode in modes:
            for _ in range(2):
                r.learn(r.choose("orientation",X,(mode,)),mode==useful,1)
        assert r.choose("orientation",X,modes)["action"]==useful


def test_query_fallback_captures_only_observed_operations(monkeypatch):
    with AssociativeEngine() as m:
        r = Regulator(m,reflective=True)
        monkeypatch.setattr(r,"_evoke",lambda *args:None)
        answer = r.ask("abc")
        obs = r.regulation.inspect()["observations"]
        assert answer.state=="unknown"
        assert obs["query"][0]["end"]==obs["query"][1]["start"]
        assert not any(x["progress"] for x in obs["query"])
        assert r.regulation.traces()[0]["status"]=="no_path"
