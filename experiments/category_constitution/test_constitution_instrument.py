"""The instrument. Engines only live seed 119. Toy seeds check the world, without engines."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent


def load():
    name = "category_constitution_pilot"  # Every pilot is called pilot.py: none is imported by that name.
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,HERE/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


pilot = load()
source = pilot.source


@pytest.fixture(scope="module")
def engines(tmp_path_factory):
    return pilot.prepare(tmp_path_factory.mktemp("motores"))


@pytest.fixture(scope="module")
def probes(engines):
    """The debug probes that several tests read, at the same time."""
    old,new = (engines[c]["ruta"] for c in pilot.CONFIGS)
    jobs = {(n,f):(c,pilot.DEBUG,f,"relacional",e) for f in pilot.FAMILIES
            for n,c,e in (("referencia","referencia",old),("actual","actual",new))}
    jobs["gemela","lugares"] = ("actual",pilot.DEBUG,"lugares","relacional",old)
    jobs["otra_vez","lugares"] = ("actual",pilot.DEBUG,"lugares","relacional",new)
    with ThreadPoolExecutor(source.WORKERS) as pool:
        return dict(zip(jobs,pool.map(lambda j: pilot.launch_probe(*j),jobs.values())))


# --- The world, without engines. ---

class Fake:
    """Keeps all that an agent receives. Its first choice is always the same."""

    def __init__(self, seen):
        self.seen,self.regulation = seen,None

    def begin(self):
        pass

    def decide(self, view, only=None):
        self.seen.append(copy.deepcopy((view.signals,view.regions,view.actions,only)))
        return dict(action=only or min(view.actions),integration={})

    def abstains(self, choice):
        return False

    def predicted(self, choice):
        return {choice["action"]:.5}

    def observe(self, choice, outcome):
        self.seen.append(copy.deepcopy((outcome.accepted,outcome.progress,outcome.cost)))

    withdraw = finish = close = lambda self,*args: None


def runner(tmp_path, seen):
    adapter = SimpleNamespace(Integrated=lambda path: Fake(seen))
    return pilot.Runner(adapter,SimpleNamespace(total=lambda: 0,sql=0),tmp_path/"nada.sqlite",source.Inputs())


def play(scene):
    while not scene.result:
        scene.act(min(scene.correct()))
    return scene.prefix


def test_seeds_are_new_and_separate():
    used = {source.DEBUG,*source.RESERVED,pilot.borrowed.DEBUG,*pilot.borrowed.RESERVED}
    assert pilot.RESERVED==tuple(range(200,208)) and pilot.DEBUG==119
    assert not used & {pilot.DEBUG,*pilot.RESERVED}


def test_the_mark_decides_which_opening_returns():
    for law in (pilot.REGULAR,pilot.REVERSED):
        for kind,before,scene in pilot.Probe(1,"relacional").battery("constitucion",law):
            if kind in ("estricta","contracaso"):
                mark = next(v for k,v in scene.traits.items() if k==pilot.Probe(1,"relacional").mark)
                *opening,last = play(scene)
                assert last==opening[law[mark]]
                assert not before or play(before[0])[:2]==opening and before[0].prefix[-1]!=last


def test_strict_places_share_no_name_with_anything_lived():
    probe = pilot.Probe(1,"relacional")
    lived = {op for scenes in probe.sources() for s in scenes for op in s.actions}
    strict = [s for k,_,s in probe.battery("constitucion") if k=="estricta"]
    names = [op for s in strict for op in s.actions]
    assert len(names)==len(set(names)) and not lived & set(names)
    assert Counter(s.traits[probe.mark] for s in strict)=={True:4,False:4}


def test_the_answer_cannot_be_read_in_the_scene(tmp_path):
    """Opposite laws show the same scenes, and free steps carry no hint."""
    told = []
    for law in (pilot.REGULAR,pilot.REVERSED):
        asked = pilot.Probe(1,"relacional").battery("cambio",law)
        seen = []
        rows = runner(tmp_path,seen).ask([q for q in asked if q[0]=="estricta"],tmp_path)
        told.append(seen)
        assert all(only is None for *_,only in [x for x in seen if len(x)==4][2::3])
        assert {r["tipo"] for r in rows}=={"estricta"}
    assert told[0]==told[1]


def test_histories_differ_only_in_their_sources():
    one,other = (pilot.Probe(1,h) for h in pilot.HISTORIES)
    pairs = [(a,b) for x,y in zip(one.sources(),other.sources()) for a,b in zip(x,y)]
    assert all((a.actions,a.traits,a.regions,a.ops[:2])==(b.actions,b.traits,b.regions,b.ops[:2]) for a,b in pairs)
    assert any(a.ops!=b.ops for a,b in pairs)
    content = lambda q: [(k,s.ops,s.actions,s.traits,s.regions) for k,_,s in q]
    assert content(one.battery("constitucion"))==content(other.battery("constitucion"))
    first,second = ({n:[(s.ops,s.regions) for d in domains for s in d] for n,domains,_ in pilot.Places(1,h).segments()} for h in pilot.HISTORIES)
    assert first.pop("fuentes")!=second.pop("fuentes") and first==second


def test_the_local_history_shares_no_relation():
    """Over its domains, each mark and order asks for the first and the second equally often."""
    for seed in range(1,6):
        probe,seen = pilot.Probe(seed,"local"),Counter()
        for scenes in probe.sources():
            for s in scenes:
                if probe.rare not in s.traits:
                    seen[s.traits[probe.mark],s.ops[2]==s.ops[0]] += 1
        assert set(seen.values())=={4}


def test_a_compound_relates_its_pieces():
    for kind,_,scene in pilot.Probe(1,"relacional").battery("vacio"):
        if kind=="compuesta":
            ops = play(scene)
            closes = [ops[i+2]==ops[i] for i in (0,3,6)]
            assert closes[0] is closes[2] is not closes[1]
            assert scene.given==frozenset(range(8))


def test_interference_is_longer_than_the_window_and_says_nothing_of_the_mark():
    probe = pilot.Probe(1,"relacional")
    scenes = [s for d in probe.filler() for s in d]
    assert sum(len(s.ops) for s in scenes)>pilot.WINDOW
    assert all(probe.mark not in s.traits and len(set(s.ops))==3 for s in scenes)


def test_one_hidden_trait_decides_in_every_place():
    places = pilot.Places(1,"relacional")
    segments = {n:(d,q) for n,d,q in places.segments()}
    value = lambda s,at: s.regions[at[0]][at[1]]
    for name in ("fuentes","destino_5","destino_10","retorno"):
        for domain in segments[name][0]:
            assert len({s.ops[1] for s in domain if value(s,places.main)})==1
            assert not {s.ops[1] for s in domain if value(s,places.main)} & {s.ops[1] for s in domain if not value(s,places.main)}
    for domain in segments["recursion"][0]:
        yes = {s.ops[1] for s in domain if value(s,places.main) and value(s,places.second)}
        assert len(yes)==1 and sum(s.ops[1] in yes for s in domain)==len(domain)//2
    assert places.main[0]!=places.second[0]
    assert all(len(q)>=pilot.ASKED for n,(_,q) in segments.items() if n!="fuentes")


class Learner(Fake):
    """Positive control. From what any agent receives, it counts which opening returned under each trait.

    It knows what to look at, so it proves that the questions can be answered, not how to learn them.
    """

    def __init__(self, path):
        super().__init__([])
        self.path,self.memory = path,json.loads(path.read_text()) if path.exists() else {}

    def begin(self):
        self.past,self.tried = [],set()

    def keys(self, view):
        found = {**{k:v for k,v in view.signals.items() if not k.startswith("tras")},"presente":True}
        if len(self.past)>=3:  # The same question about the first piece: did its opening return?
            found["cierre"] = self.past[2]==self.past[0]
        return [f"{len(self.past)}|{k}={v}" for k,v in found.items()]

    def decide(self, view, only=None):
        self.asked = self.keys(view)
        votes = [self.memory[k][-4:] for k in self.asked if k in self.memory]
        best = max(votes,key=lambda v: (max(sum(v),len(v)-sum(v))/len(v),len(v)),default=[0])
        order = [] if only else [*self.past[-2:][::-1 if 2*sum(best)>len(best) else 1],*view.actions]
        action = only or next(a for a in order if a not in self.tried)
        return dict(action=action,integration={})

    def observe(self, choice, outcome):
        action = choice["action"]
        if outcome.accepted:
            if action in self.past[-2:]:
                for k in self.asked:
                    self.memory.setdefault(k,[]).append(int(action==self.past[-1]))
            self.past.append(action)
            self.tried = set()
        else:
            self.tried.add(action)

    def close(self):
        self.path.write_text(json.dumps(self.memory))


@pytest.mark.parametrize("seed",range(1,5))
def test_the_strict_questions_can_be_answered_with_what_is_received(tmp_path, seed):
    adapter = SimpleNamespace(Integrated=Learner)
    lived = pilot.Runner(adapter,SimpleNamespace(total=lambda: 0,sql=0),tmp_path/"control.json",source.Inputs())
    probe = pilot.Probe(seed,"relacional")

    def rate(moment, law=pilot.REGULAR):
        rows = lived.ask(probe.battery(moment,law),tmp_path)
        return {t:source.mean(r["acierto"] for r in rows if r["tipo"]==t) for t in ("estricta","contracaso","compuesta")}

    def go(domains):
        agent = Learner(lived.path)
        for scene in [s for d in domains for s in d]:
            lived.live(agent,scene)
        agent.close()
    before = rate("vacio")
    go(probe.sources())
    formed = rate("constitucion")
    assert before["estricta"]<=.5 and formed["estricta"]==1 and formed["contracaso"]==1
    go(probe.lessons())
    assert rate("composicion")["compuesta"]==1
    go(probe.filler())
    assert rate("interferencia")["estricta"]==1
    go(probe.ruled("cambio",pilot.CHANGED,pilot.REVERSED))
    assert rate("cambio",pilot.REVERSED)["estricta"]==1
    go(probe.ruled("retorno",pilot.BACK,pilot.REGULAR))
    assert rate("retorno")["estricta"]==1


# --- The audit of what an engine declares. ---

CASE = dict(rasgos={"ruido":True},regiones={"uno":{"a":True,"b":False}},refs={"uno":7},prefijo=["op"])


def test_names_are_resolved_in_the_case():
    ask = lambda name: pilot.resolve(name,CASE,{1:dict(content={"d.uno.a":True})})
    assert [ask(n) for n in ("s.ruido","d.uno.b","r.uno#7","r.uno#8","p.1=op","p.2=","c.#1")]==[True,False,True,False,True,True,True]
    assert ask("d.dos.a") is None and ask("c.#9") is None and ask("otro") is None


def test_a_false_trace_is_caught():
    relations = {1:dict(content={"d.uno.a":True},border=[["d.uno.a",True]])}
    fine = dict(id=1,value=True,state="approximated",residue=[["d.uno.b",False]])
    faults = lambda **change: pilot.audited({**fine,**change},CASE,relations)
    assert faults()==[]
    assert faults(value=False)==["valor"]
    assert faults(residue=[["d.uno.b",True]])==["residuo_ajeno","caso_incompleto"]
    assert faults(residue=[])==["estado","caso_incompleto"]
    assert faults(state="recognized")==["estado"] and faults(id=2)==["sin_referencia"]


# --- Engines, only with the debug seed. ---

def bare(run, *without):
    return {k:v for k,v in source.stable_part(run).items() if k not in ("configuracion",*without)}


def test_the_reference_is_the_exact_commit(engines):
    folder = Path(engines["referencia"]["ruta"])/"micro_cognitive_engine"
    shown = subprocess.run(["git","show",f"{pilot.REFERENCE}:integration.py"],cwd=source.ROOT,capture_output=True,check=True).stdout
    assert engines["referencia"]["commit"].startswith(pilot.REFERENCE) and not (folder/"experiments").exists()
    assert (folder/"integration.py").read_bytes().replace(b"\r\n",b"\n")==shown.replace(b"\r\n",b"\n")


def test_the_same_engine_under_both_names_lives_the_same_probe(probes):
    assert bare(probes["referencia","lugares"])==bare(probes["gemela","lugares"])


def test_probes_are_reproducible_and_paired(probes):
    assert source.stable_part(probes["actual","lugares"])==source.stable_part(probes["otra_vez","lugares"])
    for family in pilot.FAMILIES:
        assert probes["actual",family]["entradas"]==probes["referencia",family]["entradas"]
        assert not probes["actual",family]["violaciones"] and not probes["referencia",family]["violaciones"]


def test_every_stage_is_asked(probes):
    names = pilot.summarize_probe(probes["referencia","nombres"])
    assert set(names["aciertos"])==set(pilot.MOMENTS) and not names["traza"]["declara"]
    assert set(names["aciertos"]["constitucion"])==set(pilot.TYPES)-{"lugar"}
    assert set(names["aciertos"]["vacio"])==set(pilot.TYPES)-{"lugar","identica","excepcion"}
    places = pilot.summarize_probe(probes["referencia","lugares"])
    assert set(places["aciertos"])=={"fuentes","destino_5","destino_10","recursion","cambio","retorno"}


def test_judging_equals_shows_no_gain(probes):
    runs = {f:{c:{h:[pilot.summarize_probe(probes["referencia",f])]*8 for h in pilot.HISTORIES} for c in pilot.CONFIGS}
            for f in pilot.FAMILIES}
    verdict = pilot.judge_probe(runs)
    assert verdict["S8_integridad"]["cumple"]
    assert not any(verdict[k]["cumple"] for k in verdict if k!="S8_integridad" and not k.startswith("S5"))
    other = copy.deepcopy(runs)
    other["lugares"]["actual"]["local"] = [dict(r,entradas="otras") for r in runs["lugares"]["actual"]["local"]]
    assert not pilot.judge_probe(other)["S8_integridad"]["cumple"]


def test_the_borrowed_instrument_is_the_published_one():
    assert set(pilot.instrument())=={"integration/pilot.py","integration/world.py","integration/adapter.py","restoration/pilot.py",
                                     "category_constitution/pilot.py","category_constitution/PROTOCOL.md"}


def test_importing_loads_no_engine():
    code = ("import importlib.util,sys\ns=importlib.util.spec_from_file_location('p',sys.argv[1])\n"
            "m=importlib.util.module_from_spec(s);sys.modules['p']=m;s.loader.exec_module(m)\n"
            "print([n for n in sys.modules if n.startswith('micro_cognitive_engine')])")
    done = subprocess.run([sys.executable,"-B","-c",code,str(HERE/"pilot.py")],capture_output=True,text=True,check=True)
    assert done.stdout.strip()=="[]"


# --- Command line. No call here reaches a reserved seed. ---

def test_command_line_guards():
    for args in (["--ensayo","--check"],["--check"],[],["--ensayo","--reservas"]):
        assert subprocess.run([sys.executable,"-B",str(HERE/"pilot.py"),*args],capture_output=True).returncode==2


def test_results_are_never_overwritten(tmp_path, monkeypatch):
    asked,path = [],tmp_path/"results.json"
    monkeypatch.setattr(pilot,"RESULTS",path)
    monkeypatch.setattr(pilot,"run",lambda seeds: asked.append(seeds) or dict(criterios={},dato=1,segundos_cpu=len(asked)))

    def call(*args):
        monkeypatch.setattr(sys,"argv",["pilot.py",*args])
        return pilot.main()
    with pytest.raises(SystemExit):
        call("--reservas","--check")
    assert not asked and not path.exists()
    assert call("--reservas")==0 and asked==[pilot.RESERVED]
    stored = path.read_bytes()
    with pytest.raises(SystemExit):
        call("--reservas")
    assert len(asked)==1 and call("--reservas","--check")==0  # Only the clock differs.
    path.write_text(json.dumps(dict(json.loads(stored),dato=2)))
    changed = path.read_bytes()
    assert call("--reservas","--check")==1 and path.read_bytes()==changed
