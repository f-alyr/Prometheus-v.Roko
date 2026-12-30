"""The cycle learns only from replies that settle its pending question."""
import json
from pathlib import Path

import pytest

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine.cycle import Cycle
from test_abstraction import SCENE, frames, memory, rivals, teach, third, triangle

LESSON = (Path(__file__).parents[1]/"examples"/"iniciativa.txt").read_text(encoding="utf-8")


def spanish(m,**options):
    m.educate(LESSON)
    cycle = Cycle(m,**options)
    assert cycle.start().question.text=="qué instrumento aprende mirta"
    return cycle


def snapshot(m):
    return memory(m),m.db.execute("SELECT * FROM m8_state").fetchall()


@pytest.mark.parametrize("text",("Mirta aprende a tocar el oboe.","oboe","El oboe.","a tocar el oboe"))
def test_full_or_short_known_reply_confirms_the_operation(text):
    with AssociativeEngine() as m:
        cycle = spanish(m)
        rows = len(memory(m)[0])
        result = cycle.reply(text)
        assert (result["state"],result["observation"])==("learned","mirta aprende a tocar el oboe")
        assert result["sleep"]["state"]=="ready" and json.loads(json.dumps(result))==result
        assert cycle.pending is None and result["next"]=="unknown"
        assert memory(m)[0][rows:]==[(rows+1,"","cycle","","mirta aprende a tocar el oboe")]
        m.educate("Celia estudia con la maestra Luisa. La maestra Luisa enseña a tocar el arpa.")
        m.sleep()
        answer = m.ask("¿Qué instrumento aprende Celia?")
        assert (answer.text,answer.proof[0])==("celia aprende a tocar el arpa","compose")


@pytest.mark.parametrize("text,reason",(
    ("sí","unrecognized"),("no","unrecognized"),("mesa","unrecognized"),("el fagot","unrecognized"),
    ("Renata","unrecognized"),("Nadia","unrecognized"),("Mirta","unrecognized"),
    ("oboe o violín","unrecognized"),("no el oboe","unrecognized"),
    ("Hoy llueve mucho","unrecognized"),("Celia estudia con la maestra Luisa","unrecognized"),
    ("¿el oboe?","question"),("oboe => oboe","question"),
    ("Simón aprende a tocar el oboe","subject"),("Mirta no aprende a tocar el oboe","subject"),
    ("Mirta aprende a tocar el oboe o el violín","ambiguous"),
    ("Mirta aprende a tocar el fagot o la tuba","ambiguous"),
    ("Mirta aprende a tocar el oboe. No.","ambiguous"),
    ("Mirta aprende a tocar el Mirta","ambiguous"),("...","unreadable"),("a "*40,"unreadable")))
def test_anything_else_is_rejected_without_a_trace(text,reason):
    with AssociativeEngine() as m:
        cycle = spanish(m)
        before,pending = snapshot(m),cycle.pending
        result = cycle.reply(text)
        assert result==dict(state="rejected",observation=None,sleep=None,reason=reason)
        assert snapshot(m)==before and cycle.pending is pending
        assert cycle.reply("el oboe")["state"]=="learned"


def test_a_new_value_needs_the_full_sentence_and_can_refute():
    with AssociativeEngine() as m:
        cycle = spanish(m)
        assert cycle.reply("fagot")["state"]=="rejected"
        assert cycle.reply("Mirta aprende a tocar el fagot")["state"]=="learned"
        assert not m.inspect()["transfers"] and cycle.pending is None


def test_no_pending_question_learns_nothing():
    with AssociativeEngine() as m:
        cycle = Cycle(m)
        assert cycle.start().state=="unknown" and cycle.pending is None
        before = snapshot(m)
        assert cycle.reply("el oboe")==dict(state="idle",observation=None,sleep=None)
        assert snapshot(m)==before


def test_gap_from_ask_is_settled_without_storing_its_context():
    with AssociativeEngine() as m:
        third(m)
        m.sleep()
        cycle = Cycle(m)
        assert not cycle.focus(m.ask("nothing learned"))
        assert cycle.focus(m.ask("ask cgoal fresh",context=SCENE[:1]))
        assert cycle.pending.question.reason=="gap"
        assert cycle.reply("end")["state"]=="rejected"
        assert cycle.reply("mid cright end")["observation"]=="mid cright end"
        assert "fresh cleft mid" not in {row[-1] for row in memory(m)[0]}
        assert m.ask("ask cgoal fresh",context=SCENE[:1]).text=="fresh cgoal end"


