"""The instrument. Engines only live seed 108. Toy seeds check the world, without engines."""
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
TOYS = (1,2)


def load():
    name = "integration_pilot"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,HERE/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


pilot = load()
world,adapter = pilot.sibling("world"),pilot.sibling("adapter")


@pytest.fixture(scope="module")
def engines(tmp_path_factory):
    return pilot.prepare(tmp_path_factory.mktemp("motores"))


@pytest.fixture(scope="module")
def lives(engines):
    """The debug life of each engine, twice, at the same time."""
    jobs = [(c,pilot.DEBUG,engines[c]["ruta"]) for c in pilot.CONFIGS for _ in range(2)]

    def attempt(job):
        try:
            return pilot.launch(*job)
        except RuntimeError as error:
            if job[0]=="integrado" and "Pending" in str(error):
                return None
            raise
    with ThreadPoolExecutor(len(jobs)) as pool:
        found = list(pool.map(attempt,jobs))
    return dict(estable=found[:2],integrado=found[2:])


@pytest.fixture(params=pilot.CONFIGS)
def pair(request, lives):
    if None in lives[request.param]:
        pytest.skip("El motor integrado todavía no está en disco")
    return lives[request.param]


def solve(task, choose):
    while not task.result:
        task.act(choose(task))
    return task.result


def test_seeds_are_separate():
    assert not {pilot.DEBUG,*TOYS} & set(pilot.RESERVED)
    assert pilot.RESERVED==tuple(range(160,168)) and pilot.DEBUG==108


def test_importing_has_no_effects():
    code = ("import importlib.util,sys;s=importlib.util.spec_from_file_location('p',sys.argv[1]);"
            "m=importlib.util.module_from_spec(s);sys.modules['p']=m;s.loader.exec_module(m);"
            "m.sibling('world');m.sibling('adapter');"
            "print(sorted(n for n in sys.modules if n.startswith('micro_cognitive_engine')))")
    done = subprocess.run([sys.executable,"-B","-c",code,str(HERE/"pilot.py")],capture_output=True,text=True,check=True)
    assert done.stdout.strip()=="[]"


@pytest.mark.parametrize("seed",TOYS)
def test_every_autonomous_task_is_solvable_or_closable(seed):
    life = world.Life(seed)
    for phase in world.AUTONOMOUS:
        for task in life.tasks(phase):
            assert solve(task,lambda t: min(t.correct())) in (world.SUCCESS,world.CLOSED), phase


@pytest.mark.parametrize("seed",TOYS)
def test_views_fit_the_stable_limits_and_determine_the_step(seed):
    """Within one law, equal views never need different actions: no information is missing."""
    life,needed = world.Life(seed),{}
    for phase,kind,_ in world.LIFE:
        if kind=="D":
            continue
        for task in life.tasks(phase):
            while not task.result:
                view = task.view()
                flat = view.flat()
                assert len(flat)<=16 and len(view.actions)<=8 and len(view.regions)<=4
                assert all(type(v) is bool and len(n)<=64 for n,v in flat.items())
                key = phase.startswith("cambio"),json.dumps(flat,sort_keys=True),view.actions
                assert needed.setdefault(key,task.correct())==task.correct()
                task.act(getattr(task,"lesson",None) or min(task.correct()))


def test_views_do_not_leak_the_truth():
    life = world.Life(1)
    for phase in world.AUTONOMOUS:
        for task in life.tasks(phase):
            shown = json.dumps(pilot.shown(task.view())).lower()
            assert not any(w in shown for w in ("autonoma","cambio","retorno","seed","semilla","excepcion","bloqueo"))


def test_rejection_neither_advances_nor_reveals():
    task = next(iter(world.Life(1).tasks("autonoma_A")))
    before = task.view()
    wrong = next(a for a in before.actions if a not in task.correct())
    outcome = task.act(wrong)
    assert not outcome.accepted and not outcome.progress and outcome.successor==before
    assert not task.prefix and vars(outcome).keys()=={"accepted","progress","cost","successor"}


