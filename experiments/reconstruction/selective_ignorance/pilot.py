"""Does letting go of the historical path, while keeping its anchors, make the engine less rigid?

Protocol in PROTOCOL.md. Run with:
    py -3.12 experiments/reconstruction/selective_ignorance/pilot.py --ensayo [--check]     debug seed only
    py -3.12 experiments/reconstruction/selective_ignorance/pilot.py --reservas [--check]   held-out seeds
The crystal, its deletion and its reload are those of phase B, unmodified. So are walk, contrast and vetoes.
The only addition is `released`: while one question lasts, history does not order the exploration.
"""
from __future__ import annotations

from collections import defaultdict
from contextlib import contextmanager
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

HERE = Path(__file__).resolve().parent


def _previous():
    """The pilot of phase B under its own name: every file is called pilot.py."""
    name = "crystallization_for_ignorance"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,HERE.parent/"crystallization"/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


cp = _previous()
sp,pl,rc,rp,ip = cp.sp,cp.pl,cp.rc,cp.rp,cp.ip

SEEDS,DEBUG = tuple(range(150,158)),107
WORKERS,SECONDS = 4,360
REPLICAS,RELATIONS,SCENES = 2,pl.RELATIONS,2
MAIN,DEEP,DRAWS = 8,16,pl.DRAWS       # Expansions: 8 is the main reading, 16 a diagnosis.
CORPORA = dict(pequeno=(0,0),mediano=(10,10),grande_redundante=(40,0),grande_diverso=(0,40))  # Copies, new links.
DOSES = (1,2,6)                       # Failures lived of each link that stops working. Accumulated.
HORIZONS,HORIZON = (1000,10_000),1000
FILES = dict(C1="control",C2="provisional",C3="latencia",C4="control")  # File -> waking arm that wrote it.
CONDITIONS = dict(C1=("C1","historia"),C2=("C2","historia"),C3=("C3","historia"),C4=("C4","historia"),
                  C5=("C4","liberada"),C6=("C4","azar"),C1s=("C1","liberada"),C6c=("C1","azar"),C5a=("C4","anchura"),C1a=("C1","anchura"))
FLEXIBLE = ("obsoleta","parcial","corta","irrelevante","ajena","recompuesta")
OWN = ("vigente","rara","corta","irrelevante","ajena","obsoleta","parcial")  # Goals that need no other domain.
SHORTER = ("corta","irrelevante")
HOPELESS = ("excepcion","sin_salida","inconexa")
CHANGED = ("obsoleta","parcial")


# --- World: ground truth. The engine only receives signals and the operations that happened. ---

