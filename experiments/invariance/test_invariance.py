"""Checks of the instrument. Only seed 100: the measured ones are blocked here."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("invariance_pilot",HERE/"pilot.py")
ip = sys.modules["invariance_pilot"] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ip)
SEED = ip.DEBUG
E,R,O,S = "contextual/explicita","contextual/referencia","contextual/opaca","estable/explicita"
SMALL = (("estable","explicita"),("contextual","explicita"),("contextual","referencia"),("contextual","opaca"))


@pytest.fixture(autouse=True)
def reserved(monkeypatch):
    """No test may touch the seeds of the measurement."""
    real = ip.scenario

    def guarded(seed, flow):
        assert seed==SEED
        return real(seed,flow)
    monkeypatch.setattr(ip,"scenario",guarded)


@pytest.fixture(scope="module")
def runs():
    return {flow:ip.simulate(SEED,flow) for flow in ("anterior","fuerza")}


def rows(n, *states):
    return [(frozenset(state.items()),ok) for state,ok in states for _ in range(n)]


def dump(db):
    return list(db.iterdump())


def test_a_weak_decisive_trait_beats_a_strong_irrelevant_one():
    """`usual` is present in 90 % of successes. `raro` appears little but decides."""
    past = rows(18,({"usual":True,"raro":False},1))+rows(2,({"usual":False,"raro":False},1))
    past += rows(5,({"usual":True,"raro":True},0))
    found = ip.pertinent({"usual":True,"raro":True},past,ip.Meter(ip.WORK),revise=False)
    assert found["path"]==[("raro","contradice")] and found["progress"]<.2
    found = ip.pertinent({"usual":True,"raro":False},past,ip.Meter(ip.WORK),revise=False)
    assert found["path"]==[("raro","apoya")] and found["progress"]>.9


def test_irrelevance_needs_no_rule_and_scarce_evidence_concludes_nothing():
    even = rows(5,({"a":True},1),({"a":True},0),({"a":False},1),({"a":False},0))
    assert ip.pertinent({"a":True},even,ip.Meter(ip.WORK),revise=False)["path"]==[]
    scarce = rows(1,({"a":True},1),({"a":False},0))
    assert ip.pertinent({"a":True},scarce,ip.Meter(ip.WORK),revise=False)["path"]==[]


def test_the_same_trait_matters_only_in_its_context():
    past = rows(8,({"c":True,"a":True},1),({"c":True,"a":False},0),({"c":False,"a":True},1),({"c":False,"a":False},1))
    ask = lambda **now: ip.pertinent(now,past,ip.Meter(ip.WORK),revise=False)["progress"]
    assert ask(c=True,a=False)<.2 and ask(c=False,a=False)>.8 and ask(c=True,a=True)>.8


def test_a_contradiction_is_found_as_recent_evidence_and_not_without_it():
    past = rows(10,({"a":True},1))+rows(10,({"a":True},0))
    assert ip.pertinent({"a":True},past,ip.Meter(ip.WORK))["path"]==[("reciente","contradice")]
    assert ip.pertinent({"a":True},past,ip.Meter(ip.WORK),revise=False)["path"]==[]


def test_strength_is_exactly_what_the_stable_regulation_predicts():
    form = ip.Form("explicita",SEED)
    stream,cases = ip.scenario(SEED,"anterior")
    for (x,_),case in list(zip(stream,cases))[:90]:
        now,meter,past = form.encode(x),ip.Meter(ip.WORK),form.evidence()
        mine = ip.strength(now,past,meter)["progress"]
        choice = form.memory.choose("query",now,("vale",))
        assert mine==choice["predictions"]["vale"]["progress"]
        # Only selecting among actions, which is not needed here, separates both charges.
        assert 0<choice["work"]-meter.used<=1+len(past)
        form.memory.learn(choice,case.vale,0)


def test_answers_probes_and_openings_leave_memory_untouched():
    form = ip.Form("referencia",SEED)
    stream,cases = ip.scenario(SEED,"fuerza")
    for (x,_),case in list(zip(stream,cases))[:70]:
        form.record(form.encode(x),case.vale)
    arm,before = ip.Arm("contextual",form),dump(form.engine.db)
    opened = 0
    for x,_ in stream[70:100]:
        opened += arm.answer(form.encode(x),form.evidence(),"pertinencia")["abre"]
    assert opened and dump(form.engine.db)==before
    x = stream[100][0]
    arm.last = arm.answer(form.encode(x),form.evidence(),"pertinencia")
    state = arm.cost.copy(),dict(arm.known),form.nodes,form.cost.copy()
    refs = dump(form.table.db)
    arm.probe(ip.flip(x,cases[100].decisivo[0]))
    assert dump(form.table.db)==refs
    assert state==(arm.cost,arm.known,form.nodes,form.cost) and dump(form.engine.db)==before


def test_opening_every_region_recovers_the_explicit_state_and_opaque_nothing():
    x = ip.scenario(SEED,"fuerza")[0][0][0]
    whole = ip.Form("explicita",SEED).encode(x)
    slots = [f"s{i}:" for i in range(ip.REGIONS)]
    folded,opaque = (ip.Form(k,SEED) for k in ("referencia","opaca"))
    assert ip.Arm("contextual",folded).view(folded.encode(x).items(),slots,{})==whole
    seen = opaque.encode(x)
    assert ip.Arm("contextual",opaque).view(seen.items(),slots,{})==seen
    # A folded state names no inner trait, and both kinds of reference cost the same.
    assert not (whole.keys()-x.exterior.keys()) & folded.encode(x).keys()
    assert folded.cost["construccion"]==opaque.cost["construccion"]==lp_built(x)


def lp_built(x):
    return ip.lp.Agent.built(x)


def test_arms_only_see_names_values_and_past_outcomes(runs):
    """Altering every outcome from t=200 on cannot change an earlier answer."""
    again = ip.simulate(SEED,"fuerza",SMALL,spoil=lambda c: c.vale if c.t<200 else not c.vale)
    plain = runs["fuerza"]["filas"]
    for arm,b in again["filas"].items():
        assert plain[arm][:201]==b[:201]
    assert any(plain[arm][201:]!=b[201:] for arm,b in again["filas"].items())
    world,(stream,cases) = {"decisivo","distractor","vale","tipo","contexto0","contexto1"},ip.scenario(SEED,"fuerza")
    assert all(world.isdisjoint(ip.Form(k,SEED).encode(stream[0][0])) for k in ip.FORMS)


def test_arms_do_not_influence_each_other(runs):
    alone = ip.simulate(SEED,"fuerza",(("contextual","referencia"),))
    assert alone["filas"][R]==runs["fuerza"]["filas"][R]


def test_the_exchange_keeps_names_and_swaps_roles():
    _,cases = ip.scenario(SEED,"fuerza")
    before,after = ({(c.tipo,c.decisivo,c.distractor) for c in part} for part in (cases[:128],cases[128:]))
    assert {(k,b,a) for k,a,b in before}==after and len(before)==2
    settled = [c for c in cases if ip.late(c)]
    usual = sum(c.usual for c in settled)/len(settled)
    critical = [c for c in settled if c.usual and not c.vale]
    assert usual>.8 and len(critical)>=20


def test_the_strict_change_shares_no_identifier():
    stream,cases = ip.scenario(SEED,"estricta")
    form = ip.Form("explicita",SEED)
    old,new = ({k for x,_ in part for k in form.encode(x)} for part in (stream[:128],stream[128:]))
    assert old.isdisjoint(new) and len(old)==len(new)==12
    naive = ip.scenario(SEED,"estricta_ingenua")
    assert naive[1]==cases[128:] and [x for x,_ in naive[0]]==[x for x,_ in stream[128:]]


def test_every_arm_stays_within_the_same_bounds(runs):
    for run in runs.values():
        assert len(run["casos"])==ip.USES<=256
        for name,answers in run["filas"].items():
            assert len(answers)==ip.USES and max(r["trabajo"] for r in answers)<=ip.WORK
            assert max(r["abre"] for r in answers)<=(ip.OPEN if name in (R,O) else 0)
            assert max(len(r["path"]) for r in answers)<=ip.DEPTH
        evidence = {m["evidencia"] for t in run["memoria"].values() for m in t.values()}
        assert max(evidence)<ip.USES*2


def test_balance_and_pairing_do_not_reward_constants_or_common_failure():
    assert ip.balanced([(True,True)]*9+[(False,False)])==.5
    case = ip.Case(70,True,True,"",False)
    fail = {f"contextual/{f}":[dict(vale=False)] for f in ip.FORMS}
    found = ip.compare([case],fail)
    assert found["acuerdo"]==1 and found["fallo_comun"]==1
    assert found["acierto_conjunto"] is None and found["conjunto_sin_opaca"] is None


def test_an_advantage_must_repeat_across_seeds():
    assert ip.advantage([.7]*8,[.5]*8,.1)["abre"]
    assert not ip.advantage([1.]*2+[.5]*6,[.5]*8,.1)["abre"]
    assert not ip.advantage([None]*8,[.5]*8,.1)["abre"]


def test_the_whole_report_builds_and_repeats_under_another_hash_seed():
    code = ("import importlib.util,json,sys;s=importlib.util.spec_from_file_location('p',sys.argv[1]);"
            "m=importlib.util.module_from_spec(s);sys.modules['p']=m;s.loader.exec_module(m);"
            "print(json.dumps(m.comparable(m.run((m.DEBUG,),1)),sort_keys=True))")
    jobs = [subprocess.Popen([sys.executable,"-c",code,str(HERE/"pilot.py")],stdout=subprocess.PIPE,text=True,
                             env={**os.environ,"PYTHONHASHSEED":value}) for value in ("1","2")]
    one,two = (job.communicate(timeout=170)[0] for job in jobs)
    assert one==two and all(job.returncode==0 for job in jobs)
    assert set(json.loads(one)["criterios"])=={"P_pertinencia","G_rasgos_comunes","I_invariancia",
                                               "T_estricta","A_adaptacion","C_coste","piezas_que_aportan"}


def test_check_never_writes(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(ip,"HERE",tmp_path)
    monkeypatch.setattr(ip,"run",lambda: dict(a=1,medidas=dict(s=2)))
    assert ip.main(["--check"])==1 and not list(tmp_path.iterdir())
    saved = tmp_path/"results.json"
    saved.write_text('{"a": 1, "medidas": {"s": 9}}',encoding="utf-8")
    assert ip.main(["--check"])==0 and "9" in saved.read_text(encoding="utf-8")
    saved.write_text('{"a": 3}',encoding="utf-8")
    assert ip.main(["--check"])==1 and saved.read_text(encoding="utf-8")=='{"a": 3}'
