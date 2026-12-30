"""Can the associative engine operate on references to its own trajectories?

Protocol in PROTOCOL.md. Run with: py -3.12 experiments/referential/pilot.py [--check]
The engine is not modified. This file only programs the adapter: executed worlds, the
reference table, generic comparators of states, and the gates, fixed before measuring.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
from random import Random
import sqlite3
import sys
from time import perf_counter
import tracemalloc

HERE = Path(__file__).resolve().parent
if str(HERE.parents[2]) not in sys.path:
    sys.path.insert(0,str(HERE.parents[2]))

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine.associative import norm
from micro_cognitive_engine.examples.category_pilot import Agent
from micro_cognitive_engine.examples.sleep_macro import _is_pair
from micro_cognitive_engine.second_order import shared

SEEDS,QUERIES,BUDGET,DEPTH = 8,64,50000,4
STREAM,CHANGE = 14,4
# `contenido` names a trajectory by its whole content: same information, no reference.
# `atomos` keeps the relations and drops the content: detects effects of mere naming.
ARMS = ("contenido","referencia","expansion","atomos")

# Routes as (start, middle, end). Every route is executed step by step.
T,U,V = (0,10,1),(1,11,2),(0,12,2)
KINDS = dict(
    cierra=dict(t=T,u=U,v=V),
    roto=dict(t=T,u=U,v=(9,12,2),x=(0,13,8)),  # Same premises, false conclusion.
    conversa=dict(t=T,u=U,v=(0,12,3)),
    medio=dict(u=U,v=(0,11,2)),
    ambas=dict(t=T,u=U,v=(0,11,2)),
    sustituye=dict(q=T,r=(9,14,1),w=U),
    paralelo=dict(x=T,y=(0,12,1)),
    no_paralelo=dict(x=T,y=(9,12,1),z=(0,13,8)),
    orden2=dict(t1=(0,10,5),t2=(5,14,1),u=U,v=V),
    tres=dict(u=U,v=V,z=(9,14,2)))

# Experience needed from each level on: name -> (kind, visible trait).
POOL = {
    1:dict(rep=("cierra",False),orden=("orden2",False)),
    2:dict(train0=("cierra",False),train1=("cierra",False),train2=("cierra",False),
           held=("cierra",False)),
    3:dict(srca0=("cierra",False),srca1=("cierra",False),srcb0=("cierra",False),
           srcb1=("cierra",False),witness=("cierra",False),extra=("cierra",False),
           contra=("roto",False)),
    4:dict(conv=("conversa",False),falsa=("roto",False),both=("ambas",False),
           tres=("tres",False),nopar0=("no_paralelo",False),nopar1=("no_paralelo",False),
           **{f"medio{i}":("medio",False) for i in range(3)},
           **{f"sust{i}":("sustituye",False) for i in range(4)},
           **{f"par{i}":("paralelo",False) for i in range(4)}),
    5:{f"{case}{t}":("roto" if t>CHANGE and t%2 else "cierra",
                     case=="visible" and t>CHANGE and t%2==1)
       for case in ("visible","oculto") for t in range(STREAM)}}

OK,FALSE,NONE,CLASH = "correcta","falsa","abstencion","conflicto"
# Gates, only judged on `referencia`: every seed must give exactly this outcome.
GATES = {
    1:dict(recupera=OK,distingue=OK,recupera_orden2=OK,sin_procedencia_colapsa=OK),
    2:dict(observada_sigue=OK,observada_cofin=OK,retenida_sin_premisas=NONE,sin_registro=NONE),
    3:dict(composicion=OK,composicion_orden2=OK,sin_premisa=NONE,sin_triangulos=NONE,
           categoria=OK,una_sola_fuente=NONE,sin_testigo=NONE,categoria_vetada=NONE)}
# Conjunction and disjunction are reported, but `compose` and `search` already program them,
# so they cannot open the gate. One of these must hold completely.
ANALOGIES = dict(
    implicacion=dict(imp_adelante=OK,imp_conversa=NONE,imp_contraejemplo=NONE,imp_sin_evidencia=NONE),
    # A rejection must differ from no evidence. `conflict` is the engine's only rejection.
    exclusion=dict(exc_excluida=CLASH,exc_desconocida=NONE),
    equivalencia_objetos=dict(equ_sustitucion=OK),
    equivalencia_relaciones=dict(equ_ida=OK,equ_vuelta=OK,equ_contraejemplo=NONE,
                                 equ_sin_evidencia=NONE))
REPORTED = dict(
    conjuncion=dict(con_ambas=OK,con_solo_sigue=NONE,con_solo_cofin=NONE,con_ninguna=NONE),
    disyuncion=dict(dis_via1=OK,dis_via2=OK,dis_ambas=OK,dis_ninguna=NONE))
MAX_REPEATED = 1  # Criterion already published in results/category-pilot.md.


def label(rng):
    return f"k{rng.getrandbits(48):012x}"


@dataclass(frozen=True)
class Path_:
    """One credited execution. `leaves` is its content and provenance, as plain fields."""
    id: str
    leaves: tuple[tuple[str,...],...]
    start: str
    mid: str | None
    end: str


class Family:
    """Ground truth and executor of a few routes. Agents only see names and transitions."""

    def __init__(self, seed: int, name: str, kind: str, visible: bool):
        rng = Random(f"{seed}/{name}")
        self.name,self.log = name,[]
        self.flag,self.visible = label(Random(f"{seed}/rasgo")),visible
        self.routes = KINDS[kind]
        places = sorted({p for route in self.routes.values() for p in route})
        self.place = {p:label(rng) for p in places}
        self.where = {v:k for k,v in self.place.items()}
        edges = sorted({e for a,m,b in self.routes.values() for e in ((a,m),(m,b))})
        self.action = {e:label(rng) for e in edges}
        self.ends = {route[2] for route in self.routes.values()}
        self.cost,self.truth,self.paths = Counter(),{},{}
        with AssociativeEngine() as body:
            agent = Agent(body,self,self.cost)
            for key,route in self.routes.items():
                for _ in range(2):
                    self.travel(agent,route,False)
                self.credit(agent,key,route)
            if name=="rep":  # The same content lived again is another episode.
                self.credit(agent,"otra",self.routes["t"])

    def state(self, p):
        return {self.place[p]:True,self.flag:self.visible}

    def move(self, state, action, t):
        here = next(self.where[k] for k in state if k in self.where)
        there = next(b for (a,b),x in self.action.items() if a==here and x==action)
        self.log.append((state,action,self.state(there)))
        return self.state(there),there in self.ends

    def travel(self, agent, route, reflect):
        for a,b in zip(route,route[1:]):
            agent.step(self.state(a),(self.action[a,b],),"experiencia",reflect)

    def credit(self, agent, key, route):
        """Build the object from the engine's own traces, never from the world."""
        self.travel(agent,route,True)
        two,one = agent.r.traces()[:2]
        assert _is_pair(one,two)
        rows = {r["id"]:r for r in agent.r._observations("query")}
        a,b = (rows[x["outcome"]["episode"]] for x in (one,two))
        places = [next(k for k in s if k!=self.flag) for s in (a["start"],a["end"],b["end"])]
        condition, = shared([a["start"],a["end"],b["end"]]).items()
        leaf = (self.name,*map(str,(a["id"],b["id"],one["choice"],two["choice"])),condition[0],
                str(int(condition[1])),places[0],a["action"],places[1],b["action"],places[2])
        self.paths[key] = Path_(f"{self.name}/{key}",(leaf,),*places)
        # Independent record: what the world executed, and its position in the log.
        self.truth[key] = [dict(steps=self.log[-2:],episodes=[len(self.log)-1,len(self.log)],
                                conditions={self.flag:self.visible})]