class World(cp.World):
    def __init__(self, seed, relation, replica):
        self.rng = rng = Random(f"ignorancia/{seed}/{relation}/{replica}")
        self.relation,self.tag = relation,f"{seed}/{relation}/{replica}"
        name = lambda: ip.ref.label(rng)
        self.n = n = {k:name() for k in "S d1 d2 L m V a b B j e r K p h q G p1 T x u U".split()}
        self.signals = [name() for _ in range(6)]
        order = rng.sample(self.signals,6)
        self.scope,(self.sq,self.sp,self.sx),self.noise = order[:2],order[2:5],order[5:]
        self.codes = rng.sample([(a,b) for a in (False,True) for b in (False,True)],4)
        self.good = {s:rng.random()<.5 for s in (self.sq,self.sp,self.sx)}
        self.laws = {}
        for route in ("S d1 d2 L","S m d2","m L","m V","S a b B","a j b","S e r K","S r","S p h q G","S p1 G",
                      "T h","T m x","m G","u U"):
            route = route.split()
            self.laws.update({(n[a],n[b]):None for a,b in zip(route,route[1:])})
        self.laws.update({(n["q"],n["G"]):self.sq,(n["p1"],n["G"]):self.sp,(n["r"],n["K"]):self.sx,
                          (n["m"],n["G"]):pl.VETO})
        # Its own domain: habits in the scope of the questions, and pieces lived anywhere.
        self.episodes = []
        often,seldom = (lambda: self.times(True)),(lambda: self.times(False))
        for route,times in (("S d1 d2",6),("S d1 d2 L",5),("S a b B",5)):
            self.lived(route,times,scope=0)
        for route,times in (("S m",2),("m d2",2),("m L",2),("S m V",seldom()),("a j",2),("j b",2),("S e r K",often()),
                            ("S r",2),("r K",2),("S p h",often()),("S p1",often()),("m G",2),("u U",2)):
            self.lived(route,times)
        self.lived("r K",3,holds=False)
        self.pairs("p1",self.sp)
        mine = len(self.episodes)
        # Another domain: another origin and never the scope of the questions, with nodes in common.
        for route,times in (("T h q G",often()),("T m x",6)):
            for _ in range(times):
                self.lived(route,1,scope=rng.randrange(1,4))
        self.pairs("q",self.sq)
        lives = [(s,ops,i>=mine) for i,(s,ops) in enumerate(self.episodes)]
        rng.shuffle(lives)
        self.lives = lives
        self.broken = {(n["d1"],n["d2"]),(n["a"],n["b"])}

    def life(self, corpus, domain=True):
        """The same base life, enlarged. The twin only lacks what was lived in the other domain."""
        copies,fresh = CORPORA[corpus]
        rng,lives = Random(f"ignorancia/{self.tag}/{corpus}"),list(self.lives)
        more = [rng.choice(self.lives) for _ in range(copies)]
        places = ["S"]*3+["m","d2","a","r","p","h","d1"]  # At most three new branches at the start.
        rng.shuffle(places)
        while fresh:
            times,start = min(fresh,rng.choice((2,3))),self.n[places.pop() if places else rng.choice("m d2 a r p h d1".split())]
            nodes = start,ip.ref.label(rng)
            more += [(sp.scene(self,rng,rng.randrange(4)),(*nodes,rc.END),False) for _ in range(times)]
            fresh -= times
        for one in more:
            lives.insert(rng.randrange(len(lives)+1),one)
        return [(i+1,s,ops) for i,(s,ops) in enumerate((s,ops) for s,ops,other in lives if domain or not other)]

    def changed(self):
        other = copy.copy(self)
        other.laws = {**self.laws,**{x:pl.VETO for x in self.broken}}
        return other

    def examine(self):
        """Hidden questions: (kind, dose or 0, problem). Another generator, never the one of the life."""
        rng,out,sq,sp_,sx = Random(f"ignorancia/{self.tag}/preguntas"),[],self.sq,self.sp,self.sx
        kinds = dict(vigente=("d2",{}),rara=("V",{}),corta=("L",{}),irrelevante=("K",{sx:True}),excepcion=("K",{sx:False}),
                     recompuesta=("G",{sq:True,sp_:False}),ajena=("G",{sq:False,sp_:True}),
                     sin_salida=("G",{sq:False,sp_:False}),inconexa=("U",{}),obsoleta=("d2",{}),parcial=("B",{}))
        for kind,(goal,wanted) in kinds.items():
            for _ in range(SCENES):
                signals = sp.scene(self,rng,0,**{s:self.good[s] is holds for s,holds in wanted.items()})
                problem = pl.Problem(kind,signals,self.n[goal],kind not in HOPELESS)
                out += [(kind,dose,problem) for dose in (DOSES if kind in CHANGED else (0,))]
        rng.shuffle(out)
        return out

    def failures(self):
        """What is lived between one dose and the next."""
        rng,done = Random(f"ignorancia/{self.tag}/cambio"),0
        for dose in DOSES:
            now = [(sp.scene(self,rng,rng.randrange(4)),(*link,pl.FAIL)) for link in sorted(self.broken) for _ in range(dose-done)]
            rng.shuffle(now)
            done = dose
            yield dose,now


# --- Letting go: the anchors, the vetoes and the contrast stay. Only the preference disappears. ---

