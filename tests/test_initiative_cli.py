"""End-to-end check using the public dialogue with an isolated memory."""
from pathlib import Path
import sys

from micro_cognitive_engine.__main__ import main


def test_initiative_then_learn(tmp_path, monkeypatch, capsys):
    lesson = Path(__file__).parents[1] / "examples" / "iniciativa.txt"
    db = tmp_path / "dialogue.sqlite"
    monkeypatch.setattr(sys, "argv", [
        "prometheus", "--db", str(db), "--learn", str(lesson), "--dialogue"])
    turns = iter(["/sueño", "/sueño", "Mirta aprende a tocar el oboe.", "/sueño",
                  "Celia estudia con la maestra Luisa.",
                  "La maestra Luisa enseña a tocar el arpa.", "/sueño",
                  "¿Qué instrumento aprende Celia?", "/salir"])
    monkeypatch.setattr("builtins.input", lambda: next(turns))
    main()
    transcript = capsys.readouterr().out.lower()
    assert transcript.count("¿qué instrumento aprende mirta?") == 1
    assert "mirta aprende a tocar el oboe" not in transcript
    assert "celia aprende a tocar el arpa" in transcript

def test_sleep_opens_dialogue_with_trace_but_no_jumps_suppresses_it(tmp_path, monkeypatch, capsys):
    lesson = Path(__file__).parents[1] / "examples" / "iniciativa.txt"
    for jumps in (True, False):
        args = ["prometheus", "--db", str(tmp_path / str(jumps)), "--learn", str(lesson),
                "--sleep", "--dialogue"]
        monkeypatch.setattr(sys, "argv", args if jumps else args + ["--no-jumps"])
        turns = iter(["/ruta", "/salir"])
        monkeypatch.setattr("builtins.input", lambda: next(turns))
        main()
        transcript = capsys.readouterr().out.lower()
        assert ("¿qué instrumento aprende mirta?" in transcript) == jumps
        assert ('"operations"' in transcript) == jumps