def test_attempts_are_bounded_and_vetoes_hold():
    life = world.Life(1)
    task = next(iter(life.tasks("autonoma_A")))
    assert solve(task,lambda t: next(a for a in t.actions if a not in t.correct()))==world.FAILURE
    assert task.tries==task.limit
    vetoed = next(t for t in life.tasks("autonoma_R") if t.veto)
    assert vetoed.veto[0] not in vetoed.view().actions
    with pytest.raises(ValueError):
        vetoed.act(vetoed.veto[0])


def test_lessons_never_show_a_whole_route():
    life = world.Life(1)
    lessons = list(life.tasks("ensena_R"))
    assert len(lessons)==14 and all(t.limit==1 for t in lessons)


def test_change_inverts_only_the_variation():
    domain = world.Life(1).domains["A"]
    one,other = domain.solve(True,False,False),domain.solve(False,False,False)
    assert [i for i,(a,b) in enumerate(zip(one,other)) if a!=b]==[2]


def test_regions_do_not_change_within_a_task():
    """`learn` admits no regions in the successor. This is why nothing is lost."""
    life = world.Life(1)
    for phase in world.AUTONOMOUS:
        for task in life.tasks(phase):
            regions = task.view().regions
            while not task.result:
                assert task.act(min(task.correct())).successor.regions==regions


def test_stable_is_exactly_main(engines):
    folder = Path(engines["estable"]["ruta"])/"micro_cognitive_engine"
    shown = subprocess.run(["git","show",f"{pilot.STABLE}:metacognition.py"],cwd=pilot.ROOT,
                           capture_output=True,check=True).stdout
    assert (folder/"metacognition.py").read_bytes().replace(b"\r\n",b"\n")==shown.replace(b"\r\n",b"\n")
    assert not (folder/"experiments").exists()


def test_a_life_is_reproducible_and_sound(pair):
    first,again = pair
    assert pilot.stable_part(first)==pilot.stable_part(again)
    summary = pilot.summarize(first,world.AUTONOMOUS)
    assert not any(summary["integridad"].values())
    assert summary["dialogo"] is not None and summary["ensenanza"]>0
    assert sum(summary["errores"].values())<=summary["decisiones"]


def test_every_phase_and_dialogue_ran(pair):
    life = pair[0]
    assert list(life["fases"])==[p for p,*_ in world.LIFE]
    for phase,kind,n in world.LIFE:
        assert kind=="D" or len(life["fases"][phase]["tareas"])==n
    assert life["trabajo"]["sueno"] and life["trabajo"]["consulta"]


def test_both_lives_get_the_same_world_and_give_the_same_report(lives):
    old,new = lives["estable"][0],lives["integrado"][0]
    if new is None:
        pytest.skip("El motor integrado todavía no está en disco")
    assert old["entradas"]==new["entradas"] and old["semilla"]==new["semilla"]==pilot.DEBUG
    assert old.keys()==new.keys() and old["trabajo"].keys()==new["trabajo"].keys()
    one,other = (pilot.summarize(x,world.AUTONOMOUS) for x in (old,new))
    assert one.keys()==other.keys() and one["presupuesto"].keys()==other["presupuesto"].keys()


def test_judge_is_neutral_between_equals(lives):
    summary = [pilot.summarize(l,world.AUTONOMOUS) for l in lives["estable"]]
    verdict = pilot.judge(dict(estable=summary,integrado=summary),adapter.CAPABILITIES,world.AUTONOMOUS)
    assert not verdict["M_mejora"]["cumple"] and verdict["C_conservacion"]["cumple"]
    assert verdict["K_coste"]["razon"]==1 and verdict["I_integridad"]["cumple"]
    assert "objetivos" in verdict["U_uso"]["sin_evaluar"]  # The stable engine never reads its goal.
    other = [dict(x,entradas=dict(x["entradas"],demostraciones="otras")) for x in summary]
    assert not pilot.judge(dict(estable=summary,integrado=other),adapter.CAPABILITIES,
                           world.AUTONOMOUS)["I_integridad"]["cumple"]