@pytest.mark.parametrize("asked",(False,True))
def test_divergence_is_settled_by_one_reply(asked):
    with AssociativeEngine() as m:
        rivals(m)
        teach(m,("u","cleft","u1"),("u1","cright","one"),("u","dleft","u2"),("u2","dright","two"))
        cycle = Cycle(m)
        cycle.start()
        scene = [*SCENE,"fresh dleft n","n dright rival"]
        if asked:
            cycle.pending = None
            assert cycle.focus(m.ask("ask cgoal fresh",context=scene))
        assert cycle.pending.question.reason=="divergence"
        assert cycle.reply("one")["observation"]=="u cgoal one"
        answer = m.ask("ask cgoal fresh",context=scene)
        assert (answer.text,answer.proof[0])==("fresh cgoal end","compose")


def test_the_cycle_ends_without_repeating_a_question():
    with AssociativeEngine() as m:
        rivals(m)
        for i in (5,6):
            teach(m,*triangle("c",i,("goal",)))
        teach(m,("u","dleft","u2"),("u2","dright","two"))
        cycle,asked = Cycle(m),[]
        cycle.start()
        while cycle.pending:
            question = cycle.pending.question
            assert question.text not in asked and len(asked)<5
            asked.append(question.text)
            assert cycle.reply(question.role.format(question.node,"new"))["state"]=="learned"
        assert asked


def test_evidence_from_outside_keeps_or_retires_the_question():
    with AssociativeEngine() as m:
        cycle = spanish(m)
        m.observe("algo ajeno")
        result = cycle.reply("sí")  # The outside evidence is consolidated once.
        assert (result["state"],result["sleep"]["state"])==("rejected","ready")
        assert cycle.reply("sí")["sleep"] is None
        old = cycle.pending
        m.observe("Mirta aprende a tocar el violín")
        rows = memory(m)
        assert cycle.reply("el oboe")["state"]=="stale"
        assert memory(m)==rows and cycle.pending is None and not cycle.focus(old)


def test_a_question_dies_with_the_operation_it_tested():
    with AssociativeEngine() as m:
        third(m)
        teach(m,*triangle("c",5,("goal",)))
        cycle = Cycle(m)
        cycle.start()
        m.retract("b")
        rows = memory(m)
        assert cycle.reply("cx5 cgoal cz5")["state"]=="stale"
        assert memory(m)==rows and cycle.pending is None


def test_exhausted_budgets_roll_back_and_keep_the_question():
    with AssociativeEngine() as m:
        cycle = spanish(m)
        before,pending = snapshot(m),cycle.pending
        with AssociativeEngine() as other:
            needed = spanish(other).reply("oboe")["sleep"]["cost"]
        for budget in (1,needed//2,needed-1):
            cycle.budget = budget
            result = cycle.reply("oboe")
            assert (result["state"],result["observation"])==("budget",None)
            assert result["sleep"]["cost"]<=budget
            assert snapshot(m)==before and cycle.pending is pending and not m.db.in_transaction
        cycle.budget,cycle.query_budget = needed,1
        assert cycle.reply("oboe")["state"]=="budget" and snapshot(m)==before
        cycle.query_budget = 512
        assert cycle.reply("oboe")["state"]=="learned"


def test_start_reports_an_insufficient_budget():
    with AssociativeEngine() as m:
        m.educate(LESSON)
        assert Cycle(m,budget=10).start().state=="budget"
        assert Cycle(m,query_budget=1).start().state=="budget"


def test_sqlite_persists_the_reply_and_isolates_contexts(tmp_path):
    path = tmp_path/"m.sqlite"
    with AssociativeEngine(path,"one") as m, AssociativeEngine(path,"two") as other:
        cycle = spanish(m)
        frames(other,"cgoal")
        other.sleep()
        before = other.inspect()
        assert not Cycle(other).focus(cycle.pending)
        assert cycle.reply("el oboe")["state"]=="learned"
        assert other.inspect()==before and len(other.db.execute(
            "SELECT 1 FROM m8_memory WHERE ctx='two' AND source='cycle'").fetchall())==0
    with AssociativeEngine(path,"one") as m:
        assert m.ask("¿Qué instrumento aprende Mirta?").state=="observed"
        assert Cycle(m).start().question is None
        assert m.retract("cycle")==1
        assert Cycle(m).start().question.text=="qué instrumento aprende mirta"


def test_identical_lessons_do_not_make_questions_portable_between_contexts(tmp_path):
    path = tmp_path / "twins.sqlite"
    with AssociativeEngine(path, "one") as a, AssociativeEngine(path, "two") as b:
        first, second = spanish(a), spanish(b)
        assert not second.focus(first.pending)
        assert second.pending.question_context == "two"
        assert second.reply("oboe")["state"] == "learned"
        assert a.initiative().question is not None
