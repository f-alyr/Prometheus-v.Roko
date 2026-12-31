"""A relation shared by several places gets a reference and comes back to the same operators."""
import json

import pytest

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine import integration as it
from micro_cognitive_engine.associative import Meter
from micro_cognitive_engine.metacognition import Regulation


@pytest.fixture
def r():
    with AssociativeEngine() as m:
        yield Regulation(m,integrated=True)


def do(r, action, ok, regions, signals=None, **options):
    """Live one step by making its action the only admissible one."""
    choice = r.choose("query",signals or {},(action,),regions=regions,**options)
    r.learn(choice,ok,1)
    return choice


def look(r, actions, regions, signals=None, **options):
    choice = r.choose("query",signals or {},actions,regions=regions,**options)
    r.discard(choice)
    return choice


def scene(n, d=None):
    """Only `d` decides. The rest varies."""
    return dict(one=dict(d=n%2==0 if d is None else d,m=n%8<4,k=n%3==0))


def opposed(r, rounds=16, law=True):
    """Each action works on one side of the same distinction."""
    for n in range(rounds):
        for action in "ab":
            do(r,action,((action=="a")==(n%2==0))==law,scene(n))


def both(r, rounds=40, actions="ab"):
    """Each action works only with an interior trait and a visible one together."""
    for n in range(rounds):
        for action in actions:
            do(r,action,n%4==0,scene(n),dict(q=n%4<2))


def relations(r):
    return r.inspect()["integration"]["constituted"]


def met(choice):
    return choice["integration"]["constituted"]


def events(choice):
    return [e["event"] for e in choice["integration"]["constitution"]]


def dump(r, table):
    """What was learned. The latest audit traces are a moving window, not evidence."""
    fields = [f for _,f,*_ in r.engine.db.execute(f"PRAGMA table_info({table})") if f!="trace"]
    return r.engine.db.execute(f"SELECT {','.join(fields)} FROM {table} ORDER BY 1").fetchall()


def forget_objects(r):
    """Leave only the reading by contrast. Sources formed before the name keep their own words."""
    with r.engine.db:
        r.engine.db.execute("DELETE FROM m13_object")


# --- Formation. ---

def test_what_two_transformations_share_gets_one_reference_with_its_provenance(r):
    opposed(r,4)
    assert not relations(r)
    opposed(r)
    item, = relations(r)
    assert item["level"]==1 and item["content"].keys()=={"d.one.d"}
    assert {s["action"]:s["value"] for s in item["sources"]} in ({"a":True,"b":False},{"a":False,"b":True})
    first,second = (set(s["episodes"]) for s in item["sources"])
    assert first and second and not first & second
    assert {s["object"] for s in item["sources"]}<={o["id"] for o in r.inspect()["integration"]["objects"]}


def test_one_place_alone_or_a_trait_already_visible_names_nothing(r):
    for n in range(24):
        do(r,"a",n%2==0,scene(n))
    for n in range(24):
        for action in "xy":
            do(r,action,(action=="x")==(n%2==0),None,dict(s=n%2==0,o=n%3==0))
    assert any("s.s" in o["conditions"] for o in r.inspect()["integration"]["objects"])
    assert not relations(r)


def test_what_each_place_does_not_share_is_kept(r):
    both(r)
    first = relations(r)[0]
    assert first["content"]=={"d.one.d":True}
    assert [s["rest"] for s in first["sources"]]==[{"s.q":True}]*2


# --- The new reference feeds the same operators. ---

def test_it_enters_the_contrast_of_another_operation_without_opening_its_region(r):
    opposed(r)
    ref = relations(r)[0]["id"]
    for n in range(8):
        choice = do(r,"c",n%2==0,scene(n))
    recurred = [s for s in relations(r)[0]["sources"] if s["action"]=="c"]
    choice = look(r,("c","x"),scene(0))
    evidence = choice["integration"]["evidence"]["c"]
    assert choice["action"]=="c" and evidence["path"]==[[f"c.#{ref}","supports"]] and not evidence["opened"]
    use, = met(choice)["used"]
    assert (use["id"],use["state"],use["via"],use["anticipated"])==(ref,"recognized","object",True)
    assert recurred and any(f"c.#{ref}" in o["conditions"] for o in r.inspect()["integration"]["objects"])
    assert choice["integration"]["coverage"]["reference"]=="used"
    assert look(r,("c","x"),scene(1))["action"]=="x"


