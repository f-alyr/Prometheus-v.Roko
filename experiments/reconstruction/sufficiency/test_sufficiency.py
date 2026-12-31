"""Checks of the instrument. Only seed 105: the held-out ones are blocked here."""
import importlib.util
import inspect
import json
from pathlib import Path
import sys

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("sufficiency_pilot",HERE/"pilot.py")
sp = sys.modules["sufficiency_pilot"] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sp)
pl,SEED = sp.pl,sp.DEBUG


@pytest.fixture(autouse=True)
def reserved(monkeypatch):
    """No test may touch the seeds of the measurement."""
    real = pl.World.__init__

    def guarded(self, seed, *rest, **more):
        assert seed==SEED
        real(self,seed,*rest,**more)
    monkeypatch.setattr(pl.World,"__init__",guarded)


def born(relation="neutro", replica=0):
    return pl.World(SEED,relation,sp.DENSITY,replica)


def lives(world, name, tag="x"):
    return sp.corpus(world,*sp.CORPORA[name],tag)


def added(world, name):
    """Episodes of a corpus that are not in the base."""
    rest = [json.dumps(e) for e in world.episodes]
    out = []
    for e in lives(world,name)[0]:
        key = json.dumps((e[0],e[1]))
        rest.remove(key) if key in rest else out.append(e)
    return out


def learned(told):
    mind = pl.rc.Mind("sin_sueno",pl.rc.Log(pl.ip.Form("explicita",SEED)))
    pl.acquire(mind,told)
    return mind,pl.Motor(mind)


def test_seeds_are_disjoint_from_every_previous_study():
    assert sp.SEEDS==tuple(range(130,138)) and SEED==105 and SEED not in sp.SEEDS
    assert not set(sp.SEEDS) & {*pl.SEEDS,pl.DEBUG,*pl.rc.SEEDS,pl.rc.DEBUG}


def test_smaller_corpora_are_contained_in_larger_ones_in_the_same_order():
    world = born()
    for kind in ("repetida","relevante"):
        small,large = (iter([json.dumps(e) for e in lives(world,f"{kind}_{n}")[0]]) for n in (sp.FEW,sp.MANY))
        assert all(e in large for e in small)


def test_the_table_crosses_quantity_and_richness():
    world,about = born(),{}
    for cell,name in sp.TABLE.items():
        about[cell] = sp.describe(world,lives(world,name)[0])
    assert about["A1"]["episodios"]==about["A3"]["episodios"]<about["A2"]["episodios"]==about["A4"]["episodios"]
    assert about["A1"]["cobertura"]==about["A2"]["cobertura"]==0 and about["A3"]["cobertura"]==about["A4"]["cobertura"]==1
    assert about["A1"]["distintos"]==about["A2"]["distintos"]<about["A3"]["distintos"]<about["A4"]["distintos"]
    assert {a["contenido"] for a in about.values()}=={1}


def test_each_control_changes_only_what_it_says():
    world = born()
    scope = lambda name: {sp.scope_of(world,s)==0 for s,_ in added(world,name)}
    links = lambda name: sorted(o[:-1] for _,o in added(world,name))
    many = sp.MANY
    assert added(world,"repetida_40") and all(e in world.episodes for e in added(world,"repetida_40"))
    assert scope("relevante_40")==scope("condicionada_40")==scope("ambigua_40")=={True}
    assert scope("ajena_40")==scope("irrelevante_40")=={False}
    assert links("ajena_40")==links("relevante_40")==links("condicionada_40")==links("reiterada_40")
    assert len({json.dumps(e) for e in added(world,"reiterada_40")})==len(sp.USEFUL)
    assert len(added(world,"relevante_40"))==many
    useful = {tuple(world.n[k] for k in r.split())[:2] for r in sp.USEFUL}
    assert not useful & {o[:2] for _,o in added(world,"irrelevante_40")}


