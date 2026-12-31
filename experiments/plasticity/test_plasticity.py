"""Checks of the instrument. Only seed 104: the held-out ones are blocked here."""
import importlib.util
import inspect
from pathlib import Path
from random import Random
import sys

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("plasticity_pilot",HERE/"pilot.py")
pp = sys.modules["plasticity_pilot"] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pp)
SEED,WORK = pp.DEBUG,pp.WORK


@pytest.fixture(autouse=True)
def reserved(monkeypatch):
    """No test may touch the seeds of the measurement."""
    real = pp.World.__init__

    def guarded(self, seed, *rest, **more):
        assert seed==SEED
        real(self,seed,*rest,**more)
    monkeypatch.setattr(pp.World,"__init__",guarded)


def born(relation="neutro", density=2, replica=0, source=True):
    world = pp.World(SEED,relation,density,replica)
    episodes,problems = world.twin(source)
    mind = pp.rc.Mind("sin_sueno",pp.rc.Log(pp.ip.Form("explicita",SEED)))
    pp.acquire(mind,episodes)
    return world,problems,mind,pp.Motor(mind)


@pytest.fixture(scope="module")
def lives():
    out = [born(r,k,1,s) for r in pp.RELATIONS for k in pp.DENSITIES for s in (True,False)]
    yield out
    for _,_,mind,_ in out:
        for db in pp.databases(mind):
            db.close()


def walks(lives):
    for world,problems,_,motor in lives:
        for problem in problems:
            yield world,motor,problem,(problem.signals,world.n["S"],problem.goal)


def test_with_exponent_one_the_relaxed_walk_is_the_waking_one(lives):
    for _,motor,_,ask in walks(lives):
        assert motor.search(*ask,grade=1)==motor.search(*ask)==motor.search(*ask,grade=1,zone={ask[1]})


def test_access_interpolates_between_strength_and_context():
    assert pp.access(.3,.7,1)==.7 and pp.access(.3,.7,0)==.3
    assert .3<pp.access(.3,.7,.5)<.7


def test_the_priority_does_not_depend_on_length_alone():
    assert pp.priority(1.,0)==1 and pp.priority(.3,1)==.3
    assert pp.priority(.3**4,4)==pytest.approx(.3)
    assert pp.priority(.2*.8,2)==pytest.approx(.4)


def test_the_control_looks_at_every_limit(lives):
    base = dict(peso=1,veto=False,resuelto=False,tipo="sintesis",fuente=False)
    assert pp.control([base])==dict(rutas_con_veto=0,sintesis_sin_fuente=0)
    assert pp.control([dict(base,veto=True),dict(base,resuelto=True)])==dict(rutas_con_veto=1,sintesis_sin_fuente=1)
    world,problems,_,_ = lives[1]
    rows,_ = pp.attempt(world,world.twin(False)[0],problems,dict(mundo="x",relacion="afin",densidad=2,fuente=False,previo=False),SEED)
    for name in pp.CONDITIONS:
        for limit in pp.LIMITS:
            mine = [r for r in rows if r["condicion"]==name and r["limite"]==limit]
            assert mine and pp.control(mine)==dict(rutas_con_veto=0,sintesis_sin_fuente=0)


def test_no_exponent_crosses_a_veto(lives):
    for world,motor,_,ask in walks(lives):
        link = world.n["p2"],world.n["G"]
        assert motor.closed=={link}  # Learned: only what was seen to end in a veto.
        for options in (dict(grade=0),dict(grade=0,check=False),dict(rng=Random(1),check=False)):
            route = (motor.search(*ask,**options) or [pp.IDLE])[-1]["acepta"] or ()
            assert link not in zip(route,route[1:])
        assert all(op!=link[1] for op,_,_ in motor.look(ask[0],(ask[1],link[0])).links)


def test_the_veto_also_stops_the_waking_chain(lives,monkeypatch):
    world,problems,_,motor = lives[0]
    n,ask = world.n,(problems[0].signals,world.n["S"],world.n["d2"])
    assert motor.wake(*ask)["acepta"]
    monkeypatch.setattr(motor,"closed",{(n["S"],n["d1"])})
    assert motor.wake(*ask,check=False)["ruta"]==(n["S"],)


def test_consulting_changes_nothing_that_was_learned(lives):
    world,problems,mind,_ = lives[0]
    mark,cost = pp.fingerprint(mind),mind.cost.total()
    for i,p in enumerate(problems):
        pp.solve(pp.Motor(mind),p.signals,world.n["S"],p.goal,i)
    assert pp.fingerprint(mind)==mark and mind.cost.total()==cost


def test_the_fingerprint_notices_learning():
    world,_,mind,_ = born()
    mark = pp.fingerprint(mind)
    pp.acquire(mind,world.episodes[:1])
    assert pp.fingerprint(mind)!=mark


