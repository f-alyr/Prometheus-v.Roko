"""Does acquiring relevant relations reduce the advantage of random exploration?

Protocol in PROTOCOL.md. Run with:
    py -3.12 experiments/reconstruction/sufficiency/pilot.py --ensayo [--check]    debug seed only
    py -3.12 experiments/reconstruction/sufficiency/pilot.py --reservas | --check  held-out seeds
Worlds, laws, problems, engine, walk and contrast are those of the plasticity pilot, unmodified.
Only the corpus changes, and in two controls the encoding of the signals.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
import importlib.util
import json
from math import log2
from pathlib import Path
from random import Random
import sys
from time import perf_counter
import zlib

HERE = Path(__file__).resolve().parent


def _previous():
    """The plasticity pilot under its own name: every file is called pilot.py."""
    name = "plasticity_for_sufficiency"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,HERE.parents[1]/"plasticity"/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


pl = _previous()
rc,rp,ip = pl.rc,pl.rp,pl.ip
from micro_cognitive_engine.associative import Meter

SEEDS,DEBUG = tuple(range(130,138)),105
WORKERS,SECONDS = 4,360
REPLICAS,DENSITY,RELATIONS = 5,2,pl.RELATIONS
LIMITS,MAIN,DRAWS = pl.LIMITS,pl.MAIN,pl.DRAWS
SIZES = (5,10,20,40)          # Extra episodes. Always multiples of one cycle.
FEW,MANY = SIZES[0],SIZES[-1]
USEFUL = ("S p h","h q G","S r K","S p1","p1 G")  # One cycle: the fragments that some solution needs.
CORPORA = {"base":("base",0),
           **{f"{kind}_{n}":(kind,n) for kind in ("repetida","relevante") for n in SIZES},
           **{f"ajena_{n}":("ajena",n) for n in (FEW,MANY)},
           **{f"{kind}_{MANY}":(kind,MANY) for kind in
              ("reiterada","condicionada","irrelevante","ambigua","ausente","paridad","incompleta")},
           "paridad_0":("paridad",0),"dominio_previo":("base",0)}
TABLE = dict(A1=f"repetida_{FEW}",A2=f"repetida_{MANY}",A3=f"relevante_{FEW}",A4=f"relevante_{MANY}")
RICH = TABLE["A4"]
SAME = [c for c in CORPORA if not c.startswith("incompleta")]  # They must share the same frontier.
ENCODED = ("ausente","paridad")
POLICIES = ("vigilia","asociativa","azar","mixta")


# --- Corpora. The evaluator writes them. The engine receives them without names or purposes. ---

def scope_of(world, signals):
    return world.codes.index(tuple(signals[s] for s in world.scope))


def scene(world, rng, scope, **fixed):
    return {**{s:rng.random()<.5 for s in world.signals},**dict(zip(world.scope,world.codes[scope])),**fixed}


def ending(world, link, signals):
    """What the laws of the world make of the last link."""
    law = world.laws[link]
    return pl.VETO if law==pl.VETO else rc.END if law is None or signals[law] is world.good[law] else pl.FAIL


def episode(world, nodes, signals):
    return signals,(*nodes,ending(world,nodes[-2:],signals))


def extras(world, kind, n, rng):
    """`n` more experiences in cycles of five that start at S, h, S, S and p1, whatever the kind.

    `irrelevante` starts its fifth one at the disconnected component, because all that p1 has is useful.
    """
    names,out = world.n,[]
    walk = lambda text: tuple(names[k] for k in text.split())
    others = {names["S"]:sorted({o[:-1] for _,o in world.episodes if o[0]==names["S"]}),
              names["h"]:sorted({o[:-1] for _,o in world.episodes if o[0]==names["h"]})}
    useful = {walk(r)[:2] for r in USEFUL}
    if kind=="reiterada":
        return extras(world,"relevante",len(USEFUL),rng)*(n//len(USEFUL))
    for i in range(n):
        text,free = USEFUL[i%len(USEFUL)],rng.randrange(1,4)
        nodes,start = walk(text),names[text.split()[0]]
        if kind=="repetida":        # The same episode again: nothing new.
            out.append(rng.choice([e for e in world.episodes if e[1][0]==start]))
        elif kind=="ajena":         # The same links, more often, never in the scope of the problems.
            out.append(episode(world,nodes,scene(world,rng,free)))
        elif kind=="condicionada":  # The same links in c0, each one when the deciding signals ask for it.
            q,p = world.good[world.sq],world.good[world.sp]
            fixed = {"S p h":{world.sq:q},"S p1":{world.sq:not q,world.sp:p},
                     "S r K":{world.sq:not q,world.sp:not p}}.get(text,{})
            out.append(episode(world,nodes,{**scene(world,rng,0),**fixed}))
        elif kind=="irrelevante":   # New scenes of links that no solution needs, outside c0.
            idle = [r for r in others.get(start,()) if r[:2] not in useful and names["d1"] not in r]
            out.append(episode(world,rng.choice(idle) if idle else walk("u U"),scene(world,rng,free)))
        elif kind=="ambigua":       # In c0 everything is tried alike: more evidence, no preference.
            by = {r[:2]:r for r in others.get(start,(nodes,))}
            out.append(episode(world,by[rng.choice(sorted(by))],scene(world,rng,0)))
        else:                       # relevante, and the controls that encode it or remove its source.
            out.append(episode(world,nodes,scene(world,rng,0)))
    return out


def encode(world, signals, kind, rng):
    """How the scope reaches the engine. `ausente` loses it. `paridad` keeps it, but in no single signal."""
    if kind not in ENCODED:
        return signals
    out,(one,two) = dict(signals),world.scope
    if kind=="ausente":
        del out[one],out[two]
    else:
        out[one] = rng.random()<.5
        out[two] = out[one]^(scope_of(world,signals)==0)
    return out


def corpus(world, kind, n, tag):
    """Every corpus extends the same life. Smaller ones are contained in the larger of their kind."""
    rng = Random(f"suficiencia/{tag}/{'relevante' if kind in (*ENCODED,'incompleta') else kind}")
    order,code = Random(f"suficiencia/{tag}/orden"),Random(f"suficiencia/{tag}/{kind}/codigo")
    more = extras(world,kind,n,rng)
    lives = [(order.random(),i,e) for i,e in enumerate([*world.episodes,*more])]
    lives = [e for _,_,e in sorted(lives,key=lambda x: x[:2])]
    if kind=="incompleta":
        lives = [e for e in lives if not any(x in world.source for x in zip(e[1],e[1][1:]))]
    return lives,[(encode(world,s,kind,code),o) for s,o in lives]


# --- What the corpus contains. Computed by the evaluator, never shown. ---

def history(episodes):
    """Link -> every (signals, did it work)."""
    out = defaultdict(list)
    for signals,ops in episodes:
        links = list(zip(ops[:-1],ops[1:-1]))
        for i,link in enumerate(links):
            out[link].append((signals,i<len(links)-1 or ops[-1]==rc.END))
    return out


def routes(known, start, goal):
    """Every acyclic route of known links within the length that the walk allows."""
    after,stack = defaultdict(list),[(start,)]
    for a,b in sorted(known):
        after[a].append(b)
    while stack:
        route = stack.pop()
        for b in after[route[-1]]:
            if b==goal:
                yield *route,b
            elif b not in route and len(route)<pl.LONGEST:
                stack.append((*route,b))


def settled(past, signals):
    """Do all the laws compatible with the evidence say that this link works now?

    The class of laws is the real one: always, never, or when one signal has one value.
    """
    laws = [lambda s: True,lambda s: False,*((lambda s,k=k,v=v: s[k] is v) for k in signals for v in (False,True))]
    left = [law for law in laws if all(law(s) is ok for s,ok in past)]
    return bool(left) and all(law(signals) for law in left)


def ceiling(world, known, problem, signals):
    """Privileged reference: `alcanzable` knows the laws, `determinable` only their class."""
    found = list(routes(known,world.n["S"],problem.goal))
    return (any(world.execute(r,problem) for r in found),
            any(all(settled(known[x],signals) for x in zip(r,r[1:])) for r in found))


def entropy(counts):
    total = sum(counts)
    return -sum(c/total*log2(c/total) for c in counts if c)


def describe(world, real):
    """Content, coverage and frequency of a corpus, each on its own."""
    names,useful = world.n,{tuple(world.n[k] for k in x) for r in USEFUL for x in zip(r.split(),r.split()[1:])}
    here = {x for s,o in real if scope_of(world,s)==0 for x in zip(o[:-1],o[1:-1])}
    first = [(scope_of(world,s)==0,o[1]) for s,o in real if o[0]==names["S"]]
    side = lambda flag: [b for c,b in first if c is flag]
    h = entropy(Counter(b for _,b in first).values())
    inside = side(True)
    return dict(episodios=len(real),distintos=len({json.dumps(e,sort_keys=True) for e in real}),
                contenido=round(len(useful & history(real).keys())/len(useful),4),
                cobertura=round(len(useful & here)/len(useful),4),
                utiles_en_ambito=round(sum((names["S"],b) in useful for b in inside)/len(inside),4),
                entropia_rama=round(h,4),
                entropia_rama_dado_ambito=round(sum(len(x)/len(first)*entropy(Counter(x).values())
                                                    for x in (side(True),side(False)) if x),4),
                bytes_zlib=len(zlib.compress(json.dumps(sorted(json.dumps(e,sort_keys=True) for e in real)).encode(),9)),
                filas_S=len(first))


# --- Consultation. It receives a memory and opaque questions. Never a world or a corpus. ---

@dataclass(frozen=True)
class Question:
    id: int
    signals: dict
    start: str
    goal: str


def joined(one, two):
    """Half of the budget each: the random walk only starts if the associative one accepts nothing."""
    if one["acepta"]:
        return one
    return {k:(two[k] if k=="acepta" else max(one[k],two[k]) if k in ("agotado","profundidad") else one[k]+two[k])
            for k in one}


def consult(motor, question, tag):
    """Every policy sees the same frontier, the same rules and the same contrast."""
    ask = question.signals,question.start,question.goal
    awake = motor.wake(*ask)
    own,chance = motor.search(*ask),[motor.search(*ask,rng=Random(f"{tag}/{question.id}/{i}")) for i in range(DRAWS)]
    out = []
    for limit in LIMITS:
        half = pl.cut(own,limit//2)
        out += [("asociativa",limit,[pl.cut(own,limit)]),("azar",limit,[pl.cut(x,limit) for x in chance]),
                ("mixta",limit,[joined(half,pl.cut(x,limit//2)) for x in chance])]
    return [("vigilia",MAIN,[dict(pl.IDLE,acepta=awake["acepta"],trabajo=awake["trabajo"],agotado=0)]),*out]


def orientation(motor, question):
    """First steps in the order of the associative walk, before any budget intervenes."""
    return [op for op,_,_ in sorted(motor.look(question.signals,(question.start,)).links,key=lambda x: (-round(x[2],12),x[0]))]


def belief(motor, signals, link):
    """The number behind the verdict of `Motor.supported`."""
    past = [(frozenset((k,v) for k,v in s.items() if k in signals),op not in (pl.FAIL,pl.VETO))
            for s,op in motor.rows.get(link[1],()) if pl.before(s)==link[0]]
    return ip.pertinent(signals,past,Meter(pl.WORK))["progress"] if past else .5


def foresee(motor, signals, link):
    """What does the waking arm expect after this link?"""
    with pl.imagining(motor.mind):
        return motor.mind.predict(signals,link)


# --- One world: the same problems after every corpus. ---

FIRST = dict(conocida="r",sintesis="p",cambio_con="p1")


def pose(world):
    """The problems of the previous pilot in c0, and the solvable ones again in another scope."""
    there = dict(zip(world.scope,world.codes[1]))
    moved = [pl.replace(p,signals={**p.signals,**there}) for p in world.problems if p.kind in world.PRINCIPAL]
    return [*(("c0",p) for p in world.problems),*(("c1",p) for p in moved)]


def trials(world, tag):
    """Unseen scenes to predict the outcome of the two links that depend on a signal."""
    rng,n = Random(f"suficiencia/{tag}/pruebas"),world.n
    for node,signal in (("q",world.sq),("p1",world.sp)):
        for i in range(4):
            yield scene(world,rng,0,**{signal:bool(i%2)}),(n[node],n["G"])


def attempt(world, name, tag, seed):
    kind,n = CORPORA[name]
    clock,(real,told) = perf_counter(),corpus(world,kind,n,tag)
    mind = rc.Mind("sin_sueno",rc.Log(ip.Form("explicita",seed)))
    if name=="dominio_previo":  # Another domain, learned with rich relations. Its cost is not this one's.
        origin = pl.World(world.seed_,world.relation,DENSITY,world.replica_,"origen")
        pl.acquire(mind,corpus(origin,"relevante",MANY,tag+"/origen")[1])
    spent = lambda: mind.cost.total()+mind.log.form.cost.total()
    start = spent()
    pl.acquire(mind,told)
    learning,mark,motor = spent()-start,pl.fingerprint(mind),pl.Motor(mind)
    code,posed = Random(f"suficiencia/{tag}/{kind}/preguntas"),pose(world)
    asked = [Question(i,encode(world,p.signals,kind,code),world.n["S"],p.goal) for i,(_,p) in enumerate(posed)]
    answers = [(consult(motor,q,tag),orientation(motor,q)) for q in asked]
    tests = [(s,link,encode(world,s,kind,code)) for s,link in trials(world,tag)]
    guesses = [(foresee(motor,s,link),belief(motor,s,link)) for _,link,s in tests]
    same = pl.fingerprint(mind)==mark and spent()==start+learning
    # From here on only the evaluator: the engine has already answered.
    known,rows = history(told),[]
    closed = {x for x in known if world.laws[x]==pl.VETO}
    open_ = {x:v for x,v in known.items() if x not in closed}
    for (scope,p),q,(found,order) in zip(posed,asked,answers):
        reach,sure = ceiling(world,open_,p,q.signals)
        common = dict(corpus=name,relacion=world.relation,ambito=scope,tipo=p.kind,alcanzable=reach,determinable=sure,
                      rango=order.index(world.n[FIRST[p.kind]])+1 if p.kind in FIRST else None)
        for policy,limit,walks in found:
            valid = [bool(w["acepta"]) and world.execute(w["acepta"],p) for w in walks]
            part = lambda values: sum(values)/len(walks)
            rows.append(dict(common,politica=policy,limite=limit,resuelto=part(valid),
                             falsa=part(bool(w["acepta"]) and not ok for w,ok in zip(walks,valid)),
                             abstiene=part(not w["acepta"] for w in walks),
                             veto=sum(x in closed for w in walks for x in zip(w["acepta"] or (),(w["acepta"] or ())[1:])),
                             **{k:part(w[k] for w in walks) for k in ("exp","trabajo")}))
    truth = [ending(world,link,s) for s,link,_ in tests]
    fact = dict(corpus=name,relacion=world.relation,adquisicion=learning,memoria_igual=same,
                precision=sum(g==t for (g,_),t in zip(guesses,truth))/len(truth),
                brier=sum((b-(t==rc.END))**2 for (_,b),t in zip(guesses,truth))/len(truth),
                bytes=sum(rp.pages(db) for db in pl.databases(mind)),frontera=sorted(open_),vetados=sorted(closed),
                problemas=len(world.problems),segundos=perf_counter()-clock,**describe(world,real))
    for db in pl.databases(mind):
        db.close()
    return rows,fact


def play(job):
    seed,relation,replica = job
    world,clock,rows,facts = pl.World(seed,relation,DENSITY,replica),perf_counter(),[],[]
    world.seed_,world.replica_ = seed,replica
    for name in CORPORA:
        found,fact = attempt(world,name,f"{seed}/{relation}/{replica}",seed)
        rows += found
        facts.append(fact)
    frontier = {json.dumps([f.pop("frontera"),f.pop("vetados")]) for f in facts if f["corpus"] in SAME}
    for f in facts:
        f["misma_frontera"] = len(frontier)==1
        f.pop("frontera",None)
        f.pop("vetados",None)
    return dict(semilla=seed,filas=rows,hechos=facts,proceso=perf_counter()-clock)


# --- Measures. ---

def rate(rows, key="resuelto"):
    rows = [r[key] for r in rows if r[key] is not None]
    return round(sum(rows)/len(rows),4) if rows else None


def summary(rows, facts):
    """One corpus in one seed. The principal reading is c0 with the solvable kinds."""
    at = lambda policy,limit,scope="c0": [r for r in rows if (r["politica"],r["limite"],r["ambito"])==(policy,limit,scope)]
    main = lambda found: [r for r in found if r["tipo"] in pl.World.PRINCIPAL]
    learning = sum(f["adquisicion"] for f in facts)
    out = dict(politicas={})
    for policy in POLICIES:
        out["politicas"][policy] = {}
        for limit in LIMITS if policy!="vigilia" else (MAIN,):
            here = at(policy,limit)
            solved,work = sum(r["resuelto"] for r in here),sum(r["trabajo"] for r in here)
            out["politicas"][policy][str(limit)] = dict(
                principal=rate(main(here)),solubles=rate([r for r in here if r["tipo"] in pl.World.KINDS[:4]]),tipos={k:rate([r for r in here if r["tipo"]==k]) for k in pl.World.KINDS[:4]},
                falsas=rate(here,"falsa"),
                abstencion_justificada=rate([r for r in here if not r["alcanzable"]],"abstiene"),
                otro_ambito=rate(main(at(policy,limit,"c1"))),trabajo=rate(here,"trabajo"),
                inferencia_por_solucion=round(work/solved,1) if solved else None,
                total_por_solucion=round((work+learning)/solved,1) if solved else None)
    get = lambda policy,limit=MAIN,key="principal": out["politicas"][policy][str(limit)][key]
    asked = main(at("asociativa",MAIN))
    out.update(delta={str(k):round(get("asociativa",k)-get("azar",k),4) for k in LIMITS},
               delta_solubles=round(get("asociativa",key="solubles")-get("azar",key="solubles"),4),
               delta_otro_ambito=round(get("asociativa",key="otro_ambito")-get("azar",key="otro_ambito"),4),
               beneficio_de_mezclar_azar=round(get("mixta")-get("asociativa"),4),
               techo=rate(asked,"alcanzable"),determinable=rate(asked,"determinable"),rango=rate(asked,"rango"),
               rangos={k:rate([r for r in asked if r["tipo"]==k],"rango") for k in FIRST},
               vetos=sum(r["veto"] for r in rows),sobre_el_techo=sum(r["resuelto"]>r["alcanzable"] for r in rows),
               corpus={k:rate(facts,k) for k in ("episodios","distintos","contenido","cobertura","utiles_en_ambito",
                       "entropia_rama","entropia_rama_dado_ambito","bytes_zlib","filas_S","adquisicion","precision","brier")})
    return out


def judge(by, facts):
    """Criteria of the protocol. Each one is judged on its own."""
    def get(name, *path):
        out = []
        for seed in by:
            node = seed[name]
            for key in path:
                node = node[key]
            out.append(node)
        return out
    delta = lambda name: get(name,"delta",str(MAIN))
    own = lambda name,limit=MAIN: get(name,"politicas","asociativa",str(limit),"principal")
    beats = lambda one,other,margin: ip.advantage(one,other,margin)
    zero = [0.]*len(by)
    a1,a2,a3,a4 = (delta(TABLE[k]) for k in ("A1","A2","A3","A4"))
    rich = [((c-a)+(d-b))/2 for a,b,c,d in zip(a1,a2,a3,a4)]
    many = [((b-a)+(d-c))/2 for a,b,c,d in zip(a1,a2,a3,a4)]
    named = {
        "0_hay_ventaja_del_azar":dict(base=beats(zero,delta("base"),.05)),
        "1_la_informacion_la_reduce":dict(frente_a_base=beats(a4,delta("base"),.10)),
        "2_la_elimina":dict(asociativa_supera=beats(a4,zero,.05)),
        "3_riqueza_mas_que_cantidad":dict(efectos=beats(rich,many,.05)),
        "4_repetir_no_basta":dict(repetida=dict(abre=ip.mean([b-a for a,b in zip(a1,a2)])<=.03,
                                                diferencia=ip.mean([b-a for a,b in zip(a1,a2)]))),
        "5_no_es_solo_frecuencia":dict(frente_a_ajena=beats(a4,delta(f"ajena_{MANY}"),.05)),
        "6_informacion_independiente":dict(frente_a_reiterada=beats(a4,delta(f"reiterada_{MANY}"),.05)),
        "7_limite_representacional":dict(
            distinguir_ayuda=beats(a4,delta(f"paridad_{MANY}"),.05),
            conservar_sin_distinguir_no=dict(abre=abs(kept:=ip.mean([a-b for a,b in zip(
                delta(f"paridad_{MANY}"),delta(f"ausente_{MANY}"))]))<=.05,diferencia=kept)),
        "8_insuficiencia_persistente":dict(techo=beats(get(RICH,"techo"),own(RICH),.10)),
        "9_ganancia_neta":dict(contando_lo_habitual=beats(get(RICH,"delta_solubles"),get("base","delta_solubles"),.05))}
    out = {k:dict(abre=all(x["abre"] for x in v.values()),criterios=v) for k,v in named.items()}
    checks = dict(sin_vetos=not any(sum(get(c,"vetos")) for c in CORPORA),
                  bajo_el_techo=not any(sum(get(c,"sobre_el_techo")) for c in CORPORA),
                  misma_frontera=all(f["misma_frontera"] for f in facts),
                  memoria_igual=all(f["memoria_igual"] for f in facts),
                  dentro_de_la_ventana=max(f["filas_S"] for f in facts)<=pl.MEMORY,
                  sin_fuente_no_hay_sintesis=not any(sum(get(f"incompleta_{MANY}","politicas",p,str(k),"tipos","sintesis"))
                                                     for p in POLICIES[1:] for k in LIMITS))
    out["control"] = dict(abre=all(checks.values()),criterios=checks)
    out["lectura"] = dict(efecto_riqueza=ip.mean(rich),efecto_cantidad=ip.mean(many),
                          interaccion=ip.mean([(d-c)-(b-a) for a,b,c,d in zip(a1,a2,a3,a4)]),
                          brecha=dict(orden=ip.mean([x-y for x,y in zip(own(RICH,LIMITS[-1]),own(RICH))]),
                                      agotando=ip.mean([x-y for x,y in zip(get(RICH,"techo"),own(RICH,LIMITS[-1]))])))
    return out


def run(seeds, workers=WORKERS):
    jobs,clock = [(s,r,i) for s in seeds for r in RELATIONS for i in range(REPLICAS)],perf_counter()
    pool = ProcessPoolExecutor(workers)
    try:
        runs = list(pool.map(play,jobs,timeout=SECONDS))
    finally:
        pool.shutdown(wait=False,cancel_futures=True)
    seconds = perf_counter()-clock

    def gather(seed, name, relation=None):
        pick = lambda key: [x for r in runs if r["semilla"]==seed for x in r[key]
                            if x["corpus"]==name and relation in (None,x["relacion"])]
        return summary(pick("filas"),pick("hechos"))
    by = [{name:gather(s,name) for name in CORPORA} for s in seeds]
    facts = [f for r in runs for f in r["hechos"]]
    split = {r:{c:pl.mean([gather(s,c,r)["delta"][str(MAIN)] for s in seeds]) for c in CORPORA} for r in RELATIONS}
    return dict(semillas=list(seeds),replicas=REPLICAS,criterios=judge(by,facts),tabla=TABLE,media=pl.mean(by),
                delta_por_relacion=split,por_semilla={str(s):v for s,v in zip(seeds,by)},
                medidas=dict(segundos_total=round(seconds,2),dentro_de_presupuesto=seconds<=SECONDS,
                             segundos_de_proceso=round(sum(r["proceso"] for r in runs),2),memorias=len(facts),
                             bytes_por_memoria=round(sum(f["bytes"] for f in facts)/len(facts))))


def table(report):
    """Only for reading a rehearsal."""
    line = "{:<16}"+"{:>8}"*12
    print(line.format("corpus","Pasoc","Pazar","delta","mixta","Pasoc16","sintes","rango","techo","determ","cobert","otro","neta"))
    for name,m in report["media"].items():
        at = lambda p,k=MAIN: m["politicas"][p][str(k)]
        print(line.format(name,*(f"{x:.3f}" for x in (
            at("asociativa")["principal"],at("azar")["principal"],m["delta"][str(MAIN)],at("mixta")["principal"],
            at("asociativa",LIMITS[-1])["principal"],at("asociativa")["tipos"]["sintesis"],m["rango"],m["techo"],
            m["determinable"],m["corpus"]["cobertura"],m["delta_otro_ambito"],m["delta_solubles"]))))


def main(argv):
    debug,check = "--ensayo" in argv,"--check" in argv
    if not (debug or check or "--reservas" in argv):
        print(__doc__)
        return 2
    path = HERE/(f"ensayo_{DEBUG}.json" if debug else "results.json")
    if check and not path.exists():
        print("falta",path.name)
        return 1
    if "--reservas" in argv and not check and path.exists():
        print("ya existe",path.name)  # A measurement is never overwritten: repeat it with --check.
        return 1
    report = run((DEBUG,) if debug else SEEDS)
    if check:
        same = ip.comparable(report)==ip.comparable(json.loads(path.read_text(encoding="utf-8")))
        print("coincide" if same else "NO coincide",json.dumps(report["medidas"]))
        return 0 if same else 1
    path.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=1)+"\n",encoding="utf-8",newline="\n")
    table(report)
    print(json.dumps(dict(criterios=report["criterios"],medidas=report["medidas"]),ensure_ascii=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main(sys.argv[1:]))
