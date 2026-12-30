"""Public dialogue tests. No manual sleep or hand-supplied inference rules."""
import sys
from pathlib import Path

import pytest

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine.__main__ import main

LESSON = Path(__file__).parents[1] / "examples" / "iniciativa.txt"


def talk(monkeypatch, capsys, db, turns, *extra):
    monkeypatch.setattr(sys, "argv", [
        "prometheus", "--db", str(db), "--dialogue", *extra])
    inputs = iter([*turns, "/salir"])
    monkeypatch.setattr("builtins.input", lambda: next(inputs))
    main()
    return capsys.readouterr().out.lower()


@pytest.mark.parametrize("reply", ["Oboe.", "El oboe", "Mirta aprende a tocar el oboe."])
def test_answer_survives_reopening_and_transfers(tmp_path, monkeypatch, capsys, reply):
    db = tmp_path / "trial.sqlite"
    out = talk(monkeypatch, capsys, db, [reply, "/ruta"], "--learn", str(LESSON))
    assert out.count("¿qué instrumento aprende mirta?") == 1
    with AssociativeEngine(db) as m:
        assert m.ask("¿Qué instrumento aprende Mirta?").text == "mirta aprende a tocar el oboe"
        assert m.sleep()["state"] == "current"
    out = talk(monkeypatch, capsys, db, [
        "Celia estudia con la maestra Luisa.",
        "La maestra Luisa enseña a tocar el arpa.",
        "¿Qué instrumento aprende Celia?"])
    assert "celia aprende a tocar el arpa" in out
    assert "¿qué instrumento aprende mirta?" not in out


def test_refusal_and_skip_do_not_teach(tmp_path, monkeypatch, capsys):
    db = tmp_path / "skip.sqlite"
    out = talk(monkeypatch, capsys, db,
               ["No sé.", "Oboe o violín.", "Renata.", "/omitir"],
               "--learn", str(LESSON))
    assert "respuesta registrada" not in out
    with AssociativeEngine(db) as m:
        assert m.initiative().question.node == "mirta"
        assert m.db.execute("SELECT count(*) FROM m8_memory").fetchone()[0] == 24


def test_missing_premise_resumes_original_question(tmp_path, monkeypatch, capsys):
    db = tmp_path / "gap.sqlite"
    out = talk(monkeypatch, capsys, db, [
        "¿Qué instrumento aprende Celia?", "La maestra Luisa enseña a tocar el arpa."],
        "--learn", str(LESSON), "--given", "Celia estudia con la maestra Luisa.")
    assert "¿qué instrumento enseña la maestra luisa?" in out
    assert "celia aprende a tocar el arpa" in out
    with AssociativeEngine(db) as m:
        # The user's temporary premise did not become a stored observation.
        assert not m.ask("¿Con qué maestra estudia Celia?").text
