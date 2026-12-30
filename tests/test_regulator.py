"""The regulator executes real choices and learns only from observed outcomes."""
from dataclasses import replace
import json

import pytest

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine import regulator as module
from micro_cognitive_engine.associative import Answer
from micro_cognitive_engine.regulator import Regulator
from test_abstraction import teach, third, triangle


class Script:
    """Stands in for Regulation: takes planned actions and logs what it is taught."""

    def __init__(self, engine):
        self.plan,self.chosen,self.learned = [],[],[]

    def choose(self, family, signals, actions):
        assert all(type(value) is bool for value in signals.values())
        action = self.plan.pop(0) if self.plan else actions[0]
        assert action in actions
        self.chosen.append((family,signals,actions))
        return dict(action=action)

    def learn(self, choice, progress, cost):
        assert type(progress) is bool and type(cost) is int and cost>=0
        self.learned.append((choice["action"],progress,cost))

    def history(self):
        return self.learned[::-1]


@pytest.fixture
def scripted(monkeypatch):
    monkeypatch.setattr(module,"Regulation",Script)


@pytest.fixture
def m():
    with AssociativeEngine() as engine:
        yield engine


def plan(r, *actions):
    r.regulation.plan = list(actions)
    r.regulation.learned.clear()
    return r.regulation.learned


def lesson(m, r, n):
    assert m.observe(f"item{n} near place{n}")
    return r.after_lesson()


def test_a_second_lesson_shows_that_deferring_grouped_work(scripted,m):
    r = Regulator(m)
    learned = plan(r,"defer","defer")
    assert lesson(m,r,0) is None and not learned and m.needs_sleep()
    lesson(m,r,1)
    assert learned==[("defer",True,0)]
    assert [signals["batch"] for _,signals,_ in r.regulation.chosen]==[False,True]


def test_a_query_that_waits_for_the_model_counts_against_deferring(scripted,m):
    r = Regulator(m)
    learned = plan(r,"defer")
    lesson(m,r,0)
    assert r.require_model() and not m.needs_sleep()
    (action,progress,cost), = learned
    assert (action,progress)==("defer",False) and cost>0
    assert r.require_model() and len(learned)==1


def test_sleep_is_rated_by_whether_its_model_was_used(scripted,m):
    r = Regulator(m)
    learned = plan(r,"sleep","sleep")
    first = lesson(m,r,0)
    assert first["state"]=="ready" and not learned
    second = lesson(m,r,1)
    assert learned==[("sleep",False,first["cost"])]
    assert r.require_model()
    assert learned[1:]==[("sleep",True,second["cost"])]


def test_changes_made_elsewhere_hide_the_outcome(scripted,m):
    r = Regulator(m)
    learned = plan(r,"defer","sleep","defer")
    lesson(m,r,0)
    m.observe("other one here")
    lesson(m,r,1)
    m.observe("other two here")
    assert r.require_model() and not learned
    lesson(m,r,2)
    m.sleep()  # Someone else consolidated.
    assert r.require_model() and not learned


def test_an_exhausted_sleep_reports_failure(scripted,m):
    r = Regulator(m,budget=1)
    learned = plan(r,"sleep")
    assert lesson(m,r,0)["state"]=="budget"
    assert not r.require_model() and m.needs_sleep()
    assert [row[:2] for row in learned]==[("sleep",False)]


@pytest.mark.parametrize("question",("ask agoal ax0","greet someone","nothing known here","ask agoal new"))
def test_evoking_agrees_with_the_full_query(scripted,m,question):
    third(m)
    m.teach("greet someone","good morning")
    m.sleep()
    full = m.ask(question)
    r = Regulator(m)
    learned = plan(r,"evoke")
    answer = r.ask(question)
    assert replace(answer,cost=0)==replace(full,cost=0)
    assert learned==[("evoke",full.state in ("observed","memory"),learned[0][2])]
    assert 0<=learned[0][2]<=answer.cost<=512


def test_evoking_does_not_hide_conflicts(scripted,m):
    third(m)
    teach(m,("ax0","agoal","another"),source="rival")
    m.teach("greet someone","good morning")
    m.teach("greet someone","good night")
    m.teach("ask agoal ax1","something else entirely",source="rival")
    m.sleep()
    r = Regulator(m)
    for question in ("ask agoal ax0","greet someone","ask agoal ax1"):
        learned = plan(r,"evoke")
        assert m.ask(question).state=="conflict"
        assert r.ask(question).state=="conflict" and not learned


def composed(m):
    for i in range(3):
        teach(m,*triangle("a",i))
    teach(m,*triangle("a",9,skip=("goal",)))
    m.sleep()
    return "ask agoal ax9"


def test_a_hypothesis_is_never_counted_as_correct(scripted,m):
    question = composed(m)
    r = Regulator(m)
    learned = plan(r,"explore","evoke")
    assert r.ask(question).state=="hypothesis" and not learned
    assert r.ask(question).state=="hypothesis"
    assert [row[:2] for row in learned]==[("evoke",False)]