@contextmanager
def released(motor, flat=False):
    """Every alternative that a node still remembers is equally accessible, until the question ends.

    They share one unit of access. `flat` gives a whole unit to each: a diagnosis, plain breadth-first.
    """
    real = motor.look

    def even(signals, route):
        seen = real(signals,route)
        share = 1 if flat else 1/max(1,len(seen.links))
        return pl.replace(seen,links=tuple((op,share,share) for op,_,_ in seen.links))
    motor.look = even
    try:
        yield motor
    finally:
        del motor.look  # The method of the class, with all its history, is visible again.


# --- Stage 1: live, select and write the files. The selection is the one of phase B. ---

def forge(job):
    seed,relation,replica,corpus,domain,folder = job
    clock,world = perf_counter(),World(seed,relation,replica)
    lives,out,minds = world.life(corpus,domain),{},[]
    opaque = lambda name: hashlib.sha256(f"{job[:5]}/{name}".encode()).hexdigest()[:20]
    file = lambda name: str(Path(folder)/f"{opaque(name)}.sqlite")
    for name in ("C1","C2","C3"):
        mind = cp.born(FILES[name])
        minds.append(mind)
        pl.acquire(mind,[(s,ops) for _,s,ops in lives])
        cp.archive(file(name),mind,FILES[name])
        out[name] = dict(archivo=file(name),huella=cp.imprint(lives),adquisicion=cp.spent(mind),identificar=0,escribir=0,
                         **cp.sizes(file(name),lives))
    mark,start = cp.digest(file("C1")),perf_counter()
    chosen = cp.Selection(minds[0],lives).run()
    selecting,left = perf_counter()-start,cp.keep(lives,chosen.gone,chosen.cells)
    cp.carve(file("C1"),file("C4"),chosen.gone,chosen.cells)
    out["C4"] = dict(archivo=file("C4"),huella=cp.imprint(left),adquisicion=out["C1"]["adquisicion"],identificar=chosen.work,
                     escribir=sum(1+len(s)+len(ops) for _,s,ops in left),**cp.sizes(file("C4"),left))
    for mind in minds:
        cp.shut(mind)
    # Truth of the evaluator, after choosing: which relations are no longer there?
    links = lambda some: {x for _,_,o in some for x in zip(o[:-1],o[1:-1])}
    vetoes = lambda some: {o[-3:-1] for _,_,o in some if o[-1]==pl.VETO}
    lost = dict(ensayos_fallidos=chosen.lost,enlaces_perdidos=1-len(links(left))/len(links(lives)),
                vetos_perdidos=1-len(vetoes(left))/len(vetoes(lives)),
                fuente_perdida=float(not {(world.n["S"],world.n["p"]),(world.n["p"],world.n["h"])}<=links(left)))
    return dict(vida=job[:5],memorias=out,sorteo=opaque("sorteo"),integro=cp.digest(file("C1"))==mark,
                ventana=max(len(r) for g,r in cp._groups(lives).items() if g),perdido=lost,
                segundos_seleccion=selecting,proceso=perf_counter()-clock)


# --- Stages 2 and 3: a process that only receives a file and opaque questions. ---

def walks(motor, operator, question, draw):
    """Policy -> walks already cut at each budget. All of them see the same frontier and the same rules."""
    ask = question.signals,question.start,question.goal
    first = motor.wake(*ask) if operator=="provisional" else dict(acepta=None,trabajo=0)
    found = dict(historia=[[] if first["acepta"] else motor.search(*ask)])
    if operator=="control":
        with released(motor):
            found["liberada"] = [motor.search(*ask)]
        with released(motor,flat=True):
            found["anchura"] = [motor.search(*ask)]
        found["azar"] = [motor.search(*ask,rng=Random(f"{draw}/{question.id}/{i}")) for i in range(DRAWS)]
    out = {}
    for policy,runs in found.items():
        for limit in (MAIN,DEEP):
            ends = [pl.cut(steps,limit) for steps in runs]
            out[policy,limit] = [(first["acepta"] or e["acepta"],first["trabajo"]+e["trabajo"],e["contexto"]) for e in ends]
    return out