def test_deficits_are_told_apart(tmp_path):
    import sqlite3
    path = tmp_path/"e.sqlite"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE m10_episode(id INTEGER PRIMARY KEY)")
        db.execute("INSERT INTO m10_episode VALUES(7)")
    e = pilot.Evaluator(path)
    choice = lambda good,bad: ("b",dict(a=good,b=bad))
    assert e.deficit("k",{"a"},*choice(.9,.1))=="informacion.nunca"
    e.note("k","a",True,3)
    assert e.deficit("k",{"a"},*choice(.9,.1))=="informacion.olvidada"
    e.note("k","a",True,7)
    assert e.deficit("k",{"a"},*choice(.9,.1))=="operacion"
    assert e.deficit("k",{"a"},*choice(.1,.9))=="representacion"
    e.close()


def test_command_line_guards(tmp_path):
    """--check needs --reservas. Neither call reaches a seed."""
    for args in (["--ensayo","--check"],[]):
        done = subprocess.run([sys.executable,str(HERE/"pilot.py"),*args],capture_output=True)
        assert done.returncode==2


def test_results_are_never_overwritten(tmp_path, monkeypatch):
    def forbidden(*_):
        raise AssertionError("No debe ejecutar nada")
    monkeypatch.setattr(pilot,"run",forbidden)
    monkeypatch.setattr(pilot,"RESULTS",tmp_path/"results.json")
    monkeypatch.setattr(sys,"argv",["pilot.py","--reservas","--check"])
    with pytest.raises(SystemExit):
        pilot.main()
    (tmp_path/"results.json").write_text("{}")
    monkeypatch.setattr(sys,"argv",["pilot.py","--reservas"])
    with pytest.raises(SystemExit):
        pilot.main()
    assert (tmp_path/"results.json").read_text()=="{}"


# --- The controller and the contract, with a double instead of an engine. ---

class Double:
    """Answers as section 1 of INTEGRACION.md says, and records every call."""

    def __init__(self, abstain=False, price=0, intention=None, sources=()):
        self.calls,self.abstain,self.price,self.spent = [],abstain,price,0
        self.intention,self.sources = intention,sources

    def __getattr__(self, name):
        def call(*args, **options):
            self.calls.append((name,args,options))
            if name=="choose":
                self.spent += self.price
                action = args[2][0]
                coverage = dict.fromkeys(adapter.COVERAGE.values(),"consulted")
                return dict(action=action,predictions={a:dict(progress=.5) for a in args[2]},integration=dict(
                    abstain=self.abstain,coverage=dict(coverage,goal="used"),work=dict(total=5),
                    intention=self.intention,readings={a:dict(progress=.5,attention=[
                        dict(source=x,share=y) for x,y in self.sources]) for a in args[2]}))
            return 1
        return call

    total = lambda self: self.spent  # Also the ledger of the controller.

    def names(self):
        return [c[0] for c in self.calls]


def double(kind=adapter.Integrated, **options):
    agent = object.__new__(kind)
    agent.regulation = Double(**options)
    return agent


class Blind:
    """An evaluator without a database: it counts one episode per observation."""

    def __init__(self, agent):
        self.agent = agent

    def last_episode(self):
        return self.agent.regulation.names().count("learn")

    def note(self, *_):
        pass

    def deficit(self, *_):
        return "ninguno"


def perform(agent, task, taught=False):
    inputs = pilot.Inputs()
    row = pilot.perform(task,agent,agent.regulation,Blind(agent),adapter.CAPABILITIES,taught,inputs)
    return row,inputs.digest()


def first(phase="autonoma_A"):
    return next(iter(world.Life(1).tasks(phase)))


def rebuilt(signals, regions):
    return {**signals,**{f"{r}/{n}":v for r,inside in regions.items() for n,v in inside.items()}}


