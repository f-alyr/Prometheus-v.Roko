"""Checks of the instrument on a seed outside the measured ones, plus the saved report."""
from dataclasses import replace
import importlib.util
import json
from pathlib import Path
import sys

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("localized_pilot",HERE/"pilot.py")
lp = sys.modules["localized_pilot"] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lp)
SEED = 100


@pytest.fixture(scope="module")
def world():
    return lp.World(SEED)


@pytest.fixture(scope="module")
def runs():
    return {arm:lp.play((SEED,arm)) for arm in lp.ARMS}


def long_one(world, kind="local1"):
    return next(x for x,_ in world.stream if x.kind==kind and x.long)


def agent(engine, arm):
    return lp.Agent(arm,engine,SEED)


def test_the_previous_pilot_is_loaded_under_another_name():
    assert Path(lp.ref.__file__).parent.name=="referential" and lp.ref is not lp


def test_reading_reveals_only_the_opened_region_and_opaque_reveals_nothing(world):
    x = long_one(world)
    for arm in ("aprendida","opaca"):
        with lp.AssociativeEngine() as engine:
            a = agent(engine,arm)
            a.learns = False  # Force references, to test access alone.
            names = a.hold(x)["names"]
            before = a.content()
            seen = a.open(names[2])
            assert set(seen)==(set(world.traits[2]) if arm=="aprendida" else set())
            assert a.content()-before==(1+4)*5+16*13 and a.table.deepest==3<=lp.DEPTH


def test_construction_formula_matches_what_the_table_charged(world):
    for x in {id(x):x for x,_ in world.stream}.values():
        with lp.AssociativeEngine() as engine:
            assert agent(engine,"fija").hold(x)["spent"]==lp.Agent.built(x)


def test_exterior_names_no_detail(world):
    inner = {name for pair in world.traits for name in pair}
    assert all(inner.isdisjoint(x.exterior) for x,_ in world.stream)
    # The same exterior precedes both outcomes, so it cannot decide.
    seen = {}
    for x,_ in world.stream:
        if x.kind.startswith("local"):
            seen.setdefault(tuple(x.exterior.values()),set()).add(x.detail)
    assert {True,False} in seen.values()


def test_content_changes_the_learned_arm_and_never_the_opaque_one(monkeypatch):
    """Flip what is inside while the world keeps every outcome: opaque must not notice."""
    real = lp.World

    class Flipped(real):
        def __init__(self, seed):
            super().__init__(seed)
            done = {}
            for i,(x,last) in enumerate(self.stream):
                if id(x) not in done:
                    turn = len(done)%2==0
                    done[id(x)] = replace(x,regions=tuple(tuple(
                        (*leaf[:6],str(int(leaf[6]=="0")),*leaf[7:]) if turn else leaf
                        for leaf in region) for region in x.regions))
                self.stream[i] = done[id(x)],last

    plain = {a:lp.play((SEED,a))["filas"] for a in ("aprendida","opaca")}
    monkeypatch.setattr(lp,"World",Flipped)
    assert lp.play((SEED,"opaca"))["filas"]==plain["opaca"]
    assert lp.play((SEED,"aprendida"))["filas"]!=plain["aprendida"]


def test_every_arm_receives_the_same_bounded_stream(runs):
    keys = [[(r["clave"],r["vale"],r["nuevo"]) for r in run["filas"]] for run in runs.values()]
    assert all(k==keys[0] for k in keys) and len(keys[0])==lp.USES<=256
    assert all(run["profundidad"]<=lp.DEPTH for run in runs.values())
    assert all(len(r["abre"])==len(set(r["abre"]))<=lp.REGIONS for run in runs.values() for r in run["filas"])


def test_controls_do_what_they_say(runs):
    assert {r["forma"] for r in runs["explicita"]["filas"]}=={"explicita"}
    assert runs["generalizada"]["aperturas"]==0
    assert all(r["abre"]==list(range(len(r["abre"]))) for r in runs["fija"]["filas"])
    assert all(runs[a]["coste"]["regulacion"]==0 for a in ("explicita","generalizada","fija"))
    assert all(runs[a]["coste"]["regulacion"]>0 for a in ("aprendida","opaca"))


def test_an_advantage_needs_both_cost_and_precision():
    m = lambda p,c: dict(precision=p,coste=dict(total=c))
    assert lp.wins(m(.9,5),m(.9,6)) and lp.wins(m(.95,6),m(.9,6))
    assert not lp.wins(m(.95,7),m(.9,6)) and not lp.wins(m(.8,1),m(.9,6)) and not lp.wins(m(.9,6),m(.9,6))


def test_runs_are_deterministic(runs):
    again = lp.play((SEED,"aprendida"))
    assert all(again[k]==runs["aprendida"][k] for k in ("filas","coste","nodos"))


def test_saved_report_follows_its_own_gates():
    saved = json.loads((HERE/"results.json").read_text(encoding="utf-8"))
    assert saved["semillas"]==list(range(lp.SEEDS)) and saved["medidas"]["dentro_de_presupuesto"]
    gates = lp.judge(saved["por_semilla"],saved["media"])
    assert gates==saved["puertas"]
    assert saved["D"].startswith("no ejecutado")==(not all(g["abre"] for g in gates.values()))