def join(one: Path_, two: Path_) -> Path_:
    assert one.end==two.start
    return Path_(f"{one.id}+{two.id}",one.leaves+two.leaves,one.start,None,two.end)


def decode(fields):
    flag = {fields[5]:fields[6]=="1"}
    a,m,b = ({fields[i]:True,**flag} for i in (7,9,11))
    return dict(steps=[(a,fields[8],m),(m,fields[10],b)],episodes=[int(fields[1]),int(fields[2])],
                conditions=flag)


RELATIONS = dict(  # Generic comparators of observed states. Programmed, not learned.
    sigue=lambda x,y: x.end==y.start,
    coini=lambda x,y: x.start==y.start,
    cofin=lambda x,y: x.end==y.end,
    comed=lambda x,y: x.mid is not None and x.mid==y.mid)


class Arm:
    """How trajectories are named and opened. Every charge is a unit of work."""

    def __init__(self, kind: str, seed: int):
        self.kind,self.seed = kind,seed
        self.rng = Random(f"{seed}/atomos")
        self.names: dict[str,str] = {}
        self.cost: Counter = Counter()
        self.queries = self.opened = self.deepest = self.facts = self.bytes = 0
        self.rival: list[str] = []
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE ref(id INTEGER PRIMARY KEY, parts TEXT, leaf TEXT)")

    def refer(self, parts=(), leaf=None) -> str:
        row = self.db.execute("INSERT INTO ref(parts,leaf) VALUES(?,?)",
                              (json.dumps(parts),json.dumps(leaf)))
        self.cost["construccion"] += 1+len(parts)+len(leaf or ())
        return f"t{row.lastrowid:05d}"

    def name(self, path: Path_, parts: tuple[Path_,...] = ()) -> str:
        if path.id not in self.names:
            if self.kind=="contenido":
                name = "c_"+"__".join("_".join(leaf) for leaf in path.leaves)
            elif self.kind=="atomos":
                name = label(self.rng)
            else:
                name = (self.refer([self.name(p) for p in parts]) if parts else
                        self.refer(leaf=path.leaves[0]))
            self.names[path.id] = name
        return self.names[path.id]

    def open(self, name: str, depth: int = DEPTH, level: int = 1) -> list[dict] | None:
        """Recover the original trajectory. Atoms have nothing to recover."""
        if level>depth:
            raise RecursionError("Profundidad de expansión excedida")
        if self.kind=="atomos":
            return None
        self.opened += 1
        self.deepest = max(self.deepest,level)
        if self.kind=="contenido":
            leaves = [leaf.split("_") for leaf in name[2:].split("__")]
            self.cost["expansion"] += sum(map(len,leaves))
            return [decode(leaf) for leaf in leaves]
        parts,leaf = map(json.loads,self.db.execute("SELECT parts,leaf FROM ref WHERE id=?",
                                                    (int(name[1:]),)).fetchone())
        self.cost["expansion"] += 1+len(parts)+len(leaf or ())
        return [decode(leaf)] if leaf else [x for p in parts for x in self.open(p,depth,level+1)]


