"""Exercise the public dialogue, with no direct training of the regulator."""
import json

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine.metacognition import Regulation
from test_dialogue_cycle import LESSON, talk


def test_confirmation_is_useful_even_if_it_refutes_prediction(tmp_path, monkeypatch, capsys):
    db = tmp_path / "dialogue.sqlite"
    out = talk(monkeypatch, capsys, db, [
        "Mirta aprende a tocar el piano.", "/mente", "/mente"
    ], "--learn", str(LESSON))
    assert "respuesta registrada" in out
    with AssociativeEngine(db) as m:
        history = Regulation(m).history()
        questions = [e for e in history if e["family"] == "initiative"]
        assert len(questions) == 1 and questions[0]["progress"]
        assert m.ask("¿Qué instrumento aprende Mirta?").text.endswith("piano")
        assert not m.inspect()["transfers"]
        assert all(w not in json.dumps(history).lower() for w in ("mirta","piano","oboe"))
    with AssociativeEngine(db,"otra") as other:
        assert Regulation(other).history() == []


def test_no_feedback_from_silence_and_explicit_request_survives_skip(tmp_path, monkeypatch, capsys):
    db = tmp_path / "dialogue.sqlite"
    talk(monkeypatch, capsys, db, ["/salir"], "--learn", str(LESSON))
    with AssociativeEngine(db) as m:
        assert not Regulation(m).history()
    talk(monkeypatch, capsys, db, ["/omitir", "/omitir"])
    with AssociativeEngine(db) as m:
        skipped = [e for e in Regulation(m).history() if e["family"] == "initiative"]
        assert len(skipped) == 1 and not skipped[0]["progress"]
        assert m.initiative().question.node == "mirta"
    out = talk(monkeypatch, capsys, db, ["/iniciativa", "el oboe"])
    assert "¿qué instrumento aprende mirta?" in out
    assert "respuesta registrada" in out


def test_sleep_and_query_credit_are_separate_from_external_memory(tmp_path, monkeypatch, capsys):
    db = tmp_path / "dialogue.sqlite"
    out = talk(monkeypatch, capsys, db, [
        "X vive en Quito.", "Y vive en Lima.", "¿Dónde vive X?", "/mente"
    ], "--no-jumps")
    with AssociativeEngine(db) as m:
        episodes = Regulation(m).history()
        assert {e["family"] for e in episodes} >= {"sleep","query"}
        assert m.db.execute("SELECT count(*) FROM m8_memory").fetchone()[0] == 2
        assert "quito" not in json.dumps(episodes).lower()
        assert "sleep" in out
