"""Eight capabilities take part in one choice, under one restriction, one selection and one credit."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from micro_cognitive_engine import Answer, AssociativeEngine
from micro_cognitive_engine import integration as it
from micro_cognitive_engine.associative import Meter
from micro_cognitive_engine.metacognition import WORK, Regulation
from micro_cognitive_engine.regulator import Regulator
from test_dialogue_cycle import talk

AB = ("a","b")
X,Y,Z = {"x":True},{"y":True},{"z":True}
OMITTED = object()


@pytest.fixture
def r():
    with AssociativeEngine() as m:
        yield Regulation(m,integrated=True)


def do(r, signals, action, progress, successor=OMITTED, local=OMITTED, cost=1, **options):
    """Live one step by making its action the only admissible one."""
    choice = r.choose("query",signals,(action,),**options)
    r.learn(choice,progress,cost,**({} if local is OMITTED else {"local":local}),**({} if successor is OMITTED else {"successor":successor}))
    return choice


def look(r, signals, actions=AB, **options):
    """Choose without executing: nothing remains."""
    choice = r.choose("query",signals,actions,**options)
    r.discard(choice)
    return choice


def coverage(choice, name):
    return choice["integration"]["coverage"][name]


def sources(choice, action):
    return {x["source"] for x in choice["integration"]["readings"][action]["attention"]}


def chain(r, times=2, **options):
    """Isolated links: b leads from X to Y, c from Y to Z, d from Z to progress."""
    for _ in range(times):
        do(r,X,"b",False,Y,**options)
        do(r,Y,"c",False,Z,**options)
        do(r,Z,"d",True,None,**options)


def rows(r, table):
    """What was learned. The latest audit traces of m13_step are a moving window, not evidence."""
    fields = [f for _,f,*_ in r.engine.db.execute(f"PRAGMA table_info({table})") if f!="trace"]
    return r.engine.db.execute(f"SELECT {','.join(fields)} FROM {table} ORDER BY 1").fetchall()


# --- Disabled: same schema, same contract. ---

def test_without_the_option_nothing_is_created_loaded_or_accepted():
    code = """import sys
from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine.regulator import Regulator
with AssociativeEngine() as m:
    r = Regulator(m,reflective=True)
    r.ask("¿algo?")
    assert not m.db.execute("SELECT 1 FROM sqlite_master WHERE name LIKE 'm13%'").fetchone()
    assert "integration" not in r.regulation.inspect() and "integration" not in r.regulation.last