def test_the_full_query_runs_once_within_the_shared_budget(scripted,m,monkeypatch):
    question = composed(m)
    calls = []
    real = m.ask

    def spy(text,**options):
        calls.append(options)
        return real(text,**options)

    monkeypatch.setattr(m,"ask",spy)
    r = Regulator(m)
    plan(r,"evoke")
    answer = r.ask(question,record=True)
    call, = calls
    assert call["record"] and 0<call["budget"]<512 and answer.cost<=512
    for budget in range(1,answer.cost+2):
        plan(r,"evoke")
        assert r.ask(question,budget=budget).cost<=budget
    calls.clear()
    plan(r,"evoke")
    assert r.ask("ask agoal ax0",record=True).state=="observed" and not calls


def test_temporary_premises_use_the_full_query(scripted,m):
    third(m)
    m.sleep()
    r = Regulator(m)
    scene = ("fresh cgoal end",)
    assert r.ask("ask cgoal fresh",context=scene)==m.ask("ask cgoal fresh",context=scene)
    assert not r.regulation.chosen


@pytest.mark.parametrize("options",(dict(budget=0),dict(budget=100001)))
def test_invalid_limits_are_rejected_before_choosing(scripted,m,options):
    r = Regulator(m)
    with pytest.raises(ValueError):
        r.ask("anything at all",**options)
    assert not r.regulation.chosen


def question(m):
    third(m)
    teach(m,*triangle("c",5,skip=("goal",)))
    m.sleep()
    answer = m.initiative()
    assert answer.question
    return answer


def test_only_the_user_rates_an_offer(scripted,m):
    answer = question(m)
    r = Regulator(m)
    learned = plan(r)
    assert not r.offer(Answer("unknown")) and not r.regulation.chosen
    assert r.offer(answer) and r.offer(answer) and not learned
    r.feedback(False)
    r.feedback(True)
    assert learned==[("ask",False,answer.cost)]


def test_waiting_is_rated_by_what_happens_to_the_question(scripted,m):
    answer = question(m)
    r = Regulator(m)
    learned = plan(r,"wait","wait")
    assert not r.offer(answer)
    r.feedback(True)
    assert not learned
    assert not r.offer(answer)
    assert learned==[("wait",False,0)]
    q = answer.question
    m.observe(q.role.format(q.node,"solution"))
    m.sleep()
    assert not r.offer(Answer("unknown"))
    assert learned[1:]==[("wait",True,0)]


def test_force_always_asks(scripted,m):
    answer = question(m)
    r = Regulator(m)
    assert r.offer(answer,force=True)
    assert r.regulation.chosen[-1][2]==("ask",)
    assert not r.offer(Answer("unknown"),force=True)


def test_real_regulation_starts_with_the_first_options_and_keeps_a_history(m):
    third(m)
    teach(m,*triangle("c",5,skip=("goal",)))
    r = Regulator(m)
    assert r.after_lesson() is None and r.require_model()
    assert r.ask("ask agoal ax0").state=="observed"
    answer = m.initiative()
    assert r.offer(answer)
    r.feedback(True)
    history = r.history()
    assert history and json.loads(json.dumps(history))==history


def test_real_regulation_does_not_wait_forever(m):
    answer = question(m)
    r = Regulator(m)
    shown = []
    for _ in range(40):
        shown.append(r.offer(answer))
        if shown[-1]:
            r.feedback(False)
    assert shown[0] and any(shown[20:])
    assert r.offer(answer,force=True)


def test_recall_reuses_only_direct_evidence_and_rechecks_after_learning(m):
    third(m)
    m.sleep()
    r = Regulator(m)
    q = "ask agoal ax0"
    first = r.ask(q)
    again = r.ask(q)
    assert first.text == again.text and again.cost < first.cost
    assert r.ask(q, context=["ax0 agoal rival"]).state == "conflict"
    teach(m, ("ax0","agoal","rival"), source="second")
    assert r.require_model()
    assert r.ask(q).state == "conflict"


def test_change_in_cadence_reverses_sleep_preference(m):
    r = Regulator(m)
    def batch(n):
        decisions = []
        for _ in range(n):
            index = r._revision()
            lesson(m, r, index)
            decisions.append(r.regulation.last["action"])
        assert r.require_model()
        return decisions
    single = [batch(1) for _ in range(4)]
    grouped = [batch(4) for _ in range(6)]
    again = [batch(1) for _ in range(7)]
    assert single[0] == ["defer"] and single[-1] == ["sleep"]
    assert grouped[-1] == ["defer"]*4
    assert again[-1] == ["sleep"]


@pytest.mark.parametrize("correct", (True,False))
def test_actual_outcome_rates_a_recorded_exploration_once(m,correct):
    third(m)
    teach(m,*triangle("c",5,skip=("goal",)))
    m.sleep()
    r = Regulator(m)
    q = "ask cgoal cx5"
    assert r.ask(q).state=="hypothesis"  # direct recall failed, then search succeeded
    before = r.history()
    ans = r.ask(q,record=True)
    assert ans.trial and r.regulation.last["action"]=="explore"
    assert r.history()==before
    r.resolve(ans.trial,ans.text if correct else "other")
    assert r.history()[0]["progress"] is correct
    with pytest.raises(ValueError):
        r.resolve(ans.trial,ans.text)
    assert len(r.history())==len(before)+1
