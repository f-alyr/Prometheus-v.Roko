"""Checks of the instrument. Only seed 106: the held-out ones are blocked here."""
import importlib.util
import inspect
import json
from pathlib import Path
import sqlite3
import sys

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("crystallization_pilot",HERE/"pilot.py")
cp = sys.modules["crystallization_pilot"] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)
pl,rc,sp,SEED = cp.pl,cp.rc,cp.sp,cp.DEBUG


@pytest.fixture(autouse=True)
def reserved(monkeypatch):
    """No test may touch the seeds of the measurement."""
    real = cp.World.__init__

    def guarded(self, seed, *rest):
        assert seed==SEED
        real(self,seed,*rest)
    monkeypatch.setattr(cp.World,"__init__",guarded)


def lives_of(world):
    return [(i+1,s,ops) for i,(s,ops) in enumerate(world.episodes)]


def asked(world, *moments):
    return [sp.Question(i,p.signals,world.n["S"],p.goal) for i,(_,_,when,p) in enumerate(world.examine("x")) if when in moments]


@pytest.fixture(scope="module")
def forged(tmp_path_factory):
    folder = tmp_path_factory.mktemp("forja")
    return cp.World(SEED,"adverso",0),cp.forge((SEED,"adverso",0,str(folder)))


@pytest.fixture(scope="module")
def chosen():
    world,shell = cp.World(SEED,"adverso",0),cp.born("control")
    yield world,cp.Selection(shell,lives_of(world)).run()
    cp.shut(shell)


def left_of(selection):
    return cp.keep(selection.lives,selection.gone,selection.cells)


def test_seeds_are_disjoint_from_every_previous_study():
    assert cp.SEEDS==tuple(range(140,148)) and SEED==106 and SEED not in cp.SEEDS
    assert not {*cp.SEEDS,SEED} & {*sp.SEEDS,sp.DEBUG,*pl.SEEDS,pl.DEBUG,*rc.SEEDS,rc.DEBUG}


def test_the_world_follows_its_laws_and_never_shows_the_synthesis():
    for relation in cp.RELATIONS:
        world = cp.World(SEED,relation,0)
        assert all(o[-1]==sp.ending(world,o[-3:-1],s) for s,o in world.episodes)
        assert not any(world.n["S"] in o and world.n["G"] in o for _,o in world.episodes)
        assert not any(world.n["Z"] in o for _,o in world.episodes)


def test_the_budget_exhausts_the_frontier():
    """What is measured is whether the content remains, not the order in which it is found."""
    for relation in cp.RELATIONS:
        world,shell = cp.World(SEED,relation,0),cp.born("control")
        motor = cp.remembering(shell,[*lives_of(world),*((900+i,s,o) for i,(s,o) in enumerate(world.aftermath("x")))])
        steps = motor.search(world.scene(0),world.n["S"],world.n["U"])
        assert steps[-1]["exp"]<=cp.MAIN and pl.cut(steps,cp.MAIN)["agotado"]==0
        extra = motor.search(world.scene(0),world.n["S"],world.n["V"])
        assert extra[-1]["acepta"]
        cp.shut(shell)


def test_every_question_has_the_answer_that_the_evaluator_says():
    world = cp.World(SEED,"neutro",0)
    known = {x for _,o in world.episodes for x in zip(o[:-1],o[1:-1])}|{(world.n["K"],world.n["Z"])}
    for kind,_,when,p in world.examine("x"):
        truth = world.changed() if when=="despues" else world
        valid = [r for r in sp.routes(known,world.n["S"],p.goal) if truth.execute(r,p)]
        assert bool(valid)==p.solvable, kind
        if kind in ("multiple","habitual"):
            assert len(valid)>1


def test_halving_keeps_exactly_what_is_needed():
    trial = cp.Selection.__new__(cp.Selection)
    trial.lives,trial.gone,trial.cells = [(i,{},("a","b",rc.END)) for i in range(16)],set(),set()
    trial.holds = lambda gone,cells,touched: not gone & {3,11}
    trial.release(list(range(16)),"gone")
    assert set(range(16))-trial.gone=={3,11}


def test_selection_only_receives_experiences():
    assert list(inspect.signature(cp.Selection).parameters)==["shell","lives"]
    for function in (cp.Selection,cp.rehearse,cp.remembering,cp.by_frequency,cp.by_chance,cp.by_quota):
        source = inspect.getsource(function)
        assert not any(word in source for word in ("world","laws","examine","solvable","source of"))


def test_nothing_rehearsed_is_lost_after_the_selection(chosen):
    world,selection = chosen
    motor = cp.remembering(selection.shell,left_of(selection))
    assert selection.targets and all(cp.rehearse(motor,e)[0] for e,_ in selection.targets)


