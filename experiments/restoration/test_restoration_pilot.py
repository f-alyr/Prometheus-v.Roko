"""The instrument. Engines only live seed 109. Toy seeds check the world, without engines."""
from concurrent.futures import ThreadPoolExecutor
import copy
import importlib.util
import json
import sqlite3
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent


def load():
    name = "restoration_pilot"  # Every pilot is called pilot.py: none is imported by that name.
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,HERE/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


pilot = load()
source = pilot.source
world,adapter = source.sibling("world"),source.sibling("adapter")


@pytest.fixture(scope="module")
def engines(tmp_path_factory):
    return pilot.prepare(tmp_path_factory.mktemp("motores"))


@pytest.fixture(scope="module")
def lives(engines):
    """The debug life: the reference under both names and unobserved, and the current tree twice."""
    old,new = (engines[c]["ruta"] for c in pilot.CONFIGS)
    jobs = dict(referencia=(pilot.launch,"referencia",old),gemela=(pilot.launch,"restaurado",old),
                sin_observar=(source.launch,"integrado",old),actual=(pilot.launch,"restaurado",new),
                otra_vez=(pilot.launch,"restaurado",new))
    with ThreadPoolExecutor(source.WORKERS) as pool:
        return dict(zip(jobs,pool.map(lambda j: j[0](j[1],pilot.DEBUG,j[2]),jobs.values())))


def bare(life, *without):
    return {k:v for k,v in source.stable_part(life).items() if k not in ("configuracion",*without)}


# --- Parity and isolation. ---

def test_seeds_are_new_and_separate():
    used = {pilot.DEBUG,source.DEBUG,*source.RESERVED}
    assert pilot.RESERVED==tuple(range(180,188)) and pilot.DEBUG==109
    assert not used & set(pilot.RESERVED) and pilot.DEBUG!=source.DEBUG


def test_the_same_engine_under_both_names_lives_the_same_life(lives):
    assert bare(lives["referencia"])==bare(lives["gemela"])


def test_observing_changes_nothing(lives):
    assert bare(lives["referencia"],"observado")==bare(lives["sin_observar"])


def test_the_current_tree_is_sound_reproducible_and_gets_the_same_world(lives):
    life = lives["actual"]
    assert source.stable_part(life)==source.stable_part(lives["otra_vez"])
    assert life["entradas"]==lives["referencia"]["entradas"]
    summary = pilot.summarize(life,world.AUTONOMOUS)
    assert not any(summary["integridad"].values()) and not summary["excedidas"]


def test_both_configurations_are_integrated(lives):
    for name in ("referencia","actual"):
        uses = pilot.summarize(lives[name],world.AUTONOMOUS)["usos"]
        assert uses["contraste.used"] and lives[name]["trabajo"]["integracion"]


def test_the_reference_is_the_exact_commit(engines):
    folder = Path(engines["referencia"]["ruta"])/"micro_cognitive_engine"
    shown = subprocess.run(["git","show",f"{pilot.REFERENCE}:integration.py"],cwd=source.ROOT,
                           capture_output=True,check=True).stdout
    assert pilot.REFERENCE.startswith("0339d46") and not (folder/"experiments").exists()
    assert (folder/"integration.py").read_bytes().replace(b"\r\n",b"\n")==shown.replace(b"\r\n",b"\n")


def test_the_borrowed_instrument_is_the_published_one():
    assert {"integration/pilot.py","integration/world.py","integration/adapter.py","restoration/pilot.py",
            "restoration/PROTOCOL.md"}==set(pilot.instrument())


def test_importing_loads_no_engine_and_leaves_the_published_pilot_alone():
    code = ("import importlib.util,sys\n"
            "def load(n,p):\n s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s)\n"
            " sys.modules[n]=m;s.loader.exec_module(m);return m\n"
            "a=load('integration_pilot',sys.argv[1]);b=load('restoration_pilot',sys.argv[2]);b.source.STABLE='x'\n"
            "print(a.STABLE[:7],a is b.source,[n for n in sys.modules if n.startswith('micro_cognitive_engine') or n=='pilot'])")
    done = subprocess.run([sys.executable,"-B","-c",code,str(pilot.SOURCE/"pilot.py"),str(HERE/"pilot.py")],
                          capture_output=True,text=True,check=True)
    assert done.stdout.strip()=="4c813a2 False []"