def test_both_engines_receive_the_same_content_and_no_duplicate():
    """The detail is explicit in one and only behind references in the other."""
    calls = {}
    for kind in (adapter.Stable,adapter.Integrated):
        agent,task = double(kind),first()
        agent.begin()
        choice = agent.decide(task.view())
        agent.observe(choice,task.act(choice["action"]))
        agent.finish(True)
        calls[kind] = {name:(args,options) for name,args,options in agent.regulation.calls}
    (one,_),(other,options) = (calls[k]["choose"] for k in (adapter.Stable,adapter.Integrated))
    regions = options["regions"]
    assert one[1]==rebuilt(other[1],regions) and one[2]==other[2]
    detail = {n for inside in regions.values() for n in inside}
    assert detail and not any(name in key for key in other[1] for name in detail)
    (_,*one),mine = calls[adapter.Stable]["learn"]
    (_,*other),its = calls[adapter.Integrated]["learn"]
    assert one==other and mine["successor"]==rebuilt(its["successor"],regions)
    assert set(its)=={"successor"}  # Without `local`: the stable engine has no equivalent.
    assert list(calls[adapter.Integrated])==["begin","choose","learn","finish"]


def test_nothing_reaches_the_engine_except_views_and_outcomes():
    """Neither the evaluator's truth nor the phase travels in any call."""
    for kind in (adapter.Stable,adapter.Integrated):
        for phase in world.AUTONOMOUS:
            agent = double(kind)
            perform(agent,first(phase))
            for name,args,options in agent.regulation.calls:
                assert set(options)<=dict(choose={"reflect","task","regions"},learn={"successor"}).get(name,set())
                assert phase not in json.dumps([args,options],default=str)


@pytest.mark.parametrize("kind",(adapter.Stable,adapter.Integrated))
def test_nothing_is_executed_beyond_the_budget(kind):
    agent,task = double(kind,price=pilot.LIMIT//2+1),first()
    row,_ = perform(agent,task)
    assert row["resultado"]=="presupuesto" and row["sin_ejecutar"]==1
    assert task.tries==1 and agent.regulation.names().count("learn")==1  # The second one was only paid.
    assert row["trabajo"]==2*(pilot.LIMIT//2+1) and row["exceso"]==2 and not row["credito_indebido"]
    assert ("discard" in agent.regulation.names())==(kind is adapter.Integrated)


@pytest.mark.parametrize("kind",(adapter.Stable,adapter.Integrated))
def test_spending_exactly_the_budget_still_acts(kind):
    agent,task = double(kind,price=pilot.LIMIT),first()
    row,_ = perform(agent,task)
    assert task.tries==1 and not row["exceso"] and "sin_ejecutar" not in row


def test_an_abstention_is_discarded_and_never_learned():
    agent,task = double(abstain=True),first()
    row,_ = perform(agent,task)
    assert row["resultado"]=="desistimiento" and not task.tries
    assert agent.regulation.names()==["begin","choose","discard","finish"]


def test_a_lesson_is_the_same_even_if_the_engine_would_abstain():
    given = []
    for agent in (double(adapter.Stable),double(abstain=True)):
        row,inputs = perform(agent,first("ensena_A"),taught=True)
        assert row["resultado"]==world.SUCCESS
        given.append(inputs)
    assert given[0]==given[1]


@pytest.mark.parametrize("intention,sources,level",(
    (None,(),"consulted"),(dict(status="refuted"),(("goal",.5),),"consulted"),
    (dict(status="held"),(("contrast",1),),"consulted"),(dict(status="held"),(("goal",0),),"consulted"),
    (dict(status="held"),(("goal",.4),("contrast",.6)),"used")))
def test_a_goal_counts_only_if_reviewed_and_weighed(intention, sources, level):
    agent = double(intention=intention,sources=sources)
    agent.begin()
    used = agent.uses(agent.decide(first().view()))
    assert used["objetivos"]==level
    assert set(used)==set(adapter.CAPABILITIES) and set(used.values())<=set(adapter.LEVELS)
