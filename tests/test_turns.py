import pytest
from micro_cognitive_engine import MicroCognitiveEngine as Engine
from micro_cognitive_engine.conversation import Conversation


def test_personal_compound_followup_and_persistence(tmp_path):
    path = tmp_path/"m.sqlite"
    with Engine(path) as m:
        c = Conversation(m)
        c.reply("Ana vive en Bogotá y trabaja en Atlas.")
        c.reply("Ella estudia física.")
        assert "bogotá" in c.reply("¿Dónde vive Ana?").lower()
        assert "atlas" in c.reply("¿Y dónde trabaja?").lower()
        assert "física" in c.reply("¿Qué estudia ella?").lower()
        c.reply("Me equivoqué: vive en Cali.")
    with Engine(path) as m:
        c = Conversation(m)
        assert "cali" in c.reply("¿Dónde vive Ana?").lower()
        assert "episodio" in c.reply("¿Cómo lo sabes?").lower()
        assert "atlas" in c.reply("¿Dónde trabaja Ana?").lower()


def test_two_hops_and_explanation():
    with Engine() as m:
        c = Conversation(m)
        c.reply("Mara es la hermana de Teo.")
        c.reply("Mara vive en León porque trabaja cerca.")
        assert "león" in c.reply("¿Dónde vive la hermana de Teo?").lower()
        proof = c.reply("¿Por qué?")
        assert "hermana" in proof and "cerca" in proof


def test_no_question_learning_or_hearsay():
    with Engine() as m:
        c = Conversation(m)
        before = m.language.db.total_changes
        for line in ("¿Alba vive en Roma?", "Según Luis, Alba vive en Roma.",
                     "Creo que Alba vive en Roma.", "¿Dónde vive Alba?", "No sé."):
            c.reply(line)
        assert before==m.language.db.total_changes


def test_pending_and_conflict():
    with Engine() as m:
        c = Conversation(m)
        c.reply("Inés estudia historia.")
        assert "¿dónde" in c.reply("¿Dónde vive Inés?").lower()
        c.reply("En Valencia.")
        assert "valencia" in c.reply("¿Dónde vive Inés?").lower()
        c.reply("Inés vive en Bilbao.")
        assert "distintas" in c.reply("¿Dónde vive Inés?").lower()
        c.reply("Bilbao.")
        assert "valencia" not in c.reply("¿Dónde vive Inés?").lower()


def test_pronoun_is_not_guessed():
    with Engine() as m:
        c = Conversation(m)
        c.reply("Ana conoce Eva.")
        before = m.language.db.total_changes
        assert "refieres" in c.reply("Ella vive en Cusco.").lower()
        assert before==m.language.db.total_changes


def test_induced_paraphrase(tmp_path):
    with Engine(tmp_path/"m.db") as m:
        m.assimilate("Ana vive en Lima. Ana tiene su hogar en Lima.")
        m.assimilate("Elsa vive en Cádiz. Elsa tiene su hogar en Cádiz.")
        m.semantics.rest()
        m.assimilate("Rita tiene su hogar en París.")
        assert "parís" in Conversation(m).reply("¿Dónde vive Rita?").lower()


def test_stream_and_retraction(tmp_path):
    path = tmp_path/"book.txt"
    path.write_text("".join(f"Persona{i} vive en Ciudad{i}.\n" for i in range(350)),encoding="utf8")
    with Engine() as m:
        assert m.read_text(path)==350
        c = Conversation(m)
        assert "ciudad349" in c.reply("¿Dónde vive Persona349?").lower()
        m.reasoner.retract(path.name)
        assert "ciudad349" not in c.reply("¿Dónde vive Persona349?").lower()


def test_negation_and_rental():
    with Engine() as m:
        c = Conversation(m)
        c.reply("El violín produce melodías.")
        c.reply("El violín no produce melodías; produce armónicos.")
        assert "armónicos" in c.reply("¿Qué produce el violín?").lower()
        c.reply("Ada ya no vive en León.")
        c.reply("Ahora renta una casa en Mérida.")
        c.reply("Sí.")
        assert "mérida" in c.reply("¿Dónde vive Ada?").lower()


def test_no_stale_subject_or_greeting_as_evidence():
    with Engine() as m:
        c = Conversation(m)
        c.reply("¿Dónde vive Inés?")
        c.reply("Buenos días.")
        assert not m.semantics.world.known("inés")
        c.reply("Ana vive en Lima.")
        c.reply("Eva llegó ayer.")
        assert "refieres" in c.reply("Ella trabaja en Atlas.")
        assert "atlas" not in c.reply("¿Dónde trabaja Ana?").lower()


def test_targeted_negative_correction():
    with Engine() as m:
        c = Conversation(m)
        c.reply("Ana come pan.")
        c.reply("Ana come fruta.")
        c.reply("Rectifico: Ana no come pan.")
        assert "fruta" in c.reply("¿Qué come Ana?")


def test_ambiguous_name_and_no_repeat_learning():
    with Engine() as m:
        c = Conversation(m)
        c.reply("Leo vive en Madrid.")
        assert "Madrid" in c.reply("¿Dónde vive Leo?")
        assert not m.semantics.world.known("yo")
        before = m.language.db.total_changes
        for _ in range(3):
            c.reply("¿Dónde vive Leo?")
        assert m.language.db.total_changes==before


def test_grandparents_and_coordinated_subjects():
    with Engine() as m:
        c = Conversation(m)
        c.reply("Alba es la madre de Pablo.")
        c.reply("Pablo es el padre de Aida.")
        assert "Alba" in c.reply("¿Quién es la abuela de Aida?")
        assert "Pablo" in c.reply("¿Por qué?")
        c.reply("Julia estudia arte y Emilio estudia derecho.")
        assert "arte" in c.reply("¿Qué estudia Julia?")
        assert "derecho" in c.reply("¿Y Emilio?")


def test_no_guess_on_multiple_people_and_indirect_query():
    with Engine() as m:
        c = Conversation(m)
        c.reply("Luna tiene un perro y Gala tiene un gato.")
        assert "refieres" in c.reply("Ella trabaja en un banco.")
        c.reply("Gala trabaja en un banco.")
        assert "gato" in c.reply("¿Qué animal tiene la persona que trabaja en el banco?")


def test_corrected_name_survives_restart(tmp_path):
    path = tmp_path/"episode.sqlite"
    with Engine(path) as m:
        c = Conversation(m)
        c.reply("Mi jefa se llama Teresa.")
        c.reply("Digo, no, se llama Beatriz; Teresa es la contadora.")
    with Engine(path) as m:
        reply = Conversation(m).reply("¿Cómo se llama mi jefa?")
        assert "Beatriz" in reply and "Teresa" not in reply


def test_correction_with_old_location():
    with Engine() as m:
        c = Conversation(m)
        c.reply("Alicia vive en Veracruz.")
        c.reply("Perdón, me equivoqué: Alicia vive en Linares, no en Veracruz.")
        assert c.reply("¿Dónde vive Alicia?") == "Alicia vive en Linares."