class Mind:
    """The unmodified engine, taught relations between named trajectories."""

    def __init__(self, arm: Arm):
        self.arm,self.engine = arm,AssociativeEngine()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pages,size = (self.engine.db.execute(f"PRAGMA {x}").fetchone()[0] for x in ("page_count","page_size"))
        self.arm.bytes = max(self.arm.bytes,pages*size)
        self.engine.close()

    def word(self, relation, domain):
        return label(Random(f"{self.arm.seed}/{domain}/{relation}"))

    def say(self, x, relation, y, domain):
        return f"{self.arm.name(x)} r{self.word(relation,domain)} {self.arm.name(y)}"

    def teach(self, family: Family, only=tuple(RELATIONS), domain="a", asked=True):
        paths = list(family.paths.values())
        for x in paths:
            for y in paths:
                for relation in only:
                    self.arm.cost["comparacion"] += 1
                    if x is y or not RELATIONS[relation](x,y):
                        continue
                    text,q = self.say(x,relation,y,domain),f"{self.word(relation,domain)} {self.arm.name(x)}"
                    self.arm.cost["ensenanza"] += len(text.split())+(len(q.split()) if asked else 0)
                    self.arm.facts += 1
                    (self.engine.teach(q,text,family.name) if asked else
                     self.engine.observe(text,family.name))
        return self

    def sleep(self):
        result = self.engine.sleep(BUDGET)
        assert result["state"]=="ready" and result["schemas_ready"]
        self.arm.cost["sueno"] += result["cost"]
        return self

    def ask(self, relation, x, premises=(), domain="a", **options):
        arm = self.arm
        arm.queries += 1
        assert arm.queries<=QUERIES
        context = [self.say(a,r,b,domain) for a,r,b in premises]
        if arm.kind=="expansion":  # Every reference in sight is opened, needed or not.
            for name in dict.fromkeys([arm.name(x)]+[arm.name(p) for a,_,b in premises for p in (a,b)]):
                arm.open(name)
        answer = self.engine.ask(f"{self.word(relation,domain)} {arm.name(x)}",context=context,
                                 budget=BUDGET,**options)
        assert answer.state!="budget"
        arm.cost["consulta"] += answer.cost
        if not answer.text:
            arm.cost["consulta_sin_respuesta"] += answer.cost  # Already included in `consulta`.
        return answer

    def judge(self, relation, x, true, premises=(), domain="a"):
        """Compare with the executed world. `true` is None if nothing satisfies it."""
        answer = self.ask(relation,x,premises,domain)
        guess = associate(x,premises)
        self.arm.rival.append(NONE if guess is None else OK if guess is true else FALSE)
        if not answer.text:
            return CLASH if answer.state=="conflict" else NONE
        return OK if true and answer.text==norm(self.say(x,relation,true,domain)) else FALSE