def test_need_is_not_frequency(chosen):
    world,selection = chosen
    count = lambda lives,route: sum(cp.path_of(o)==tuple(world.n[k] for k in route.split()) for _,_,o in lives)
    left = left_of(selection)
    assert count(left,"S v V")==2==count(selection.lives,"S v V")          # Rare, and nothing replaces it.
    assert count(selection.lives,"S d1 d2")==8 and count(left,"S d1 d2")<=1  # Frequent, and redundant.


def test_controls_are_never_smaller_than_the_crystal(forged):
    _,made = forged
    size = {k:v["logicos"] for k,v in made["memorias"].items()}
    for name in ("B4","B7",*cp.RANDOM):
        assert size["B5"]<=size[name]<=size["B5"]*1.1
    assert size["mutilada"]<size["B5"]<size["B1"]


def test_physical_deletion_leaves_nothing_behind(forged):
    world,made = forged
    whole,small = (made["memorias"][k] for k in ("B1","B5"))
    assert made["hechos"]["integro"] and small["archivo_bytes"]<small["sin_compactar"]==whole["archivo_bytes"]
    db = sqlite3.connect(small["archivo"])
    rows = db.execute("SELECT senales,operaciones FROM p_episodio").fetchall()
    assert db.execute("PRAGMA freelist_count").fetchone()==(0,)
    assert [t for t, in db.execute("SELECT name FROM sqlite_master")]==["p_episodio"]
    db.close()
    raw,all_ = Path(small["archivo"]).read_bytes(),Path(whole["archivo"]).read_bytes()
    kept = {k for s,_ in rows for k in json.loads(s)}
    for name in set(world.signals)-kept:
        assert name.encode() not in raw and name.encode() in all_
    assert len(rows)==small["experiencias"]


def test_a_reloaded_copy_is_the_memory_under_temporary_exclusion(chosen,tmp_path):
    world,selection = chosen
    mind = cp.born("control")
    pl.acquire(mind,world.episodes)
    cp.archive(tmp_path/"a.sqlite",mind,"control")
    cp.carve(tmp_path/"a.sqlite",tmp_path/"b.sqlite",selection.gone,selection.cells)
    again,rows = cp.revive(tmp_path/"b.sqlite","control")
    assert cp.imprint(rows)==cp.imprint(left_of(selection))
    one,two = cp.remembering(selection.shell,left_of(selection)),pl.Motor(again)
    for q in asked(world,"antes"):
        assert cp.respond(one,"control",q)==cp.respond(two,"control",q)
    cp.shut(mind)
    cp.shut(again)


@pytest.mark.parametrize("operator",tuple(cp.WHOLE.values()))
def test_reloading_a_whole_memory_changes_no_answer(operator,tmp_path):
    world,mind = cp.World(SEED,"neutro",0),cp.born(operator)
    pl.acquire(mind,world.episodes)
    cp.archive(tmp_path/"a.sqlite",mind,operator)
    again,_ = cp.revive(tmp_path/"a.sqlite",operator)
    one,two = pl.Motor(mind),pl.Motor(again)
    for q in asked(world,"antes"):
        assert [r for r,_ in cp.respond(one,operator,q).values()]==[r for r,_ in cp.respond(two,operator,q).values()]
    cp.shut(mind)
    cp.shut(again)


def test_the_answering_process_receives_no_world():
    source = inspect.getsource(cp.consult)+inspect.getsource(cp.respond)+inspect.getsource(cp.revive)
    assert not any(word in source for word in ("World(","world.","laws","B1","B5","truth"))
    assert set(sp.Question.__dataclass_fields__)=={"id","signals","start","goal"}


def test_without_its_source_the_synthesis_is_not_invented(forged):
    world,made = forged
    info = made["memorias"]["mutilada"]
    found = cp.consult((info["archivo"],"control",asked(world,"antes"),world.aftermath("x"),asked(world,"despues")))
    rows,_ = cp.grade(world,world.examine("x"),info,found)
    assert found["igual"] and found["huella"]==info["huella"]
    assert all(r["abstiene"] for r in rows if r["tipo"]=="sintesis")


def test_the_reserved_seeds_need_an_explicit_order(monkeypatch):
    monkeypatch.setattr(cp,"run",lambda *a: pytest.fail("no debía ejecutarse"))
    assert cp.main([])==cp.main(["--check"])==cp.main(["--ensayo","--reservas"])==2
    if (HERE/"results.json").exists():
        assert cp.main(["--reservas"])==1
    else:
        assert cp.main(["--reservas","--check"])==1