def test_naming_can_change_the_choice_that_the_same_experience_supports(monkeypatch):
    def actions(naming):
        with AssociativeEngine() as m, monkeypatch.context() as patch:
            if not naming:
                patch.setattr(it.Integration,"_common",lambda *args: None)
            r = Regulation(m,integrated=True)
            opposed(r)
            found = []
            for n in range(12):
                view = dict(scene(n),two=dict(z=n%3==0,w=n%5<2))
                choice = look(r,("c","e"),view)
                found.append((choice["action"],choice["integration"]["evidence"]["c"]["path"]))
                for action in "ce":
                    do(r,action,(action=="c")==(n%2==0),view)
            return found
    named,plain = actions(True),actions(False)
    assert any(name.startswith("c.#") for _,path in named for name,_ in path)
    assert not any(name.startswith("c.#") for _,path in plain for name,_ in path)
    right = lambda found: sum(a==("c" if n%2==0 else "e") for n,(a,_) in enumerate(found))
    assert right(named)>=right(plain)


def test_a_relation_can_contain_earlier_ones_and_be_used(r):
    both(r)
    inner,outer = relations(r)
    assert outer["level"]==2 and outer["content"]=={f"c.#{inner['id']}":True,"s.q":True}
    both(r,16,"c")
    choice = look(r,("c","x"),scene(0),dict(q=True))
    assert choice["integration"]["evidence"]["c"]["path"]==[[f"c.#{outer['id']}","supports"]]
    assert [u["level"] for u in met(choice)["used"]]==[2]
    for item in relations(r):
        assert all(int(k[3:])<item["id"] for k in item["content"] if k.startswith("c.#"))


def test_a_corrupt_cycle_is_unknown_and_never_followed(r):
    both(r)
    inner,outer = relations(r)
    with r.engine.db:
        r.engine.db.execute("UPDATE m13_relation SET content=? WHERE id=?",
                            (json.dumps({f"c.#{outer['id']}":True}),inner["id"]))
    choice = look(r,("a","b"),scene(0),dict(q=True))
    assert not met(choice)["visible"]


# --- Recognition, approximation and ignorance. ---

def test_an_exact_case_is_recognized_and_a_new_value_leaves_a_residue(r):
    opposed(r)
    same,new = look(r,("a",),scene(0)),look(r,("a",),scene(0),dict(rare=True))
    assert [(v["state"],v["residue"]) for v in met(same)["visible"]]==[("recognized",[])]
    assert [(v["state"],v["residue"]) for v in met(new)["visible"]]==[("approximated",[["s.rare",True]])]
    assert met(same)["visible"][0]["value"] is met(new)["visible"][0]["value"]


def test_a_state_that_lacks_a_named_trait_leaves_it_unresolved_not_denied(r):
    both(r)
    inner,outer = relations(r)
    seen = met(look(r,("a",),dict(two=dict(z=True)),dict(q=True)))
    assert not seen["visible"] and seen["unresolved"]==[dict(id=outer["id"],level=2,missing=[f"c.#{inner['id']}"])]
    # One contrary trait is enough to deny it.
    seen = met(look(r,("a",),dict(two=dict(z=True)),dict(q=False)))
    assert [(v["id"],v["value"]) for v in seen["visible"]]==[(outer["id"],False)]


def relearn(r, ok, signals=None):
    """One use of the relation through an operation that has no object of its own yet."""
    forget_objects(r)
    choice = do(r,"a",ok,scene(0),signals)
    assert met(choice)["used"]
    return choice


def test_an_approximation_that_fails_is_an_exception_and_keeps_its_difference(r):
    opposed(r)
    before, = relations(r)
    choice = relearn(r,False,dict(rare=True))
    after, = relations(r)
    assert events(choice)==["excepted"]
    assert (after["exceptions"],after["misses"],after["recent"])==(1,0,before["recent"])
    (_,local,residue), = after["residue"]
    assert local is False and residue==[["s.rare",True]]
    assert after["border"]==before["border"] and after["content"]==before["content"]


def test_an_approximation_that_succeeds_widens_the_frontier_and_keeps_its_difference(r):
    opposed(r)
    assert events(relearn(r,True,dict(rare=True)))[0]=="confirmed"
    item, = relations(r)
    assert ["s.rare",True] in item["border"] and item["residue"][0][1:]==[True,[["s.rare",True]]]
    assert met(look(r,("a",),scene(0),dict(rare=True)))["visible"][0]["state"]=="recognized"