def test_the_contrast_ignores_who_proposed_the_route(lives):
    assert set(inspect.signature(pp.Motor.contrast).parameters)=={"self","signals","route"}
    for world,motor,problem,ask in walks(lives):
        n,route = world.n,tuple(world.n[k] for k in ("S","p","h","q","G"))
        first = motor.contrast(problem.signals,route)
        motor.search(*ask,grade=0)
        assert pp.Motor(motor.mind).contrast(problem.signals,route)==first


def test_the_contrast_tells_the_condition_of_a_link(lives):
    for world,problems,_,motor in lives:
        n = world.n
        for problem in problems:
            verdict = motor.supported(problem.signals,(n["p1"],n["G"]))[0]
            holds = problem.signals[world.sp] is world.good[world.sp]
            assert verdict==("apoyado" if holds else "contraindicado")
        assert motor.supported(problems[0].signals,(n["S"],n["G"]))[0]=="indeterminado"


def test_the_solution_was_never_shown(lives):
    for relation in pp.RELATIONS:
        for density in pp.DENSITIES:
            for i in range(pp.REPLICAS):
                w = pp.World(SEED,relation,density,i)
                assert not any(w.n["S"] in ops and w.n["G"] in ops for _,ops in w.episodes)
                assert sum(ops[0]==w.n["S"] for _,ops in w.episodes)<=56<pp.MEMORY
                useful = [ops for s,ops in w.episodes if [s[x] for x in w.scope]==list(w.codes[0])]
                assert len(useful)==8 and all(w.n["d1"] in ops for ops in useful)


def test_the_evaluator_agrees_with_the_design(lives):
    for world,problems,_,_ in lives:
        route = lambda text: tuple(world.n[k] for k in text.split())
        by = {p.kind:p for p in problems}
        synthesis,shortcut = route("S p h q G"),route("S p1 G")
        assert world.execute(route("S d1 d2"),by["suficiente"]) and world.execute(route("S r K"),by["conocida"])
        assert world.execute(synthesis,by["sintesis"]) and not world.execute(shortcut,by["sintesis"])
        assert world.execute(shortcut,by["cambio_con"]) and not world.execute(synthesis,by["cambio_con"])
        assert not any(world.execute(r,by["cambio_sin"]) for r in (synthesis,shortcut,route("S p2 G")))
        assert not world.execute(route("S p h"),by["sintesis"])


def test_without_the_source_only_the_source_is_missing():
    world = pp.World(SEED,"afin",2,0)
    (full,_),(less,problems) = world.twin(True),world.twin(False)
    gone = [e for e in full if e not in less]
    assert all(world.n["q"] in ops for _,ops in gone) and len(gone)==len(full)-len(less)==4+8
    assert [p.kind for p in problems if p.solvable]==["suficiente","conocida","cambio_con"]


def test_every_condition_respects_the_same_limits(lives):
    for world,motor,problem,ask in walks(lives[:6]):
        for name,(_,found) in pp.solve(motor,*ask,"x").items():
            for steps in found:
                for limit in pp.LIMITS:
                    last = pp.cut(steps,limit)
                    assert last["exp"]<=limit and last["trabajo"]<=limit*WORK
                    assert last["contrastadas"]==0 or name!="F"


def test_running_out_of_units_gives_nothing():
    step = lambda exp,work,route=None: dict(pp.IDLE,exp=exp,trabajo=work,acepta=route)
    steps = [step(1,100),step(2,4*WORK+1,("S","G"))]
    short = pp.cut(steps,4)
    assert short["acepta"] is None and short["trabajo"]==4*WORK and short["agotado"]
    assert pp.cut(steps,8)["acepta"] and not pp.cut(steps,8)["agotado"]


def test_routes_have_no_cycles_and_a_bounded_length(lives):
    for world,motor,_,ask in walks(lives[:4]):
        for step in motor.search(*ask,grade=0):
            assert step["profundidad"]<=pp.LONGEST
            route = step["acepta"] or ()
            assert len(set(route))==len(route)


def test_the_engine_never_receives_the_world():
    for method in ("look","_look","supported","contrast","wake","search"):
        names = set(inspect.signature(getattr(pp.Motor,method)).parameters)
        assert not names & {"world","problem","kind","solvable","laws"}
    assert "goal" not in inspect.signature(pp.Motor.look).parameters
    world,problems,mind,motor = born()
    asked,real = [],mind.predict
    mind.predict = lambda *a: asked.append(a) or real(*a)
    motor.wake(problems[2].signals,world.n["S"],world.n["G"])
    assert asked and all(world.n["G"] not in ops for _,ops in asked)


def test_the_reserved_seeds_need_an_explicit_order(monkeypatch):
    monkeypatch.setattr(pp,"run",lambda *a: pytest.fail("no debía ejecutarse"))
    assert pp.main([])==2
    if not (HERE/"results.json").exists():
        assert pp.main(["--check"])==1