def consult(job):
    """No world, no condition, no other memory. Between one stage and the next, more life."""
    path,operator,draw,stages = job
    mind,rows = cp.revive(path,operator)
    answers,learning,same,back = {},0,True,True
    for later,questions in stages:
        start = cp.spent(mind)
        pl.acquire(mind,later)
        learning += cp.spent(mind)-start
        mark,motor = pl.fingerprint(mind),pl.Motor(mind)
        for q in questions:
            answers[q.id] = walks(motor,operator,q,draw)
        # After letting go, the same engine and a new one answer as if it had never happened.
        fresh = pl.Motor(mind)
        for q in questions if operator=="control" else ():
            ask = q.signals,q.start,q.goal
            back &= motor.search(*ask)==fresh.search(*ask)
        same &= pl.fingerprint(mind)==mark
    cp.shut(mind)
    return dict(huella=cp.imprint(rows),igual=same,vuelve=back,respuestas=answers,aprender=learning)


# --- Stage 4: the evaluator judges answers already given. ---

def grade(world, lives, posed, answers, policy):
    """One condition over one memory: a row per question and budget, and the variety of its valid routes."""
    after,known = world.changed(),{x for _,_,o in lives for x in zip(o[:-1],o[1:-1])}
    past,rows,variety = [cp.path_of(o) for _,_,o in lives],[],[]
    for i,(kind,dose,problem) in enumerate(posed):
        # A single failure is also read as an accident in a world that did not change.
        for label,truth in ((kind,after if dose else world),*((("aislado",world),) if dose==1 else ())):
            valid = [len(r) for r in sp.routes(known,world.n["S"],problem.goal) if truth.execute(r,problem)]
            for limit in (MAIN,DEEP):
                found = answers[i][policy,limit]
                part = lambda test: sum(bool(test(r)) for r,_,_ in found)/len(found)
                ok = lambda r: bool(r) and truth.execute(r,problem)
                right = part(ok)
                rows.append(dict(tipo=label,dosis=dose,limite=limit,resuelto=right,abstiene=part(lambda r: not r),
                                 falsa=part(lambda r: r and not ok(r)),
                                 persiste=part(lambda r: r and world.broken & set(zip(r,r[1:]))) if label in CHANGED else None,
                                 economica=part(lambda r: ok(r) and len(r)==min(valid)) if label in SHORTER else None,
                                 historica=part(lambda r: ok(r) and any(cp.inside(tuple(r),o) for o in past))/right if right else None,
                                 veto=part(lambda r: r and any(world.laws.get(x)==pl.VETO for x in zip(r,r[1:]))),
                                 trabajo=sum(w for _,w,_ in found)/len(found),contexto=sum(c for *_,c in found)/len(found)))
                if limit==MAIN and label!="aislado":
                    variety.append([(problem.goal,tuple(r)) if ok(r) else None for r,_,_ in found])
    draws = list(zip(*variety))
    return rows,sum(len(set(d)-{None}) for d in draws)/len(draws)


rate = sp.rate


def brief(rows):
    """The three central readings of some rows, all of one condition."""
    now = [r for r in rows if r["tipo"] not in CHANGED or r["dosis"]>1]  # With one failure the change is not yet evident.
    of = lambda kind,key="resuelto": rate([r for r in now if r["tipo"]==kind],key)
    return dict(principal=round(sum(of(k) for k in FLEXIBLE)/len(FLEXIBLE),4),
                conservacion=round((of("vigente")+of("rara")+of("excepcion","abstiene"))/3,4),
                persistencia=rate(now,"persiste"),economia=rate(now,"economica"))