assert "micro_cognitive_engine.integration" not in sys.modules"""
    subprocess.run([sys.executable,"-c",code],check=True,cwd=Path(__file__).resolve().parents[2])
    with AssociativeEngine() as m:
        r = Regulation(m)
        for options in (dict(regions={"u":{"k":True}}),dict(task=1)):
            with pytest.raises(ValueError):
                r.choose("query",X,AB,**options)
        with pytest.raises(ValueError):
            r.begin()
        choice = r.choose("query",X,AB)
        with pytest.raises(ValueError):
            r.learn(choice,True,1,local=True)
        r.learn(choice,True,1)  # The rejected attempt left the choice open.


def test_other_families_keep_their_own_regulation(r):
    for family in ("sleep","initiative","orientation"):
        choice = r.choose(family,X,AB)
        assert "integration" not in choice
        with pytest.raises(ValueError):
            r.choose(family,X,AB,regions={"u":{"k":True}})
        r.learn(choice,True,1)
    assert not rows(r,"m13_step")


# --- 1 and 2. Context and contradiction. ---

def conditioned(r, uses=12):
    for n in range(uses):
        s = dict(x=n%2==0,n=n%3==0,o=n%4<2)
        for action in AB:
            do(r,s,action,(action=="a")==s["x"])


def test_the_pertinent_trait_decides_and_the_contradicted_action_is_restricted(r):
    conditioned(r)
    for x,best,other in ((True,"a","b"),(False,"b","a")):
        choice = look(r,dict(x=x,n=False,o=False))
        assert choice["action"]==best and other in choice["integration"]["vetoed"]
        assert choice["integration"]["evidence"][best]["path"]==[["s.x","supports"]]
        assert coverage(choice,"modulation")==coverage(choice,"contrast")=="used"
        assert choice["integration"]["coverage"].keys()==set(it.CAPABILITIES)


def test_two_failures_in_this_exact_state_restrict_and_only_here(r):
    for _ in range(6):
        do(r,X,"a",True)
    for _ in range(2):
        do(r,Y,"a",False)
    assert look(r,Y)["integration"]["vetoed"]=={"a":"state"} and look(r,Y)["action"]=="b"
    assert not look(r,X)["integration"]["vetoed"] and look(r,X)["action"]=="a"


def test_no_frequency_object_or_route_reopens_a_contradicted_action(r):
    for _ in range(4):
        do(r,X,"a",True,None)
    assert sources(look(r,X,reflect=True),"a")>={"prefix","reflection"}
    for _ in range(2):
        do(r,X,"a",True,None,local=False)  # Progress is reported, but the step is refuted.
    choice = look(r,X,reflect=True)
    assert choice["action"]=="b" and not sources(choice,"a") & {"prefix","reflection","procedure","goal"}
    assert choice["reflection"]["status"]=="proposed"


def test_when_everything_is_contradicted_the_caller_can_abstain_without_trace(r):
    for action in AB*2:
        do(r,X,action,False)
    before = {t:rows(r,t) for t in ("m10_choice","m10_episode","m11_turn","m12_trace","m13_step","m13_object")}
    choice = r.choose("query",X,AB)
    assert choice["integration"]["abstain"]
    r.discard(choice)
    after = {t:rows(r,t) for t in before}
    before["m11_turn"] = []  # Second order also sees that the sequence was interrupted.
    assert after==before
    with pytest.raises(ValueError):
        r.learn(choice,True,1)


# --- 3 and 4. References and localized resolution. ---

def test_equal_contents_share_one_reference_and_runs_keep_their_own_credit(tmp_path):
    path,one = tmp_path/"m",{"u":{"k":True,"m":False}}
    with AssociativeEngine(path) as m:
        r = Regulation(m,integrated=True)
        first = do(r,X,"a",True,regions=one)["integration"]["refs"]
    with AssociativeEngine(path) as m:
        r = Regulation(m,integrated=True)
        again = do(r,X,"a",False,regions={"u":{"m":False,"k":True}})["integration"]["refs"]
        assert first==again and do(r,X,"a",True,regions={"u":{"k":False}})["integration"]["refs"]!=first
        state = r.inspect()["integration"]
        assert len(state["references"])==2 and [s["progress"] for s in state["steps"]]==[True,False,True]
    with AssociativeEngine(path,"otro") as m:
        r = Regulation(m,integrated=True)
        assert look(r,X,regions=one)["integration"]["refs"]!=first
        assert not r.inspect()["integration"]["steps"]


def scene(n):
    """Only `d`, inside `one`, decides. The other region and traits vary."""
    return dict(one=dict(d=n%2==0,m=n%4<2,k=n%8<4),two=dict(z=n%3==0))


def test_doubt_opens_what_stands_out_and_the_interior_changes_the_choice(r,monkeypatch):
    different = 0
    for n in range(40):
        view = look(r,{},regions=scene(n))
        for e in view["integration"]["evidence"].values():
            assert len(e["opened"])<=it.OPEN and all(x["gain"]>0 for x in e["opened"])
        with monkeypatch.context() as closed:
            closed.setattr(it,"OPEN",0)
            different += look(r,{},regions=scene(n))["action"]!=view["action"]
        for action in AB:
            do(r,{},action,(action=="a")==(n%2==0),regions=scene(n))
    assert different
    for d,best in ((True,"a"),(False,"b")):
        choice = look(r,{},regions=dict(one=dict(d=d,m=True,k=False),two=dict(z=False)))
        assert choice["action"]==best
        assert choice["integration"]["evidence"][best]["path"]==[["d.one.d","supports"]]
        assert coverage(choice,"reference")==coverage(choice,"resolution")=="used"


def test_opening_a_view_changes_nothing_that_was_learned(r):
    for n in range(24):
        do(r,{},"a",n%2==0,regions=scene(n))
    before = {t:rows(r,t) for t in ("m10_episode","m13_step","m13_object")}
    look(r,{},regions=scene(1))
    assert {t:rows(r,t) for t in before}==before


@pytest.mark.parametrize("regions",[{"u":{}},{"u.v":{"k":True}},{"u#1":{"k":True}},{"u":{"k":1}},
                                    {str(i):{"k":True} for i in range(it.REGIONS+1)},[]])
def test_regions_are_declared_bounded_and_boolean(r,regions):
    with pytest.raises(ValueError):
        r.choose("query",X,AB,regions=regions)


# --- 5 and 6. Procedures and provisional objects. ---

def perform(r, right, wrong=()):
    task = r.begin()
    for i,action in enumerate(right):
        for other in wrong:
            if other!=action:
                do(r,{},other,False,task=task)
        do(r,{},action,i==len(right)-1,local=True,task=task)
    r.finish(task,True)


def test_a_repeated_role_transfers_to_new_names_and_a_new_one_proposes_nothing(r):
    for _ in range(3):
        perform(r,"pqvp",wrong="q")
    task = r.begin()
    assert not any(sources(look(r,{},("x","y"),task=task),a) for a in "xy")
    for action in "xyz":
        do(r,{},action,False,local=True,task=task)
    choice = look(r,{},("w","z","y","x"),task=task)
    assert choice["integration"]["prefix"]==["x","y","z"]
    assert choice["action"]=="x" and sources(choice,"x")=={"procedure"}
    assert not sources(choice,"w") and coverage(choice,"procedure")=="used"
    with AssociativeEngine() as m:  # Without that experience the caller's order decides.
        bare = Regulation(m,integrated=True)
        task = bare.begin()
        for action in "xyz":
            do(bare,{},action,False,local=True,task=task)
        assert look(bare,{},("w","z","y","x"),task=task)["action"]=="w"


def test_only_operations_with_effect_advance_the_prefix(r):
    task = r.begin()
    do(r,X,"a",False,task=task)              # No effect.
    do(r,X,"b",False,Y,task=task)            # The state changed.
    do(r,Y,"c",False,Z,local=False,task=task)  # Harmful, but it was executed.
    assert r.tasks()[0]["prefix"]==["b","c"]
    open_step = r.choose("query",Z,AB,task=task)
    with pytest.raises(ValueError):
        r.choose("query",Z,AB,task=task)
    r.discard(open_step)
    r.finish(task,None)
    with pytest.raises(ValueError):
        r.choose("query",Z,AB,task=task)


def test_an_object_spares_the_search_survives_and_loses_trust(tmp_path):
    path,s = tmp_path/"m",dict(x=True,n=False,o=False)
    with AssociativeEngine(path) as m:
        r = Regulation(m,integrated=True)
        conditioned(r,24)
        r.engine.db.execute("CREATE TEMP TABLE kept AS SELECT * FROM m13_object")
        choice = look(r,s,("a",))
        assert coverage(choice,"prefix")=="used" and sources(choice,"a")>={"prefix","contrast"}
        with m.db:
            m.db.execute("DELETE FROM m13_object")
        plain = look(r,s,("a",))
        assert plain["integration"]["work"]["contrast"]>choice["integration"]["work"]["contrast"]
        with m.db:
            m.db.execute("INSERT INTO m13_object SELECT * FROM kept")
    with AssociativeEngine(path) as m:
        r = Regulation(m,integrated=True)
        choice = look(r,s,("a",))
        ref = choice["integration"]["evidence"]["a"]["object"]
        assert ref
        assert look(r,dict(s,new=True),("a",))["integration"]["evidence"]["a"]["object"] is None
        do(r,s,"a",False)
        assert look(r,s,("a",))["integration"]["evidence"]["a"]["object"]!=ref  # 3 of its last 4.
        revised = next(o for o in r.inspect()["integration"]["objects"] if o["id"]==ref)
        assert revised["misses"]==1 and revised["recent"][-1][1] is False


def test_an_object_without_verifiable_provenance_is_not_used(r):
    conditioned(r)
    s = dict(x=True,n=False,o=False)
    assert coverage(look(r,s,("a",)),"prefix")=="used"
    with r.engine.db:
        r.engine.db.execute("UPDATE m13_object SET recent=json_replace(recent,'$[0][0]',-1,'$[1][0]',-2,'$[2][0]',-3)")
    assert coverage(look(r,s,("a",)),"prefix")=="consulted"


def test_frozen_criteria_freeze_objects_too():
    with AssociativeEngine() as m:
        r = Regulation(m,write_enabled=False,integrated=True)
        conditioned(r)
        assert not rows(r,"m13_object") and rows(r,"m13_step")
        assert coverage(look(r,dict(x=True,n=False,o=False)),"prefix")=="absent"


# --- 7 and 8. Reflection without precedence, and an intention that guides what follows. ---

def test_reflection_competes_and_a_better_direct_action_wins(r):
    chain(r)
    assert look(r,X,("a","b","e"))["action"]=="a"  # What it would do without reflecting.
    choice = look(r,X,("a","b","e"),reflect=True)
    assert choice["action"]=="b" and coverage(choice,"reflection")=="used"
    assert choice["reflection"]["goal"]==Y and choice["reflection"]["status"]=="pursuing"
    for _ in range(2):
        do(r,X,"e",True,None)  # As reliable, and cheaper than the whole route.
    choice = look(r,X,("a","b","e"),reflect=True)
    assert choice["action"]=="e" and choice["reflection"]["selected"]["steps"]==["e"]


def test_a_route_is_not_forced_when_its_evidence_is_weaker(r):
    chain(r)
    for _ in range(2):
        do(r,X,"b",False,Y)
    do(r,Z,"d",False,None)
    for _ in range(2):
        do(r,Z,"d",True,None)  # The route recovers with mixed evidence.
    for _ in range(4):
        do(r,X,"e",True,None,cost=90)
    choice = look(r,X,("b","e"),reflect=True)
    assert choice["integration"]["readings"]["b"]["rate"]<1
    assert choice["action"]=="e" and choice["reflection"]["chosen_action"]=="e"


def test_a_contradicted_link_drops_the_whole_route(r):
    chain(r)
    for _ in range(2):
        do(r,Y,"c",False,Z,local=False)
    choice = look(r,X,reflect=True)
    assert choice["reflection"]["selected"]["steps"]==["b","c","d"]  # Still composed by transitions,
    assert "reflection" not in sources(choice,"b") and choice["reflection"]["status"]=="proposed"  # not adopted.


def adopt(r, **options):
    choice = r.choose("query",X,AB,reflect=True,**options)
    assert choice["action"]=="b" and choice["reflection"]["goal"]==Y
    return choice


def test_the_goal_guides_the_next_choices_until_progress(r):
    chain(r)
    assert look(r,Y,("a","c"))["action"]=="a"  # Without an intention and without reflecting.
    first = adopt(r)
    r.learn(first,False,1,successor=Y)
    second = r.choose("query",Y,("a","c"))     # Nobody asked to reflect again.
    assert second["action"]=="c" and coverage(second,"goal")=="used"
    trace = second["reflection"]
    assert (trace["origin"],trace["continues"],trace["goal"])==("goal",first["id"],Z)
    r.learn(second,False,1,successor=Z)
    third = r.choose("query",Z,("a","d"))
    assert third["action"]=="d" and third["reflection"]["goal"] is None
    r.learn(third,True,1,successor=None)
    assert [t["status"] for t in r.traces()[:3]]==["completed","reached","reached"]
    totals = r.inspect()["integration"]["totals"]
    assert (totals["goal.adopted"],totals["goal.reached"],totals["goal.completed"])==(2,2,1)
    assert coverage(look(r,Y,("a","c")),"goal")=="absent"  # It ended with progress.


def test_the_goal_survives_a_restart_even_before_its_outcome(tmp_path):
    path = tmp_path/"m"
    with AssociativeEngine(path) as m:
        r = Regulation(m,integrated=True)
        chain(r)
        task = r.begin()
        adopt(r,task=task)
    with AssociativeEngine(path) as m:
        r = Regulation(m,integrated=True)
        open_choice, = r.pending()
        assert open_choice["task"]==task==r.tasks()[0]["id"] and r.tasks()[0]["pending"]==open_choice["id"]
        assert r.learn(open_choice,False,1,successor=Y)["status"]=="reached"
    with AssociativeEngine(path) as m:
        r = Regulation(m,integrated=True)
        assert r.tasks()[0]["prefix"]==["b"]
        # The prefix groups the evidence by position. The goal still knows how to continue.
        choice = r.choose("query",Y,("a","c"),task=task)
        assert choice["action"]=="c" and coverage(choice,"goal")=="used"
        r.discard(choice)
        r.finish(task,None)  # A new task does not inherit the intention.
        assert look(r,Y,("a","c"),task=r.begin())["action"]=="a"
    with AssociativeEngine(path,"otro") as m:
        assert not Regulation(m,integrated=True).pending()


def test_a_refuted_link_releases_the_goal(r):
    chain(r)
    r.learn(adopt(r),False,1,successor=Y)
    second = r.choose("query",Y,("a","c"))
    r.learn(second,False,1,successor=None)
    assert r.traces()[0]["status"]=="discarded"
    assert look(r,Y,("a","c"))["action"]=="a"
    # The links are observed again before each continuation, not only when adopting.
    chain(r)
    r.learn(adopt(r),False,1,successor=Y)
    with r.engine.db:
        r.engine.db.execute("UPDATE m12_transition SET successor='null' WHERE action='c'")
    choice = look(r,Y,("a","c"))
    assert choice["integration"]["intention"]["status"]=="refuted" and "goal" not in sources(choice,"c")


@pytest.mark.parametrize("case",["elsewhere","task","interleaved","inadmissible"])
def test_the_goal_is_not_applied_out_of_place(r,case):
    chain(r)
    r.learn(adopt(r),False,1,successor=Y)
    options,signals,actions = {},Y,("a","c")
    if case=="elsewhere":
        signals = dict(Y,w=True)
    elif case=="task":
        options = dict(task=r.begin())
    elif case=="interleaved":
        do(r,X,"a",False)
    else:
        actions = ("a","e")
    choice = look(r,signals,actions,**options)
    assert choice["action"]=="a" and not any(sources(choice,a) & {"goal"} for a in actions)


# --- One credit, one budget, one transaction. ---

def test_each_outcome_is_credited_once_and_the_global_one_never(r):
    task = r.begin()
    choice = r.choose("query",X,("a",),task=task)
    r.learn(choice,False,3,local=True)
    before = rows(r,"m10_episode"),rows(r,"m12_transition"),rows(r,"m13_step"),rows(r,"m13_object")
    with pytest.raises(ValueError):
        r.learn(choice,True,3,local=True)
    r.finish(task,True)
    with pytest.raises(ValueError):
        r.finish(task,False)
    assert before==(rows(r,"m10_episode"),rows(r,"m12_transition"),rows(r,"m13_step"),rows(r,"m13_object"))
    assert len(before[0])==len(before[2])==1 and r.tasks()[0]["outcome"] is True
    step, = r.inspect()["integration"]["steps"]
    assert step["local"] is True and step["progress"] is False


def test_an_object_counts_each_episode_once(r):
    conditioned(r)
    for o in r.inspect()["integration"]["objects"]:
        refs = [ref for ref,*_ in o["recent"]]
        assert len(set(refs))==len(refs) and o["hits"]+o["misses"]<=12


@pytest.mark.parametrize("progress,successor,local",[
    (True,OMITTED,True),(True,None,True),(False,OMITTED,False),(False,None,False),(False,X,False),(False,Y,None)])
def test_a_change_without_progress_is_left_undetermined(r,progress,successor,local):
    do(r,X,"a",progress,successor)
    assert r.inspect()["integration"]["steps"][0]["local"] is local


def test_overlapping_readings_share_one_unit():
    same = dict(progress=.75,rate=1,cost=2)
    alone,both = (it.combine({k:same for k in names},Meter(WORK)) for names in ("a","ab"))
    assert alone["progress"]==both["progress"]==.75 and sum(x["share"] for x in both["attention"])==1


def test_the_budget_is_one_and_an_incomplete_reading_yields_to_the_stable_choice(r):
    conditioned(r)
    s = dict(x=True,n=False,o=False)
    full,poor = look(r,s),look(r,s,integration_budget=1)
    assert not full["integration"]["incomplete"] and poor["integration"]["incomplete"]
    assert poor["action"]==poor["integration"]["base_action"]
    for choice,limit in ((full,WORK),(poor,1)):
        work = dict(choice["integration"]["work"])
        assert sum(work.values())==2*work["total"]
        assert work["total"]-work["selection"]-work["writing"]<=limit
    for limit in (0,WORK+1,True):
        with pytest.raises(ValueError):
            r.choose("query",s,AB,integration_budget=limit)


def test_the_callers_rollback_undoes_every_layer(r):
    conditioned(r)
    tables = ("m10_episode","m13_step","m13_object","m13_total","m13_task","m13_ref")
    before = {t:rows(r,t) for t in tables}
    with pytest.raises(RuntimeError):
        with r.engine.db:
            r.engine.db.execute("BEGIN")
            do(r,dict(x=True),"a",True,task=r.begin(),regions={"u":{"k":True}})
            raise RuntimeError
    assert {t:rows(r,t) for t in tables}==before


def test_evidence_is_bounded_and_references_expire_with_it(r):
    for n in range(80):
        do(r,{str(i):bool(n>>i&1) for i in range(7)},"a",n%2==0,regions={"u":{str(n):True}})
    state = r.inspect()["integration"]
    assert len(state["steps"])==len(state["references"])==64 and len(state["traces"])==4
    assert all(x["bytes"]>0 for t,x in state["stored"].items() if t!="m13_task")
    assert json.loads(json.dumps(state))==state


# --- Dialogue. ---

def test_dialogue_uses_one_task_per_question_and_keeps_words_out(monkeypatch):
    with AssociativeEngine() as m:
        r = Regulator(m,reflective=True,integrated=True)
        monkeypatch.setattr(r,"_evoke",lambda *args: None)
        assert r.ask("¿palabra secreta?").state=="unknown"
        state = r.regulation.inspect()["integration"]
        assert [(s["action"],s["local"]) for s in state["steps"]]==[("evoke",False),("explore",None)]
        assert state["steps"][1]["prefix"]==["evoke"]
        assert state["tasks"][0]["status"]=="closed" and state["tasks"][0]["outcome"] is False
        r.ask("¿palabra secreta?")
        assert r.regulation.last["integration"]["refs"].keys()=={"jumps","gaps","proof"}
        assert "secreta" not in json.dumps(r.regulation.inspect(),ensure_ascii=False)


def test_temporary_premises_and_sleep_do_not_enter_the_layer():
    with AssociativeEngine() as m:
        r = Regulator(m,reflective=True,integrated=True)
        m.observe("uno dos tres")
        r.after_lesson()
        assert r.require_model()
        r.ask("¿uno?",context=["cuatro cinco seis"])
        state = r.regulation.inspect()["integration"]
        assert not state["steps"] and not state["tasks"] and not state["totals"]


def test_a_hypothesis_keeps_its_task_open_until_it_is_resolved(monkeypatch):
    with AssociativeEngine() as m:
        r = Regulator(m,reflective=True,integrated=True)
        monkeypatch.setattr(r,"_evoke",lambda *args: None)
        monkeypatch.setattr(m,"ask",lambda *args,**options: Answer("hypothesis","x",cost=3,trial=7))
        monkeypatch.setattr(m,"resolve",lambda trial,actual: dict(correct=True))
        r.ask("¿algo?")
        task, = r.regulation.tasks()
        assert task["status"]=="open" and task["pending"]
        r.resolve(7,"x")
        task, = r.regulation.tasks()
        assert (task["status"],task["outcome"],task["pending"])==("closed",True,None)
        assert [s["local"] for s in r.regulation.inspect()["integration"]["steps"]]==[False,True]


def test_the_cli_option_persists_and_is_inspectable(tmp_path,monkeypatch,capsys):
    db = tmp_path/"dialogue.sqlite"
    lines = ["donde vive ana => ana vive en quito","donde vive luis => luis vive en lima","¿donde vive ana?"]
    assert "ana vive en quito" in talk(monkeypatch,capsys,db,lines,"--integrated")
    talk(monkeypatch,capsys,db,["¿donde vive luis?"],"--integrated")
    with AssociativeEngine(db) as m:
        state = Regulation(m,integrated=True).inspect()["integration"]
        assert [t["outcome"] for t in state["tasks"]]==[True,True] and state["totals"]["resolved"]>=2
        assert not any(name in json.dumps(state) for name in ("ana","luis","quito","lima"))
    talk(monkeypatch,capsys,tmp_path/"plain.sqlite",lines,"--reflective")
    with AssociativeEngine(tmp_path/"plain.sqlite") as m:
        assert not m.db.execute("SELECT 1 FROM sqlite_master WHERE name LIKE 'm13%'").fetchone()


@pytest.mark.parametrize("blocked",[1,2])
def test_dialogue_does_not_execute_a_vetoed_choice(monkeypatch,blocked):
    with AssociativeEngine() as engine:
        r = Regulator(engine,reflective=True,integrated=True)
        choose = r.regulation.choose
        calls = []
        def gate(family,*args,**kw):
            result = choose(family,*args,**kw)
            if family=="query":
                calls.append(result["action"])
                result["integration"]["abstain"] = len(calls)==blocked
            return result
        monkeypatch.setattr(r.regulation,"choose",gate)
        monkeypatch.setattr(r,"_evoke",lambda *args: None)
        monkeypatch.setattr(engine,"ask",lambda *args,**kw: pytest.fail("vetoed exploration"))
        assert r.ask("¿dato?").state=="unknown"
        assert len(calls)==blocked
        assert not r.regulation.pending()
        assert len(r.regulation.history())==blocked-1
        assert r.regulation.tasks()[0]["status"]=="closed"


@pytest.mark.parametrize("misses",[5,7])
def test_unanswered_questions_do_not_inhibit_search_for_a_known_fact(misses):
    with AssociativeEngine() as engine:
        for person,city in (("ana","quito"),("luis","lima"),("eva","roma")):
            engine.teach(f"donde vive {person}",f"{person} vive en {city}")
        r = Regulator(engine,reflective=True,integrated=True)
        r.require_model()
        for i in range(misses):
            assert r.ask(f"¿dato ausente {i}?").state=="unknown"
        assert r.ask("¿donde vive ana?").state in ("observed","memory")


def test_restored_object_remains_revisable_after_episode_expiry(r):
    conditioned(r,24)
    s = dict(x=True,n=False,o=False)
    def current():
        return look(r,s,("a",))["integration"]["evidence"]["a"]["object"]
    ref = current()
    assert ref
    for i in range(it.MEMORY+1):
        do(r,{f"other{i}":True},"elsewhere",False)
    assert not r.engine.db.execute("SELECT 1 FROM m13_step WHERE action='a'").fetchone()
    assert current()==ref
    do(r,s,"a",False)
    assert current()!=ref


def test_equal_opposite_evidence_is_not_a_name_based_decision():
    rows = [(frozenset(dict(left=i%2==0,right=i%2!=0).items()),i%2==0,1) for i in range(16)]
    result = it.pertinent(dict(left=True,right=True),rows,it.Meter(it.WORK))
    assert set(result["ambiguous"])=={"left","right"}
    assert not result["path"] and result["progress"]==.5