def associate(x, premises):
    """Rival: symmetric association. The last thing linked to `x`, whatever the relation."""
    found = [x]
    for node in found:
        for a,_,b in premises:
            found += [n for m,n in ((a,b),(b,a)) if m is node and all(n is not f for f in found)]
    return found[-1] if len(found)>1 else None


def premises(p):
    return (p["t"],"sigue",p["u"]),(p["u"],"cofin",p["v"])


def level1(arm, fam):
    def same(name, truth):
        return arm.open(name)==truth
    out = {}
    families = [fam["rep"],fam["orden"]]
    named = [(arm.name(p),f.truth[k]) for f in families for k,p in f.paths.items()]
    out["recupera"] = OK if all(same(*x) for x in named) else FALSE
    out["distingue"] = OK if len({n for n,_ in named})==len(named) else FALSE
    p,truth = fam["orden"].paths,fam["orden"].truth
    whole = arm.name(join(p["t1"],p["t2"]),(p["t1"],p["t2"]))
    out["recupera_orden2"] = OK if same(whole,truth["t1"]+truth["t2"]) else FALSE
    # Rival identity: steps without provenance cannot tell two executions apart.
    a,b = (fam["rep"].paths[k].leaves[0][5:] for k in ("t","otra"))
    out["sin_procedencia_colapsa"] = OK if a==b else FALSE
    return out


def trained(mind, fam, *extra, only=("sigue","coini","cofin")):
    for name in ("train0","train1","train2",*extra):
        mind.teach(fam[name],only)
    return mind


def scattered(mind, fam, domain="a"):
    """Every relation is known, but no family shows them together."""
    for name,relation in (("train0","sigue"),("train1","sigue"),("train2","cofin"),("extra","coini")):
        mind.teach(fam[name],(relation,),domain)
    return mind


def categorical(mind, fam, sources="ab", witness=True):
    """Two domains with their own relation names, and one local example in a third."""
    for d in sources:
        for i in range(2):
            mind.teach(fam[f"src{d}{i}"],("sigue","coini","cofin"),"src"+d)
    if not witness:
        return scattered(mind,fam,"destino")
    mind.teach(fam["witness"],("sigue","coini","cofin"),"destino")
    return mind.teach(fam["extra"],("sigue",),"destino")


def level2(arm, fam):
    p = fam["held"].paths
    with Mind(arm) as m:
        trained(m,fam).teach(fam["held"],("sigue",),asked=False)
        m.teach(fam["rep"],("cofin",),asked=False).sleep()
        r = fam["rep"].paths
        return dict(observada_sigue=m.judge("sigue",p["t"],p["u"]),
                    observada_cofin=m.judge("cofin",r["v"],r["u"]),
                    retenida_sin_premisas=m.judge("coini",p["t"],p["v"]),
                    sin_registro=m.judge("sigue",fam["orden"].paths["t1"],fam["orden"].paths["t2"]))


