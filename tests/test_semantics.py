import pytest
from micro_cognitive_engine import MicroCognitiveEngine as Engine


def train(m):
    m.assimilate("Ana ayuda Luis. Luis recibe apoyo de Ana.", "primera")
    m.assimilate("Eva ayuda Leo. Leo recibe apoyo de Eva.", "segunda")


def test_induce_reversed_roles_and_replay(tmp_path):
    path = tmp_path / "test.sqlite"
    with Engine(path) as m:
        train(m)
        m.assimilate("Sol recibe apoyo de Luz.", "nuevo")
        assert not m.language.read("luz","ayuda").answer
        assert m.semantics.rest(1)==1
        assert m.semantics.rest(1)==0
        assert m.language.read("luz","ayuda").answer=="sol"
        assert "sol" in m.ask("¿A quién ayuda Luz?")
        assert not m.language.read("sol","ayuda").answer
        assert [r["source"] for r in m.semantics.episodes()]==["primera","segunda","nuevo"]
    with Engine(path) as m:
        assert m.language.read("luz","ayuda").answer=="sol"
        m.reasoner.retract("primera")
        assert not m.language.read("luz","ayuda").answer
        assert m.semantics.rest()==1
        assert not m.language.read("luz","ayuda").answer
        assert m.semantics.episodes()[0]["active"]==0


def test_counterexample_reopens_rule_and_does_not_leak():
    with Engine() as m:
        train(m)
        m.semantics.rest()
        m.assimilate("Sol recibe apoyo de Luz.")
        m.assimilate("Omar sigue Rita. Rita recibe apoyo de Omar.", "conflicto")
        assert not m.language.read("luz","ayuda").answer
        m.semantics.rest()
        assert not m.language.read("luz","ayuda").answer
        m.reasoner.retract("conflicto")
        m.semantics.rest()
        assert m.language.read("luz","ayuda").answer=="sol"


def test_generation_round_trip():
    with Engine() as m:
        train(m)
        m.semantics.rest()
        m.assimilate("Paz ayuda Mar. Alba no ayuda Pedro.")
        text = m.semantics.say("paz","ayuda")
        denial = m.semantics.say("alba","ayuda")
        assert text=="mar recibe apoyo de paz."
        assert denial=="alba no ayuda pedro."
        with Engine() as reader:
            train(reader)
            reader.semantics.rest()
            reader.assimilate(text+" "+denial)
            assert reader.language.read("paz","ayuda").answer=="mar"
            assert not reader.language.read("alba","ayuda").answer
            assert reader.semantics.say("alba","ayuda")==denial


def test_context_isolation_and_retention(tmp_path):
    base = tmp_path / "world.sqlite"
    for context, noun in (("finanzas","dinero"),("parque","visitantes")):
        with Engine(base,context=context) as m:
            m.assimilate(f"El banco recibe {noun}.","registro")
            assert m.language.read("banco","recibe").answer==noun
    with Engine(base,context="parque") as m:
        m.assimilate("El banco recibe hojas.")
        assert m.language.read("banco","recibe").status=="ambigüedad"
    with Engine(base,context="Finanzas") as m:
        assert m.language.read("banco","recibe").answer=="dinero"
        assert len(m.semantics.episodes())==1
    with Engine(base) as m:
        assert not m.language.read("banco","recibe").answer


def test_question_and_answer_reduce_candidates():
    with Engine() as m:
        m.assimilate("Nilo come fruta. Nilo bebe agua. Lira come fruta. Lira bebe agua. "
                     "Vega come fruta. Vega bebe agua. Vega usa tren. Lira usa bici.")
        check = lambda: m.semantics.distinguish("nilo",["vega","lira"])
        assert check().question=="¿Qué usa nilo?"
        m.assimilate("Nilo usa bici.")
        assert check().candidates==("lira",) and not check().question
        with pytest.raises(ValueError):
            m.semantics.distinguish("nilo",["vega","lira"],2)


def test_no_discriminating_signal_and_no_learning_from_copies():
    with Engine() as m:
        for source in ("a","b"):
            m.assimilate("Ana ayuda Luis. Luis recibe apoyo de Ana.",source)
        m.semantics.rest()
        m.assimilate("Sol recibe apoyo de Luz.")
        assert not m.language.read("luz","ayuda").answer
        for name in ("nilo","lira","vega"):
            m.assimilate(f"{name} come fruta. {name} bebe agua.")
        assert m.semantics.distinguish("nilo",["lira","vega"]).question is None


def test_replay_budget_and_polarity():
    with Engine() as m:
        train(m)
        m.assimilate("Ana guía Luis. Luis recibe consejo de Ana. Eva guía Leo. Leo recibe consejo de Eva.")
        assert m.semantics.rest(1)==m.semantics.rest(1)==1
        assert m.semantics.rest()==0
        m.assimilate("Sol no recibe apoyo de Luz.")
        assert not m.language.read("luz","ayuda").answer


def test_large_training_and_conflict_at_end():
    with Engine() as m:
        for i in range(70):
            m.assimilate(f"x{i} ayuda y{i}. y{i} recibe apoyo de x{i}.")
        m.assimilate("Sol recibe apoyo de Luz.")
        assert m.semantics.rest(1)==1
        assert m.language.read("luz","ayuda").answer=="sol"
        m.assimilate("Zoé ayuda Marta. Marta recibe apoyo de Zoé.")
        assert m.language.read("luz","ayuda").answer=="sol"
        m.assimilate("Luna guía Daniel. Daniel recibe apoyo de Luna.")
        m.semantics.rest()
        assert not m.language.read("luz","ayuda").answer


def test_episodes_compact_only_adjacent_repeats():
    with Engine() as m:
        for name in ("Paz","Paz","Mar","Paz"):
            m.assimilate(f"{name} ayuda Luis.","casa")
        assert [e["repeats"] for e in m.semantics.episodes()] == [2,1,1]
        m.reasoner.retract("casa")
        m.assimilate("Paz ayuda Luis.","casa")
        assert [e["active"] for e in m.semantics.episodes()] == [0,0,0,1]


def test_idle_once_and_new_dialogue():
    from micro_cognitive_engine.dialogue import dialogue
    from threading import Event
    ready = Event()
    outputs = []
    def receive():
        assert ready.wait(timeout=3)
        return "/salir"
    def emit(text):
        outputs.append(text)
        if "pausa" in text:
            ready.set()
    with Engine() as m:
        train(m)
        dialogue(m,delay=.01,receive=receive,emit=emit)
        assert len(outputs)==2
        assert m.semantics.rest()==0
