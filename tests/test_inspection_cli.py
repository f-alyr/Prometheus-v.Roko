"""Public inspection must report local internal structure without raw teaching text."""
import json
import sys

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine.__main__ import main
from micro_cognitive_engine.metacognition import Regulation
from test_dialogue_cycle import talk


def test_dialogue_inspection_is_persistent_and_scoped(tmp_path, monkeypatch, capsys):
    db = tmp_path / "observations.sqlite"
    turns = []
    for n in range(6):
        turns.extend([f"where item{n} => item{n} near private{n}",
                      f"where bag{n} => bag{n} near other{n}",
                      f"where bag{n}?"])
    seen = talk(monkeypatch, capsys, db, [*turns, "/operaciones"], "--no-jumps")
    assert "bag5 near other5" in seen
    with AssociativeEngine(db) as m:
        policy = Regulation(m)
        evidence = policy.history()
        details = policy.inspect()
        assert details and evidence == policy.history()
        assert "sleep" in json.dumps(details)
        assert "private" not in json.dumps(details)
    monkeypatch.setattr(sys, "argv", ["prometheus","--db",str(db),"--operations"])
    main()
    assert json.loads(capsys.readouterr().out) == json.loads(json.dumps(details))
    with AssociativeEngine(db, "separate") as other:
        isolated = Regulation(other)
        assert not isolated.history() and isolated.inspect() != details