# --- What engines may change. ---

def test_scope_tells_numbers_and_sleep_from_the_rest(tmp_path):
    engines = {}
    texts = dict(referencia=("SURE,AGAINST = .75,.25\nNAMES = ('a','b')\n","def sleep(self):\n    return 1\n"),
                 restaurado=("SURE,AGAINST = .7,.25\nNAMES = ('a',)\nEXTRA = 3\n","def sleep(self):  # Other comment.\n\n    return 1\n"))
    for config,(layer,memory) in texts.items():
        folder = tmp_path/config/"micro_cognitive_engine"
        folder.mkdir(parents=True)
        engines[config] = dict(ruta=str(folder.parent))
        for name,text in {"integration.py":layer,"associative.py":memory,"regulator.py":"","cycle.py":""}.items():
            (folder/name).write_text(text,encoding="utf-8")
    found = pilot.scope(engines)
    assert found["constantes_cambiadas"]=={"integration.py:SURE":[.75,.7]}
    assert found["constantes_nuevas"]=={"integration.py:EXTRA":3} and found["sueno"]==[]
    assert found["archivos"]==["associative.py","integration.py"]
    (tmp_path/"restaurado"/"micro_cognitive_engine"/"associative.py").write_text("def sleep(self):\n    return 2\n")
    assert pilot.scope(engines)["sueno"]==["associative.py:sleep"]


def test_the_reference_declares_its_window(engines):
    found = pilot.constants(Path(engines["referencia"]["ruta"])/"micro_cognitive_engine")
    assert found["metacognition.py:MEMORY"]==pilot.WINDOW and {"integration.py:SURE","integration.py:AGAINST"}<=found.keys()


# --- The observer, without engines. ---

def watched(tmp_path, moves):
    """A task of a toy seed. Each move is (action, vetoed, abstains), given the right action."""
    watch = pilot.Watch(tmp_path/"nada.sqlite")
    task = next(iter(world.Life(1).tasks("autonoma_A")))
    watch.begin_phase("autonoma_A")
    watch.begin_task(task,False)
    for move in moves:
        right, = task.correct()
        wrong = next(a for a in task.actions if a!=right)
        action,vetoed,abstains = move(right,wrong)
        choice = dict(action=action,integration=dict(vetoed=vetoed,abstain=abstains))
        before = copy.deepcopy(choice)
        assert watch.decided(choice) is None and choice==before
        if not abstains:
            watch.observed()
            task.act(action)
    return watch


def test_wrong_vetoes_are_counted_by_decision_and_by_arrival(tmp_path):
    stuck = lambda right,wrong: (wrong,{right:"condition"},False)
    fine = lambda right,wrong: (right,{wrong:"state"},False)
    rows = watched(tmp_path,[stuck,stuck,fine,stuck]).rows
    assert [r["veto_erroneo"] for r in rows]==[True,True,False,True]
    assert len({r["lugar"] for r in rows if r["veto_erroneo"]})==2
    assert [r["primero"] for r in rows]==[True,False,False,True]
    assert [r["repetida"] for r in rows]==[False,True,False,False]
    assert [r["vetos_acertados"] for r in rows]==[0,0,1,0]


def test_an_abstention_is_an_arrival_that_was_not_solved(tmp_path):
    row, = watched(tmp_path,[lambda right,wrong: (right,{right:"state",wrong:"state"},True)]).rows
    assert row["primero"] and row["valida"] and row["abstiene"] and not row["ejecutada"] and row["veto_erroneo"]


def test_abstaining_keeps_the_denominator_and_the_recount(tmp_path):
    with sqlite3.connect(tmp_path/"nada.sqlite") as db:
        db.execute("CREATE TABLE m10_episode(id INTEGER,ctx TEXT,family TEXT)")
    db.close()
    watch = watched(tmp_path,[lambda right,wrong: (right,{},False),lambda right,wrong: (right,{right:"state"},True)])
    watch.measure()
    seen = pilot.report(watch,pilot.offered(world.Life(1),("autonoma_A",)))
    common = seen["primer_intento"]["autonoma_A"]["comun"]
    assert (common["alcanzados"],common["aciertos"])==(2,1) and common["ofrecidos"]>50
    done = dict(decisiones=1,primero_comun=1,primero_bien_comun=1)
    pilot.recount(dict(fases=dict(autonoma_A=dict(tareas=[dict(done,abstenciones=1)]))),seen)
    with pytest.raises(RuntimeError):
        pilot.recount(dict(fases=dict(autonoma_A=dict(tareas=[done]))),seen)