def level3(arm, fam):
    p,o = fam["held"].paths,fam["orden"].paths
    whole = join(o["t1"],o["t2"])
    arm.name(whole,(o["t1"],o["t2"]))
    out = {}
    with Mind(arm) as m:
        trained(m,fam).sleep()
        out["composicion"] = m.judge("coini",p["t"],p["v"],premises(p))
        out["composicion_orden2"] = m.judge("coini",whole,o["v"],premises(dict(o,t=whole)))
        out["sin_premisa"] = m.judge("coini",p["t"],p["v"],premises(p)[:1])
    with Mind(arm) as m:
        scattered(m,fam).sleep()
        out["sin_triangulos"] = m.judge("coini",p["t"],p["v"],premises(p))
    for cell,options,veto in (("categoria",{},False),("una_sola_fuente",dict(sources="a"),False),
                              ("sin_testigo",dict(witness=False),False),("categoria_vetada",{},True)):
        with Mind(arm) as m:
            categorical(m,fam,**options)
            if veto:
                m.teach(fam["contra"],("sigue","coini","cofin"),"destino")
            m.sleep()
            out[cell] = m.judge("coini",p["t"],p["v"],premises(p),"destino")
    return out


def level4(arm, fam):
    out = {}
    p,c,f,b = (fam[k].paths for k in ("held","conv","falsa","both"))
    e,t = fam["sust3"].paths,fam["tres"].paths
    s,k = premises(p)
    with Mind(arm) as m:
        trained(m,fam).sleep()
        for cell,given in (("con_ambas",(s,k)),("con_solo_sigue",(s,)),("con_solo_cofin",(k,)),
                           ("con_ninguna",())):
            out[cell] = m.judge("coini",p["t"],p["v"],given)
        out["imp_adelante"] = m.judge("coini",p["t"],p["v"],(s,k))
        # The conclusion and one premise hold, the other premise is false in the world.
        out["imp_conversa"] = m.judge("cofin",c["u"],None,((c["t"],"coini",c["v"]),(c["t"],"sigue",c["u"])))
        out["imp_error_sin_contraejemplo"] = m.judge("coini",f["t"],f["x"],premises(f))
        # Known to end elsewhere, against never observed.
        out["exc_excluida"] = m.judge("cofin",c["v"],None,((c["t"],"coini",c["v"]),(c["t"],"sigue",c["u"])))
        out["exc_desconocida"] = m.judge("cofin",c["v"],None)
        # Two different ends of one relation, both true in the world.
        out["exc_doble_verdad"] = m.judge("cofin",t["u"],t["v"],((t["u"],"cofin",t["v"]),
                                                                  (t["u"],"cofin",t["z"])))
    with Mind(arm) as m:
        trained(m,fam,"contra").sleep()
        out["imp_contraejemplo"] = m.judge("coini",f["t"],f["x"],premises(f))
    with Mind(arm) as m:
        scattered(m,fam).sleep()
        out["imp_sin_evidencia"] = m.judge("coini",p["t"],p["v"],(s,k))
    with Mind(arm) as m:
        trained(m,fam)
        for i in range(3):
            m.teach(fam[f"medio{i}"],("cofin","comed"))
        m.sleep()
        one = ((b["v"],"comed",b["u"]),)
        two = ((b["v"],"coini",b["t"]),(b["t"],"sigue",b["u"]))
        for cell,given in (("dis_via1",one),("dis_via2",two),("dis_ambas",one+two),("dis_ninguna",())):
            out[cell] = m.judge("cofin",b["v"],b["u"],given)
    with Mind(arm) as m:
        for i in range(3):
            m.teach(fam[f"sust{i}"],("sigue","cofin"))
        m.sleep()
        out["equ_sustitucion"] = m.judge("sigue",e["r"],e["w"],((e["r"],"cofin",e["q"]),
                                                                (e["q"],"sigue",e["w"])))
    x,n = fam["par3"].paths,fam["nopar1"].paths
    with Mind(arm) as m:
        for i in range(3):
            m.teach(fam[f"par{i}"],("coini","cofin"))
        m.sleep()
        out["equ_ida"] = m.judge("coini",x["x"],x["y"],((x["x"],"cofin",x["y"]),))
        out["equ_vuelta"] = m.judge("cofin",x["x"],x["y"],((x["x"],"coini",x["y"]),))
    with Mind(arm) as m:
        for name in ("par0","par1","par2","nopar0"):
            m.teach(fam[name],("coini","cofin"))
        m.sleep()
        out["equ_contraejemplo"] = m.judge("coini",n["x"],n["z"],((n["x"],"cofin",n["y"]),))
    with Mind(arm) as m:
        m.teach(fam["par0"],("coini",)).teach(fam["par1"],("cofin",)).sleep()
        out["equ_sin_evidencia"] = m.judge("coini",x["x"],x["y"],((x["x"],"cofin",x["y"]),))
    return out


