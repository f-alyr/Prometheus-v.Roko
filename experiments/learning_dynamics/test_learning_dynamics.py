"""El instrumento. Los motores solo viven la semilla 139. Las de juguete comprueban el mundo, sin motores."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent


def load(name, path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,path)
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


pilot = load("learning_dynamics_pilot",HERE/"pilot.py")
control = load("learning_dynamics_control",HERE.parent/"differentiation"/"test_differentiation_pilot.py")
source,base = pilot.source,pilot.base
TOYS = range(1,4)


@pytest.fixture(scope="module")
def material():
    return pilot.Material(1)


def flat(units):
    return [s for unit in units for s in unit]


def contents(scenes):
    return [json.dumps(s.content(),sort_keys=True) for s in scenes]


def names(scenes):
    return {n for s in scenes for signals,regions in s.states
            for n in (*s.actions,*signals,*regions,*(t for i in regions.values() for t in i))}


def shape(scene):
    """La escena sin nombres."""
    return [[scene.actions.index(o) for o in scene.ops],[[list(s.values()),[list(i.values()) for i in r.values()]] for s,r in scene.states]]


# --- El mundo, sin motores. ---

def test_seeds_are_new_and_the_reserve_is_apart():
    used = {source.DEBUG,*source.RESERVED,pilot.borrowed.DEBUG,*pilot.borrowed.RESERVED,base.DEBUG,*base.RESERVED,119,*range(200,208)}
    assert pilot.DEBUG==139 and pilot.RESERVED==tuple(range(240,248)) and not used & {139,*pilot.RESERVED}


@pytest.mark.parametrize("arm",pilot.ARMS)
def test_every_scene_can_be_solved_and_the_material_is_deterministic(arm):
    one,two = (pilot.Material(2,"valores" if arm=="valores" else base.MAIN) for _ in range(2))
    lived = [s for _,units,doses,_ in one.itinerary(arm) for s in flat(units[:doses[-1]])]
    again = [s for _,units,doses,_ in two.itinerary(arm) for s in flat(units[:doses[-1]])]
    assert contents(lived)==contents(again)
    battery = one.battery(arm)
    assert contents(q for _,_,q in battery)==contents(q for _,_,q in two.battery(arm))
    for scene in map(pilot.fresh,[*lived,*(s for _,past,q in battery for s in (*past,q))]):
        assert len(scene.actions)==len(set(scene.actions))<=8 and set(scene.ops)<=set(scene.actions)
        while not scene.result:
            scene.act(min(scene.correct()))
        assert scene.result==pilot.world.SUCCESS


def test_fixed_questions_are_the_same_everywhere_and_never_lived():
    for seed in TOYS:
        whole = pilot.Material(seed)
        fixed = lambda arm: {k:contents(s for kind,past,q in pilot.Material(seed).battery(arm) if kind==k for s in (*past,q))
                             for k in pilot.KINDS[arm] if k not in pilot.TRACED}
        first,lived = fixed("diversa"),[]
        for arm in pilot.ARMS:
            if arm!="valores":
                asked = fixed(arm)
                assert all(asked[k]==first[k] for k in asked.keys() & first.keys())
                lived += [s for _,units,_,_ in whole.itinerary(arm) for s in flat(units)]
        assert not names(lived) & names(s for _,past,q in whole.fixed for s in (*past,q))
        assert Counter(k for k,_,_ in whole.battery("frecuente"))==dict(estricta=16,renombrada=8,contexto=4,transformacion=4,variacion=4,
                                                                      desconocida=4,identica=4,ancla=4,excepcion=4)
        cells = Counter(q.tag["celda"] for k,_,q in whole.fixed if k=="estricta")
        assert set(cells.values())=={4} and len(cells)==4


def test_counterexamples_reverse_the_answer(material):
    for kind,(past,),scene in [q for q in material.fixed if q[0] in ("contexto","transformacion")]:
        assert past.ops[:2]==scene.ops[:2] and past.ops[2]!=scene.ops[2] and past.actions==scene.actions
        assert (past.states[0],past.states[2])==(scene.states[0],scene.states[2]) and past.states[1]!=scene.states[1]


def test_equal_doses_have_the_declared_information(material):
    lived = {arm:material.trunk(arm) for arm in pilot.TRUNKS if arm!="valores"}
    assert all(len(units)==32 and all(len(u)==4 for u in units) for units in lived.values())
    seen = {arm:pilot.coverage(flat(units),0) for arm,units in lived.items()}
    part = lambda arm,*keys: [seen[arm][k] for k in keys]
    assert part("diversa","distintas","dominios","situaciones","excepciones")==[128,32,[32]*4,0]
    assert part("repetida","distintas","dominios","situaciones")==[4,1,[32]*4]
    assert part("superficial","dominios","situaciones")==[1,[32]*4] and seen["superficial"]["distintas"]>64
    assert part("estrecha","dominios","situaciones")==[32,[64,64,0,0]]
    assert seen["repetida"]["transformaciones"]==seen["superficial"]["transformaciones"]==seen["diversa"]["transformaciones"]
    assert seen["estrecha"]["transformaciones"]<seen["diversa"]["transformaciones"]<seen["local"]["transformaciones"]
    assert [seen[a]["excepciones"] for a in pilot.ODD]==[16,32,32,32]
    assert seen["frecuente"]["situaciones"]==[24]*4 and seen["rara"]["situaciones"]==[28]*4
    assert pilot.coverage(flat(lived["repetida"][:2]),4)["novedad"]==0 and pilot.coverage(flat(lived["diversa"][:2]),4)["novedad"]==1


def test_orders_share_their_multiset_at_the_compared_doses(material):
    for one,others in (("diversa",("bloques",)),("frecuente",("inicio","final"))):
        for other in others:
            a,b = (material.trunk(x) for x in (one,other))
            for dose in pilot.SAME:
                assert sorted(contents(flat(a[:dose])))==sorted(contents(flat(b[:dose])))
            assert contents(flat(a[:8]))!=contents(flat(b[:8]))
    blocks = [[s.tag["celda"][0] for s in flat(material.trunk("bloques")[n:n+8])] for n in (0,8)]
    assert blocks==[[True]*16+[False]*16,[False]*16+[True]*16]
    odd = {arm:[s.tag["excepcion"] for s in flat(material.trunk(arm)[:8])] for arm in ("inicio","final")}
    assert odd==dict(inicio=[True]*8+[False]*24,final=[False]*24+[True]*8)


def test_exceptions_share_mark_operation_and_domain(material):
    rare = [s for s in flat(material.trunk("frecuente")) if s.tag["excepcion"]]
    asked = [q for k,_,q in material.battery("frecuente") if k=="excepcion"]
    assert len({s.ops[2] for s in rare+asked})==1 and all(s.ops[2] not in s.ops[:2] and s.states[0][0][material.rare] for s in rare+asked)
    assert {s.tag["dominio"] for s in rare}=={material.anchor.number} and set(Counter(s.tag["celda"] for s in rare).values())=={8}
    assert not set(contents(asked)) & set(contents(rare))
    plain = [q for k,_,q in material.battery("frecuente") if k=="ancla"]
    assert [q.tag["celda"] for q in plain]==[q.tag["celda"] for q in asked]


def test_identical_questions_were_lived_first():
    for arm in pilot.TRUNKS:
        whole = pilot.Material(3,"valores" if arm=="valores" else base.MAIN)
        lived = set(contents(flat(whole.trunk(arm)[:8])))
        assert set(contents(q for k,_,q in whole.battery(arm) if k=="identica"))<=lived


@pytest.mark.parametrize("seed",TOYS)
def test_local_rules_cancel_at_every_even_dose(seed):
    whole = pilot.Material(seed)
    local,regular = whole.trunk("local"),whole.trunk("diversa")
    for a,b in zip(flat(local),flat(regular),strict=True):
        assert (a.ops[:2],a.actions,a.states,a.tag)==(b.ops[:2],b.actions,b.states,b.tag)
    for dose in range(2,33,2):
        told = Counter((s.tag["celda"],s.ops[2]==s.ops[control.pointed(s).index(True)]) for s in flat(local[:dose]))
        assert len(told)==8 and set(told.values())=={dose//2}


def test_returns_are_structural_twins_with_other_names(material):
    phases = {name:units for name,units,_,_ in material.itinerary("inversion")}
    first,back = flat(phases["practica"][:8]),flat(phases["retorno"])
    assert [shape(s) for s in first]==[shape(s) for s in back] and not names(first) & names(back)
    against = flat(phases["inversion"])
    assert all(s.ops[2]==s.ops[control.pointed(s).index(True)^s.tag["celda"][0]] or s.tag["celda"][0] is False for s in against)
    for s in against:
        at = control.pointed(s).index(True)
        assert s.ops[2]==s.ops[1-at if s.tag["celda"][0] else at]


def test_branches_share_trunk_and_lessons(material):
    plan = {arm:material.itinerary(arm) for arm in pilot.ARMS if arm!="valores"}
    for arm,(trunk,_) in pilot.BRANCHES.items():
        assert contents(flat(plan[arm][0][1]))==contents(flat(plan[trunk][0][1])) and plan[arm][0][3]==()
        assert plan[arm][0][2]==tuple(d for d in plan[trunk][0][2] if d<=pilot.FORK)  # Los mismos reinicios.
    chains = [contents(flat(units)) for a in ("cadena","cadena_local","cadena_vacia") for n,units,_,_ in plan[a] if n=="cadena"]
    assert chains[0]==chains[1]==chains[2]
    idle = flat(plan["relleno"][1][1])
    assert sum(len(s.ops) for s in idle)>pilot.borrowed.WINDOW and all(len(set(s.ops))==3 for s in idle)


# --- ¿Basta la información? El instrumento entero, con el aprendiz de control en vez de un motor. ---

class Learner(control.Learner):
    regulation = SimpleNamespace(inspect=lambda: dict(integration=dict(references=[],objects=[],steps=[])))


def pretend(folder, arm, seed=1, config="actual"):
    return pilot.course(SimpleNamespace(Integrated=Learner),SimpleNamespace(total=lambda: 0,sql=0),
                        dict(folder=str(folder),brazo=arm,seed=seed,config=config))


@pytest.fixture(scope="module")
def learned():
    """Todos los brazos con el control, una vez y cada uno en su proceso."""
    def call(arm):
        done = subprocess.run([sys.executable,"-B",__file__,arm],capture_output=True,text=True,encoding="utf-8")
        assert done.returncode==0,done.stderr[-2000:]
        return json.loads(done.stdout)
    with ThreadPoolExecutor(pilot.WORKERS) as pool:
        return dict(zip(pilot.ARMS,pool.map(call,pilot.ARMS)))


@pytest.mark.parametrize("arm",("diversa","bloques","frecuente","valores","relleno","inversion","cadena","cadena_vacia","compuesta"))
def test_the_information_is_enough(learned, arm):
    run = learned[arm]
    told = pilot.measures(run,learned[pilot.BRANCHES[arm][0]] if arm in pilot.BRANCHES else None)
    last = {k[8:]:v[-1] for k,v in told.items() if k.startswith("acierto.") and k.count(".")==1}
    assert run["violaciones"]=={} and {k:last[k] for k in last if k not in pilot.TRACED}==dict.fromkeys((k for k in last if k not in pilot.TRACED),1.0)
    if arm=="diversa":
        assert told["acierto.estricta"][0]<=.5 and told["equivalencia"][-1]==1 and told["separacion"][-1]>=.25
    if arm=="inversion":  # Se responde según la ley contraria, y se vuelve.
        assert told["otra.estricta"][3]==1


@pytest.mark.parametrize("arm",("local","estrecha"))
def test_the_controls_do_not_teach_the_whole_relation(learned, arm):
    told = pilot.measures(learned[arm])
    if arm=="estrecha":
        assert told["acierto.estricta.contexto_quieto"][-1]==1 and told["acierto.estricta.contexto_alterna"][-1]<=.25
    if arm=="local":
        assert told["acierto.estricta"][-1]<=.75


# --- Lectura de lo que el motor declara, con datos escritos a mano. ---

def test_relations_are_identified_by_content():
    def info(shift):
        i = lambda n: n+shift
        row = lambda n,action,conditions: dict(id=i(n),action=action,conditions=conditions,hits=3,misses=1,recent=[[1,1,1],[2,0,1]])
        return dict(references=[dict(id=i(1),content={"!":True,"=":False}),dict(id=i(2),content={str(i(7)):True})],
                    relations=[row(8,"1",{f"r.#{i(2)}":True}),row(7,"0",{f"r.1#{i(1)}":True,"p.1=1":True}),row(9,"1",{f"d..{i(7)}":True})])
    one,two = pilot.resolved(info(0)),pilot.resolved(info(50))
    assert [r["clave"] for r in one]==[r["clave"] for r in two] and one[0]["clave"]=="0 | p.1=1 & r.1=!"
    assert [r["superior"] for r in one]==[False,True,True] and one[0]["recientes"]==[1,2]


def test_a_reading_is_identified_like_a_stored_relation():
    contents,names = {4:{"!":True,"=":False}},{7:"0 | p.1=1"}
    assert pilot.identity("0",{"r.1#4":True,"p.1=1":True},contents,names)=="0 | p.1=1 & r.1=!"
    assert pilot.identity("0",{"d..7":True,"d.2.!=":False},contents,names)=="0 | d..<0 | p.1=1> & no d.2.!="


def told(answers="0", favor=None, relation=None, asked="1", mark=0, kept=(), twin=None):
    """Una estricta y, si se pide, otra de la misma situación."""
    more = 1 if twin is not None else 0
    row = dict(acierto=answers+"1"*more,papel="0"+"1"*more,consultada=asked+"1"*more,favor=[favor]+[twin]*more,
               relacion=[relation]+[None]*more,firma=[mark]+[mark]*more)
    return dict(sondas=row,memoria=dict(relaciones=[[k] for k in kept]))


@pytest.mark.parametrize("points,expected",(
    ([told(favor=.8)],"no_usada"),
    ([told()],"no_adquirida"),
    ([told(favor=.2)],"no_adquirida"),
    ([told(asked="0",twin=.8)],"no_consultada"),
    ([told("1",.8,0,kept=[0]),told(kept=[0])],"inaccesible"),
    ([told("1",.8,0,kept=[0]),told()],"desaparecida"),
    ([told("1",.8,0),told(kept=[0])],"inaccesible"),      # Hablaba por episodios. Ahora hay relación, y calla.
    ([told("1",.8,0),told()],"evidencia_caducada")))
def test_each_cause_follows_its_rule(points, expected):
    count = len(points[-1]["sondas"]["acierto"])
    run = dict(sondas=dict(tipos=dict(estricta=count),papel="1"*count,situacion="0"*count),claves=["k"],puntos=points)
    assert pilot.cause(run,[(run,p) for p in points],"estricta",0)==expected


def test_a_collision_is_a_limit_of_representation():
    point = told(favor=.8,twin=.8)
    run = dict(sondas=dict(tipos=dict(estricta=2),papel="10",situacion="01"),claves=[],puntos=[point])
    assert pilot.cause(run,[(run,point)],"estricta",0)=="representacion"
    point["sondas"]["firma"] = [0,1]
    assert pilot.cause(run,[(run,point)],"estricta",0)=="no_usada"


def test_regimes_follow_the_protocol():
    curve = lambda *v: pilot.regime(dict(zip(pilot.SPARSE,v,strict=True)))["regimen"]
    assert curve(.2,.5,.8,.8,.7,.8,.8)=="adquirida" and curve(.2,.5,.8,.8,.6,.8,.8)=="inestable"
    assert curve(.2,.3,.4,.4,.5,.5,.5)=="en_curso" and curve(.2,.5,.6,.6,.5,.4,.5)=="regresion"
    assert curve(.2,.4,.5,.5,.5,.5,.55)=="estancada"


def test_transitions_need_a_plateau_a_jump_and_persistence():
    assert pilot.jumps([.2,.2,.25,.8,.8,.9])==[2]
    assert pilot.jumps([.2,.3,.4,.5,.6,.7])==[]          # Gradual.
    assert pilot.jumps([.2,.2,.8,.3,.8,.8])==[]          # No se sostiene.
    assert pilot.jumps([.6,.2,.8,.8,.8,.8])==[]          # No había meseta.
    assert pilot.jumps([0,.4,.4,.4,.5,1])==[]            # Ningún salto concentra la distancia.
    assert 0<=pilot.false_alarm(.2,.8)==pilot.false_alarm(.2,.8)<=.2


# --- Motores, solo con la semilla de depuración. ---

@pytest.fixture(scope="module")
def engines(tmp_path_factory):
    return pilot.prepare(tmp_path_factory.mktemp("motores"))


@pytest.fixture(scope="module")
def runs(engines):
    """Los brazos que leen varias pruebas, a la vez."""
    jobs = [(c,arm,turn) for c in pilot.CONFIGS for arm in ("diversa","cadena","cadena_vacia") for turn in range(1+(arm=="cadena_vacia"))]
    with ThreadPoolExecutor(pilot.WORKERS) as pool:
        return dict(zip(jobs,pool.map(lambda j: pilot.launch(j[0],pilot.DEBUG,j[1],engines[j[0]]["ruta"]),jobs)))


def test_the_engines_are_the_published_ones(engines):
    known = pilot.published()["motores"]
    assert {c:engines[c]["sha256"] for c in pilot.CONFIGS}=={c:known[c]["sha256"] for c in pilot.CONFIGS}
    shown = subprocess.run(["git","rev-parse","212aeff^{commit}"],cwd=source.ROOT,capture_output=True,text=True,check=True).stdout.strip()
    assert engines["referencia"]["commit"]==shown


def test_another_engine_is_refused(tmp_path):
    known = dict(motores={c:dict(sha256="otra") for c in pilot.CONFIGS})
    with pytest.raises(RuntimeError):
        pilot.prepare(tmp_path,known)


def test_arms_are_reproducible_paired_and_clean(runs):
    for config in pilot.CONFIGS:
        assert runs[config,"cadena_vacia",0]==runs[config,"cadena_vacia",1]
    for arm in ("diversa","cadena","cadena_vacia"):
        assert runs["actual",arm,0]["entradas"]==runs["referencia",arm,0]["entradas"]
    assert not any(r["violaciones"] or r["fallos_traza"] for r in runs.values())
    spoken = [(r,p,i) for r in runs.values() for p in r["puntos"] for i,f in enumerate(p["sondas"]["favor"]) if f is not None]
    assert spoken and all(p["sondas"]["relacion"][i] is not None and "?" not in r["claves"][p["sondas"]["relacion"][i]] for r,p,i in spoken)
    own = [(r,p,i) for r,p,i in spoken if p["sondas"]["respaldo"][i]=="r" and i<16]
    assert own and all(p["sondas"]["relacion"][i] in [x[0] for x in p["memoria"]["relaciones"]] for r,p,i in own)


def test_asking_does_not_change_what_is_learned(runs):
    """La rama rehízo su tronco sin preguntar, y llegó a la misma base."""
    for config in pilot.CONFIGS:
        one,other = (runs[config,arm,0]["huella_base"] for arm in ("diversa","cadena"))
        assert one and one==other
    assert runs["actual","diversa",0]["huella_base"]!=runs["referencia","diversa",0]["huella_base"]


def test_every_measure_is_there(runs):
    new,old = (pilot.measures(runs[c,"diversa",0]) for c in ("actual","referencia"))
    assert all(len(v)==len(pilot.DOSES) for v in new.values())
    assert set(old)<set(new) and {"disponible.estricta","colision","relaciones.total"}<=set(new)-set(old)
    for n in range(len(pilot.DOSES)):  # Cada fallo tiene una sola causa.
        for kind in pilot.OPENINGS:
            assert sum(new[f"causa.{kind}.{c}"][n] for c in pilot.CAUSES)==pytest.approx(1-new[f"acierto.{kind}"][n],abs=1e-3)
        for kind in ("identica","ancla"):
            assert new[f"fallo_con_rastro.{kind}"][n]+new[f"fallo_sin_rastro.{kind}"][n]==pytest.approx(1-new[f"acierto.{kind}"][n],abs=1e-3)
    assert new["practica.trabajo_acumulado"]==sorted(new["practica.trabajo_acumulado"])
    chain = pilot.measures(runs["actual","cadena",0],runs["actual","diversa",0])
    assert chain["practica.trabajo_acumulado"][0]>new["practica.trabajo_acumulado"][8] and "uso_superior" in chain


def test_importing_loads_no_engine():
    code = ("import importlib.util,sys\ns=importlib.util.spec_from_file_location('p',sys.argv[1])\n"
            "m=importlib.util.module_from_spec(s);sys.modules['p']=m;s.loader.exec_module(m)\n"
            "print([n for n in sys.modules if n.startswith('micro_cognitive_engine')])")
    done = subprocess.run([sys.executable,"-B","-c",code,str(HERE/"pilot.py")],capture_output=True,text=True,check=True)
    assert done.stdout.strip()=="[]"


# --- Análisis completo y línea de órdenes. Nada aquí ejecuta una semilla reservada. ---

def test_the_same_engine_twice_shows_no_gain_over_itself(learned):
    runs = []
    for arm in pilot.ARMS:
        run = copy.deepcopy(learned[arm])
        for point in run["puntos"]:  # El control no paga trabajo ni declara relaciones.
            point["practica"]["trabajo"] = point["resolucion"]["trabajo"] = 1
        empty = [None]*len(run["puntos"][0]["sondas"]["firma"])
        assert all(p["sondas"]["firma"]==empty for p in run["puntos"])
        for p in run["puntos"]:
            p["sondas"]["firma"] = list(range(len(empty)))
        run["declara"] = True
        runs += [dict(run,configuracion=c,semilla=s) for s in range(8) for c in pilot.CONFIGS]
    found = pilot.analyse(runs,tuple(range(8)))
    verdict = json.loads(json.dumps(found))["criterios"]
    assert not verdict["L1_adquisicion"]["frente_a_referencia"]["cumple"] and verdict["L1_adquisicion"]["nivel"]["cumple"]
    assert not verdict["L13_composicion_lejana"]["cumple"] and verdict["L18_integridad"]["cumple"] and verdict["L17_traza"]["cumple"]
    assert verdict["L11_revision"]["cambio"]["cumple"] and verdict["L10_retencion"]["estricta"]["cumple"]
    assert found["regimenes"]["diversa"]["actual"]["estricta"]["lectura"]=="transitorio"
    runs[0] = dict(runs[0],entradas="otras")
    assert not pilot.analyse(runs,tuple(range(8)))["criterios"]["L18_integridad"]["cumple"]


def test_command_line_guards():
    for args in (["--ensayo","--check"],["--check"],[],["--ensayo","--reservas"]):
        assert subprocess.run([sys.executable,"-B",str(HERE/"pilot.py"),*args],capture_output=True).returncode==2


def test_results_are_never_overwritten(tmp_path, monkeypatch):
    asked,path = [],tmp_path/"results.json"
    monkeypatch.setattr(pilot,"RESULTS",path)
    monkeypatch.setattr(pilot,"run",lambda seeds: asked.append(seeds) or dict(criterios={},dato=1,segundos=len(asked)))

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
    assert len(asked)==1 and call("--reservas","--check")==0 and path.read_bytes()==stored
    path.write_text(json.dumps(dict(json.loads(stored),dato=2)))
    assert call("--reservas","--check")==1


if __name__=="__main__":  # Un brazo con el aprendiz de control, para `learned`.
    pilot.dumped = lambda path: path.read_text()  # Su memoria no es una base SQLite.
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(pretend(folder,sys.argv[1])))
