"""The instrument. Engines only live seed 129. Toy seeds check the world, without engines."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import copy
import importlib.util
from itertools import combinations, takewhile
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent


def load():
    name = "differentiation_pilot"  # Every pilot is called pilot.py: none is imported by that name.
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,HERE/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


pilot = load()
source = pilot.source
TOYS = range(1,4)
POINTED = ("cambios","valores")  # Families where a change points at an opening.


def moments(probe):
    """Every segment and battery of a history, by name."""
    lived,asked = defaultdict(list),{}
    for name,domains,moment,questions in probe.segments():
        lived[name] += domains
        asked[moment] = questions
    return lived,asked


def every(probe):
    lived,asked = moments(probe)
    yield from (s for domains in lived.values() for d in domains for s in d)
    yield from (s for questions in asked.values() for _,before,q in questions for s in (*before,q))


def of(questions, kind):
    return [(before,q) for k,before,q in questions if k==kind]


# --- The world, without engines. ---

def test_seeds_are_new_and_separate():
    used = {source.DEBUG,*source.RESERVED,pilot.borrowed.DEBUG,*pilot.borrowed.RESERVED,119,*range(200,208)}
    assert pilot.RESERVED==tuple(range(220,228)) and pilot.DEBUG==129
    assert not used & {pilot.DEBUG,*pilot.RESERVED}


@pytest.mark.parametrize("family,history",pilot.COURSES)
def test_every_scene_fits_the_public_limits_and_can_be_solved(family, history):
    for scene in every(pilot.Probe(1,family,history)):
        assert len({(*sorted(signals),*sorted((r,*sorted(i)) for r,i in regions.items())) for signals,regions in scene.states})==1  # Nothing appears.
        assert len(scene.actions)==len(set(scene.actions))<=8 and set(scene.ops)<=set(scene.actions)
        while not scene.result:
            scene.act(min(scene.correct()))
        assert scene.result==pilot.world.SUCCESS


def moved(scene, step):
    """Visible traits that changed after a step, read only in what was shown."""
    before,after = scene.states[step][0],scene.states[step+1][0]
    return {k for k in after if before[k] is not after[k]}


def pointed(scene, start=0):
    """Openings of a piece after which some trait changed for the only time."""
    one,other = moved(scene,start),moved(scene,start+1)
    return [bool(one-other),bool(other-one)]


def context(scene, family):
    """True if another trait stays. In `valores`, the value of the one that stays."""
    still = [v for k,v in scene.states[0][0].items() if not any(k in moved(scene,i) for i in range(2))]
    return still[0] if family=="valores" else bool(still)


@pytest.mark.parametrize("seed",TOYS)
@pytest.mark.parametrize("family",POINTED)
def test_the_change_and_its_context_decide(seed, family):
    asked = moments(pilot.Probe(seed,family,"relacional"))[1]
    for moment,law in (("constitucion",pilot.REGULAR),("cambio",pilot.REVERSED)):
        for kind,_,scene in asked.get(moment,()):
            if kind in ("estricta","renombrada","contexto","transformacion","variacion"):
                assert sum(pointed(scene))==1
                at = pointed(scene).index(True)
                assert scene.ops[2]==scene.ops[at if law[context(scene,family)] else 1-at]


def test_counterexamples_are_minimal_pairs():
    """In `cambios` only the state between the openings differs. The asked view is the same."""
    asked = moments(pilot.Probe(1,"cambios","relacional"))[1]["constitucion"]
    for kind in ("transformacion","contexto"):
        for (one,),other in of(asked,kind):
            assert (one.ops[:2],one.actions,one.states[0],one.states[2])==(other.ops[:2],other.actions,other.states[0],other.states[2])
            assert sum(one.states[1][0][k] is not v for k,v in other.states[1][0].items())==1 and one.ops[2]!=other.ops[2]


@pytest.mark.parametrize("family",pilot.FAMILIES)
def test_strict_places_share_no_name_with_anything_lived(family):
    probe = pilot.Probe(1,family,"relacional")
    lived,asked = moments(probe)
    names = lambda scenes: {n for s in scenes for signals,regions in s.states
                            for n in (*s.actions,*signals,*regions,*(t for i in regions.values() for t in i))}
    old = names(s for d in lived["fuentes"] for s in d)
    strict = [q for k in pilot.RELATED for _,q in of(asked["constitucion"],k)]
    assert old & names(strict)==({probe.mark} if family=="nombres" else set())
    assert len({a for q in strict for a in q.actions})==sum(len(q.actions) for q in strict)


def test_twins_are_the_same_scene_under_a_bijection():
    asked = moments(pilot.Probe(1,"cambios","relacional"))[1]["constitucion"]
    pairs = list(zip(*([q for _,q in of(asked,k)] for k in ("estricta","renombrada"))))
    assert len(pairs)==8 and any([a.actions.index(o) for o in a.ops]!=[b.actions.index(o) for o in b.ops] for a,b in pairs)
    for one,other in pairs:
        names = dict(zip(one.ops,other.ops))
        assert len(set(names.values()))==len(names) and not set(one.actions) & set(other.actions)
        assert [[one.ops.index(o) for o in one.ops],pointed(one)]==[[other.ops.index(o) for o in other.ops],pointed(other)]
        assert sorted(one.states[2][0].values())==sorted(other.states[2][0].values())


def test_unknown_scenes_are_resolved_by_no_lived_relation():
    asked = moments(pilot.Probe(1,"cambios","relacional"))[1]["constitucion"]
    assert all(pointed(q)==[False]*2 for _,q in of(asked,"desconocida"))
    assert Counter(len(moved(q,0)) for _,q in of(asked,"desconocida"))=={0:1,1:2,2:1}


def test_histories_differ_only_in_what_they_declare():
    one,local,back = (moments(pilot.Probe(1,"cambios",h)) for h in ("relacional","local","permutada"))
    flat = lambda run: [s for d in run[0]["fuentes"] for s in d]
    assert all((a.ops[:2],a.actions,a.states)==(b.ops[:2],b.actions,b.states) for a,b in zip(flat(one),flat(local),strict=True))
    assert any(a.ops!=b.ops for a,b in zip(flat(one),flat(local)))
    assert [s.content() for s in flat(one)]==[s.content() for s in flat(back)][::-1]
    asked = lambda run,moment: [(k,q.content()) for k,_,q in run[1][moment] if k not in pilot.KNOWN]
    for moment in ("vacio","medio","constitucion","composicion"):
        assert asked(one,moment)==asked(local,moment)
    assert asked(one,"constitucion")==asked(back,"constitucion")


@pytest.mark.parametrize("seed",TOYS)
def test_the_local_history_shares_no_relation(seed):
    seen = Counter()
    for domain in pilot.Probe(seed,"cambios","local").sources():
        for s in domain:
            if len(s.states[2][0])==2:  # Without the exceptions.
                at = pointed(s).index(True)
                seen[at,context(s,"cambios"),s.ops[2]==s.ops[at]] += 1
    assert len(seen)==8 and set(seen.values())=={pilot.SOURCES//2}


def test_exceptions_are_marked_and_asked_in_unseen_cells():
    probe = pilot.Probe(1,"cambios","relacional")
    lived,asked = moments(probe)
    odd = [s for d in lived["fuentes"] for s in d if probe.rare in s.states[0][0]]
    assert len(odd)==2 and len({s.ops[2] for s in odd})==1 and not odd[0].ops[2] in odd[0].ops[:2]
    for _,q in of(asked["constitucion"],"excepcion"):
        assert q.ops[2]==odd[0].ops[2] and q.states not in [s.states for s in odd]
    assert all(any(q.content()==s.content() for s in lived["fuentes"][-1]) for _,q in of(asked["constitucion"],"identica"))


def test_a_chain_depends_on_which_relation_held():
    """The first opening returns only after the pointed one closed in the still context, having come first."""
    asked = moments(pilot.Probe(1,"cambios","relacional"))[1]["encadenamiento"]
    first = [q.ops[3]==q.ops[0] for _,q in of(asked,"encadenada")]
    assert first==[pointed(q)[0] and context(q,"cambios") for _,q in of(asked,"encadenada")] and sum(first)==3 and len(first)==6
    assert all(q.given==frozenset(range(3)) for _,q in of(asked,"encadenada"))


def test_a_compound_relates_its_pieces():
    asked = moments(pilot.Probe(1,"cambios","relacional"))[1]["composicion"]
    places = Counter()
    for _,q in of(asked,"compuesta"):
        closes = [q.ops[i+2]==q.ops[i+pointed(q,i).index(True)] for i in (0,3,6)]
        assert closes[0] is closes[2] is not closes[1] and q.given==frozenset(range(8))
        assert not any(moved(q,i) for i in (2,5))  # A closing changes nothing: the state alone cannot tell.
        places[q.ops[2]==q.ops[0],q.ops[8]==q.ops[6]] += 1
    assert set(places.values())=={2}  # Repeating the position of the first closing is right half of the times.


def test_interference_is_longer_than_the_window_and_shows_no_relation():
    scenes = [s for d in pilot.Probe(1,"cambios","relacional").filler() for s in d]
    assert sum(len(s.ops) for s in scenes)>pilot.WINDOW
    assert all(not any(moved(s,i) for i in range(3)) and len(set(s.ops))==3 and len(s.states[0][0])==1 for s in scenes)


# --- Can the questions be answered with what is received, and only with all of it? ---

class Fake:
    """Keeps all that an agent receives. Its first choice is always the same."""
    regulation = None

    def __init__(self, seen):
        self.seen = seen

    def decide(self, view, only=None):
        self.seen.append(copy.deepcopy((view.signals,view.regions,view.actions,only)))
        return dict(action=only or min(view.actions),integration={})

    def abstains(self, choice):
        return False

    def predicted(self, choice):
        return {choice["action"]:.5}

    def observe(self, choice, outcome):
        self.seen.append(copy.deepcopy((outcome.accepted,outcome.progress,outcome.cost)))

    begin = withdraw = finish = close = lambda self,*args: None


class Learner(Fake):
    """Control of identifiability, not a configuration. It counts combinations of nameless descriptors.

    It is not told which one matters. It does know what kind of thing can be described: the place
    of an opening in its piece, whether something changed only after it, what stayed or kept
    changing, and how the previous piece closed. `blind` removes kinds, to check for shortcuts.
    """
    blind = ()

    def __init__(self, path):
        super().__init__([])
        self.path,self.memory = path,json.loads(path.read_text()) if path.exists() else {}

    def begin(self):
        self.past,self.views,self.tried = [],[],set()

    def described(self, action, end):
        """An opening within the last piece before `end`, or nothing if it is not there."""
        closing = [i for i in range(end) if self.past[i] in self.past[:i]]
        cuts = [-1,*closing]
        if closing and closing[-1]==end-1:  # Just closed: the piece is the one before the closing.
            cuts.pop()
        steps = [i for i in range(cuts[-1]+1,end) if i not in closing]
        at = next((i for i in steps if self.past[i]==action),None)
        moved = {i:{k for k,v in self.views[i+1].items() if self.views[i].get(k) is not v} for i in steps}
        own = dict(puesto=None) if at is None else dict(
            puesto=at-steps[0],solo=bool(moved[at]-set().union(*(m for i,m in moved.items() if i!=at))))
        still = [v for k,v in self.views[end].items() if not any(k in m for m in moved.values())]
        return own,dict(contexto="alterna" if moved and set.intersection(*moved.values()) else "quieto" if still else None,
                        valor=still[0] if len(still)==1 else None)

    def keys(self, action):
        end = len(self.past)
        own,around = self.described(action,end)
        around |= {f"s.{k}":v for k,v in self.views[-1].items()}
        closing = [i for i in range(end) if self.past[i] in self.past[:i]]
        phase = bool(closing) and closing[-1]==end-1
        if closing and not phase:
            around |= {f"cierre.{k}":v for k,v in self.described(self.past[closing[-1]],closing[-1])[0].items()}
        keep = lambda d: [f"{k}={v}" for k,v in d.items() if not any(b in k for b in self.blind)]
        own,around = keep(own),keep(around)
        own += ["|".join(p) for p in combinations(own,2)]
        return [f"{phase}|{k}" for k in own+[f"{a}|{b}" for a in own for b in around]]

    def value(self, action):
        """The combination with the longest unbroken run of equal outcomes speaks, so a new law can win."""
        runs = [(sum(1 for _ in takewhile(lambda x: x==v[-1],reversed(v))),v[-1]) for k in self.keys(action) if (v := self.memory.get(k))]
        rates = [(1+n*last)/(2+n) for n,last in runs]
        return max(rates,key=lambda r: abs(r-.5),default=.5)

    def decide(self, view, only=None):
        self.views.append(view.signals)
        self.values = {a:self.value(a) for a in view.actions}
        action = only or max((a for a in view.actions if a not in self.tried),key=self.values.get)
        return dict(action=action,integration={})

    def predicted(self, choice):
        return self.values

    def observe(self, choice, outcome):
        action = choice["action"]
        if not outcome.accepted:
            self.tried.add(action)
            self.views.pop()
            return
        if action in self.past:  # Something returned. The other admissible ones did not.
            for a in self.values:
                for k in self.keys(a):
                    self.memory.setdefault(k,[]).append(int(a==action))
        self.past.append(action)
        self.tried = set()

    def close(self):
        self.path.write_text(json.dumps(self.memory))


def lifetime(tmp_path, seed, family, learner=Learner, last=None):
    """Accuracy by moment and type, through the same runner that lives the engines."""
    adapter = SimpleNamespace(Integrated=learner)
    path = tmp_path/f"{learner.__name__}_{seed}.json"
    runner = pilot.Runner(adapter,SimpleNamespace(total=lambda: 0,sql=0),path,source.Inputs())
    rates,rows = {},{}
    for name,domains,moment,questions in pilot.Probe(seed,family,"relacional").segments():
        if name:
            runner.segment(domains)
        rows[moment] = runner.ask(questions,tmp_path)
        rates[moment] = pilot.by_type(rows[moment],"acierto")
        if moment==last:
            break
    return rates,rows


@pytest.mark.parametrize("family",pilot.FAMILIES)
@pytest.mark.parametrize("seed",TOYS)
def test_the_questions_can_be_answered_with_what_is_received(tmp_path, seed, family):
    rates,rows = lifetime(tmp_path,seed,family)
    assert rates["vacio"]["estricta"]<=.5
    for moment,kinds in (("constitucion",("estricta","renombrada","contexto","transformacion","variacion")),
                         ("encadenamiento",("estricta","encadenada")),("composicion",("estricta","compuesta")),
                         ("interferencia",("estricta",)),("cambio",("estricta","contexto","transformacion")),("retorno",("estricta",))):
        if moment in rates:
            assert {k:rates[moment][k] for k in kinds}==dict.fromkeys(kinds,1.0),moment
    lead = pilot.by_type(rows["constitucion"],"ventaja")
    assert lead["estricta"]-lead["desconocida"]>=.25
    assert pilot.equivalence(rows["constitucion"])==1


@pytest.mark.parametrize("hidden",(("solo",),("contexto","valor"),("puesto","solo")))
def test_no_part_of_the_relation_answers_alone(tmp_path, hidden):
    blind = type("Ciego",(Learner,),dict(blind=hidden))
    rates = [lifetime(tmp_path,s,"cambios",blind,"constitucion")[0]["constitucion"]["estricta"] for s in range(1,9)]
    assert source.mean(rates)<=.65


def test_the_answer_cannot_be_read_in_the_scene(tmp_path):
    """Opposite laws show the same scenes until the asked step, which carries no hint."""
    told = []
    for law in (pilot.REGULAR,pilot.REVERSED):
        seen = []
        adapter = SimpleNamespace(Integrated=lambda path: Fake(seen))
        runner = pilot.Runner(adapter,SimpleNamespace(total=lambda: 0,sql=0),tmp_path/"nada.json",source.Inputs())
        questions = [q for q in pilot.Probe(1,"cambios","relacional").battery("cambio",law) if q[0]=="estricta"]
        runner.ask(questions,tmp_path)
        told.append(seen)
        assert [x[3] for x in seen if len(x)==4][2::3]==[None]*8
    assert told[0]==told[1]


def test_simple_cues_carry_no_information():
    """Context, change, values, place in the list and name: none tells by itself which opening returns."""
    seen = defaultdict(Counter)
    for seed in range(1,41):
        for _,q in of(pilot.Probe(seed,"cambios","relacional").battery("constitucion"),"estricta"):
            first = q.ops[2]==q.ops[0]
            cues = dict(todas=0,contexto=context(q,"cambios"),cambio=pointed(q)[0],vistos=sum(q.states[2][0].values()),
                        lista=q.actions.index(q.ops[0])<q.actions.index(q.ops[1]),nombre=q.ops[0]<q.ops[1])
            for cue,value in cues.items():
                seen[cue,value][first] += 1
    for cue,count in seen.items():
        assert abs(count[True]/count.total()-.5)<=.1,cue


# --- The audit of what an engine declares. ---

def test_courses_are_read_as_the_contract_says():
    assert [pilot.course(v) for v in ([1,2],[1,1],[1,2,1],[1,1,2],[1,2,2],[1,1,1])]==["!","=","!=","!!","=!","=="]


def test_a_false_trace_is_caught():
    states = [(dict(x=True,y=True),dict(r=dict(z=True))),(dict(x=False,y=True),dict(r=dict(z=True)))]
    fine = dict(levels={"1":["!","="]},names={"s.x":"!","s.y":"=","d.r.z":"="})
    assert pilot.audited(fine,states)==[] and pilot.audited(dict(levels={},names={}),states[:1])==[]
    assert pilot.audited(dict(fine,levels={"1":["="]}),states)==["nivel"]
    assert pilot.audited(dict(fine,names={"s.x":"!"}),states)==["residuo"]
    assert pilot.audited(dict(levels={},names={}),states)==["sin_diferencias"]
    assert pilot.audited(dict(levels={"1":["?!"]},names={"s.x":"?!"}),[({},{}),(dict(x=True),{})])==[]


def test_only_the_reading_of_the_chosen_action_counts_as_used():
    told = lambda source,reading,conditions: pilot.declared(dict(action="a",integration=dict(
        differences={},relations=dict(a=dict(role="0",state="recognized",conditions=conditions,residue=[],reading=reading),b=None),
        readings=dict(a=dict(attention=[dict(source=source,share=.5)])))))["a"]
    assert told("procedure",{"progress":.8},{"d..7":True})["usada"] and told("procedure",{"progress":.8},{"d..7":True})["nivel"]==2
    assert not told("prefix",{"progress":.8},{})["usada"] and not told("procedure",None,None)["usada"]
    assert told("procedure",{"progress":.8},{"d.2.!!":True})["nivel"]==1
    assert pilot.declared(dict(action="a",integration={})) is None


# --- Engines, only with the debug seed. ---

@pytest.fixture(scope="module")
def engines(tmp_path_factory):
    return pilot.prepare(tmp_path_factory.mktemp("motores"))


@pytest.fixture(scope="module")
def probes(engines):
    """The debug probes that several tests read, at the same time."""
    old,new = (engines[c]["ruta"] for c in pilot.CONFIGS)
    jobs = {("referencia",f,h):("referencia",pilot.DEBUG,f,h,old) for f,h in pilot.COURSES}
    jobs |= {("actual",f,h):("actual",pilot.DEBUG,f,h,new) for f,h in pilot.COURSES}
    jobs["gemela",*pilot.COURSES[2]] = ("actual",pilot.DEBUG,*pilot.COURSES[2],old)
    jobs["otra_vez",*pilot.COURSES[2]] = ("actual",pilot.DEBUG,*pilot.COURSES[2],new)
    with ThreadPoolExecutor(source.WORKERS) as pool:
        return dict(zip(jobs,pool.map(lambda j: pilot.launch_probe(*j),jobs.values())))


def test_the_reference_is_the_exact_commit(engines):
    folder = Path(engines["referencia"]["ruta"])/"micro_cognitive_engine"
    shown = subprocess.run(["git","show",f"{pilot.REFERENCE}:integration.py"],cwd=source.ROOT,capture_output=True,check=True).stdout
    assert engines["referencia"]["commit"].startswith(pilot.REFERENCE) and not (folder/"experiments").exists()
    assert (folder/"integration.py").read_bytes().replace(b"\r\n",b"\n")==shown.replace(b"\r\n",b"\n")


def test_probes_are_reproducible_and_paired(probes):
    bare = lambda run: {k:v for k,v in source.stable_part(run).items() if k!="configuracion"}
    short = pilot.COURSES[2]
    assert bare(probes["referencia",*short])==bare(probes["gemela",*short])
    assert bare(probes["actual",*short])==bare(probes["otra_vez",*short])
    for course in pilot.COURSES:
        assert probes["actual",*course]["entradas"]==probes["referencia",*course]["entradas"]
        assert not probes["actual",*course]["violaciones"] and not probes["referencia",*course]["violaciones"]


def test_every_moment_is_asked_and_judged(probes):
    runs = {f:{h:{c:[pilot.summarize_probe(probes[c,f,h])]*8 for c in pilot.CONFIGS} for g,h in pilot.COURSES if g==f}
            for f in pilot.FAMILIES}
    rates = runs[pilot.MAIN]["relacional"]["referencia"][0]["aciertos"]
    assert {m:set(x) for m,x in rates.items()}=={m:set(x) for m,x in pilot.ASKED.items()}
    assert pilot.judge_probe(runs)["D15_integridad"]["cumple"]
    equal = {f:{h:dict(by,actual=by["referencia"]) for h,by in x.items()} for f,x in runs.items()}
    verdict = pilot.judge_probe(equal)  # The same engine twice never shows a gain.
    assert not any(verdict[k]["cumple"] for k in verdict if k[:3] in ("D1_","D2_","D3_","D4_","D5_","D7_","D8_","D9_","W1_","N1_","D14"))
    equal[pilot.MAIN]["local"]["actual"] = [dict(r,entradas="otras") for r in equal[pilot.MAIN]["local"]["actual"]]
    assert not pilot.judge_probe(equal)["D15_integridad"]["cumple"]


def test_the_borrowed_instrument_is_the_published_one():
    assert set(pilot.instrument())=={"integration/pilot.py","integration/world.py","integration/adapter.py","restoration/pilot.py",
                                     "differentiation/pilot.py","differentiation/PROTOCOL.md"}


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