def stream(arm, fam, case):
    """Contradictions over references. Reality is what each family really executed."""
    good,bad,traits,log = [],[],[],[]
    detail = True
    with Mind(arm) as m:
        categorical(m,fam).sleep()
        for t in range(STREAM):
            family = fam[f"{case}{t}"]
            p = family.paths
            condition = {family.flag:family.visible}
            situation = json.dumps({k:condition[k] for k in traits if k in condition},sort_keys=True)
            arm.cost["condiciones"] += 1
            answer = m.ask("coini",p["t"],premises(p),"destino",situation=situation,record=True)
            true = p["x"] if "x" in p else p["v"]
            actual = norm(m.say(p["t"],"coini",true,"destino"))
            entry = dict(valida="x" not in p,responde=bool(answer.text),acierta=answer.text==actual)
            log.append(entry)
            if answer.trial is not None:
                m.engine.resolve(answer.trial,actual)
            if entry["acierta"]:
                good.append(condition)
            elif entry["responde"]:
                bad.append(condition)
                # The contradiction, and nothing else, opens the references involved.
                opened = [arm.open(arm.name(p[k])) for k in "tuv"]
                detail &= opened==[family.truth[k] for k in "tuv"]
                if good and None not in opened:
                    a,b = shared(good),shared(bad)
                    traits = sorted(k for k in a.keys() & b.keys() if a[k]!=b[k])
    first = next((t for t,e in enumerate(log) if e["responde"] and not e["acierta"]),STREAM)
    late = log[first+1:]
    return dict(primer_error=first,detalle=detail,refina=bool(traits),
                validas=sum(e["valida"] for e in late),
                validas_correctas=sum(e["valida"] and e["acierta"] for e in late),
                invalidas=sum(not e["valida"] for e in late),
                errores_repetidos=sum(e["responde"] and not e["acierta"] for e in late),
                traza="".join("c" if e["acierta"] else "F" if e["responde"] else "-" for e in log))


def level5(arm, fam):
    return {case:stream(arm,fam,case) for case in ("visible","oculto")}


LEVELS = {1:level1,2:level2,3:level3,4:level4,5:level5}


def holds(rows, expected):
    return {cell:all(row[cell]==want for row in rows) for cell,want in expected.items()}


def gate(level, rows, rivals=()):
    """Judge one level on the reference arm. Returns whether it opens, and why."""
    if level<=3:
        checks = holds(rows,GATES[level])
        return all(checks.values()),checks
    if level==4:
        # Besides holding, the rival must assert something false in one of its cells.
        checks = {k:all(holds(rows,v).values()) and
                    all(any(r[cell]==FALSE for cell in v) for r in rivals) for k,v in ANALOGIES.items()}
        extra = {k:all(holds(rows,v).values()) for k,v in REPORTED.items()}
        return any(checks.values()),dict(cuentan=checks,programadas_no_cuentan=extra)
    seen = [row["visible"] for row in rows]
    checks = dict(detalle=all(x["detalle"] for x in seen),refina=all(x["refina"] for x in seen),
                  conserva=all(x["validas_correctas"]==x["validas"] for x in seen),
                  revisa=all(x["errores_repetidos"]<=MAX_REPEATED for x in seen))
    return all(checks.values()),checks


def tally(rows):
    if "visible" in rows[0]:
        return {case:{k:sum(r[case][k] for r in rows) for k in rows[0][case] if k!="traza"}|
                dict(trazas=dict(Counter(r[case]["traza"] for r in rows))) for case in rows[0]}
    return {cell:dict(Counter(r[cell] for r in rows)) for cell in rows[0]}