def test_an_approximation_does_not_forbid(r):
    opposed(r)
    forget_objects(r)
    case = scene(15)  # Seen only once: no verdict of its own state.
    known = look(r,("a","b"),case)["integration"]
    assert known["vetoed"]=={"a":"condition"} and known["evidence"]["a"]["path"][0][0].startswith("c.#")
    with r.engine.db:
        r.engine.db.execute("UPDATE m13_relation SET border='[]'")
    assert not look(r,("a","b"),case)["integration"]["vetoed"]


# --- Revision by consequences. ---

def test_consequences_refute_it_without_erasing_it_and_it_can_recover_inverted(r):
    opposed(r)
    before, = relations(r)
    seen = []
    for n in range(32):
        for action in "ab":  # The law is now the opposite one.
            seen += events(do(r,action,(action=="b")==(n%2==0),scene(n)))
            if "latent" in seen and "recovered" not in seen:
                item, = relations(r)
                if item["latent"]:
                    assert item["content"]==before["content"] and not met(look(r,("z",),scene(n)))["visible"]
    after, = relations(r)
    assert after["id"]==before["id"] and after["misses"]>=2 and not after["latent"]
    assert seen.index("refuted")<seen.index("latent")<seen.index("inverted")<=seen.index("recovered")
    values = lambda item: {s["action"]:s["value"] for s in item["sources"]}
    assert values(after)=={a:not v for a,v in values(before).items()}


def test_only_the_relations_used_are_revised_and_each_outcome_counts_once(r):
    opposed(r)
    before, = relations(r)
    choice = do(r,"new",False,scene(0))
    assert met(choice)["visible"] and not met(choice)["used"] and not events(choice)
    assert relations(r)==[before]
    both(r)
    for item in relations(r):
        episodes = [e for e,_ in item["recent"]]
        assert len(set(episodes))==len(episodes)<=it.tr.CAPACITY


def test_an_unknown_consequence_revises_nothing(r):
    opposed(r)
    forget_objects(r)
    before = relations(r)
    choice = r.choose("query",{},("a",),regions=scene(0))
    assert met(choice)["used"]
    r.learn(choice,False,1,local=None)
    assert not events(choice) and relations(r)==before


# --- Bounds, persistence and contract. ---

def test_forming_and_using_do_not_alter_steps_or_references(r):
    opposed(r)
    before = {t:dump(r,t) for t in ("m13_step","m13_object","m13_ref","m13_relation")}
    look(r,("a","b"),scene(1))
    assert {t:dump(r,t) for t in before}==before


def test_it_survives_reopening_and_the_loss_of_its_episodes_and_contexts_do_not_mix(tmp_path):
    path = tmp_path/"m"
    with AssociativeEngine(path) as m:
        r = Regulation(m,integrated=True)
        opposed(r)
        for n in range(it.MEMORY+1):
            r.learn(r.choose("query",{f"o{n}":True},("z",)),False,1)
        assert not m.db.execute("SELECT 1 FROM m13_step WHERE action='a'").fetchone()
        kept = relations(r)
    with AssociativeEngine(path) as m:
        r = Regulation(m,integrated=True)
        assert relations(r)==kept and met(look(r,("a",),scene(0)))["visible"][0]["state"]=="recognized"
    with AssociativeEngine(path,"otro") as m:
        r = Regulation(m,integrated=True)
        assert not relations(r) and not met(look(r,("a",),scene(0)))["visible"]


def copies(r, n, named=False):
    """Fill the table with other relations. A conjunction of absent traits stays unresolved."""
    with r.engine.db:
        for i in range(n):
            content = {f"d.far.{i}":True,**({"c.#1":True} if named else {})}
            r.engine.db.execute("""INSERT INTO m13_relation(ctx,family,level,content,sources,hits,misses,exceptions,
                recent,residue,border,formed,used) SELECT ctx,family,1,?,'[]',0,0,0,'[]','[]','[]',0,0
                FROM m13_step LIMIT 1""",(json.dumps(content),))


def test_the_store_is_bounded_and_what_is_named_does_not_leave(r):
    do(r,"z",False,scene(0))
    copies(r,it.MEMORY)
    seen = []
    for n in range(16):
        for action in "ab":
            seen += events(do(r,action,(action=="a")==(n%2==0),scene(n)))
    assert seen.count("retired")==seen.count("formed")==1 and len(relations(r))==it.MEMORY
    with r.engine.db:  # Now an object names every one: nothing can leave, so nothing new is formed.
        r.engine.db.execute("DELETE FROM m13_relation WHERE id=(SELECT max(id) FROM m13_relation)")
    copies(r,1)
    for item in relations(r):
        with r.engine.db:
            r.engine.db.execute("""INSERT INTO m13_object(ctx,family,action,conditions,hits,misses,recent,used,border)
                SELECT ctx,family,'far',?,1,0,'[]',9999,'[]' FROM m13_step LIMIT 1""",(json.dumps({f"c.#{item['id']}":True}),))
    ids = [x["id"] for x in relations(r)]
    opposed(r)
    assert [x["id"] for x in relations(r)]==ids


