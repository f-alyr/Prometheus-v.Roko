from micro_cognitive_engine import AssociativeEngine


def train(m, together=True):
    for i in range(2):
        for a,r,b in (("a","sor","b"),("b","vek","c"),("a","fim","c"),
                      ("d","fim","e"),("e","nol","f"),("d","ral","f")):
            m.teach(f"ku {r} {a}{i}?",f"{a}{i} {r} {b}{i}",f"set{i}")
        if together:
            m.observe(f"d{i} sor k{i}",f"set{i}")
            m.observe(f"k{i} vek e{i}",f"set{i}")


CASE = ["u sor v", "v vek w", "w nol z"]


def test_sleep_and_recursive_proof(tmp_path):
    path = tmp_path/"m.db"
    with AssociativeEngine(path) as m:
        train(m)
        assert m.ask("ku sor a0?").state=="memory"
        assert m.ask("ku ral u?",context=CASE).state=="unknown"
        assert m.sleep(4)["state"]=="budget"
        assert not m.inspect()
        assert m.sleep()["meta"]>=1
        assert m.sleep()["cost"]==0
    with AssociativeEngine(path) as m:
        snapshot = m.inspect()
        changes = m.db.total_changes
        q = "ku ral u?"
        answer = m.ask(q,context=CASE)
        assert answer.state=="hypothesis" and answer.text=="u ral z"
        assert answer.proof[2][0]=="compose"
        assert m.ask(q,context=CASE,meta=False).text==answer.text
        assert m.ask(q,context=CASE,inquiry=False).text==answer.text
        assert not m.ask(q,context=CASE[:1],inquiry=False).gaps
        assert not m.ask(q,context=CASE,analogy=False).text
        assert m.ask(q,context=CASE,budget=1).state=="budget"
        assert "ku vek v" in m.ask(q,context=CASE[:1]).gaps
        assert not m.ask(q).text
        assert m.inspect()==snapshot and changes==m.db.total_changes


def test_counterexample_retraction_and_copy():
    with AssociativeEngine() as m:
        train(m)
        m.sleep()
        q = "ku fim u?"
        assert m.ask(q,context=CASE).text=="u fim w"
        for a in ("k sor l","l vek n","k fim p"):
            m.observe(a,"contradiction")
        assert not m.inspect()
        m.sleep()
        assert not m.ask(q,context=CASE).text
        m.retract("contradiction")
        m.sleep()
        assert m.ask(q,context=CASE).text=="u fim w"
        m.retract("set1")
        m.sleep()
        assert not m.ask(q,context=CASE).text


def test_copies_do_not_teach_a_frame():
    with AssociativeEngine() as m:
        for i in range(10):
            m.teach("ku sor a?","a sor b",str(i))
        assert not m.sleep()["frames"]


def test_conflict_and_isolation(tmp_path):
    path = tmp_path/"memory.db"
    with AssociativeEngine(path) as m, AssociativeEngine(path,"other") as other:
        train(m)
        m.sleep()
        assert m.ask("ku fim u?",context=CASE+["v vek k"]).state=="conflict"
        assert not other.ask("ku fim u?",context=CASE).text
        assert not m.ask("ku fim u?",context=CASE[1:]).text


def test_words_are_taught_and_order_matters():
    with AssociativeEngine() as m:
        m.teach("¿Dónde vive Luz?", "Luz vive en Lima.")
        m.teach("¿Dónde vive Sara?", "Sara vive en Vigo.")
        m.observe("Ivo vive en Quito.")
        m.sleep()
        assert m.ask("¿Dónde vive Ivo?").text=="ivo vive en quito"
        assert not m.ask("¿Dónde vive Quito?").text


def test_unobserved_join_and_multiword():
    with AssociativeEngine() as m:
        train(m,False)
        assert m.sleep()["meta"]==0
        assert not m.ask("ku ral u?",context=CASE,strict=True).text
        assert m.ask("ku ral u?",context=CASE,meta=False).text=="u ral z"
        assert m.ask("ku sor san luis?",context=["san luis sor costa norte"]).text=="san luis sor costa norte"


def test_cold_budget_before_deserialization(tmp_path):
    path = tmp_path/"cold.db"
    with AssociativeEngine(path) as m:
        train(m)
        m.sleep()
    with AssociativeEngine(path) as m:
        assert m.ask("ku ral u?",budget=1).state=="budget"
        assert m._cache is None


def test_multiple_paths_can_agree_without_overriding_conflicts():
    with AssociativeEngine() as m:
        for who in ("yara","zora"):
            for role in ("flin","tram"):
                m.teach(f"ku {role} {who}",f"{who} {role} {role}{who}")
        m.sleep()
        assert m.ask("ku flin yara").text=="yara flin flinyara"
        assert m.ask("ku flin yara",context=["yara flin different"]).state=="conflict"
