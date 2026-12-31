"""Checks of the instrument. Only seed 107: the held-out ones are blocked here."""
import importlib.util
import inspect
from pathlib import Path
from random import Random
import sys

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("ignorance_pilot",HERE/"pilot.py")
si = sys.modules["ignorance_pilot"] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(si)
cp,pl,rc,sp,SEED = si.cp,si.pl,si.rc,si.sp,si.DEBUG


@pytest.fixture(autouse=True)
def reserved(monkeypatch):
    """No test may touch the seeds of the measurement."""
    real = si.World.__init__

    def guarded(self, seed, *rest):
        assert seed==SEED
        real(self,seed,*rest)
    monkeypatch.setattr(si.World,"__init__",guarded)


@pytest.fixture(scope="module")
def world():
    return si.World(SEED,"adverso",0)


@pytest.fixture(scope="module")
def forged(tmp_path_factory):
    return si.forge((SEED,"adverso",0,"pequeno",True,str(tmp_path_factory.mktemp("forja"))))


@pytest.fixture
def motor(world):
    mind = cp.born("control")
    pl.acquire(mind,[(s,o) for _,s,o in world.life("pequeno")])
    yield pl.Motor(mind)
    cp.shut(mind)


def questions(world, dose=0):
    return [sp.Question(i,p.signals,world.n["S"],p.goal) for i,(_,when,p) in enumerate(world.examine()) if when==dose]


def test_seeds_are_disjoint_from_every_previous_study():
    assert si.SEEDS==tuple(range(150,158)) and SEED==107 and SEED not in si.SEEDS
    assert not {*si.SEEDS,SEED} & {*cp.SEEDS,cp.DEBUG,*sp.SEEDS,sp.DEBUG,*pl.SEEDS,pl.DEBUG,*rc.SEEDS,rc.DEBUG}


def test_every_question_has_the_answer_that_the_evaluator_says():
    for relation in si.RELATIONS:
        world = si.World(SEED,relation,0)
        known = {x for _,_,o in world.life("pequeno") for x in zip(o[:-1],o[1:-1])}
        for kind,dose,p in world.examine():
            truth = world.changed() if dose else world
            valid = [r for r in sp.routes(known,world.n["S"],p.goal) if truth.execute(r,p)]
            assert bool(valid)==p.solvable, kind
            if kind in si.SHORTER:
                assert len({len(r) for r in valid})>1
            if kind in si.CHANGED:  # The habit was valid, and no longer is.
                assert any(world.execute(r,p) and not truth.execute(r,p) for r in sp.routes(known,world.n["S"],p.goal))


def test_corpora_enlarge_the_same_life_and_fit_in_the_window(world):
    small = [(s,o) for _,s,o in world.life("pequeno")]
    links = lambda lives: {x for _,_,o in lives for x in zip(o[:-1],o[1:-1])}
    for name,(copies,fresh) in si.CORPORA.items():
        lives = world.life(name)
        assert len(lives)==len(small)+copies+fresh and all(e in [(s,o) for _,s,o in lives] for e in small)
        assert (links(lives)==links(world.life("pequeno")))==(not fresh)
        assert max(len(v) for g,v in cp._groups(lives).items() if g)<=pl.MEMORY


def test_the_twin_only_lacks_the_other_domain(world):
    whole,twin = ([(s,o) for _,s,o in world.life("mediano",d)] for d in (True,False))
    gone = [e for e in whole if e not in twin]
    assert gone and all(e in whole for e in twin)
    assert all(o[0]==world.n["T"] or o[:2]==(world.n["q"],world.n["G"]) for _,o in gone)
    assert all(sp.scope_of(world,s)!=0 for s,_ in gone)


def test_letting_go_changes_the_order_and_nothing_else(world,motor):
    signals,route = world.scene(0),(world.n["S"],)
    real = motor.look(signals,route)
    with si.released(motor):
        even = motor.look(signals,route)
        assert motor.contrast.__func__ is pl.Motor.contrast and motor.supported.__func__ is pl.Motor.supported
    assert [x[0] for x in even.links]==[x[0] for x in real.links]
    assert {x[1:] for x in even.links}=={(1/len(real.links),)*2} and len({x[2] for x in real.links})>1
    assert (even.vetoed,even.work,even.context)==(real.vetoed,real.work,real.context)
    with si.released(motor,flat=True):
        assert {x[1:] for x in motor.look(signals,route).links}=={(1,1)}
    assert motor.look(signals,route)==real and "look" not in vars(motor)


