"""The registered evaluation is fair, reproducible and causal. Development seeds only."""
from collections import Counter
import json
from math import inf
from random import Random

import pytest

from micro_cognitive_engine.examples import evaluate_reflection as ev

SEEDS = tuple(range(6))  # Two worlds of each length.
VARIANTS = ({},dict(detour=True),dict(direct="fails"),dict(direct="expensive"),
            dict(abstain=True),dict(abstain=True,solvable=False))


@pytest.fixture(scope="module")
def report():
    return ev.evaluate(SEEDS)


def successes(report,experiment,condition,arm):
    return report["aggregate"][experiment][condition][arm]["successes"]


def observed(report,experiment,condition,arm,key):
    found = report["aggregate"][experiment][condition][arm]["observations"][key]
    return found["sum"],found["defined"]


@pytest.mark.parametrize("options",VARIANTS)
def test_worlds_are_opaque_reproducible_and_solvable_only_by_design(options):
    for seed in ev.DEVELOPMENT:
        world = ev.build(seed,"t",**options)
        assert world==ev.build(seed,"t",**options)
        assert len(world.route)==2+seed%3
        distance = world.distances()
        solvable = options.get("solvable",True)
        expected = 1 if options.get("direct")=="expensive" else len(world.route)
        assert distance[world.start]==(expected if solvable else inf)
        for node,actions in world.actions.items():
            assert {a for n,a in world.arcs if n==node}==set(actions)
            assert world.useful[world.partner[node]]!=world.useful[node]
        # Before the end of a route no operation is distinguished by its own progress.
        rewarded = {n for (n,_),arc in world.arcs.items() if arc.progress}
        ends = {world.route[-1],*world.detour[-1:]} if solvable else set()
        assert rewarded==ends|({world.start} if options.get("direct")=="expensive" else set())


@pytest.mark.parametrize("options",VARIANTS)
def test_lessons_isolate_every_arc_and_never_demonstrate_a_continuation(options):
    for seed in ev.DEVELOPMENT:
        world = ev.build(seed,"t",**options)
        order = ev.lessons(world,Random(seed))
        assert dict(Counter(order))==dict.fromkeys(world.arcs,ev.REPEATS)
        assert len(order)+ev.STEPS<=64  # Nothing taught is forgotten during one trial.
        for edge,following in zip(order,order[1:]):
            assert not (ev._advances(world,edge) and world.arcs[edge].target==following[0])


def test_withheld_state_is_never_taught():
    for seed in ev.DEVELOPMENT:
        world = ev.build(seed,"t")
        order = ev.lessons(world,Random(seed),(world.route[1],))
        assert order and world.route[1] not in {node for node,_ in order}


def test_reserved_seeds_need_the_explicit_final_option(monkeypatch):
    """The generator is replaced: no reserved world is ever built here."""
    opened = []
    monkeypatch.setattr(ev,"EXPERIMENTS",dict(A=lambda seed,baseline: opened.append(seed) or {}))
    with pytest.raises(ValueError):
        ev.evaluate([ev.RESERVED[0]],baseline=True)
    assert not opened
    assert list(ev.selection(False))==list(range(20))
    assert (ev.RESERVED[0],ev.RESERVED[-1],len(ev.RESERVED))==(91000,91039,40)
    assert ev.selection(True)==ev.RESERVED


def test_baseline_uses_only_the_original_interface(monkeypatch):
    choose,learn = ev.Regulation.choose,ev.Regulation.learn
    monkeypatch.setattr(ev.Regulation,"choose",lambda self,f,s,a: choose(self,f,s,a))
    monkeypatch.setattr(ev.Regulation,"learn",lambda self,c,p,k: learn(self,c,p,k))
    monkeypatch.setattr(ev.Regulation,"reflect",None,raising=False)
    found = ev.evaluate(SEEDS[:2],baseline=True)
    assert found["mode"]=="baseline"
    assert set(found["aggregate"]["G"]["by_arm"])=={"original","original_without_source"}
    assert successes(found,"A","direct","original")==2
    assert found["aggregate"]["G"]["by_arm"]["original"]["reflections"]==0
    assert json.dumps(found)==json.dumps(ev.evaluate(SEEDS[:2],baseline=True))