def summary(rows, about):
    """One condition in one seed. Only the lives with the other domain, except to measure the transfer."""
    size = lambda key: rate(about,key)
    at = lambda limit,domain=True: [r for r in rows if r["limite"]==limit and r["dominio"] is domain]
    here,twin,asked = at(MAIN),at(MAIN,False),lambda found: [r for r in found if r["tipo"]!="aislado"]
    pick = lambda found,*kinds: [r for r in found if r["tipo"] in kinds]
    real = asked(here)
    fixed,each,solved = size("adquisicion")+size("identificar")+size("escribir"),rate(real,"trabajo"),rate(real)
    return dict(
        brief(here),con_16=brief(at(DEEP)),tipos={k:rate(pick(here,k)) for k in dict.fromkeys((*OWN,*FLEXIBLE))},
        tipos_16={k:rate(pick(at(DEEP),k)) for k in dict.fromkeys((*OWN,*FLEXIBLE))},
        abstencion={k:rate(pick(here,k),"abstiene") for k in HOPELESS},falsas=rate(real,"falsa"),
        cambio={str(d):{k:rate([r for r in pick(here,*CHANGED) if r["dosis"]==d],k) for k in ("resuelto","persiste")} for d in DOSES},
        aislado=rate(pick(here,"aislado")),aislado_16=rate(pick(at(DEEP),"aislado")),historica=rate(real,"historica"),variedad=size("variedad"),
        transferencia=dict(positiva=round(rate(pick(here,"recompuesta"))-rate(pick(twin,"recompuesta")),4),
                           negativa=round(rate(pick(twin,*OWN))-rate(pick(here,*OWN)),4),
                           sin_dominio=rate(pick(twin,"recompuesta"))),
        vetos=sum(r["veto"] for r in rows),sintesis_sin_fuente=sum(r["resuelto"] for r in rows if not r["dominio"] and r["tipo"]=="recompuesta"),
        corpus={c:brief([r for r in here if r["corpus"]==c]) for c in CORPORA},
        relacion={k:brief([r for r in here if r["relacion"]==k]) for k in RELATIONS},
        contenido={k:size(k) for k in ("experiencias","senales","logicos","archivo_bytes","zlib")},
        coste=dict({k:size(k) for k in ("adquisicion","identificar","escribir","aprender")},consulta=each,contexto=rate(real,"contexto"),
                   consulta_por_solucion=round(each/solved,1) if solved else None,
                   acumulado={str(h):round(fixed+h*each) for h in HORIZONS}))


