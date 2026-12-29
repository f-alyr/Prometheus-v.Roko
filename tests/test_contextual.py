import pytest
from micro_cognitive_engine import AssociativeEngine


def seed(m):
    for i in range(2):
        for a,r,b in (("a","r","b"),("b","s","c"),("a","t","c"),
                      ("d","t","e"),("e","v","f"),("d","w","f"),
                      ("g","p","h"),("j","q","k")):
            m.teach(f"ask {r} {a}{i}",f"{a}{i} {r} {b}{i}")
    m.sleep()


def test_unseen_jump_context_calibration_and_reversal(tmp_path):
    path = tmp_path/"memory.sqlite"
    args = ["x r y","y s z","z v end"]
    with AssociativeEngine(path) as m:
        seed(m)
        q = "ask w x"
        assert not m.ask(q,context=args,jumps=False).text
        assert not m.ask(q,context=args,acceptance=.8).text
        first = m.ask(q,context=args,situation="A",record=True)
        assert first.text=="x w end" and first.decisions[0].score==.75
        assert m.resolve(first.trial,"x w other")["correct"] is False
        with pytest.raises(ValueError):
            m.resolve(first.trial,"x w end")
        assert not m.ask(q,context=args,situation="A").text
        assert m.ask(q,context=args,situation="B").text=="x w end"
    with AssociativeEngine(path) as m:
        assert m.threshold("A")>m.threshold("B")
        probe = m.ask(q,context=args,situation="A",acceptance=0,record=True)
        m.resolve(probe.trial,probe.text)
        assert m.ask(q,context=args,situation="A").text=="x w end"


def test_cross_node_gap_by_feature_alignment():
    with AssociativeEngine() as m:
        seed(m)
        ctx = ["x r y","y p blue","y q round","u p blue","u q round","u s done"]
        result = m.ask("ask t x",context=ctx)
        assert result.text=="x t done"
        assert result.proof[3][0]=="bridge"
        assert not m.ask("ask t x",context=ctx,jumps=False).text
        assert not m.ask("ask t x",context=ctx[:4]+ctx[5:]).text
        assert not m.ask("ask t x",context=ctx+["u q square"]).text


def test_narrative_and_functional_projection():
    with AssociativeEngine() as m:
        m.educate("¿Dónde vive Ada? Ada vive en Vigo. ¿Dónde reside Ada? Ada reside en Vigo. "
                  "¿Dónde vive Zoe? Zoe vive en Lima. ¿Dónde reside Zoe? Zoe reside en Lima.")
        m.observe("Leo reside en Quito.")
        m.sleep()
        assert m.ask("¿Dónde vive Leo?").text=="leo vive en quito"
        assert not m.ask("¿Dónde vive Leo?",jumps=False).text
        assert m.ask("¿Dónde reside Leo?").state=="observed"
        assert m.ask("¿Dónde vive Leo?",indexed=False)==m.ask("¿Dónde vive Leo?")


def test_context_is_inferred_without_manual_scene(tmp_path):
    path = tmp_path/"local.db"
    bridge = ["x r y","y p blue","y q round","u p blue","u q round","u s done"]
    chain = ["k r l","l s o","o v p"]
    with AssociativeEngine(path) as m:
        seed(m)
        before = m.ask("ask t x",context=bridge)
        first = m.ask("ask w k",context=chain,record=True)
        assert first.text=="k w p" and before.text=="x t done"
        m.resolve(first.trial,"k w other")
    with AssociativeEngine(path) as m:
        assert not m.ask("ask w k",context=chain).text
        assert before==m.ask("ask t x",context=bridge)
        assert m.ask("ask w k",context=chain,acceptance=.725).text=="k w p"
        probe = m.ask("ask w k",context=chain,acceptance=0,record=True)
        m.resolve(probe.trial,probe.text)
        assert m.ask("ask w k",context=chain).text=="k w p"


def test_bridge_conflict_and_no_self_teaching():
    with AssociativeEngine() as m:
        seed(m)
        ctx = ["x r y","y p blue","y q round","u p blue","u q round","u s done"]
        changes = m.db.total_changes
        assert m.ask("ask t x",context=ctx+["a p blue","a q round","a s other"]).state=="conflict"
        for _ in range(10):
            assert m.ask("ask t x",context=ctx).text=="x t done"
        assert not m.ask("ask t x").text
        assert changes==m.db.total_changes
