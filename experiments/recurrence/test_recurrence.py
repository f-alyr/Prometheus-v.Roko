"""Checks of the instrument. Only seed 102: the measured ones are blocked here."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("recurrence_pilot",HERE/"pilot.py")
rc = sys.modules["recurrence_pilot"] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)
rp,ip,SEED = rc.rp,rc.ip,rc.DEBUG
C,B = "completa/referencia","control/referencia"


@pytest.fixture(autouse=True)
def reserved(monkeypatch):
    """No test may touch the seeds of the measurement."""
    real = rc.scenario

    def guarded(seed, flow):
        assert seed==SEED
        return real(seed,flow)
    monkeypatch.setattr(rc,"scenario",guarded)


@pytest.fixture(scope="module")
def run():
    result = rc.simulate(SEED,"retorno")
    yield result
    rc.finish(result)


def mind(operator="completa"):
    return rc.Mind(operator,rc.Log(ip.Form("explicita",SEED)))


def live(m, scene, ops, n=1):
    """One whole task, as `simulate` does it."""
    for _ in range(n):
        m.doubt = False
        said = []
        for i,op in enumerate(ops):
            said.append(m.predict(scene,ops[:i]))
            m.observe(ops[:i],op,m.log.n+1)
        m.log.add(scene,ops)
    return said


def test_the_control_is_the_retention_arm_as_it_was(run):
    """Asked directly, the untouched arm answers the same as inside the new shell."""
    arm = run["mentes"][B].arm
    assert type(arm) is rp.Keep and arm.operator=="sin_sueno" and not arm.out
    m,plain = mind("control"),rp.Keep("sin_sueno",ip.Form("explicita",SEED))
    for x,task in rc.scenario(SEED,"familia")[:60]:
        scene = m.log.form.encode(x)
        for i,op in enumerate(task.ops):
            m.predict(scene,task.ops[:i])
            for turn in m.asked:
                for option,answer,_ in turn["questions"]:
                    state = rc.describe(rc.NAMES,scene,task.ops[:i])[0]
                    plain.wrong = m.arm.wrong
                    past = [(s,int(n==option),0) for s,n,_ in turn["rows"]]
                    mine = plain.use(0,state,past)
                    assert {k:v for k,v in mine.items() if k!="trabajo"}=={k:v for k,v in answer.items() if k!="trabajo"}
                    plain.learn(option==op)
            m.observe(task.ops[:i],op,m.log.n+1)
        m.log.add(scene,task.ops)


def test_nothing_names_what_the_evaluator_knows():
    """The arm receives one scene and operations with opaque names. No label of the step."""
    x,task = rc.scenario(SEED,"familia")[0]
    seen = json.dumps([ip.Form("explicita",SEED).encode(x),task.ops])
    assert not any(word in seen for word in ("comun","variacion","excepcion","fits","rare"))


def test_the_worlds_do_what_they_say():
    for flow in ("familia","retorno"):
        tasks = [k for _,k in rc.scenario(SEED,flow)]
        assert len(tasks)==rc.TASKS and all(len(k.ops)==len(k.kinds)==(5 if k.rare else 6) for k in tasks)
        assert len({k.ops[2] for k in tasks if k.fits} & {k.ops[2] for k in tasks if not k.fits})==0
    same,other,naive = ([k for _,k in rc.scenario(SEED,f)] for f in ("estricta","estricta_ajena","estricta_ingenua"))
    assert same[rc.HALF:]==other[rc.HALF:]==naive
    names = lambda tasks: {o for k in tasks for o in k.ops}-{rc.END}
    shape = lambda k: rc.describe(rc.ROLES,{},k.ops[:-1])
    assert not names(same[:rc.HALF]) & names(naive)
    first = lambda tasks: next(shape(k) for k in tasks if not k.rare)
    assert first(same)==first(naive)!=first(other)


def test_the_description_without_names_only_keeps_what_repeats():
    a,b = (rc.describe(rc.ROLES,{"rasgo":True},ops) for ops in (("p","q","p"),("x","y","x")))
    assert a==b==({"ante2=r1":True,"ante3=r0":True},"r0")
    # That there was nothing before is also visible: it tells a first `q` from a later one.
    assert rc.describe(rc.NAMES,{},("p","q"))[0]=={"ante2=p":True,"ante3=":True}
    assert rc.target(rc.ROLES,("p","q"),"p")=="r0" and rc.target(rc.ROLES,("p",),"z")==rc.NEW


def test_a_provisional_object_answers_awake_only_within_its_border():
    m = mind("provisional")
    ops = ("p","q",rc.END)
    # Two outcomes follow `p`, so there is something to ask.
    for _ in range(6):
        live(m,dict(luz=True,raro=False),ops)
        live(m,dict(luz=False,raro=False),("p","z",rc.END))
    m.predict(dict(luz=True,raro=False),("p",))
    o = m.asked[-1]["object"]
    assert o and o.value=="q" and o.status=="provisional" and o.conditions=={"luz":True}
    db = m.arm.engine.db
    assert db.execute("SELECT COUNT(*) FROM p_procedencia WHERE objeto=? AND acierto=1",(o.id,)).fetchone()[0]==o.hits
    m.predict(dict(luz=True,raro=True),("p",))
    assert m.asked[-1]["object"] is None  # Never seen with that: ask again.
    o.recent = [True,True,True,False]
    m.predict(dict(luz=True,raro=False),("p",))
    assert m.asked[-1]["object"] is None  # One contradiction reopens it.


def test_sleep_keeps_the_common_part_and_adds_only_the_difference():
    m = mind("sueno")
    for i in range(24):
        rare = i%6==5
        m.log.add(dict(raro=rare,ruido=i%2==0),("p","x" if rare else "q",rc.END))
    m.dirty = {(rc.NAMES,"p")}
    stored = list(m.log.form.engine.db.iterdump())
    regulation = lambda: m.arm.engine.db.execute("SELECT COUNT(*) FROM m10_episode").fetchone()
    before = regulation()
    m.sleep()
    found = {(json.dumps(o.conditions),o.value,o.status) for o in m.active[rc.NAMES,"p"]}
    assert found=={("{}","q","fijada"),('{"raro": true}',"x","fijada")}
    assert list(m.log.form.engine.db.iterdump())==stored and regulation()==before
    assert m.cost["sueno"] and not m.cost["registro"]


def test_latency_changes_access_and_disuse_changes_nothing():
    m,group = mind("latencia"),(rc.NAMES,"p")
    m.strength[group,"luz",True] = [3,0]
    for _ in range(4):
        m.log.add(dict(luz=True,ruido=True),("p",rc.END))
    kept = {k:list(v) for k,v in m.strength.items()}
    assert m.latent(group,dict(luz=True,ruido=True))=={"ruido"}
    assert not m.latent(group,dict(luz=True,ruido=False))  # An unusual value is always looked at.
    assert not m.latent(group,dict(luz=False,ruido=True))  # Nothing useful here: look at everything.
    assert m.strength==kept


def test_each_sleep_decision_gets_exactly_the_next_task(monkeypatch):
    m,seen = mind("sueno"),[]
    learn = m.arm.control.learn
    monkeypatch.setattr(m.arm.control,"learn",lambda c,p,k: (seen.append((c["id"],p,k)),learn(c,p,k)))
    outcomes = [True,False,False,True,True]
    m.doubt = False
    for right in outcomes:
        m.close(right,1)
    assert [p for _,p,_ in seen]==outcomes[1:] and len({i for i,_,_ in seen})==len(outcomes)-1
    assert m.pending  # The last one has no outcome yet, and gets none.


def test_arms_only_use_the_past(run):
    """Altering every operation from t=150 on cannot change an earlier answer."""
    swap = lambda k: k.ops if k.t<150 else (*k.ops[:2],k.ops[1],*k.ops[3:])
    again = rc.simulate(SEED,"retorno",(("completa","referencia"),),spoil=swap)
    a,b = run["filas"][C],again["filas"][C]  # Also: the other arms had no influence.
    assert a[:150]==b[:150] and a[150]["dice"][:3]==b[150]["dice"][:3] and a[151:]!=b[151:]
    rc.finish(again)


def test_everything_stays_on_disk_and_matches_what_is_used(run):
    for name,m in run["mentes"].items():
        assert m.log.form.engine.db.execute("SELECT COUNT(*) FROM p_episodio").fetchone()[0]==rc.TASKS
        if not m.pieces:
            continue
        db = m.arm.engine.db
        rows = {r[0]:r[1:] for r in db.execute("SELECT id,estado,aciertos,fallos,ultimos FROM p_objeto")}
        assert rows=={o.id:(o.status,o.hits,o.misses,json.dumps(o.recent)) for o in m.index.values()}
        assert sum(s!="inactiva" for s,*_ in rows.values())==sum(map(len,m.active.values()))
        assert db.execute("SELECT COUNT(*) FROM p_fuerza").fetchone()[0]==len(m.strength)
        assert not m.arm.out


def test_pieces_only_act_in_their_arms(run):
    for name,m in run["mentes"].items():
        for event,letters in (("suenos","SZ"),("por_forma","R"),("latentes","L"),("por_objeto","PSZ")):
            assert m.events[event]==0 or set(letters) & set(m.pieces)
        for part in ("sueno","control"):
            assert m.cost[part]==0 or set("SZ") & set(m.pieces)
        assert all(a["trabajo"]<=rc.WORK for t in m.asked for _,a,_ in t["questions"])


def test_the_whole_report_builds_and_repeats_under_another_hash_seed():
    one,two = (subprocess.run([sys.executable,str(HERE/"pilot.py"),"--ensayo"],stdout=subprocess.PIPE,text=True,
                              check=True,timeout=300,env={**os.environ,"PYTHONHASHSEED":value}).stdout.splitlines()
               for value in ("1","2"))
    assert one[-1].startswith("medidas") and one[:-1]==two[:-1]
    assert len(one)==10+sum(map(len,rc.FLOWS.values()))+1


def test_check_never_writes(monkeypatch, tmp_path):
    monkeypatch.setattr(rc,"HERE",tmp_path)
    monkeypatch.setattr(rc,"run",lambda: dict(a=1,medidas=dict(s=2)))
    assert rc.main(["--check"])==1 and not list(tmp_path.iterdir())
    saved = tmp_path/"results.json"
    saved.write_text('{"a": 1, "medidas": {"s": 9}}',encoding="utf-8")
    assert rc.main(["--check"])==0 and "9" in saved.read_text(encoding="utf-8")
    saved.write_text('{"a": 3}',encoding="utf-8")
    assert rc.main(["--check"])==1 and saved.read_text(encoding="utf-8")=='{"a": 3}'


def test_sleep_can_see_just_finished_task_once(monkeypatch):
    seen = []
    monkeypatch.setattr(rc.Mind,"sleep",lambda m: seen.append((m.tasks,m.log.n)))
    result = rc.simulate(SEED,"familia",(("sueno_siempre","referencia"),))
    rc.finish(result)
    assert seen==[(i,i) for i in range(1,rc.TASKS+1)]