def run(seeds=tuple(range(SEEDS))) -> dict:
    fams: dict = {s:{} for s in seeds}
    arms = {(s,a):Arm(a,s) for s in seeds for a in ARMS}
    results,gates,costs,measures = {},{},{},{}
    stopped = None
    for level,play in LEVELS.items():
        if stopped:
            results[str(level)] = "no ejecutado"
            continue
        for s in seeds:  # Shared experience, outside the measures of any arm.
            fams[s].update({n:Family(s,n,*spec) for n,spec in POOL[level].items()})
        rows = {a:[] for a in ARMS}
        rivals = []
        costs[str(level)],measures[str(level)] = {},{}
        for a in ARMS:
            spent,seconds,peak = Counter(),0.,0
            for s in seeds:
                arm = arms[s,a]
                before = Counter(arm.cost)
                before.update(consultas=arm.queries,aperturas=arm.opened,hechos=arm.facts,objetos=len(arm.names))
                arm.rival.clear()
                tracemalloc.start()
                clock = perf_counter()
                rows[a].append(play(arm,fams[s]))
                seconds += perf_counter()-clock
                peak = max(peak,tracemalloc.get_traced_memory()[1])
                tracemalloc.stop()
                if a=="referencia" and level in (2,3,4):  # Cells are judged in this order.
                    rivals.append(dict(zip(rows[a][-1],arm.rival,strict=True)))
                after = Counter(arm.cost)
                after.update(consultas=arm.queries,aperturas=arm.opened,hechos=arm.facts,objetos=len(arm.names))
                after.subtract(before)
                spent.update(after)
            costs[str(level)][a] = {k:v for k,v in sorted(spent.items()) if v}
            measures[str(level)][a] = dict(segundos=round(seconds,3),pico_python_bytes=peak,
                                           sqlite_max_bytes=max(arms[s,a].bytes for s in seeds))
        ok,checks = gate(level,rows["referencia"],rivals)
        gates[str(level)] = dict(abre=ok,criterios=checks)
        results[str(level)] = {a:tally(rows[a]) for a in ARMS}
        if rivals:
            results[str(level)]["rival_asociacion"] = tally(rivals)
        if not ok:
            stopped = level
    results["7"] = "no ejecutado" if stopped else "no implementado: requiere un protocolo propio"
    units = ("construccion","comparacion","ensenanza","sueno","consulta","expansion","condiciones")
    total = {a:{u:sum(arms[s,a].cost[u] for s in seeds) for u in units} for a in ARMS}
    asked = sum(arms[s,"referencia"].queries for s in seeds)
    saving = (total["contenido"]["consulta"]-total["referencia"]["consulta"])/asked
    summary = {a:dict(total[a],total=sum(total[a].values()),
                      profundidad=max(arms[s,a].deepest for s in seeds),
                      consultas_por_semilla=max(arms[s,a].queries for s in seeds)) for a in ARMS}
    return dict(
        semillas=list(seeds),detenido_en=stopped,puertas=gates,niveles=results,coste_por_nivel=costs,
        coste_total=summary,
        experiencia_compartida=dict(sum((f.cost for s in seeds for f in fams[s].values()),Counter())),
        amortizacion=dict(ahorro_por_consulta=round(saving,3),
            consultas_para_pagar_construccion=(round(total["referencia"]["construccion"]/saving,1)
                                               if saving>0 else None),
            consultas_hechas=asked),
        niveles_identicos_a_referencia={a:[k for k,v in results.items() if isinstance(v,dict)
                                            and v[a]==v["referencia"]] for a in ARMS if a!="referencia"},
        medidas=measures)


def comparable(report):
    """Everything except time and memory."""
    return {k:v for k,v in json.loads(json.dumps(report)).items() if k!="medidas"}


def main(argv) -> int:
    target = HERE/"results.json"
    if "--ensayo" in argv:  # Debug the instrument on a seed that is never measured.
        print(json.dumps(run((100,)),ensure_ascii=False))
        return 0
    report = run()
    if "--check" in argv:
        same = comparable(report)==comparable(json.loads(target.read_text(encoding="utf-8")))
        print("coincide" if same else "NO coincide")
        return 0 if same else 1
    text = json.dumps(report,ensure_ascii=False,sort_keys=True,indent=1)
    target.write_text(text+"\n",encoding="utf-8",newline="\n")
    print(json.dumps(dict(detenido_en=report["detenido_en"],puertas=report["puertas"]),ensure_ascii=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main(sys.argv[1:]))
