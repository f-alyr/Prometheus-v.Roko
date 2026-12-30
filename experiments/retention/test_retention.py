"""Checks of the instrument. Only seed 101: the measured ones are blocked here."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("retention_pilot",HERE/"pilot.py")
rp = sys.modules["retention_pilot"] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rp)
ip,SEED = rp.ip,rp.DEBUG
R,E = "retencion/referencia","retencion/explicita"


@pytest.fixture(autouse=True)
def reserved(monkeypatch):
    """No test may touch the seeds of the measurement."""
    real = rp.scenario

    def guarded(seed, flow):
        assert seed==SEED
        return real(seed,flow)
    monkeypatch.setattr(rp,"scenario",guarded)


@pytest.fixture(scope="module")
def runs():
    return {flow:rp.simulate(SEED,flow) for flow in ("fuerza","retorno")}


def dump(db):
    return list(db.iterdump())


def arm(kind="explicita", operator="retencion"):
    return rp.Keep(operator,ip.Form(kind,SEED))


def rows(*groups):
    return [(json.dumps(state,sort_keys=True),int(ok),0) for n,state,ok in groups for _ in range(n)]


# `raro` is present in one use of eight and then decides. `ruido` never matters.
RARE = rows(*[(7,dict(raro=False,ruido=z),True) for z in (True,False)],
            *[(1,dict(raro=True,ruido=z),False) for z in (True,False)])*3
SEEN = json.dumps(dict(raro=True,ruido=True),sort_keys=True)


def test_previous_arms_give_exactly_the_previous_answers(runs):
    old = ip.simulate(SEED,"fuerza",tuple(a for a in rp.CONTROLS if a in ip.ARMS))
    for name,answers in old["filas"].items():
        mine = [{k:v for k,v in r.items() if k!="claves"} for r in runs["fuerza"]["filas"][name]]
        assert mine==answers
        assert {k:runs["fuerza"]["coste"][name][k] for k in old["coste"][name]}==old["coste"][name]


def test_without_learning_the_new_arm_is_the_base_without_arbiter():
    """Nothing inhibited or preserved: same answer, path, openings and work."""
    form = ip.Form("referencia",SEED)
    base,mine = ip.Arm("sin_arbitro",form),rp.Keep("retencion",form)
    stream,cases = rp.scenario(SEED,"fuerza")
    for (x,_),case in list(zip(stream,cases))[:90]:
        now,past = form.encode(x),form.evidence()
        a,b = base.answer(now,past,"pertinencia"),mine.answer(now,past)
        assert all(a[k]==b[k] for k in ("vale","path","abre"))
        form.record(now,case.vale)
    assert base.cost["logica"]==mine.cost["logica"]


def test_a_rare_decisive_signal_is_protected_by_memory_of_its_need():
    for operator,lost in (("retencion",False),("sin_proteccion",True)):
        a = arm(operator=operator)
        a.evidence,a.witness = RARE,{"raro":[(SEEN,False)]}
        a.sleep()
        assert ("raro" in a.out)==lost and "ruido" in a.out


def test_a_witness_that_no_longer_helps_does_not_protect():
    a = arm()
    a.evidence = rows(*[(6,dict(raro=x,ruido=z),True) for x in (True,False) for z in (True,False)])
    a.witness = {"raro":[(SEEN,False)]}
    a.sleep()
    assert "raro" in a.out and not a.witness["raro"]


def test_being_right_by_default_proves_no_need():
    for state,outcome,needed in ((SEEN,False,True),(SEEN.replace("true","false"),True,False)):
        a = arm()
        a.use(0,json.loads(state),RARE)
        assert ("raro" in dict(a.last["path"])) and a.last["vale"] is outcome
        a.learn(outcome)
        assert a.served["raro"]==1 and bool(a.witness.get("raro"))==needed


def test_inhibition_deletes_nothing_and_rehearsals_are_not_outcomes():
    form = ip.Form("referencia",SEED)
    a = rp.Keep("retencion",form)
    stream,cases = rp.scenario(SEED,"fuerza")
    for (x,_),case in list(zip(stream,cases))[:70]:
        form.record(form.encode(x),case.vale)
    now,a.evidence = form.encode(stream[0][0]),form.evidence()
    whole = a.view(now.items(),(),{},a.out)
    before,refs,own = dump(form.engine.db),dump(form.table.db),dump(a.engine.db)
    a.sleep()
    assert a.out and len(a.view(now.items(),(),{},a.out))<len(whole)
    assert dump(form.engine.db)==before and dump(form.table.db)==refs
    assert a.view(now.items(),(),{},set())==whole  # Everything is still there.
    regulation = lambda text: [row for row in text if "r_" not in row]
    assert regulation(dump(a.engine.db))==regulation(own)


def test_only_a_real_outcome_restores_what_was_inhibited():
    for outcome,back in ((False,True),(True,False)):
        a = arm()
        a.out,a.wrong = {"raro"},True
        a.use(0,json.loads(SEEN),RARE)
        assert a.last["enciende"]==["raro"] and a.last["antes"] and not a.last["vale"]
        assert "raro" in a.out  # Access was temporary.
        a.learn(outcome)
        assert ("raro" not in a.out)==back
        assert a.events["recuperacion_util"]==back and a.events["recuperacion_danina"]==(not back)
    fixed = arm(operator="sin_reactivacion")
    fixed.out,fixed.wrong = {"raro"},True
    assert fixed.answer(json.loads(SEEN),RARE)["vale"]


def test_a_preserved_relation_is_read_without_opening_the_reference():
    form = ip.Form("referencia",SEED)
    a = rp.Keep("retencion",form)
    x = rp.scenario(SEED,"fuerza")[0][0][0]
    now,whole = form.encode(x),ip.Form("explicita",SEED).encode(x)
    trait = x.regions[2][0][5]
    a.slot[trait] = "s2:"
    a.build([n for n in now if ":" in n])
    before = form.table.cost["expansion"]
    seen = a.view(now.items(),(),{},a.out)
    assert seen[trait]==whole[trait] and form.table.cost["expansion"]==before
    assert len(seen)==len(now)+1  # No other inner relation shows.


def test_arms_only_use_past_outcomes(runs):
    """Altering every outcome from t=150 on cannot change an earlier answer."""
    team = (("retencion","referencia"),("retencion","explicita"))
    again = rp.simulate(SEED,"retorno",team,spoil=lambda c: c.vale if c.t<150 else not c.vale)
    for name,b in again["filas"].items():
        a = runs["retorno"]["filas"][name]  # Also: the other arms had no influence.
        assert a[:151]==b[:151] and a[151:]!=b[151:]


def test_the_state_on_disk_is_the_state_in_use(runs, monkeypatch):
    kept = []

    class Spy(rp.Keep):
        def __init__(self, *args):
            super().__init__(*args)
            kept.append(self)
    monkeypatch.setattr(rp,"Keep",Spy)
    monkeypatch.setattr(rp.AssociativeEngine,"close",lambda self: None)
    rp.simulate(SEED,"retorno",(("retencion","referencia"),))
    a, = kept
    db = a.engine.db
    states = dict(db.execute("SELECT clave,estado FROM r_estado"))
    assert {k for k,v in states.items() if v in ("inhibida","comprimida")}==a.out
    assert db.execute("SELECT COUNT(*) FROM r_testigo WHERE activo=1").fetchone()[0]==sum(map(len,a.witness.values()))
    assert db.execute("SELECT COUNT(*) FROM r_nota").fetchone()[0]==sum(map(len,a.notes.values()))


def test_the_return_world_does_what_it_says():
    stream,cases = rp.scenario(SEED,"retorno")
    parts = [{c.decisivo for c in cases if rp.phase(c.t)==i} for i in range(3)]
    assert parts[0]==parts[2]!=parts[1] and all(len(p)==1 for p in parts)
    assert not any(c.vale for c in cases if c.rara) and .04<sum(c.rara for c in cases)/len(cases)<.22
    assert all(x.exterior[c.senal] is c.rara for (x,_),c in zip(stream,cases))
    assert sum(rp.settled(c.t) for c in cases)==3*rp.TAIL


def test_every_arm_stays_within_its_bounds(runs):
    for run in runs.values():
        for name,answers in run["filas"].items():
            assert len(answers)==rp.USES and max(r["trabajo"] for r in answers)<=rp.WORK
            assert max(r["abre"] for r in answers)<=ip.OPEN
        assert run["eventos"]["sin_sueno/referencia"].get("suenos",0)==0
        assert run["eventos"]["sueno_fijo/referencia"]["suenos"]==rp.USES//rp.FIXED
        assert all(m[a]["elementos_activos"]<=m[a]["elementos_guardados"]
                   for m in run["memoria"].values() for a in (E,"sin_abstraccion/referencia"))
        assert not run["eventos"]["sin_reactivacion/referencia"].get("encendidos",0)
        assert not run["eventos"]["sin_abstraccion/referencia"].get("conserva",0)


def test_not_being_worse_must_also_repeat():
    assert rp.keeps([.7]*8,[.72]*8,.03)["abre"] and not rp.keeps([.7]*8,[.8]*8,.03)["abre"]
    assert not rp.keeps([1.]*6+[.5]*2,[.8]*8,.03)["abre"] and not rp.keeps([None]*8,[.5]*8,.03)["abre"]


def test_the_whole_report_builds_and_repeats_under_another_hash_seed():
    one,two = (subprocess.run([sys.executable,str(HERE/"pilot.py"),"--ensayo"],stdout=subprocess.PIPE,
                              text=True,check=True,timeout=300,env={**os.environ,"PYTHONHASHSEED":value})
               .stdout.splitlines() for value in ("1","2"))
    assert one[-1].startswith("medidas") and one[:-1]==two[:-1]
    assert len(one)==10+sum(map(len,rp.FLOWS.values()))+3


def test_check_never_writes(monkeypatch, tmp_path):
    monkeypatch.setattr(rp,"HERE",tmp_path)
    monkeypatch.setattr(rp,"run",lambda: dict(a=1,medidas=dict(s=2)))
    assert rp.main(["--check"])==1 and not list(tmp_path.iterdir())
    saved = tmp_path/"results.json"
    saved.write_text('{"a": 1, "medidas": {"s": 9}}',encoding="utf-8")
    assert rp.main(["--check"])==0 and "9" in saved.read_text(encoding="utf-8")
    saved.write_text('{"a": 3}',encoding="utf-8")
    assert rp.main(["--check"])==1 and saved.read_text(encoding="utf-8")=='{"a": 3}'


def test_rare_subset_changes_the_answer_by_itself():
    world = rp.Return(SEED,"retorno")
    assert any(c.decisive_rare for c in world.cases)
    for (x,_),c in zip(world.stream,world.cases):
        i,j,polarity = world.roles[1 if rp.phase(c.t)==1 else 0]
        fits = bool(int(x.regions[i][j][6])) is polarity
        assert c.decisive_rare == (c.rara and fits)
        assert c.vale == (fits and not c.rara)
