"""Transfer and abstention over the three language families in aula09.txt."""
from pathlib import Path

import pytest

from micro_cognitive_engine import AssociativeEngine

LESSON = (Path(__file__).parents[1]/"examples"/"aula09.txt").read_text(encoding="utf-8")

# unseen entities, premises, question, conclusion, gap left by removing each premise
CASES = [
    pytest.param(
        ("astrolabio","ópalo","ulises"),
        ("El astrolabio descansa en el cofre Ópalo.","El cofre Ópalo lo custodia Ulises."),
        "¿Quién responde por el astrolabio?",
        "por el astrolabio responde ulises",
        ("en qué cofre descansa el astrolabio","quién custodia el cofre ópalo"),
        id="custodia"),
    pytest.param(
        ("quebrada","zumaya","ondara"),
        ("A la aldea de Quebrada la riega el río Zumaya.","El río Zumaya muere en el lago Ondara."),
        "¿Adónde llegan las barcas que zarpan de Quebrada?",
        "las barcas que zarpan de quebrada llegan al lago ondara",
        ("qué río riega la aldea de quebrada","en qué lago muere el río zumaya"),
        id="cauce"),
    pytest.param(
        ("ezequiel","ifigenia","fagot"),
        ("Ezequiel estudia con la maestra Ifigenia.","La maestra Ifigenia enseña a tocar el fagot."),
        "¿Qué instrumento aprende Ezequiel?",
        "ezequiel aprende a tocar el fagot",
        ("con qué maestra estudia ezequiel","qué instrumento enseña la maestra ifigenia"),
        id="aprendizaje"),
]


@pytest.fixture
def engine():
    with AssociativeEngine() as m:
        m.educate(LESSON,"aula09")
        assert m.sleep()["state"]=="ready"
        yield m


def test_each_family_induces_one_composition(engine):
    model = engine.inspect()
    assert len(model["patterns"])==9
    assert {rule[0] for rule in model["rules"]}=={
        "por el {0} responde {1}",
        "las barcas que zarpan de {0} llegan al lago {1}",
        "{0} aprende a tocar el {1}",
    }
    assert len(model["rules"])==3


@pytest.mark.parametrize("entities,premises,question,expected,gaps",CASES)
def test_transfer_to_unseen_entities(engine,entities,premises,question,expected,gaps):
    assert not any(entity in LESSON.casefold() for entity in entities)
    for jumps in (True,False):
        answer = engine.ask(question,context=premises,jumps=jumps)
        assert (answer.state,answer.text)==("hypothesis",expected)
        assert answer.proof[0]=="compose"


@pytest.mark.parametrize("removed",(0,1))
@pytest.mark.parametrize("entities,premises,question,expected,gaps",CASES)
def test_abstains_without_a_context_premise(engine,entities,premises,question,expected,gaps,removed):
    answer = engine.ask(question,context=[premises[1-removed]])
    assert (answer.state,answer.text)==("unknown","")
    assert answer.gaps==(gaps[removed],)


@pytest.mark.parametrize("removed",(0,1))
@pytest.mark.parametrize("entities,premises,question,expected,gaps",CASES)
def test_abstains_after_retracting_a_stored_premise(engine,entities,premises,question,expected,gaps,removed):
    for i,premise in enumerate(premises):
        engine.observe(premise,f"premise:{i}")
    engine.sleep()
    assert engine.ask(question).text==expected
    assert engine.retract(f"premise:{removed}")==1
    engine.sleep()
    answer = engine.ask(question)
    assert (answer.state,answer.text)==("unknown","")
    assert answer.gaps==(gaps[removed],)
