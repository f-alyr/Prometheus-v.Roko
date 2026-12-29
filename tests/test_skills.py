import pytest
from micro_cognitive_engine import MicroCognitiveEngine


def test_concepts_without_probe_leakage():
    with MicroCognitiveEngine() as m:
        for obj in ("lima", "pera", "uva", "kiwi"):
            for trait in ("pulpa", "piel", "semilla"):
                if obj != "kiwi" or trait != "semilla":
                    m.assimilate(f"{obj} tiene {trait}.", obj)
        concept, = m.skills.concepts(probe="kiwi")
        assert concept.saved_links == 3
        assert concept.members == ("lima","pera","uva")
        assert concept.hypotheses == ("semilla",)
        assert m.skills.concepts(probe="desconocido") == []
        with pytest.raises(ValueError):
            m.skills.concepts(limit=2)
        m.reasoner.retract("pera")
        assert m.skills.concepts(probe="kiwi")[0].saved_links == 1


def test_permuted_traits_same_frequency():
    with MicroCognitiveEngine() as m:
        for i in range(4):
            for j in range(4):
                if i != j:
                    m.assimilate(f"x{i} tiene t{j}.")
        assert not m.skills.concepts()


def teach(m):
    for i in range(2):
        m.assimilate(f"x{i}|habilita|y{i}. y{i}|abre|z{i}.", f"doc{i}")
        assert m.skills.teach("acceso", f"x{i}", f"z{i}") == 1
        assert m.skills.teach("acceso", f"x{i}", f"z{i}") == 0
        if i == 0:
            assert m.skills.solve("acceso", "x0").answer is None


def test_transfer_is_structural_and_guards_are_live(tmp_path):
    db = tmp_path / "test.sqlite"
    with MicroCognitiveEngine(db) as m:
        teach(m)
        m.assimilate("lluvia|habilita|brote. brote|abre|flor. x9|abre|y9. y9|habilita|z9.", "new")
    with MicroCognitiveEngine(db) as m:
        macro = m.skills.solve("acceso","lluvia")
        raw = m.skills.solve("acceso","lluvia",expanded=True)
        assert macro.answer == raw.answer == "flor"
        assert macro.trace == raw.trace and macro.decisions < raw.decisions
        assert macro.cost < raw.cost
        assert m.skills.solve("acceso","x9").status == "guarda cerrada"
        m.assimilate("brote|abre|otra.", "ambigua")
        assert m.skills.solve("acceso","lluvia").answer is None
        m.reasoner.retract("ambigua")
        assert m.skills.solve("acceso","lluvia").answer == "flor"
        m.reasoner.retract("doc0")
        assert m.skills.solve("acceso","lluvia").status == "sin procedimiento"


def test_budget_and_training_rollback():
    with MicroCognitiveEngine() as m:
        teach(m)
        for budget in range(1,15):
            result = m.skills.solve("acceso","x1",budget=budget)
            assert result.cost <= budget
            assert bool(result.answer) == (budget >= 7)
        with pytest.raises(ValueError):
            m.skills.teach("otra","x1","z1",budget=2)
        assert m.skills.solve("otra","x1").support == 0


def test_adapt_and_reverse(tmp_path):
    db = tmp_path / "history.sqlite"
    with MicroCognitiveEngine(db) as m:
        for i in range(2):
            m.assimilate(f"a{i}|atajo|c{i}. a{i}|paso|b{i}. b{i}|fin|c{i}.")
            m.skills.teach("ruta",f"a{i}",f"c{i}")
        m.assimilate("p|atajo|mal. p|paso|q. q|fin|bien.")
        first = m.skills.solve("ruta","p",record=True)
        assert first.answer == "mal" and first.risk == .5
        assert not m.skills.resolve(first.trial,"bien")
        with pytest.raises(ValueError):
            m.skills.resolve(first.trial,"mal")
    with MicroCognitiveEngine(db) as m:
        assert m.skills.solve("ruta","p").answer == "bien"
        assert m.skills.solve("ruta","p",policy="cheap").answer == "mal"
        assert m.skills.solve("ruta","p",budget=8).answer == "mal"
        for _ in range(4):
            trial = m.skills.solve("ruta","p",record=True)
            m.skills.resolve(trial.trial,"mal")
        assert m.skills.solve("ruta","p").answer == "mal"


def test_corroboration_and_large_support():
    with MicroCognitiveEngine() as m:
        teach(m)
        m.assimilate("x0|habilita|y0.", "copy")
        assert m.skills.solve("acceso","x1").support == 2
        m.reasoner.retract("copy")
        assert m.skills.solve("acceso","x1").support == 2
        for i in range(2,260):
            m.assimilate(f"x{i}|habilita|y{i}. y{i}|abre|z{i}.", f"doc{i}")
            m.skills.teach("acceso",f"x{i}",f"z{i}")
        large = m.skills.solve("acceso","x1",budget=7)
        assert large.answer == "z1" and large.support == 260 and large.cost == 7
        m.reasoner.retract("doc0")
        assert m.skills.solve("acceso","x1").support == 259


def test_shared_sources_and_transient_ambiguity():
    with MicroCognitiveEngine() as m:
        teach(m)
        m.assimilate("x0|habilita|otro.", "contra")
        assert m.skills.solve("acceso","x1").status == "sin procedimiento"
        m.reasoner.retract("contra")
        assert m.skills.teach("acceso","x0","z0") == 1
        assert m.skills.solve("acceso","x1").answer == "z1"


def test_cross_domain_trial_is_not_a_fact():
    with MicroCognitiveEngine() as m:
        teach(m)
        m.assimilate("nube|habilita|lluvia. lluvia|abre|flor.", "campo")
        candidate = m.skills.solve("acceso","nube",record=True)
        assert candidate.answer == "flor"
        assert m.predict("nube","flor").status == "sin evidencia"
        assert m.skills.resolve(candidate.trial,"flor")
        assert m.predict("nube","flor").status == "sin evidencia"
