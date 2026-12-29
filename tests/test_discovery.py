from micro_cognitive_engine import MicroCognitiveEngine as Engine
from micro_cognitive_engine.conversation import Conversation
from micro_cognitive_engine.memory.discovery import CapacityError, segment
import pytest


def populate(m):
    for text,source in [
        ("Orquesta y música. La trompa produce notas.", "uno"),
        ("Selva y elefante. La trompa produce chorros.", "dos"),
        ("En el bosque. El pájaro produce sonidos.", "tres"),
        ("Orquesta y música. El violín produce melodías.", "cuatro"),
    ]:
        m.assimilate(text,source)


def test_context_and_direction():
    with Engine() as m:
        populate(m)
        view = m.discovery.build()
        assert view.recall("trompa").status=="ambiguo"
        assert view.recall("trompa","selva").choices[0].target=="chorros"
        assert view.recall("trompa","música").choices[0].target=="notas"
        assert not view.recall("chorros").choices
        assert not view.recall("trompa","planeta").choices


def test_turns_and_session_reset():
    with Engine() as m:
        populate(m)
        c = Conversation(m)
        before = m.language.db.total_changes
        assert "contexto" in c.reply("Háblame de la trompa")
        assert "notas" in c.reply("En la orquesta.")
        c.reply("Gracias")
        assert "chorros" in c.reply("¿Y en la selva?")
        assert "dos" in c.reply("¿Por qué?")
        assert "melodías" in c.reply("¿Y el violín?")
        assert "tema" in Conversation(m).reply("¿Y en la selva?")
        assert m.language.db.total_changes == before


def test_retraction_in_other_connection(tmp_path):
    path = tmp_path / "context.sqlite"
    with Engine(path) as m:
        populate(m)
        assert m.discovery.build().recall("trompa").status=="ambiguo"
        with Engine(path) as other:
            other.reasoner.retract("uno")
        assert m.discovery.build().recall("trompa").choices[0].target=="chorros"
        with pytest.raises(CapacityError):
            m.discovery.build(1)


def test_induced_composition():
    with Engine() as m:
        for i in range(3):
            m.assimilate(f"X{i} pone en marcha Y{i}. Y{i} da paso a Z{i}.")
            if i<2:
                m.assimilate(f"X{i} hace surgir Z{i}.")
        view = m.discovery.build()
        assert view.predict("x2","hace surgir")==("x2","pone en marcha","y2","da paso a","z2")
        assert not view.predict("z2","hace surgir")
        session = Conversation(m)
        assert "z2" in session.reply("¿Qué hace surgir x2?")
        assert "y2" in session.reply("¿Por qué?")
        m.assimilate("X2 no hace surgir Z2.")
        assert not m.discovery.build().predict("x2","hace surgir")


def test_recurrent_unit_without_copy_votes():
    with Engine() as m:
        for i in range(6):
            m.assimilate(f"x{i} viaja por mar abierto rumbo{i}.")
        assert "viaja por mar abierto" in {u.text for u in m.discovery.build().units}
    with Engine() as m:
        for i in range(6):
            m.assimilate("Ana viaja por mar abierto.",str(i))
        assert not m.discovery.build().units


def test_context_local_negation_and_new_subject():
    with Engine() as m:
        populate(m)
        m.assimilate("Selva y elefante. La trompa no produce notas.")
        m.assimilate("El violín nunca produce melodías.")
        view = m.discovery.build()
        assert view.recall("trompa","música").choices[0].target=="notas"
        assert not view.recall("violín").choices
        c = Conversation(m)
        c.reply("Háblame de la trompa")
        assert "referencia" in c.reply("¿Y la guitarra?")
        assert "registrada" in c.reply("En el bosque. El pájaro produce sonidos.")


def test_legacy_query_still_works_above_discovery_limit():
    with Engine() as m:
        populate(m)
        m.assimilate("Ana trupa Luis.")
        assert "luis" in Conversation(m,2).reply("¿A quién trupa Ana?")


def test_repeated_adjacent_episode_reuses_snapshot():
    with Engine() as m:
        m.assimilate("Ana trupa Luis.")
        snapshot = m.discovery.build()
        m.assimilate("Ana trupa Luis.")
        assert m.discovery.build() is snapshot


def test_same_question_under_opposite_histories_and_indirect_cues():
    with Engine() as m:
        populate(m)
        m.assimilate("La orquesta prepara el concierto.", "pista")
        a,b = Conversation(m), Conversation(m)
        a.reply("Hablemos del tema")
        a.reply("Hablemos de la selva")
        b.reply("Hablemos de conciertos")
        b.reply("Hablemos de un concierto")
        question = "¿Qué produce la trompa?"
        assert "chorros" in a.reply(question)
        assert "notas" in b.reply(question)
        a.reply("Otro tema")
        assert "contexto" in a.reply(question)


def test_free_segmentation_held_out():
    from micro_cognitive_engine.examples.evaluate_discovery import evaluate
    for i in range(5):
        normal, shuffled = evaluate(i)
        assert normal > shuffled