def test_every_kind_adds_the_same_volume_at_the_decision():
    world = born()
    starts = {name:sum(o[0]==world.n["S"] for _,o in added(world,name)) for name,(_,n) in sp.CORPORA.items() if n==sp.MANY}
    assert set(starts.values())=={sp.MANY*3//5}


def test_no_episode_shows_the_synthesis():
    for relation in sp.RELATIONS:
        world = born(relation)
        for name in sp.CORPORA:
            assert not any(world.n["S"] in o and world.n["G"] in o for _,o in lives(world,name)[0])


def test_every_outcome_follows_the_laws():
    world = born()
    for name in sp.CORPORA:
        assert all(o[-1]==sp.ending(world,o[-3:-1],s) for s,o in lives(world,name)[0])


def test_parity_keeps_the_scope_and_hides_it_from_every_single_signal():
    world,(one,two) = born(),born().scope
    real,told = lives(world,"paridad_40")
    assert [o for _,o in real]==[o for _,o in told]
    assert all((t[one]^t[two])==(sp.scope_of(world,s)==0) for (s,_),(t,_) in zip(real,told))
    assert all(s[k]==t[k] for (s,_),(t,_) in zip(real,told) for k in s if k not in world.scope)
    assert all(one not in t and two not in t for t,_ in lives(world,"ausente_40")[1])
    assert real==lives(world,"relevante_40")[0]==lives(world,"ausente_40")[0]


def test_the_frontier_is_the_same_whatever_was_learned():
    world,seen = born(),set()
    signals = world.problems[0].signals
    for name in sp.SAME:
        mind,motor = learned(lives(world,name)[1])
        asked = sp.encode(world,signals,sp.CORPORA[name][0],sp.Random(1))
        seen.add(json.dumps([sorted(motor.closed),{n:sorted(op for op,_,_ in motor.look(asked,(n,)).links)
                                                   for n in sorted(world.n.values())}]))
        for db in pl.databases(mind):
            db.close()
    assert len(seen)==1


def test_the_belief_is_the_one_behind_the_verdict():
    world = born()
    mind,motor = learned(lives(world,"relevante_40")[1])
    for signals,link in sp.trials(world,"x"):
        value,verdict = sp.belief(motor,signals,link),motor.supported(signals,link)[0]
        assert verdict==("apoyado" if value>=pl.SUPPORTED else "contraindicado" if value<=pl.AGAINST else "indeterminado")


def test_the_reference_knows_only_what_the_evidence_settles():
    yes,no = dict(a=True,b=True),dict(a=False,b=True)
    assert not sp.settled([],yes)
    assert sp.settled([(yes,True)],yes) and not sp.settled([(yes,True)],no)
    assert sp.settled([(yes,True),(no,False)],yes) and not sp.settled([(yes,True),(no,False)],no)


def test_the_ceiling_loses_the_synthesis_without_its_source():
    world = born()
    p = next(p for p in world.problems if p.kind=="sintesis")
    reach = lambda name: sp.ceiling(world,{k:v for k,v in sp.history(lives(world,name)[0]).items()
                                           if world.laws[k]!=pl.VETO},p,p.signals)[0]
    assert reach("base") and reach("relevante_40") and not reach("incompleta_40")


def test_policies_share_budget_and_the_mixture_does_not_exceed_it():
    world = born()
    mind,motor = learned(lives(world,"base")[1])
    for i,p in enumerate(world.problems):
        for policy,limit,walks in sp.consult(motor,sp.Question(i,p.signals,world.n["S"],p.goal),"x"):
            assert len(walks)==(sp.DRAWS if policy in ("azar","mixta") else 1)
            if policy!="vigilia":
                assert all(w["exp"]<=limit and w["trabajo"]<=limit*pl.WORK for w in walks)


def test_the_engine_answers_blindly():
    assert set(sp.Question.__dataclass_fields__)=={"id","signals","start","goal"}
    for function in (sp.consult,sp.orientation,sp.belief,sp.foresee):
        assert not set(inspect.signature(function).parameters) & {"world","problem","kind","corpus","name"}


def test_consulting_changes_nothing_and_no_route_crosses_a_veto():
    world = born()
    world.seed_,world.replica_ = SEED,0
    for name in ("base","paridad_40","incompleta_40"):
        rows,fact = sp.attempt(world,name,"x",SEED)
        assert fact["memoria_igual"] and not any(r["veto"] or r["falsa"] for r in rows)
        assert all(r["resuelto"]<=r["alcanzable"] for r in rows)
        if name.startswith("incompleta"):
            assert not any(r["resuelto"] for r in rows if r["tipo"]=="sintesis")


def test_the_reserved_seeds_need_an_explicit_order(monkeypatch):
    monkeypatch.setattr(sp,"run",lambda *a: pytest.fail("no debía ejecutarse"))
    assert sp.main([])==2
    if not (HERE/"results.json").exists():
        assert sp.main(["--check"])==1
