"""Can existing regulation learn when, where and how much of a trajectory to open?

Protocol in PROTOCOL.md. Run with: py -3.12 experiments/localized/pilot.py [--check|--ensayo]
The engine is not modified. Programmed here: worlds, the adapter, costs and gates. Every
choice of the learned arm comes from `Regulation.choose` and is credited by outcomes only.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
import importlib.util
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
if str(HERE.parents[2]) not in sys.path:
    sys.path.insert(0,str(HERE.parents[2]))


def _previous():
    """The previous pilot under its own name: both files are called pilot.py."""
    name = "referential_pilot"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,HERE.parent/"referential"/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


ref = _previous()
from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine.metacognition import Regulation

SEEDS,USES,CHANGE,SLOTS,REGIONS,DEPTH = 8,256,128,4,4,4
WORKERS,SECONDS = 4,180
ARMS = ("explicita","generalizada","fija","aprendida","opaca")
KINDS = ("libre","local1","local2","oculto")
REUSE = (1,2,4,8)  # One per context, shuffled in each world and never told.
SURE = .75  # Two agreeing outcomes, as in the engine's `strength(2)`.
ANSWERS,FORMS = ("vale","no_vale"),("explicita","referencia")


@dataclass
class Trajectory:
    kind: str
    exterior: dict     # Visible without reading.
    regions: tuple     # Leaves in the format of the previous pilot. Read only by `Agent`.
    detail: bool       # Truth of the relevant trait. Only the world uses it.
    uses: int
    long: bool

    @property
    def size(self):
        return sum(len(leaf) for region in self.regions for leaf in region)


class World:
    """Ground truth. The same stream for every arm, independent of what agents do."""

    def __init__(self, seed: int):
        self.rng = rng = Random(f"localizada/{seed}")
        name = lambda: ref.label(rng)
        self.context,self.length,self.noise,self.alarm = (name(),name()),name(),name(),name()
        self.traits = [(name(),name()) for _ in range(REGIONS)]
        codes = [(a,b) for a in (False,True) for b in (False,True)]
        self.code = dict(zip(KINDS,rng.sample(codes,4)))
        self.reuse = dict(zip(KINDS,rng.sample(REUSE,4)))
        self.where = dict(zip(("local1","local2"),rng.sample(range(REGIONS),2)))
        self.which = {k:(rng.randrange(2),rng.random()<.5) for k in self.where}  # Trait, polarity.
        active,self.stream = [],[]
        for t in range(USES):
            while len(active)<SLOTS:
                active.append(self.create(t))
            now = rng.choice(active)
            now.uses -= 1
            if not now.uses:
                active.remove(now)
            self.stream.append((now,not now.uses))

    def create(self, t):
        rng,kind = self.rng,self.rng.choice(KINDS)
        flags = [[rng.random()<.5 for _ in range(2)] for _ in range(REGIONS)]
        long = rng.random()<.5
        regions = tuple(tuple(self.leaf(self.traits[i][j%2],flags[i][j%2])
                              for j in range(16 if long else 2)) for i in range(REGIONS))
        exterior = {**dict(zip(self.context,self.code[kind])),self.length:long,
                    self.noise:rng.random()<.5,
                    self.alarm:kind=="libre" and t>=CHANGE and rng.random()<.5}
        detail = True
        if kind in self.where:
            trait,polarity = self.which[kind]
            detail = flags[self.where[kind]][trait] is polarity
        return Trajectory(kind,exterior,regions,detail,self.reuse[kind],long)

    def leaf(self, trait, value):
        a,b,c,x,y = (ref.label(self.rng) for _ in range(5))
        return ("r","1","2","1","2",trait,str(int(value)),a,x,b,y,c)

    def valid(self, trajectory, t):
        if trajectory.kind=="oculto":
            return t<CHANGE
        return trajectory.detail and not trajectory.exterior[self.alarm]


def traits(leaves):
    """Conditions found in recovered steps. Nothing says which of them matters."""
    return {k:v for leaf in leaves for k,v in leaf["conditions"].items()}


class Agent:
    def __init__(self, arm: str, engine, seed: int):
        self.arm,self.r,self.cost = arm,Regulation(engine),Counter()
        self.table = ref.Arm("referencia",seed)
        self.held: dict[int,dict] = {}
        self.learns = arm in ("aprendida","opaca")
        self.objects,self.opened,self.reads = 0,0,0

    def choose(self, family, signals, actions, account):
        before = self.r.second.work
        choice = self.r.choose(family,signals,actions)
        self.cost[account] += choice["work"]+self.r.second.work-before
        return choice

    def learn(self, choice, progress, cost, account):
        before = self.r.second.work
        self.r.learn(choice,progress,cost)
        self.cost[account] += 1+self.r.second.work-before

    def content(self):
        return self.cost["carga"]+self.table.cost["construccion"]+self.table.cost["expansion"]

    def hold(self, x):
        """Choose a representation when a trajectory arrives, without knowing its reuse."""
        choice,start = None,self.content()
        form = "explicita" if self.arm=="explicita" else "referencia"
        if self.learns:
            choice = self.choose("sleep",x.exterior,FORMS,"regulacion")
            form = choice["action"]
        names = []
        if form=="referencia":
            for region in x.regions:
                parts = [self.table.refer(leaf=leaf) for leaf in region]
                if len(parts)>4:
                    parts = [self.table.refer(parts[i:i+4]) for i in range(0,len(parts),4)]
                names.append(self.table.refer(parts))
        self.objects += len(names) or 1
        return dict(form=form,choice=choice,names=names,uses=0,opened=0,spent=self.content()-start)

    def open(self, name):
        """Opaque references cost the same and return nothing."""
        self.opened += 1
        leaves = self.table.open(name,DEPTH)
        return {} if self.arm=="opaca" else traits(leaves)

    def use(self, x, last, truth):
        item = self.held.get(id(x)) or self.held.setdefault(id(x),self.hold(x))
        start,signals,opened,turns = self.content(),dict(x.exterior),[],[]
        explicit = item["form"]=="explicita"
        if explicit:
            self.cost["carga"] += x.size
            if self.arm!="opaca":
                signals |= traits(ref.decode(leaf) for region in x.regions for leaf in region)
        else:
            self.cost["carga"] += REGIONS

        def ask():
            choice = self.choose("query",signals,ANSWERS,"asociacion")
            return choice,choice["predictions"][choice["action"]]["progress"]>=SURE
        answer,sure = ask()
        while not explicit and self.arm!="generalizada" and len(opened)<REGIONS:
            left = [i for i in range(REGIONS) if i not in opened]
            if self.arm=="fija":
                if sure:
                    break
                region = left[0]
            else:
                state = {**x.exterior,"segura":sure,**{f"abierta{i}":i in opened for i in range(REGIONS)}}
                turn = self.choose("orientation",state,("parar",*(f"abrir{i}" for i in left)),"regulacion")
                turns.append((turn,self.content()))
                if turn["action"]=="parar":
                    break
                region = int(turn["action"][-1])
            before = self.content()
            signals |= self.open(item["names"][region])
            item["opened"] += self.content()-before
            opened.append(region)
            answer,sure = ask()
        correct = (answer["action"]=="vale")==truth  # The only feedback the world gives.
        self.learn(answer,correct,self.content()-start,"asociacion")
        for turn,before in turns:
            self.learn(turn,correct,self.content()-before,"regulacion")
        item["uses"] += 1
        item["spent"] += self.content()-start
        self.reads += len(x.regions) if explicit else len(opened)
        row = dict(nuevo=item["uses"]==1,correcta=correct,segura=sure,forma=item["form"],
                   abre=opened,contenido=self.content()-start)
        if last:
            row["cierre"] = self.close(x,item)
        return row

    def close(self, x, item):
        """Hindsight once the trajectory leaves: was the other form cheaper for these uses?

        The need to open of an explicit trajectory is unknown, so it counts as zero."""
        n = item["uses"]
        whole = n*x.size
        folded = self.built(x)+n*REGIONS+item["opened"]
        best = whole<=folded if item["form"]=="explicita" else folded<=whole
        if item["choice"]:
            self.cost["regulacion"] += 2
            self.learn(item["choice"],best,item["spent"]//n,"regulacion")
        del self.held[id(x)]
        return dict(mejor=best,explicita=whole<=folded)

    @staticmethod
    def built(x):
        """Construction charged by the table of the previous pilot."""
        total = 0
        for region in x.regions:
            n = len(region)
            total += sum(1+len(leaf) for leaf in region)+(1+n if n<=4 else n//4*5+1+n//4)
        return total


def play(job):
    seed,arm = job
    world = World(seed)
    clock = perf_counter()
    with AssociativeEngine() as engine:
        agent,rows = Agent(arm,engine,seed),[]
        for t,(x,last) in enumerate(world.stream):
            truth = world.valid(x,t)
            row = agent.use(x,last,truth)
            row.update(t=t,tipo=x.kind,larga=x.long,vale=truth,alarma=x.exterior[world.alarm],
                       clave=json.dumps(x.exterior,sort_keys=True),region=world.where.get(x.kind))
            rows.append(row)
        size = sum(db.execute("PRAGMA page_count").fetchone()[0]*db.execute("PRAGMA page_size").fetchone()[0]
                   for db in (engine.db,agent.table.db))
    cost = dict(carga=agent.cost["carga"],construccion=agent.table.cost["construccion"],
                expansion=agent.table.cost["expansion"],asociacion=agent.cost["asociacion"],
                regulacion=agent.cost["regulacion"])
    return dict(semilla=seed,brazo=arm,filas=rows,coste=dict(cost,total=sum(cost.values())),
                objetos=agent.objects,nodos=agent.table.db.execute("SELECT COUNT(*) FROM ref").fetchone()[0],
                aperturas=agent.opened,leidas=agent.reads,profundidad=agent.table.deepest,
                segundos=perf_counter()-clock,sqlite_bytes=size)


def rate(rows):
    rows = list(rows)
    return round(sum(map(bool,rows))/len(rows),3) if rows else None


def visible(r):
    """Not judged: outcomes of the hidden change, which nothing could anticipate."""
    return r["tipo"]!="oculto" or r["t"]<CHANGE


def measure(run):
    rows = run["filas"]
    late = [r for r in rows if r["t"]>=CHANGE]
    local = [r for r in late if r["tipo"].startswith("local")]
    hidden = [r for r in late if r["tipo"]=="oculto"]
    alarm = [r for r in late if r["alarma"]]
    folded = [r for r in local if r["forma"]=="referencia"]
    closed = [r for r in rows if "cierre" in r]
    ends = [r["cierre"] for r in closed if r["t"]>=CHANGE]
    forms = defaultdict(set)
    for r in late:
        if r["nuevo"]:
            forms[r["clave"]].add(r["forma"])
    return dict(
        precision=rate(r["correcta"] for r in rows if visible(r)),
        transferencia=rate(r["correcta"] for r in local if r["nuevo"]),
        casos_nuevos=sum(r["nuevo"] for r in local),
        local_tardia=rate(r["correcta"] for r in local),
        conserva=rate(r["correcta"] for r in late if r["tipo"]=="libre" and r["vale"]),
        alarma_tras_primera=rate(r["correcta"] for r in alarm[1:]),
        oculto_tras_primera=rate(r["correcta"] for r in hidden[1:]),
        errores_oculto_tras_primera=sum(not r["correcta"] for r in hidden[1:]),
        sin_seguridad=rate(not r["segura"] for r in rows),
        precision_segura=rate(r["correcta"] for r in rows if r["segura"] and visible(r)),
        localiza=rate(r["abre"][:1]==[r["region"]] for r in folded),
        localiza_si_abre=rate(r["abre"][0]==r["region"] for r in folded if r["abre"]),
        abre_por_tipo={k:rate(r["abre"] for r in late if r["tipo"]==k and r["forma"]=="referencia")
                       for k in KINDS},
        regiones_expandidas=round(run["leidas"]/(REGIONS*len(rows)),3),
        referencia_tardia=rate(r["forma"]=="referencia" for r in late if r["nuevo"]),
        situaciones_por_forma=[sum(f in v for v in forms.values()) for f in FORMS],
        forma_mejor_tardia=rate(e["mejor"] for e in ends),
        mejor_constante=max(rate(e["explicita"] for e in ends),rate(not e["explicita"] for e in ends)),
        contenido_por_uso={k:round(sum(r["contenido"] for r in rows if r["larga"] is v)/
                                   max(1,sum(r["larga"] is v for r in rows)),1)
                           for k,v in (("corta",False),("larga",True))},
        coste=run["coste"],objetos=run["objetos"],nodos=run["nodos"],aperturas=run["aperturas"],
        profundidad=run["profundidad"])


def mean(values):
    values = [v for v in values if v is not None]
    if values and isinstance(values[0],dict):
        return {k:mean([v[k] for v in values]) for k in values[0]}
    if values and isinstance(values[0],list):
        return [mean(v) for v in zip(*values)]
    return round(sum(values)/len(values),3) if values else None


def wins(a, b):
    """Lower total cost at no less precision, or more precision at no more cost."""
    pa,pb,ca,cb = a["precision"],b["precision"],a["coste"]["total"],b["coste"]["total"]
    return pa>=pb and ca<cb or pa>pb and ca<=cb


def judge(by, average):
    """Gates of the protocol. Written before the measurement."""
    seeds,learned,opaque = range(len(by["aprendida"])),by["aprendida"],by["opaca"]
    most = -(-7*len(seeds)//8)  # At least seven of every eight seeds.
    gain = [learned[i]["transferencia"]-opaque[i]["transferencia"] for i in seeds
            if learned[i]["transferencia"] is not None]
    a = dict(ventaja_sobre_opacos=mean(gain)>=.15 and sum(g>0 for g in gain)>=most,
             conserva_validas=average["aprendida"]["conserva"]>=.9,
             localiza_sobre_azar=sum((m["localiza"] or 0)>1/REGIONS for m in learned)>=most)
    b = dict(usa_ambas_formas=sum(all(m["situaciones_por_forma"]) for m in learned)>=most,
             elige_mejor_que_constante=average["aprendida"]["forma_mejor_tardia"]>
                                       average["aprendida"]["mejor_constante"])
    c = dict(ventaja_sobre_fija=wins(average["aprendida"],average["fija"]))
    extra = {k:wins(average["aprendida"],average[k]) for k in ("explicita","generalizada")}
    return dict(A=dict(abre=all(a.values()),criterios=a,ganancia_por_semilla=[round(g,3) for g in gain]),
                B=dict(abre=all(b.values()),criterios=b),
                C=dict(abre=all(c.values()),criterios=c,contraste_informado=extra))


def amortize(average):
    """Length multiplier at which less reading would pay for regulation. Extrapolated."""
    def split(m):
        c = m["coste"]
        return c["carga"]+c["construccion"]+c["expansion"],c["asociacion"]+c["regulacion"]
    content,control = split(average["aprendida"])
    out = {}
    for arm in ("explicita","generalizada","fija"):
        other,work = split(average[arm])
        out[arm] = (round((control-work)/(other-content),2) if other>content and control>work else
                    "siempre" if other>=content and control<=work else "nunca")
    return out


def run(seeds=tuple(range(SEEDS)), workers=WORKERS):
    jobs,clock = [(s,a) for s in seeds for a in ARMS],perf_counter()
    if workers>1:
        with ProcessPoolExecutor(workers) as pool:
            runs = list(pool.map(play,jobs))
    else:
        runs = list(map(play,jobs))
    seconds = perf_counter()-clock
    by = {a:[measure(r) for r in runs if r["brazo"]==a] for a in ARMS}
    average = {a:mean(by[a]) for a in ARMS}
    gates = judge(by,average)
    failed = [k for k,g in gates.items() if not g["abre"]]
    return dict(semillas=list(seeds),usos=USES,cambio=CHANGE,puertas=gates,
                D=("no ejecutado: puertas cerradas "+",".join(failed)) if failed else "pendiente",
                media=average,por_semilla=by,amortizacion_longitud=amortize(average),
                medidas=dict(segundos_total=round(seconds,2),dentro_de_presupuesto=seconds<=SECONDS,
                             segundos={a:round(sum(r["segundos"] for r in runs if r["brazo"]==a),2) for a in ARMS},
                             sqlite_bytes={a:max(r["sqlite_bytes"] for r in runs if r["brazo"]==a) for a in ARMS}))


def comparable(report):
    """Everything except time and memory."""
    return {k:v for k,v in json.loads(json.dumps(report)).items() if k!="medidas"}


def main(argv):
    target = HERE/"results.json"
    if "--ensayo" in argv:  # Debug the instrument on a seed that is never measured.
        print(json.dumps(run((100,),1),ensure_ascii=False,indent=1))
        return 0
    report = run()
    if "--check" in argv:
        same = comparable(report)==comparable(json.loads(target.read_text(encoding="utf-8")))
        print("coincide" if same else "NO coincide")
        return 0 if same else 1
    target.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=1)+"\n",
                      encoding="utf-8",newline="\n")
    print(json.dumps(dict(puertas=report["puertas"],D=report["D"],medidas=report["medidas"]),
                     ensure_ascii=False,indent=1))
    return 0


if __name__=="__main__":
    raise SystemExit(main(sys.argv[1:]))