def test_report_is_reproducible_and_keeps_costs_apart(report):
    again = ev.evaluate(SEEDS[:1])
    for name,by_seed in again["detail"].items():
        assert json.dumps(by_seed["0"])==json.dumps(report["detail"][name]["0"])
    assert set(report["aggregate"])==set("ABCDEFG")
    assert set(report["detail"]["A"])=={str(s) for s in SEEDS}
    arms = report["aggregate"]["G"]["by_arm"]
    assert arms["intact"]["reflection_work"]>0==arms["ordinary"]["reflection_work"]
    assert report["aggregate"]["G"]["external_consultations"] is None
    for by_seed in report["detail"].values():
        for result in by_seed.values():
            for arms in result.values():
                for found in arms.values():
                    assert all(1<=len(t["steps"])<=ev.STEPS for t in found["trials"])


def test_reflection_recomposes_isolated_lessons(report):
    assert successes(report,"A","composed","intact")==len(SEEDS)
    assert successes(report,"A","composed","intact")>successes(report,"A","composed","ordinary")
    assert successes(report,"A","no_route","intact")==0


def test_an_unrewarded_state_is_selected_pursued_and_reached(report):
    goals = report["aggregate"]["B"]["fails"]["intact"]["goals"]
    assert goals["selected"]>=goals["used"]>=goals["reached"]>=goals["completed"]>0
    assert report["aggregate"]["B"]["fails"]["no_subgoals"]["goals"]["completed"]==0


def test_a_route_longer_than_an_expensive_shortcut_still_counts_as_correct(report):
    for experiment,condition in (("B","expensive"),("A","informant")):
        found = report["aggregate"][experiment][condition]["intact"]
        assert found["successes"]==len(SEEDS)
        assert found["decisions"]["error"]==0
    assert observed(report,"B","expensive","intact","took_direct")[0]==0
    assert observed(report,"A","informant","intact","requests")[0]==0


def test_ablations_restore_the_previous_policy_from_equal_copies(report):
    arms = report["aggregate"]["F"]["equivalent"]
    for arm in arms:
        assert observed(report,"F","equivalent",arm,"equal_start")==(len(SEEDS),len(SEEDS))
    for seed in SEEDS:
        found = report["detail"]["F"][str(seed)]["equivalent"]
        actions = {arm:[s["action"] for s in found[arm]["trials"][0]["steps"]] for arm in found}
        for arm in ("no_access","no_compose","no_subgoals"):
            assert actions[arm]==actions["ordinary"]
    assert observed(report,"F","equivalent","intact","changed_actions")[0]>0
    correct = {arm:observed(report,"F","equivalent",arm,"isolated_correct")[0] for arm in arms}
    assert correct["intact"]>max(correct["ordinary"],correct["permuted"])


def test_simulation_is_not_evidence_but_contrary_observations_are(report):
    for key in ("predicts_false_arc","reflection_writes_nothing","simulation_earns_no_evidence",
                "predictions_unchanged","traces_stable","choice_agrees_with_reflection",
                "other_context_isolated"):
        assert observed(report,"E","simulated","intact",key)==(len(SEEDS),len(SEEDS)),key
    assert observed(report,"E","simulated","intact","simulations_in_repetitions")[0]==0
    assert observed(report,"D","other_goal","intact","route_for_other_goal")[0]==0
    # Revised in every seed, and never before observing something contrary.
    for seed in SEEDS:
        found = report["detail"]["E"][str(seed)]["contradicted"]["intact"]["observations"]
        assert found["abandoned_after"] is not None and found["abandoned_after"]>0


def test_longer_internal_route_and_simulated_request_are_both_viable(report):
    for row in report["detail"]["A"].values():
        for arm in row["informant"].values():
            assert arm["observations"]["requests"] in (0,1)
            assert arm["trials"][0]["steps"][0]["verdict"]=="correct"
    assert report["aggregate"]["G"]["simulated_requests_avoided"]==len(SEEDS)
