"""Checks of the instrument on a seed outside the measured ones, plus the saved report."""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import pilot

SEED = 100


@pytest.fixture(scope="module")
def fam():
    return {n:pilot.Family(SEED,n,*spec) for level in (1,2,3,4) for n,spec in pilot.POOL[level].items()}


@pytest.fixture(scope="module")
def report():
    return pilot.run((SEED,))


def test_reference_recovers_what_the_world_executed_and_atoms_cannot(fam):
    p,truth = fam["rep"].paths,fam["rep"].truth
    arm = pilot.Arm("referencia",SEED)
    assert arm.open(arm.name(p["t"]))==truth["t"]!=truth["otra"]
    assert arm.name(p["t"])!=arm.name(p["otra"])
    atoms = pilot.Arm("atomos",SEED)
    assert atoms.open(atoms.name(p["t"])) is None


def test_expansion_is_bounded(fam):
    arm = pilot.Arm("referencia",SEED)
    name = arm.name(fam["rep"].paths["t"])
    for _ in range(pilot.DEPTH-1):
        name = arm.refer([name])
    assert arm.open(name)==fam["rep"].truth["t"] and arm.deepest==pilot.DEPTH
    with pytest.raises(RecursionError):
        arm.open(arm.refer([name]))


def test_false_conclusion_shares_its_premises_with_the_true_one(fam):
    """The equality is contingent: the same premises hold where the conclusion fails."""
    for name,true in (("held",True),("falsa",False)):
        p = fam[name].paths
        assert all(pilot.RELATIONS[r](a,b) for a,r,b in pilot.premises(p))
        assert pilot.RELATIONS["coini"](p["t"],p["v"]) is true


def test_a_failed_gate_stops_the_progression(monkeypatch):
    real = pilot.gate
    monkeypatch.setattr(pilot,"gate",lambda level,*rest: (level<2,real(level,*rest)[1]))
    report = pilot.run((SEED,))
    assert report["detenido_en"]==2
    assert {report["niveles"][k] for k in "3457"}=={"no ejecutado"}


def test_gate_rejects_one_wrong_seed():
    good = dict(pilot.GATES[3])
    assert pilot.gate(3,[good])[0]
    assert not pilot.gate(3,[good,dict(good,sin_premisa=pilot.OK)])[0]


def test_symmetric_association_fails_where_the_rule_abstains(report):
    rival,engine = (report["niveles"]["4"][k] for k in ("rival_asociacion","referencia"))
    for cell in ("imp_conversa","imp_contraejemplo","equ_contraejemplo"):
        assert (rival[cell],engine[cell])==({pilot.FALSE:1},{pilot.NONE:1})


def test_runs_are_deterministic_and_bounded(report):
    assert pilot.comparable(pilot.run((SEED,)))==pilot.comparable(report)
    assert all(x["consultas_por_semilla"]<=pilot.QUERIES and x["profundidad"]<=pilot.DEPTH
               for x in report["coste_total"].values())


def test_saved_report_follows_its_own_gates():
    saved = json.loads((Path(pilot.__file__).parent/"results.json").read_text(encoding="utf-8"))
    assert saved["semillas"]==list(range(pilot.SEEDS))
    opened = [int(k) for k,g in saved["puertas"].items() if g["abre"]]
    stop = saved["detenido_en"]
    assert all(k<stop for k in opened) if stop else len(opened)==len(pilot.LEVELS)
    assert all((saved["niveles"][str(k)]=="no ejecutado")==(bool(stop) and k>stop) for k in (*pilot.LEVELS,7))