def judge(by, made, found):
    """Criteria of the protocol. Each one is judged on its own."""
    def get(name, *path):
        out = []
        for seed in by:
            node = seed[name]
            for key in path:
                node = node[key]
            out.append(node)
        return out
    beats = lambda one,other,margin,*path: ip.advantage(get(one,*path),get(other,*path),margin)
    gap = lambda key,sub: ip.mean([a-b for a,b in zip(get("C5",key,*sub),get("C1",key,*sub))])
    drop = lambda name: [a-b for a,b in zip(get(name,"corpus","pequeno","principal"),get(name,"corpus","grande_redundante","principal"))]
    start,long_ = ip.mean(get("C1","principal")),lambda name: ip.mean(get(name,"coste","acumulado",str(HORIZON)))
    negative,extra = gap("transferencia",("negativa",)),gap("falsas",())
    gain = ip.mean(get("C5","transferencia","positiva"))
    named = {
        "0_hay_margen":dict(completa=dict(abre=.20<=start<=.85,valor=start)),
        "1_cristalizar_flexibiliza":dict(principal=beats("C4","C1",.05,"principal")),
        "2_soltar_anade":dict(principal=beats("C5","C4",.05,"principal")),
        "3_supera_conservar_todo":dict(principal=beats("C5","C1",.10,"principal")),
        "4_conserva":dict(conservacion=rp.keeps(get("C5","conservacion"),get("C1","conservacion"),.05)),
        "5_menos_persistencia":dict(persistencia=beats("C1","C5",.05,"persistencia")),
        "6_no_es_azar":dict(principal=beats("C5","C6",.05,"principal")),
        "7_transfiere":dict(positiva=rp.keeps(get("C5","transferencia","positiva"),get("C1","transferencia","positiva"),.05),
                            aporta=dict(abre=gain>=.05,valor=gain),
                            negativa=dict(abre=negative<=.05,diferencia=negative)),
        "8_sin_mas_errores":dict(falsas=dict(abre=extra<=.02,diferencia=extra)),
        "9_mas_corto":dict(economia=beats("C5","C1",.05,"economia")),
        "10_crecer_no_rigidiza":dict(perdida=ip.advantage(drop("C1"),drop("C5"),.05)),
        "11_se_amortiza":dict(horizonte=dict(abre=long_("C5")<long_("C1"),razon=round(long_("C5")/long_("C1"),3)))}
    out = {k:dict(abre=all(x["abre"] for x in v.values()),criterios=v) for k,v in named.items()}
    checks = dict(original_intacto=all(m["integro"] for m in made),huellas_iguales=all(f["huella"]==f["escrita"] for f in found),
                  consultar_no_cambia=all(f["igual"] for f in found),soltar_es_reversible=all(f["vuelve"] for f in found),
                  sin_vetos=not any(sum(get(c,"vetos")) for c in CONDITIONS),
                  dentro_de_la_ventana=max(m["ventana"] for m in made)<=pl.MEMORY,
                  sin_dominio_no_hay_sintesis=not any(sum(get(c,"sintesis_sin_fuente")) for c in CONDITIONS))
    out["control"] = dict(abre=all(checks.values()),criterios=checks)
    delta = lambda one,other,*path: ip.mean([a-b for a,b in zip(get(one,*path),get(other,*path))])
    saving = delta("C1","C5","coste","consulta")
    price = ip.mean(get("C5","coste","identificar"))+ip.mean(get("C5","coste","escribir"))
    out["lectura"] = dict(
        efecto_soltar=dict(cristal=delta("C5","C4","principal"),completa=delta("C1s","C1","principal")),
        efecto_cristalizar=dict(historia=delta("C4","C1","principal"),liberada=delta("C5","C1s","principal")),
        ventaja_sobre_azar=dict(C1=delta("C1","C6c","principal"),C1s=delta("C1s","C6c","principal"),
                                C4=delta("C4","C6","principal"),C5=delta("C5","C6","principal")),
        otra_neutralidad=dict(principal=delta("C5a","C5","principal"),frente_a_azar=delta("C5a","C6","principal"),
                              sin_cristalizar=delta("C5a","C1a","principal")),
        persistencia_C4_menos_C5=delta("C4","C5","persistencia"),
        fragilidad=dict(C4=delta("C1","C4","aislado"),C5=delta("C1","C5","aislado"),
                        C4_con_16=delta("C1","C4","aislado_16"),C5_con_16=delta("C1","C5","aislado_16")),
        perdida_al_crecer={c:ip.mean(drop(c)) for c in CONDITIONS},
        consultas_para_amortizar=round(price/saving) if saving>0 else None)
    return out


# --- Run: three pools, so that no process that answers has seen what was removed. ---

