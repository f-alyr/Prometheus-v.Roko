"""Checks of the instrument. Only seed 103: the measured ones are blocked here."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("consolidation_pilot",HERE/"pilot.py")
cp = sys.modules["consolidation_pilot"] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)
rc,SEED,H = cp.rc,cp.DEBUG,cp.HORIZON
LOCAL = "local/referencia"


@pytest.fixture(autouse=True)
def reserved(monkeypatch):
    """No test may touch the seeds of the measurement."""
    real = cp.scenario

    def guarded(seed, flow):
        assert seed==SEED
        return real(seed,flow)
    monkeypatch.setattr(cp,"scenario",guarded)


@pytest.fixture(scope="module")
def run():
    result = rc.simulate(SEED,"continuo",cp.ARMS)
    yield result
    rc.finish(result)


@pytest.fixture
def mind():
    m = cp.Local("local",rc.Log(cp.ip.Form("explicita",SEED)))
    yield m
    rc.finish(dict(mentes={"m":m},logs={"l":m.log}))


def locals_of(run):
    return {n:m for n,m in run["mentes"].items() if isinstance(m,cp.Local)}


def test_the_baselines_are_the_previous_arms(run):
    for name,pieces in (("vigilia","PLR"),("global","PLSR")):
        m = run["mentes"][name+"/referencia"]
        assert type(m) is rc.Before and m.pieces==pieces
    assert all(m.pieces=="PLR" for m in locals_of(run).values())


def test_the_long_worlds_do_what_they_say():
    for flow in cp.LONG:
        stream = cp.scenario(SEED,flow)
        tasks = [k for _,k in stream]
        assert [k.t for k in tasks]==list(range(cp.TASKS))
        odd = [k for k in tasks if "contradicha" in k.kinds]
        assert min(k.t for k in odd)>=cp.NOISY and 10<=len(odd)<=50
        fair = [k for k in tasks if k not in odd]
        rule = {(k.ops[0],k.ops[2]):k.fits for k in fair}
        assert all(rule[k.ops[0],k.ops[2]] is not k.fits for k in odd)
        again = [i for i,(x,_) in enumerate(stream) if any(x is y for y,_ in stream[:i])]
        start = cp.NOISY if flow=="redundante" else cp.PHASES[4]
        assert again and min(again)>=start
    names = lambda a,b: {k.ops[0] for k in [k for _,k in cp.scenario(SEED,"continuo")][a:b]}
    assert names(0,256)==names(384,448)!=names(256,384) and len(names(448,512))==2


def test_every_real_visit_credits_at_most_one_decision(run):
    for m in locals_of(run).values():
        ends = {}
        for d in m.choices:
            assert d["inicio"]>=ends.get(d["region"],0)
            ends[d["region"]] = d["inicio"]+H
            seen = len(m.visits[d["region"]])-d["inicio"]
            assert ("inmediato" in d)==(seen>=1) and ("futuro" in d)==(seen>=H)


def test_the_two_horizons_are_disjoint_and_the_intervention_is_charged_once(mind):
    region,learned = ("nombres","p"),[]
    real = mind.arm.control.learn
    mind.arm.control.learn = lambda c,p,k: (learned.append((c["id"],p,k)),real(c,p,k))
    signals = dict(sorpresa=False,duda=False,carga=False)
    mind.visits[region] = [(True,100)]*H
    mind.open[region] = dict(id=1,accion="consolidar",senales=signals,inicio=H,coste=700,
                             eleccion=mind.ask(signals,("consolidar",)))
    for _ in range(H):
        assert region in mind.open
        mind.visit(region,True,50,False,False)
    assert region not in mind.open
    # Immediate: 50 against 100. Future: 50+700/7 against 100.
    assert [(p,k) for _,p,k in learned]==[(True,50),(False,150)] and learned[0][0]!=learned[1][0]


def test_without_a_need_nothing_is_decided(mind):
    mind.visit(("nombres","p"),True,5,False,False)
    mind.close(True,5)
    assert not mind.choices and mind.cost["control"]==1


def test_dismissing_ignores_new_needs_and_deferring_keeps_them(mind):
    for name,kept in (("prescindir",False),("aplazar",True),("consolidar",True)):
        region = "nombres",name
        mind.visits[region] = [(True,1)]
        mind.open[region] = dict(id=1,accion=name,senales={},inicio=0,coste=0,eleccion=None)
        mind.visit(region,False,10,True,True)
        assert (region in mind.needs) is kept


def test_it_only_touches_its_region_and_what_its_episodes_talk_about(mind):
    for i in range(40):  # The rare case is only in the oldest episodes.
        rare = i<8
        mind.log.add(dict(raro=rare,ruido=i%2==0),("p","x" if rare else "q",rc.END))
    region,other = (rc.NAMES,"p"),(rc.NAMES,"q")
    make = lambda g,c,v: mind.shape(g,c,v,"provisional",mind.seen(mind.log.after[g]))
    exception,old,foreign = make(region,{"raro":True},"x"),make(region,{"ruido":True},"q"),make(other,{},rc.END)
    stored = list(mind.log.form.engine.db.iterdump())
    mind.dirty = {region,other}
    sizes = mind.consolidate(region,(dict(raro=False,ruido=False),"q"))
    assert sizes==[cp.NEAR] and mind.dirty=={other}
    assert exception in mind.active[region] and exception.status=="provisional"
    assert old not in mind.active[region] and old.status=="inactiva" and old in mind.index.values()
    assert mind.active[other]==[foreign]
    assert list(mind.log.form.engine.db.iterdump())==stored
    rows = dict(mind.arm.engine.db.execute("SELECT id,estado FROM p_objeto"))
    assert rows=={o.id:o.status for o in mind.index.values()}


def test_the_neighbourhood_grows_only_if_the_case_stays_unexplained(mind):
    for i in range(80):
        mind.log.add(dict(ruido=i%2==0),("p","q",rc.END))
    region = rc.NAMES,"p"
    assert mind.consolidate(region,(dict(ruido=True),"q"))==[16]
    assert mind.consolidate(region,(dict(ruido=True),"otra"))==[16,32,64]


def test_arms_only_use_the_past(run):
    """Altering every operation from t=150 on cannot change an earlier answer or decision."""
    swap = lambda k: k.ops if k.t<150 else (*k.ops[:2],k.ops[1],*k.ops[3:])
    again = rc.simulate(SEED,"continuo",(("local","referencia"),),spoil=swap)
    a,b = run["filas"][LOCAL],again["filas"][LOCAL]  # Also: the other arms had no influence.
    assert a[:150]==b[:150] and a[150]["dice"][:3]==b[150]["dice"][:3] and a[151:]!=b[151:]
    early = lambda r: [(d["region"],d["accion"],d["coste"]) for d in r["mentes"][LOCAL].choices if d["tarea"]<=150]
    assert early(run)==early(again)
    rc.finish(again)


def test_everything_is_charged_and_stays_on_disk(run):
    for name,m in locals_of(run).items():
        assert sum(d["coste"] for d in m.choices)==m.cost["sueno"]==run["coste"][name]["sueno"]
        parts = dict(run["coste"][name])
        assert parts.pop("total")==sum(parts.values()) and parts["control"]>0
        db = m.arm.engine.db
        rows = db.execute("SELECT accion,coste,inmediato,futuro FROM p_decision ORDER BY id").fetchall()
        assert rows==[(d["accion"],d["coste"],d.get("inmediato"),d.get("futuro")) for d in m.choices]
        assert dict(db.execute("SELECT id,estado FROM p_objeto"))=={o.id:o.status for o in m.index.values()}
        assert m.log.form.engine.db.execute("SELECT COUNT(*) FROM p_episodio").fetchone()[0]==cp.TASKS


def test_controls_do_not_learn_when(run):
    for name,m in locals_of(run).items():
        learned = m.arm.engine.db.execute("SELECT COUNT(*) FROM m10_episode").fetchone()[0]
        assert bool(learned)==(m.operator in ("local","global_regulada","global_foco"))
        if m.operator=="local_siempre":
            assert {d["accion"] for d in m.choices}=={"consolidar"}


def test_the_reading_is_positive_only_with_capacity_transfer_and_waking():
    block = lambda cost,**k: dict(dict.fromkeys(("tarea","inedita","variacion","excepcion","tras_cambio"),.9),
                                  inmediata=.8,coste=dict(total=cost),memoria=dict(bytes=1),
                                  intervencion=dict(consolidar_libre=1,proporcion=.5),**k)

    def judged(own, **changes):
        by = {f:{f"{a}/{r}":[block(own if a=="local" else 100) for _ in range(8)] for a,r in arms}
              for f,arms in cp.FLOWS.items()}
        for m in by["estricta_ingenua"][LOCAL]:
            m["inmediata"] = .6
        for m in by["continuo"][LOCAL]:
            m.update(changes)
        return cp.judge(by)
    assert judged(80)["lectura"]==dict(positivo=True,necesidad_aprendida=False)
    assert not judged(100)["lectura"]["positivo"]              # Same cost as waking.
    assert not judged(80,excepcion=.7)["lectura"]["positivo"]  # Cheaper, but it forgets.


def test_the_whole_report_builds_and_repeats_under_another_hash_seed():
    both = [subprocess.Popen([sys.executable,str(HERE/"pilot.py"),"--ensayo"],stdout=subprocess.PIPE,text=True,
                             env={**os.environ,"PYTHONHASHSEED":value}) for value in ("1","2")]  # Two workers each.
    one,two = (p.communicate(timeout=300)[0].splitlines() for p in both)
    assert [p.returncode for p in both]==[0,0]
    assert one[-1].startswith("medidas") and one[:-1]==two[:-1]
    assert len(one)==9+sum(map(len,cp.FLOWS.values()))+1


def test_check_never_writes(monkeypatch, tmp_path):
    monkeypatch.setattr(cp,"HERE",tmp_path)
    monkeypatch.setattr(cp,"run",lambda: dict(a=1,medidas=dict(s=2)))
    assert cp.main(["--check"])==1 and not list(tmp_path.iterdir())
    saved = tmp_path/"results.json"
    saved.write_text('{"a": 1, "medidas": {"s": 9}}',encoding="utf-8")
    assert cp.main(["--check"])==0 and "9" in saved.read_text(encoding="utf-8")
    saved.write_text('{"a": 3}',encoding="utf-8")
    assert cp.main(["--check"])==1 and saved.read_text(encoding="utf-8")=='{"a": 3}'


def test_single_outcome_per_prediction_and_cost(run):
    for name,m in locals_of(run).items():
        assert sum(map(len,m.visits.values()))<=sum(len(t.ops) for t in run["tareas"])
        assert m.horizons[cp.TASKS]==run["coste"][name]["total"]
        assert len(m.widths)==m.events["suenos"]