def test_the_offer_depends_only_on_the_world():
    one,other = (pilot.offered(world.Life(2),world.AUTONOMOUS) for _ in range(2))
    kinds = [k for _,k,_ in one]
    assert one==other and kinds.count("excepcion")==7 and set(kinds)==set(pilot.FIXED)
    assert not any(p in pilot.ROUTES for p,*_ in one)


def test_measures_of_a_life_add_up(lives):
    life = lives["referencia"]
    for phase,group in life["observado"]["primer_intento"].items():
        for cell in group.values():
            assert cell["aciertos"]<=cell["alcanzados"]<=cell["ofrecidos"], phase
    veto = life["observado"]["vetos"]
    assert sum(p["decisiones"] for p in veto["lugares"])==veto["decisiones_erroneas"]
    assert len(veto["lugares"])==veto["llegadas_erroneas"]<=veto["llegadas"]
    assert set(life["observado"]["reencuentro"])==set(pilot.BACK) and len(life["observado"]["base_sha256"])==64


# --- Criteria. ---

def test_the_sign_test_ignores_ties():
    assert pilot.signs([1]*7+[-1])==.0352 and pilot.signs([1]*5+[0]*3)==.0312
    assert pilot.signs([1]*6+[-1]*2)>.05 and pilot.signs([0]*8)==1


def test_margins_need_size_and_direction():
    assert pilot.margin([.1]*8,.05)["cumple"]
    assert not pilot.margin([.01]*8,.05)["cumple"]            # Constant, but too small.
    assert not pilot.margin([.9]+[0]*7,.05)["cumple"]         # Large, but from one life.
    assert pilot.shrink([4]*8,[2]*8,.5)["cumple"] and not pilot.shrink([4]*8,[3]*8,.5)["cumple"]
    assert not pilot.shrink([0]*8,[0]*8,.5)["cumple"]         # Nothing to reduce shows nothing.


def test_judge_is_neutral_between_equals_and_blocks_forbidden_changes(lives):
    summary = [pilot.summarize(lives["referencia"],world.AUTONOMOUS)]*8
    clean = dict(archivos=[],sueno=[],constantes_cambiadas={},constantes_nuevas={})
    ask = lambda new,scoped: pilot.judge(dict(referencia=summary,restaurado=new),scoped,adapter.CAPABILITIES,world.AUTONOMOUS)
    verdict = ask(summary,clean)
    assert [k[0] for k,v in verdict.items() if not v["cumple"]]==list("RVEWTQ")
    assert set(verdict["K_coste"]["razones"].values())=={1}
    assert not ask(summary,dict(clean,sueno=["associative.py:sleep"]))["A_alcance"]["cumple"]
    assert not ask(summary,dict(clean,constantes_cambiadas={"x":[1,2]}))["A_alcance"]["cumple"]
    assert not ask([dict(s,excedidas=["m13_step"]) for s in summary],clean)["A_alcance"]["cumple"]
    other = [dict(s,entradas=dict(s["entradas"],tareas="otras")) for s in summary]
    assert not ask(other,clean)["I_integridad"]["cumple"]


# --- Command line. No call here reaches a reserved seed. ---

def test_command_line_guards():
    for args in (["--ensayo","--check"],["--check"],[],["--ensayo","--reservas"]):
        assert subprocess.run([sys.executable,"-B",str(HERE/"pilot.py"),*args],capture_output=True).returncode==2


def test_results_are_never_overwritten(tmp_path, monkeypatch, capsys):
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
    assert len(asked)==1
    assert call("--reservas","--check")==0  # Only the clock differs.
    path.write_text(json.dumps(dict(json.loads(stored),dato=2)))
    changed = path.read_bytes()
    assert call("--reservas","--check")==1 and path.read_bytes()==changed