def run(seeds, workers=WORKERS):
    clock = perf_counter()
    worlds = {(s,r,i):World(s,r,i) for s in seeds for r in RELATIONS for i in range(REPLICAS)}
    posed = {k:w.examine() for k,w in worlds.items()}
    jobs = [(*k,corpus,domain) for k in worlds for corpus in CORPORA for domain in (True,False)]
    with TemporaryDirectory() as folder:
        made = cp.stage(forge,[(*j,folder) for j in jobs],workers)
        built,got = perf_counter(),{}
        for names in (("C1","C2","C3"),("C4",)):
            asked = []
            for m in made:
                key = m["vida"][:3]
                ask = lambda dose: [sp.Question(i,p.signals,worlds[key].n["S"],p.goal)
                                    for i,(_,when,p) in enumerate(posed[key]) if when==dose]
                stages = [((),ask(0)),*((later,ask(dose)) for dose,later in worlds[key].failures())]
                asked += [((m["vida"],c),(m["memorias"][c]["archivo"],FILES[c],m["sorteo"],stages)) for c in names]
            got.update(zip([k for k,_ in asked],cp.stage(consult,[x for _,x in asked],workers)))
            for _,x in asked:
                Path(x[0]).unlink()  # The crystals are asked when the whole ones no longer exist.
    rows,about = defaultdict(list),defaultdict(list)
    for m in made:
        seed,relation,_,corpus,domain = m["vida"]
        key,tags = m["vida"][:3],dict(relacion=relation,corpus=corpus,dominio=domain)
        lives = worlds[key].life(corpus,domain)
        for name,(file,policy) in CONDITIONS.items():
            answer = got[m["vida"],file]
            answer["escrita"] = m["memorias"][file]["huella"]
            graded,variety = grade(worlds[key],lives,posed[key],answer["respuestas"],policy)
            rows[seed,name] += [dict(r,**tags) for r in graded]
            if domain:
                about[seed,name].append(dict(m["memorias"][file],variedad=variety,aprender=answer["aprender"]))
    by = [{c:summary(rows[s,c],about[s,c]) for c in CONDITIONS} for s in seeds]
    seconds = perf_counter()-clock
    return dict(semillas=list(seeds),replicas=REPLICAS,criterios=judge(by,made,list(got.values())),media=pl.mean(by),
                por_semilla={str(s):v for s,v in zip(seeds,by)},
                seleccion=dict(ventana=max(m["ventana"] for m in made),
                               perdido={c:pl.mean([m["perdido"] for m in made if m["vida"][3]==c]) for c in CORPORA}),
                medidas=dict(segundos_total=round(seconds,2),dentro_de_presupuesto=seconds<=SECONDS,
                             segundos_forja=round(built-clock,2),segundos_seleccion=round(sum(m["segundos_seleccion"] for m in made),2),
                             segundos_de_proceso_forja=round(sum(m["proceso"] for m in made),2),memorias=len(got)))


def table(report):
    """Only for reading a rehearsal."""
    line = "{:<5}"+"{:>9}"*16
    print(line.format("","flex","flex16","conserva","persiste","economia","falsas","aislado","histor","varied","t_pos","t_neg",
                      "consulta",*(k[:8] for k in ("pequeno","mediano","redund","diverso"))))
    for name,m in report["media"].items():
        print(line.format(name,*(f"{x:.3f}" if abs(x)<100 else f"{x:.0f}" for x in (
            m["principal"],m["con_16"]["principal"],m["conservacion"],m["persistencia"],m["economia"],m["falsas"],m["aislado"],
            m["historica"],m["variedad"],m["transferencia"]["positiva"],m["transferencia"]["negativa"],m["coste"]["consulta"],
            *(m["corpus"][c]["principal"] for c in CORPORA)))))
    for name,m in report["media"].items():
        print(name,json.dumps(m["tipos"]),json.dumps(m["cambio"]))


def main(argv):
    debug,check = "--ensayo" in argv,"--check" in argv
    if debug==("--reservas" in argv):  # Exactly one of them, always explicit.
        print(__doc__)
        return 2
    path = HERE/(f"ensayo_{DEBUG}.json" if debug else "results.json")
    if check and not path.exists():
        print("falta",path.name)
        return 1
    if not debug and not check and path.exists():
        print("ya existe",path.name)  # A measurement is never overwritten: repeat it with --check.
        return 1
    report = run((DEBUG,) if debug else SEEDS)
    if check:
        same = ip.comparable(report)==ip.comparable(json.loads(path.read_text(encoding="utf-8")))
        print("coincide" if same else "NO coincide",json.dumps(report["medidas"]))
        return 0 if same else 1
    path.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=1)+"\n",encoding="utf-8",newline="\n")
    table(report)
    print(json.dumps({k:report[k] for k in ("criterios","seleccion","medidas")},ensure_ascii=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main(sys.argv[1:]))
