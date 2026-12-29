import json
import pytest
from micro_cognitive_engine import MicroCognitiveEngine


def test_diamond_intervention_and_removal(tmp_path):
    db = tmp_path / "diamond.sqlite"
    with MicroCognitiveEngine(db) as m:
        m.assimilate("A es un B. B es un D.", "left")
        m.assimilate("A es un C. C es un D.", "right")
        first = m.predict("A", "D")
        assert first.paths[0][0].category == "b"
        assert m.predict("A", "D", focus="C").paths[0][0].category == "c"
        hot = m.predict("A", "D")
        assert hot.cached and hot.inspected == 0 and hot.paths == first.paths
        with MicroCognitiveEngine(db) as other:
            assert other.reasoner.retract("left") == 2
        after = m.predict("A", "D")
        assert not after.cached and after.revision > first.revision
        assert after.paths[0][0].category == "c"
        assert after == m.reasoner.predict("A","D",cold=True)
        m.reasoner.retract("right")
        assert m.predict("A", "D").status == "sin evidencia"


def test_prediction_before_outcome_and_decay(tmp_path):
    db = tmp_path / "learn.sqlite"
    with MicroCognitiveEngine(db) as m:
        m.assimilate("Luna es una gata.", "a")
        m.assimilate("Luna es una gata.", "mirror")
        def weight():
            return m.predict("Luna", "gata").paths[0][0].weight
        assert weight() == weight() == pytest.approx(2/3)
        pred = m.predict("Luna", "gata", record=True)
        assert m.reasoner.trials()[0]["outcome"] is None
        m.reasoner.resolve(pred.trial_id, True)
        assert weight() == pytest.approx(3/4)
        with pytest.raises(ValueError):
            m.reasoner.resolve(pred.trial_id, False)
        m.reasoner.resolve(m.predict("Luna","gata",record=True).trial_id, None, rho=.5)
        assert weight() == pytest.approx(2.5/3.5)
    with MicroCognitiveEngine(db) as m:
        m.reasoner.resolve(m.predict("Luna","gata",record=True).trial_id, False)
        trial = m.reasoner.trials()[-1]
        assert trial["error"] == 1
        assert json.loads(trial["trace"])["status"] == "sí"
        assert m.predict("Luna","gata").paths[0][0].weight == pytest.approx(2.5/4.5)


def test_cycle_budget_negative_and_conflict():
    with MicroCognitiveEngine() as m:
        m.assimilate("Nube es un felino. Felino es un animal. Felino es un Nube.", "zoo")
        assert m.predict("Nube","animal").render().encode("cp1252")
        assert "zoo" in m.ask("¿Nube es un animal?")
        assert m.predict("Nube","animal",budget=1).status == "presupuesto agotado"
        assert m.reasoner.predict("Nube","animal",depth=1).status == "sin evidencia"
        assert m.predict("Nube","ave").status == "sin evidencia"
        m.assimilate("Nube no es un animal.", "corrección")
        assert m.predict("Nube","animal").status == "conflicto"
        m.reasoner.retract("zoo")
        assert m.ask("¿Nube es un animal?").startswith("no\n")


def test_block_inconsistent_intermediate_and_no_causal_composition():
    with MicroCognitiveEngine() as m:
        m.assimilate("A es un B. A no es un B. B es un C. C produce D.")
        assert m.predict("A","C").status == "sin evidencia"
        assert m.predict("B","D").status == "sin evidencia"


def test_guarded_shortcut_and_composite_correction():
    with MicroCognitiveEngine() as m:
        m.assimilate("A es un B. B es un C. C es un D.", "initial")
        assert m.predict("A","D").status == "sí"
        trial = m.predict("A","D",record=True)
        assert trial.cached
        m.reasoner.resolve(trial.trial_id, False)
        assert m.predict("A","D").status == "sin evidencia"
        assert m.predict("B","D").status == "sí"
        m.assimilate("A no es un C.", "exception")
        assert m.predict("A","C").status == "conflicto"
        assert m.predict("A","D").status == "sin evidencia"


def test_new_exception_blocks_longer_conclusion():
    with MicroCognitiveEngine() as m:
        m.assimilate("A es un B. B es un C. C es un D.")
        assert m.predict("A","D").status == "sí"
        m.assimilate("A no es un C.", "exception")
        assert m.predict("A","D").status == "sin evidencia"
        m.reasoner.retract("exception")
        assert m.predict("A","D").status == "sí"


def test_reversible_control_on_unseen_pairs(tmp_path):
    db = tmp_path / "policy.sqlite"
    with MicroCognitiveEngine(db) as m:
        for i in range(14):
            m.assimilate(f"P{i} es un Q{i}. Q{i} es un R{i}.")
        for i in range(8):
            p = m.predict(f"P{i}", f"R{i}", record=True, regulate=True)
            assert p.status == "sí"
            m.reasoner.resolve(p.trial_id, False)
    with MicroCognitiveEngine(db) as m:
        assert m.predict("P8", "R8", regulate=True).decision == "abstención por riesgo"
        assert m.predict("P8", "R8").decision == "sí"
        assert m.predict("P8", "Q8", regulate=True).decision == "sí"
        for i in range(8,13):
            p = m.predict(f"P{i}", f"R{i}", record=True, regulate=True)
            m.reasoner.resolve(p.trial_id, True)
        new = m.predict("P13", "R13", regulate=True)
        assert new.samples == 8 and new.risk == pytest.approx(.4)
        assert new.decision == "sí"