def test_attention_admits_a_few(r):
    do(r,"z",False,scene(0))
    with r.engine.db:
        for i in range(9):
            r.engine.db.execute("""INSERT INTO m13_relation(ctx,family,level,content,sources,hits,misses,exceptions,
                recent,residue,border,formed,used) SELECT ctx,family,1,?,'[]',?,0,0,'[]','[]','[]',0,0
                FROM m13_step LIMIT 1""",(json.dumps({"d.one.d":True,"d.one.m":bool(i%2)}),i))
    visible = met(look(r,("a",),scene(0)))["visible"]
    assert [v["id"] for v in visible]==[6,7,8,9]  # The most confirmed ones.


def test_frozen_criteria_neither_form_nor_consult_and_exhaustion_falls_back(r):
    with AssociativeEngine() as m:
        frozen = Regulation(m,write_enabled=False,integrated=True)
        opposed(frozen)
        assert not dump(frozen,"m13_relation")
    opposed(r)
    poor = look(r,("a","b"),scene(0),integration_budget=1)
    assert poor["integration"]["incomplete"] and not met(poor)["visible"]
    assert poor["action"]==poor["integration"]["base_action"]
    full = look(r,("a","b"),scene(0))["integration"]["work"]
    assert full["constitution"]>0 and sum(full.values())==2*full["total"]


def test_the_traces_are_additive_serializable_and_agree_with_the_store(r):
    choice = do(r,"a",True,scene(0))
    assert met(choice)==dict(visible=[],unresolved=[],used=[]) and events(choice)==[]
    assert "constitution" not in choice["integration"]["work"]
    counted = it.Counter()
    for n in range(40):
        for action in "ab":
            choice = do(r,action,n%4==0,scene(n),dict(q=n%4<2))
            counted.update(events(choice))
            assert choice["integration"]["coverage"].keys()==set(it.CAPABILITIES)
            assert json.loads(json.dumps(choice))==choice
            stored, = r.engine.db.execute("SELECT relations FROM m13_step WHERE choice=?",(choice["id"],)).fetchone() or (None,)
            assert (json.loads(stored) if stored else [])==met(choice)["used"]
    state = r.inspect()["integration"]
    assert json.loads(json.dumps(state))==state and state["stored"]["m13_relation"]["rows"]==len(relations(r))
    totals = {k.split(".")[1]:v for k,v in state["totals"].items() if k.startswith("constitution.")}
    assert {k:v for k,v in totals.items() if k not in ("used","recognized","approximated")}==counted
    assert totals["used"]==totals["recognized"]+totals.get("approximated",0)


def test_the_callers_rollback_undoes_the_relation(r):
    opposed(r,7)
    with pytest.raises(RuntimeError):
        with r.engine.db:
            r.engine.db.execute("BEGIN")
            opposed(r)
            assert relations(r)
            raise RuntimeError
    assert not relations(r)


def test_a_store_without_the_column_is_upgraded(tmp_path):
    path = tmp_path/"m"
    with AssociativeEngine(path) as m:
        do(Regulation(m,integrated=True),"a",True,scene(0))
        with m.db:
            m.db.execute("ALTER TABLE m13_step DROP COLUMN relations")
            m.db.execute("DROP TABLE m13_relation")
    with AssociativeEngine(path) as m:
        r = Regulation(m,integrated=True)
        opposed(r)
        assert relations(r)


def test_values_are_three_and_the_fold_says_the_same():
    book = it.Contents(None,[dict(id=1,content={"s.x":True}),dict(id=2,content={"c.#1":False,"s.y":True})])
    at = lambda **signals: it.Step(signals,{},())
    value = lambda step: book.value(2,step,Meter(100))
    assert [value(at(x=False,y=True)),value(at(x=True,y=True)),value(at(x=True)),value(at(x=False))]==[True,False,False,None]
    folded = book.fold({"s.x":False,"s.y":True,"p.1=a":True})
    assert folded=={"c.#2":True,"p.1=a":True} and book.fold(folded)==folded
