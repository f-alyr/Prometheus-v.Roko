"""Contextual activation accumulates, competes and reopens inhibited jumps."""
import pytest

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine import trajectory as tr
from micro_cognitive_engine.associative import Exhausted, Meter


def jump(key,node,score=.75,errors=1):
    """An inhibited jump whose threshold reflects `errors` past failures."""
    return tr.Jump("join","a","b",2,score,tr.cutoff(0,errors),False,key,node)


def rows(m,table="m9_recognition"):
    return m.db.execute(f"SELECT * FROM {table} ORDER BY ctx,policy").fetchall()


def seen(m,key):
    return m.db.execute("SELECT seen FROM m9_recognition WHERE policy=?",(key,)).fetchone()[0]


def attempts(jumps,field,key,limit=40):
    """Recognitions needed until `key` gains access, or None."""
    with AssociativeEngine() as m:
        for count in range(1,limit+1):
            if key in [f.key for f in tr.reconsider(m.db,"",jumps,field,Meter(100))]:
                return count
    return None


def test_top_k_matches_a_full_stable_sort():
    scores = {f"n{i:02}":float(i*7%5) for i in range(30)}
    expected = sorted(scores,key=lambda k: (-scores[k],k))
    for capacity in (1,4,40):
        meter = Meter(30)
        focus = tr.attend(scores,meter,capacity=capacity)
        assert [f.key for f in focus]==expected[:capacity]
        assert meter.used==30


def test_direct_and_propagated_signals_combine_within_bounds():
    alone = tr.activation({"a","b"},{},{},Meter(50))
    linked = tr.activation({"a","b"},{},{"a":{"r":{"b":1}}},Meter(50))
    assert alone["b"]==pytest.approx(.5)
    assert linked["b"]==pytest.approx(.75)      # 1-(1-.5)*(1-.5), not .5+.5
    assert linked["a"]==alone["a"]
    dense = tr.activation({"a","b","c"},{},{n:{"r":{"hub":1}} for n in "abc"},Meter(50))
    assert all(0<=value<=1 for value in dense.values())
    assert dense["hub"]>dense["a"]


def test_full_focus_recovers_on_the_second_recognition_and_weak_focus_later():
    one = [jump("k","n")]
    strong = attempts(one,{"n":1.},"k")
    weak = attempts(one,{"n":.25},"k")
    assert strong==2
    assert weak is not None and weak>strong


def test_more_errors_demand_more_accumulated_activation():
    assert [attempts([jump("k","n",errors=e)],{"n":1.},"k") for e in (1,2,3)]==[2,3,4]


def test_relation_weight_helps_to_cross_the_threshold():
    heavy = attempts([jump("k","n",score=.79,errors=3)],{"n":1.},"k")
    light = attempts([jump("k","n",score=.73,errors=3)],{"n":1.},"k")
    assert heavy<light


def test_first_recognition_is_inhibited_even_next_to_the_threshold():
    close = tr.cutoff(0,1)-1e-6
    assert attempts([jump("k","n",score=close)],{"n":1.},"k")==2


def test_without_activation_nothing_accumulates_or_opens():
    with AssociativeEngine() as m:
        for _ in range(20):
            assert tr.reconsider(m.db,"",[jump("k","n")],{"other":1.},Meter(100))==()
        assert not rows(m)
        # Neither does activation gathered earlier open it without present focus.
        m.db.execute("INSERT INTO m9_recognition(ctx,policy,seen) VALUES('','k',50)")
        assert tr.reconsider(m.db,"",[jump("k","n")],{},Meter(100))==()
        assert seen(m,"k")==50


def test_competitive_share_slows_the_weaker_jump():
    field = {"s":1.,"w":.5}
    weak,strong = jump("weak","w"),jump("strong","s")
    assert attempts([weak,strong],field,"weak")>attempts([weak],field,"weak")
    assert attempts([weak,strong],field,"strong")==attempts([strong],field,"strong")
    with AssociativeEngine() as m:
        tr.reconsider(m.db,"",[weak,strong],field,Meter(100))
        assert seen(m,"strong")==1
        assert 0<seen(m,"weak")<.5


def test_only_attended_jumps_accumulate():
    with AssociativeEngine() as m:
        jumps = [jump(f"k{i}",f"n{i}") for i in range(tr.CAPACITY+2)]
        field = {f"n{i}":1-i/10 for i in range(len(jumps))}
        tr.reconsider(m.db,"",jumps,field,Meter(100))
        assert [row[1] for row in rows(m)]==[f"k{i}" for i in range(tr.CAPACITY)]


def test_exhausted_budget_changes_nothing():
    jumps = [jump("a","n"),jump("b","n")]
    with AssociativeEngine() as m:
        tr.reconsider(m.db,"",jumps,{"n":1.},Meter(100))
        before,changes = rows(m),m.db.total_changes
        for budget in range(100):
            meter = Meter(budget)
            try:
                focus = tr.reconsider(m.db,"",jumps,{"n":1.},meter)
            except Exhausted:
                assert rows(m)==before and m.db.total_changes==changes
                assert meter.used<=budget
            else:
                break
        assert budget>0 and meter.used==budget
        assert [f.key for f in focus]==["a","b"] and rows(m)!=before


def test_activation_pays_before_working():
    overlay = {"x":{"r":{"y":"context:0"}}}
    meter = Meter(100)
    tr.activation({"x"},overlay,{},meter)
    for budget in range(meter.used):
        with pytest.raises(Exhausted):
            tr.activation({"x"},overlay,{},Meter(budget))


def test_engine_recovers_after_an_error_without_touching_evidence():
    chain = ["x r y","y s z","z v end"]
    with AssociativeEngine() as m:
        for i in range(2):
            for a,r,b in (("a","r","b"),("b","s","c"),("a","t","c"),
                          ("d","t","e"),("e","v","f"),("d","w","f")):
                m.teach(f"ask {r} {a}{i}",f"{a}{i} {r} {b}{i}")
        m.sleep()
        trial = m.ask("ask w x",context=chain,acceptance=0,record=True)
        m.resolve(trial.trial,"otro resultado")
        before = rows(m,"m9_local")
        assert before
        assert m.ask("ask w x",context=chain,record=True).state=="unknown"
        assert m.ask("ask w x",context=chain,record=True).text=="x w end"
        assert rows(m,"m9_local")==before