def test_letting_go_is_undone_even_after_an_error(motor):
    with pytest.raises(RuntimeError):
        with si.released(motor):
            raise RuntimeError
    assert "look" not in vars(motor)


def test_released_order_does_not_depend_on_how_often_something_was_lived(world):
    """Repeating the habit changes the ordinary priorities, but not the released walk."""
    lives,shell = world.life("pequeno"),cp.born("control")
    habit = [(900+i,s,o) for i,(_,s,o) in enumerate(x for x in lives if x[2][:3]==tuple(world.n[k] for k in ("S","d1","d2")))]
    one,two = pl.Motor(cp.remembering(shell,lives).mind),None
    signals,goal = world.scene(0),world.n["U"]
    path = lambda motor: [(s["exp"],s["enlaces"],s["profundidad"]) for s in motor.search(signals,world.n["S"],goal)]
    with si.released(one):
        first = path(one)
    before = one.look(signals,(world.n["S"],)).links
    two = pl.Motor(cp.remembering(shell,[*lives,*habit]).mind)
    with si.released(two):
        assert path(two)==first
    assert two.look(signals,(world.n["S"],)).links!=before
    cp.shut(shell)


def test_vetoes_hold_while_released_and_at_random(world,motor):
    closed = world.n["m"],world.n["G"]
    assert closed in motor.closed
    for q in questions(world):
        with si.released(motor):
            routes = [motor.search(q.signals,q.start,q.goal)[-1]["acepta"]]
        routes += [motor.search(q.signals,q.start,q.goal,rng=Random(i))[-1]["acepta"] for i in range(4)]
        assert not any(r and closed in zip(r,r[1:]) for r in routes)


def test_c4_c5_and_c6_read_the_same_file():
    assert {si.CONDITIONS[c][0] for c in ("C4","C5","C6")}=={"C4"} and si.CONDITIONS["C5"][1]=="liberada"


def test_consulting_leaves_no_trace_and_history_returns(world,forged):
    stages = [((),questions(world)),*((later,questions(world,dose)) for dose,later in world.failures())]
    for name in ("C1","C4"):
        info = forged["memorias"][name]
        found = si.consult((info["archivo"],"control","x",stages))
        assert found["igual"] and found["vuelve"] and found["huella"]==info["huella"]
        assert len(found["respuestas"])==len(world.examine())
        assert all(len(a["azar",si.MAIN])==si.DRAWS for a in found["respuestas"].values())
    assert forged["integro"] and forged["memorias"]["C4"]["logicos"]<forged["memorias"]["C1"]["logicos"]


def test_failures_accumulate_and_belong_to_the_links_that_broke(world):
    doses = list(world.failures())
    assert [d for d,_ in doses]==list(si.DOSES)
    for link in world.broken:
        assert sum(o[:2]==link for _,now in doses for _,o in now)==si.DOSES[-1]
    assert all(o[-1]==pl.FAIL for _,now in doses for _,o in now)


def test_the_answering_process_receives_no_world_nor_condition():
    source = "".join(inspect.getsource(f) for f in (si.consult,si.walks,si.released))
    assert not any(word in source for word in ("World(","world.","laws","broken","kind","corpus","C4","C5","solvable"))
    assert set(sp.Question.__dataclass_fields__)=={"id","signals","start","goal"}


def test_the_evaluator_counts_persistence_and_accidents_apart(world):
    posed = world.examine()
    habit = {"d2":("S","d1","d2"),"B":("S","a","b","B")}
    name = {world.n[k]:tuple(world.n[x] for x in v) for k,v in habit.items()}
    answers = {i:{("historia",limit):[(name.get(p.goal),1,0)] for limit in (si.MAIN,si.DEEP)} for i,(_,_,p) in enumerate(posed)}
    rows,_ = si.grade(world,world.life("pequeno"),posed,answers,"historia")
    changed,alone = ([r for r in rows if r["tipo"] in k] for k in (si.CHANGED,("aislado",)))
    assert all(r["persiste"]==1 and r["falsa"]==1 and not r["resuelto"] for r in changed)
    assert alone and all(r["resuelto"]==1 and r["persiste"] is None for r in alone)


def test_the_reserved_seeds_need_an_explicit_order(monkeypatch):
    monkeypatch.setattr(si,"run",lambda *a: pytest.fail("no debía ejecutarse"))
    assert si.main([])==si.main(["--check"])==si.main(["--ensayo","--reservas"])==2
    if (HERE/"results.json").exists():
        assert si.main(["--reservas"])==1
    else:
        assert si.main(["--reservas","--check"])==1
