import pytest
from micro_cognitive_engine import MicroCognitiveEngine as Engine


def teach(m):
    m.assimilate("La llave activa la cerradura. La cerradura libera la puerta. "
                 "La llave abre la puerta.", "casa")
    m.assimilate("La tarjeta activa el lector. El lector libera la barrera. "
                 "La tarjeta abre la barrera.", "metro")
    m.assimilate("El pulso activa el circuito. El circuito libera la señal.", "taller")


def test_transfer_and_intervention(tmp_path):
    db = tmp_path / "nl.sqlite"
    with Engine(db) as m:
        teach(m)
        m.assimilate("El sensor libera la alarma.", "prueba")
        before = m.memory._connection.total_changes
        assert "señal" in m.ask("¿Qué abre el pulso?")
        assert "circuito" in m.ask("¿Qué activa el pulso?")
        sim = m.language.infer("pulso","abre",assume=("pulso","activa","sensor"))
        assert sim.status == "simulación" and sim.answer == "alarma"
        assert m.memory._connection.total_changes == before
        assert m.language.infer("pulso","abre").answer == "señal"
        assert not m.language.read("pulso","abre").answer
    with Engine(db) as m:
        assert m.language.infer("pulso","abre",2).status == "presupuesto agotado"
        assert m.language.infer("pulso","abre").sources == ("casa","metro","taller")
        m.reasoner.retract("metro")
        assert not m.language.infer("pulso","abre").answer


def test_adversarial_language():
    with Engine() as m:
        m.assimilate("Ana trupa a Luis. Elías no trupa a Inés. Si Julia trupa a Juan. "
                     "Marta podría trupar a Pablo. Leo fue trupado por Ana. "
                     "Sara lo trupa. ¿Nuria trupa a Rosa?")
        assert "luis" in m.ask("¿A quién trupa Ana?")
        for name in ("elías","julia","marta","leo","sara","nuria"):
            assert m.language.read(name,"trupa").answer is None
        m.assimilate("Ana no trupa a Luis.")
        assert m.language.read("ana","trupa").status == "ambigüedad"


def test_counterexample_and_budget_isolation():
    with Engine() as m:
        teach(m)
        m.assimilate(" ".join(f"X{i} cuida Y{i}." for i in range(90)))
        assert m.language.infer("pulso","abre",64).answer == "señal"
        m.assimilate("Sol activa Luna. Luna libera Mar. Sol abre Río.", "contra")
        assert m.language.infer("pulso","abre").answer is None
        m.reasoner.retract("contra")
        m.assimilate("El pulso no abre la señal.")
        assert not m.language.infer("pulso","abre").answer


def test_risk_before_work_and_feedback():
    with Engine() as m:
        teach(m)
        result = m.language.forecast("pulso","abre",record=True)
        assert result.risk == .5
        assert not m.language.evaluate(result.trial,"otra")
        with pytest.raises(ValueError):
            m.language.evaluate(result.trial,"otra")
        blocked = m.language.forecast("pulso","abre",max_risk=.6)
        assert blocked.risk == pytest.approx(2/3)
        assert blocked.answer is None and blocked.inspected == 0
        assert m.language.forecast("pulso","abre").answer == "señal"


def test_nested_groups():
    with Engine() as m:
        for i in range(6):
            m.assimilate(f"x{i} consume agua. x{i} necesita luz.")
            if i < 3:
                m.assimilate(f"x{i} produce fruto. x{i} genera semillas.")
        groups = m.language.hierarchy()
        assert len(groups)==2 and groups[1]["parent"] == groups[0]["id"]
        assert groups[1]["members"] == ("x0","x1","x2")
        with pytest.raises(ValueError):
            m.language.hierarchy(2)


def test_selective_retirement():
    with Engine() as m:
        m.assimilate("Ana trupa Luis. Paco evita León. Luz evita Nube. Ana no grita Sol.", "a")
        m.assimilate("Sol crea Sombra.", "b")
        assert m.language.retire(1) == [("ana","trupa","luis","a")]
        assert m.language.read("ana","trupa").answer == "luis"
        m.language.retire(1,apply=True)
        assert m.language.read("ana","trupa").answer is None
        assert m.language.read("luz","evita").answer == "nube"


def test_independent_skill_witnesses():
    with Engine() as m:
        m.assimilate("A|usa|B. C|usa|D.", "datos")
        for src in ("uno","dos"):
            m.skills.teach("proceso","a","b",source=src)
        m.skills.teach("proceso","c","d",source="tres")
        m.reasoner.retract("uno")
        assert m.skills.solve("proceso","a").support == 2
        m.reasoner.retract("dos")
        assert not m.skills.solve("proceso","a").answer


def test_no_false_clause_on_wrapped_negation():
    for size in (1000,13):
        with Engine(max_chunk_chars=size) as m:
            m.assimilate("Es falso que\nAna trupa a Luis.")
            assert not m.language.read("ana","trupa").answer


def test_intervention_requires_consistent_history():
    with Engine() as m:
        teach(m)
        m.assimilate("El sensor libera la alarma. El pulso abre la ventana.")
        assert not m.language.infer("pulso","abre",assume=("pulso","activa","sensor")).answer


def test_meter_integration_and_rejection():
    from micro_cognitive_engine.examples.evaluate_language import integrate
    samples = [(i, 5+i) for i in range(11)]
    assert integrate(samples,.5,9.5,5) == pytest.approx(45)
    for invalid in (samples[:2],samples[::5],list(reversed(samples)),[(i,0) for i in range(11)]):
        with pytest.raises(ValueError):
            integrate(invalid,0,10,5)


@pytest.mark.parametrize("fact,expected",[
    ("El pulso abre la señal.",1/3),
    ("El pulso abre la ventana.",2/3),
    ("El pulso abre la ventana. El pulso abre la señal.",.5),
])
def test_autonomous_observation(fact,expected):
    with Engine() as m:
        teach(m)
        m.assimilate("Luz activa el sensor. El sensor libera la alarma.")
        first = m.language.forecast("pulso","abre",record=True)
        assert first.trial == m.language.forecast("pulso","abre",record=True).trial
        m.assimilate(fact,"observación")
        future = m.language.forecast("luz","abre",max_risk=0)
        assert future.risk == pytest.approx(expected)


def test_multiword_entities_and_abstention():
    with Engine() as m:
        m.assimilate("El viento frío mueve la hoja seca. El sol intenso no mueve la roca.")
        assert "hoja seca" in m.ask("¿Qué mueve el viento frío?")
        assert not m.language.read("sol intenso","mueve").answer
        assert "sin evidencia" in m.ask("¿Qué mueve el río?")
