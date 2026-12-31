"""¿Qué fallos eran estados transitorios del aprendizaje y cuáles persisten con más y con otra experiencia?

Protocolo en PROTOCOL.md y esquema de los datos en README.md. Uso:
    py -3.12 experiments/learning_dynamics/pilot.py --ensayo              semilla de depuración, no guarda nada
    py -3.12 experiments/learning_dynamics/pilot.py --reservas            semillas reservadas, crea results.json
    py -3.12 experiments/learning_dynamics/pilot.py --reservas --check    repite y compara, no guarda nada

Solo cambia la experiencia. Mundo, escenas, observador y auditoría son los de experiments/differentiation,
sin modificar. Aquí se añaden los brazos, las sondas fijas y la lectura de lo que el motor conserva.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
import os
from pathlib import Path
from random import Random
import shutil
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent/"differentiation"
RESULTS = HERE/"results.json"
DEBUG,RESERVED = 139,tuple(range(240,248))
CONFIGS = ("referencia","actual")
WORKERS = 10


def load_base():
    """Copia privada del piloto publicado: sus propias pruebas pueden tener otra."""
    name = "learning_dynamics_base"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,SOURCE/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


base = load_base()
source,borrowed,world = base.source,base.borrowed,base.world
mean,GRID,CHAIN,BITS = source.mean,base.GRID,base.CHAIN,base.BITS
REGULAR,REVERSED,Scene,Place = base.REGULAR,base.REVERSED,base.Scene,base.Place


# --- Diseño. ---

DOSES = (0,1,2,3,4,6,8,12,16,24,32)  # Unidades de cuatro escenas.
SPARSE = (0,4,8,12,16,24,32)         # Donde se pregunta en los troncos que no son `diversa`.
LATER = (1,2,4,8)
FORK,TOP = 16,LATER[-1]              # Base de las ramas, y duración de cada una de sus fases.
BLOCK = 8                            # Unidades tras las que coinciden los multiconjuntos.
SAME = (8,16,24,32)
GENERAL = ("estricta","renombrada","contexto","transformacion","variacion","desconocida","identica","ancla")
ODD = ("rara","frecuente","inicio","final")
TRUNKS = ("diversa","repetida","superficial","estrecha","local","bloques",*ODD,"valores")
BRANCHES = dict(relleno=("diversa",("relleno","retorno")),inversion=("diversa",("inversion","retorno")),
                cadena=("diversa",("cadena",)),cadena_local=("local",("cadena",)),compuesta=("diversa",("compuesta",)))
ARMS = (*TRUNKS,"cadena_vacia",*BRANCHES)
KINDS = {**dict.fromkeys(TRUNKS,GENERAL),**dict.fromkeys(ODD,(*GENERAL,"excepcion")),
         **dict.fromkeys(("relleno","inversion"),GENERAL),"cadena_vacia":("estricta","encadenada"),
         **dict.fromkeys(("cadena","cadena_local"),("estricta","encadenada","identica")),"compuesta":("estricta","compuesta")}
OPENINGS = ("estricta","renombrada","contexto","transformacion","variacion")  # Se responden con la relación.
TRACED = ("identica","ancla","excepcion")                                      # Se responden con nombres vividos.
CAUSES = ("representacion","no_usada","no_consultada","inaccesible","desaparecida","evidencia_caducada","no_adquirida")


def asked_at(arm):
    """Dosis de un tronco en las que se pregunta. Practicar y reiniciar es igual en todos."""
    return DOSES if arm=="diversa" else SPARSE


def tagged(scene, cell=None, place=None, rare=False):
    """Lo que el evaluador sabe de una escena. Nunca llega al agente."""
    scene.tag = dict(celda=cell,dominio=place and place.number,excepcion=rare)
    return scene


def fresh(scene):
    """La misma escena sin empezar."""
    new = Scene(scene.ops,scene.actions,scene.states,scene.given,scene.sort)
    new.tag = scene.tag
    return new


class Material(base.Probe):
    """Todo lo que puede vivirse o preguntarse con una semilla. Los brazos solo eligen y ordenan.

    Se construye siempre entero y en el mismo orden, para que los nombres coincidan entre brazos.
    Un borrador es (dominio, contexto, apertura, detalles): la ley se decide al construir la escena.
    """

    def __init__(self, seed, family=base.MAIN):
        super().__init__(seed,family,"relacional")
        self.places = 0
        self.fixed = self.questions()
        self.drafts = self.domains("diversa",DOSES[-1])
        self.anchor = self.drafts[0][0][0]
        self.drawn = {part:self.redraw(part,count) for part,count in (("ancla",1),("excepciones",DOSES[-1]//2),("superficial",DOSES[-1]))}
        self.again = self.domains("diversa",TOP)  # El mismo azar con otros nombres: gemelas estructurales.
        self.against = self.domains("inversion",TOP)
        self.linked = self.domains("cadena",TOP,CHAIN)
        self.idle,self.pieces = self.filler_units(),self.compound_units()

    def chance(self, *part):
        return Random("/".join(map(str,("dinamica",self.seed,self.family,*part))))

    def place(self, rng, *size):
        place = Place(self,rng,*size)
        self.places += 1
        place.number = self.places
        return place

    def domains(self, part, count, cells=GRID):
        rng,units = self.chance(part),[]
        for _ in range(count):
            place = self.place(rng)
            units.append([(place,m,s,place.draw()) for m,s in self.grid(rng,cells)])
        return units

    def redraw(self, part, count):
        """Escenas nuevas del primer dominio."""
        self.anchor.rng = rng = self.chance(part)
        return [[(self.anchor,m,s,self.anchor.draw()) for m,s in self.grid(rng)] for _ in range(count)]

    def build(self, draft, law=REGULAR, *, rule=None, **options):
        place,m,s,parts = draft
        scene = place.scene(m,s,law,parts=parts,returns=None if rule is None else rule[m,s],**options)
        return tagged(scene,(m,s),place,options.get("rare",False))

    def rules(self):
        """Una regla por dominio. Cada pareja lleva una y su contraria, y ninguna es la ley."""
        law,rng = tuple(m for m,_ in GRID),self.chance("reglas")
        tables = [t for n in range(8) if (t := (True,*(bool(n>>i&1) for i in range(3))))!=law]
        chosen = [rng.choice(tables) for _ in range(DOSES[-1]//2)]
        return [dict(zip(GRID,r)) for t in chosen for r in rng.sample((t,tuple(not v for v in t)),2)]

    def odd(self, often):
        """Unidades de `diversa` con escenas sustituidas por excepciones de la misma situación.

        Cada bloque de ocho cubre por igual las cuatro situaciones. La primera unidad queda intacta.
        """
        spare = {c:[d for unit in self.drawn["excepciones"] for d in unit if d[1:3]==c] for c in GRID}
        spots = [(u,GRID[(u-1)%4]) for u in range(1,BLOCK)]+[(BLOCK-1,GRID[3])] if often else [(u,GRID[u//2]) for u in range(1,BLOCK,2)]
        units = []
        for n,unit in enumerate(self.drafts):
            swap = {cell for u,cell in spots if u==n%BLOCK}
            units.append([self.build(spare[d[1:3]].pop(),rare=True) if d[1:3] in swap else self.build(d) for d in unit])
        return units

    def filler_units(self):
        """Nada cambia y nada vuelve."""
        rng,units = self.chance("relleno"),[]
        for _ in range(TOP):
            place = self.place(rng)
            units.append([tagged(Scene(rng.sample(place.ops,3),rng.sample(place.ops,5),
                                       [({place.moving:x},{place.region:place.draw()["inside"]})]*4,range(3),"relleno"),None,place)
                          for x in BITS*2])
        return units

    def compound_units(self):
        rng,units = self.chance("compuesta"),[]
        for _ in range(TOP):
            place = self.place(rng,8)
            units.append([tagged(place.compound(k,(rng.random()<.5,rng.random()<.5,k ^ odd)),None,place)
                          for odd in BITS for k in rng.sample(BITS,2)])
        return units

    def questions(self):
        """(tipo, escenas previas, escena preguntada). Las mismas en todos los brazos y puntos."""
        rng = self.chance("bateria")

        def ask(m, s, *size, parts=None, place=None, **options):
            place = place or self.place(rng,*size)
            return self.build((place,m,s,parts or place.draw()),**options)

        def shown(scene, count):  # Solo se pregunta el último paso.
            return tagged(Scene(scene.ops,scene.actions,scene.states,range(count),scene.sort),scene.tag["celda"])
        strict = [ask(m,s) for _ in range(4) for m,s in self.grid(rng)]
        found = [("estricta",(),q) for q in strict]
        found += [("renombrada",(),tagged(q.renamed(rng,self.label),q.tag["celda"])) for q in strict[:8]]
        for kind,other in (("contexto",lambda m,s: (not m,s)),("transformacion",lambda m,s: (m,not s))):
            for cell in self.grid(rng):
                place = self.place(rng)
                parts = place.draw()
                found.append((kind,(ask(*cell,parts=parts,place=place),),ask(*other(*cell),parts=parts,place=place)))
        found += [("variacion",(),ask(m,s,7,3,varied=True)) for m,s in self.grid(rng)]
        found += [("desconocida",(),ask(m,True,silent=kind)) for m in BITS for kind in ("ninguna","ambas")]
        if self.family==base.MAIN:
            found += [("encadenada",(),shown(ask(m,s,chained=True),3)) for _ in range(2) for m,s in self.grid(rng,CHAIN)]
            for kind in BITS:
                for one in BITS:
                    for three in BITS:
                        scene = self.place(rng,8).compound(kind,(one,rng.random()<.5,three),range(8))
                        found.append(("compuesta",(),tagged(scene)))
        return found

    def trunk(self, arm):
        """Las unidades de un tronco."""
        regular = [[self.build(d) for d in unit] for unit in self.drafts]
        if arm in ("diversa","valores"):
            return regular
        if arm=="repetida":
            return regular[:1]*len(regular)
        if arm=="superficial":
            return [regular[0],*([self.build(d) for d in unit] for unit in self.drawn["superficial"][1:])]
        if arm=="estrecha":  # Los mismos dominios y detalles, con un solo contexto.
            return [[self.build((place,True,n%2==0,parts)) for n,(place,_,_,parts) in enumerate(unit)] for unit in self.drafts]
        if arm=="local":
            return [[self.build(d,rule=rule) for d in unit] for unit,rule in zip(self.drafts,self.rules(),strict=True)]
        units = regular if arm=="bloques" else self.odd(arm!="rara")
        if arm in ("rara","frecuente"):
            return units
        found = []
        for n in range(0,len(units),BLOCK):
            scenes = [s for unit in units[n:n+BLOCK] for s in unit]
            last = (lambda s: s.tag["celda"][0] is bool(n//BLOCK%2)) if arm=="bloques" else (
                lambda s: s.tag["excepcion"] is (arm=="final"))
            scenes.sort(key=last)  # Estable: dentro de cada parte se conserva el orden.
            found += [scenes[i:i+4] for i in range(0,len(scenes),4)]
        return found

    def itinerary(self, arm):
        """(fase, unidades, dosis tras las que se reinicia, dosis en las que se pregunta) de un brazo."""
        chained = [[self.build(d,chained=True) for d in unit] for unit in self.linked]
        phases = dict(relleno=self.idle,cadena=chained,compuesta=self.pieces,
                      inversion=[[self.build(d,REVERSED) for d in unit] for unit in self.against],
                      retorno=[[self.build(d) for d in unit] for unit in self.again])
        if arm=="cadena_vacia":
            return [("cadena",chained,(0,*LATER),(0,*LATER))]
        if arm in TRUNKS:
            return [("practica",self.trunk(arm),DOSES,asked_at(arm))]
        trunk,names = BRANCHES[arm]
        return [("practica",self.trunk(trunk),tuple(d for d in DOSES if d<=FORK),()),*((n,phases[n],LATER,LATER) for n in names)]

    def battery(self, arm):
        """Las sondas fijas y las del primer dominio, según lo que ese brazo vivió en él."""
        trunk = arm if arm in TRUNKS else BRANCHES[arm][0] if arm in BRANCHES else None
        found = list(self.fixed)
        if trunk:
            rule = self.rules()[0] if trunk=="local" else None
            first = self.trunk(trunk)[0] if trunk in ("local","estrecha") else [self.build(d) for d in self.drafts[0]]
            found += [("identica",(),q) for q in first]
            found += [("ancla",(),self.build(d,rule=rule)) for d in self.drawn["ancla"][0]]
            found += [("excepcion",(),self.build(d,rare=True)) for d in self.drawn["ancla"][0]]
        return [q for kind in KINDS[arm] for q in found if q[0]==kind]


def opening(scene):
    """Las dos aperturas de la pieza preguntada."""
    at = len(scene.ops)-3 if scene.sort=="compuesta" else 0
    return scene.ops[at:at+2]


def role(scene, action):
    pair = opening(scene)
    return str(pair.index(action)) if action in pair else "-"


def nameless(scene):
    """Qué cambió y qué volvió, sin nombres. Es cobertura del mundo, no lectura del motor."""
    states = [s for s,_ in scene.states[:len(scene.ops)]]
    told = sorted({base.course([s[k] for s in states]) for k in states[0]})
    return json.dumps([told,[scene.ops.index(o) for o in scene.ops]])


def coverage(scenes, before):
    """Qué información contiene lo vivido, y cuánta es nueva desde el punto anterior."""
    content = [json.dumps(s.content(),sort_keys=True) for s in scenes]
    cells = Counter(s.tag["celda"] for s in scenes if s.tag["celda"] and not s.tag["excepcion"])
    old = set(content[:before])
    return dict(escenas=len(scenes),pasos=sum(len(s.ops) for s in scenes),distintas=len(set(content)),
                dominios=len({s.tag["dominio"] for s in scenes}),situaciones=[cells[c] for c in GRID],
                transformaciones=len({nameless(s) for s in scenes if not s.tag["excepcion"]}),
                excepciones=sum(s.tag["excepcion"] for s in scenes),
                novedad=mean(c not in old for c in content[before:]) if content[before:] else None)


# --- Un brazo, en su propio proceso. ---

def identity(action, conditions, contents, names):
    """Papel y condiciones, con las referencias sustituidas por su contenido y sin números de fila."""
    def tell(name, value):
        if name.startswith("r."):
            region,ref = name[2:].split("#")
            inside = contents.get(int(ref))
            marks = ["?"] if inside is None else [k for k,v in sorted(inside.items()) if v]
            name = f"r.{region}="+",".join(marks if region else (f"<{names.get(int(k),'?')}>" for k in marks if k!="?"))
        elif name.startswith("d.."):
            name = f"d..<{names.get(int(name[3:]),'?')}>"
        return name if value else f"no {name}"
    return f"{action} | "+" & ".join(sorted(tell(k,v) for k,v in conditions.items()))


def contained(info):
    return {r["id"]:r["content"] for r in info["references"]}


def resolved(info):
    """Relaciones guardadas, con su identidad."""
    contents,names,rows = contained(info),{},[]
    for r in sorted(info.get("relations",()),key=lambda r: r["id"]):  # Una superior siempre es posterior.
        names[r["id"]] = key = identity(r["action"],r["conditions"],contents,names)
        rows.append(dict(id=r["id"],clave=key,aciertos=r["hits"],fallos=r["misses"],
                         recientes=[sum(bool(ok) for _,ok,_ in r["recent"]),len(r["recent"])],
                         diferencia=any(k.startswith(("r.","d.")) for k in r["conditions"]),
                         superior=any(k.startswith(("d..","r.#")) for k in r["conditions"])))
    return rows


class Observer(base.Runner):
    """El observador publicado, que además lee por qué se eligió y qué queda guardado."""

    def __init__(self, *args):
        super().__init__(*args)
        self.keys,self.marks,self.stored,self.contents,self.last = {},{},{},{},None

    def step(self, agent, scene, spent):
        found = super().step(agent,scene,spent)
        self.last = found[0]
        return found

    def live(self, agent, scene, ask=False):
        scene = fresh(scene)
        row = super().live(agent,scene,ask)
        return self.explained(row,scene) if ask else dict(row,final=scene.result)

    @staticmethod
    def index(table, key):
        return None if key is None else table.setdefault(key,len(table))

    def explained(self, row, scene):
        """Lo que el motor declara sobre la respuesta correcta y sobre la elegida."""
        joint,right = self.last["integration"],scene.ops[-1]
        told = joint.get("relations") or {}
        mine,used = told.get(right),[u for u in row.get("relaciones",()) if u["usada"]]
        levels = joint["differences"]["levels"] if "differences" in joint else None
        key = None
        if mine and mine["conditions"]:  # Una referencia nacida en la copia se lee de la propia traza.
            here = {ref:dict.fromkeys(levels[k],True) for k,ref in joint["differences"]["refs"].items() if k in levels}
            key = identity(mine["role"],mine["conditions"],here | self.contents,self.stored)
        return dict(acierto=bool(row.get("acierto")),papel=role(scene,row.get("accion")),parada=row.get("parada","antes"),
                    confianza=row.get("confianza",0),ventaja=row.get("ventaja",0),trabajo=row["trabajo"],
                    consultada=any(told.values()),estado=mine["state"][0] if mine else "-",
                    favor=mine["reading"]["progress"] if mine and mine["reading"] else None,
                    relacion=self.index(self.keys,key),
                    respaldo="-" if not mine or not mine["reading"] else "e" if mine["object"] is None else "r",
                    usada=bool(used),nivel=max((u["nivel"] for u in used),default=0),
                    resuelta=bool(joint.get("settled")),dudosa=right in joint.get("doubtful",()),
                    firma=self.index(self.marks,None if levels is None else json.dumps({k:sorted(v) for k,v in sorted(levels.items())})))

    def practice(self, scenes):
        """Escenas en orden, sobre la base persistente."""
        agent = self.adapter.Integrated(self.path)
        try:
            return [self.live(agent,s) for s in scenes]
        finally:
            agent.close()

    def state(self, folder, wanted):
        """Lo guardado, leído en una copia. `wanted` son operaciones cuyo rastro se busca."""
        if not self.path.exists():
            self.stored,self.contents = {},{}
            return dict(relaciones=[],objetos=0,pasos=0,referencias=0,rastro={a:[0,0] for a in wanted})
        copy = Path(folder)/"estado.sqlite"
        shutil.copyfile(self.path,copy)
        agent = self.adapter.Integrated(copy)
        try:
            info = agent.regulation.inspect()["integration"]
        finally:
            agent.close()
            copy.unlink(missing_ok=True)
        rows = resolved(info)
        self.stored,self.contents = {r["id"]:r["clave"] for r in rows},contained(info)
        trace = {a:[sum(o["action"]==a for o in info["objects"]),sum(s["action"]==a and bool(s["local"]) for s in info["steps"])] for a in wanted}
        return dict(relaciones=[[self.index(self.keys,r["clave"]),r["id"],r["aciertos"],r["fallos"],*r["recientes"],
                                 int(r["diferencia"]),int(r["superior"])] for r in rows],
                    objetos=len(info["objects"]),pasos=len(info["steps"]),referencias=len(info["references"]),rastro=trace)


def dumped(path):
    """Contenido de una base, sin depender de cómo se repartió en páginas."""
    db = sqlite3.connect(path)
    try:
        return hashlib.sha256("\n".join(db.iterdump()).encode()).hexdigest()
    finally:
        db.close()


def bits(values):
    return "".join("1" if v else "0" for v in values)


def packed(rows):
    """Una columna por dato, en el orden de las sondas."""
    column = lambda name: [r[name] for r in rows]
    return dict({k:bits(column(k)) for k in ("acierto","consultada","usada","resuelta","dudosa")},
                papel="".join(column("papel")),estado="".join(column("estado")),respaldo="".join(column("respaldo")),nivel="".join(map(str,column("nivel"))),
                paradas=sum(map(bool,column("parada"))),motivos=dict(Counter(filter(None,column("parada")))),**{k:column(k) for k in ("confianza","ventaja","trabajo","favor","relacion","firma")})


def observe(order):
    """Un brazo con un motor. Solo este proceso lo importa."""
    sys.path.insert(0,order["engine"])
    import micro_cognitive_engine
    if Path(micro_cognitive_engine.__file__).resolve().parent!=(Path(order["engine"])/"micro_cognitive_engine").resolve():
        raise RuntimeError("Se importó otro motor")
    adapter = source.sibling("adapter")
    ledger = adapter.Ledger()
    ledger.install()
    return course(adapter,ledger,order)


def course(adapter, ledger, order):
    """Vive y pregunta un brazo con el agente que se le dé."""
    inputs,folder,arm = source.Inputs(),Path(order["folder"]),order["brazo"]
    path = folder/"curso.sqlite"
    runner = Observer(adapter,ledger,path,inputs)
    material = Material(order["seed"],"valores" if arm=="valores" else base.MAIN)
    battery = material.battery(arm)
    wanted = sorted({q.ops[-1] for kind,_,q in battery if kind in TRACED})
    points,lived,shared = [],[],None

    def spend(call):
        work,sql = ledger.total(),ledger.sql
        value = call()
        return value,ledger.total()-work,ledger.sql-sql

    for phase,units,doses,asked in material.itinerary(arm):
        done,before,rows,work,sql,uses = 0,len(lived),[],0,0,[]
        for dose in doses:
            scenes = [s for unit in units[done:dose] for s in unit]
            done,runner.stage,runner.used = dose,"practica",[]
            lived += scenes
            if scenes:
                more,*cost = spend(lambda: runner.practice(scenes))
                rows,work,sql,uses = rows+more,work+cost[0],sql+cost[1],uses+runner.used
            if phase=="practica" and dose==FORK:
                shared = dumped(path)
            if dose not in asked:
                continue
            point = dict(fase=phase,dosis=dose,cobertura=coverage(lived,before),
                         practica=dict(escenas=len(rows),errores=sum(r["errores"] for r in rows),completas=sum(r["completa"] for r in rows),
                                       finales=dict(Counter(r["final"] for r in rows)),
                                       primeros="".join(bits(r["primeros"][-1:]) for r in rows),trabajo=work,sql_miles=sql,
                                       usos=[len(uses),sum(u["acierto"] for u in uses)],
                                       superiores=[sum(u["nivel"]>1 for u in uses),sum(u["nivel"]>1 and u["acierto"] for u in uses)]),
                         memoria=runner.state(folder,wanted))
            kept = path.read_bytes() if path.exists() else b""
            runner.stage = "sondas"
            rows,work,sql = spend(lambda: runner.ask(battery,folder))
            runner.broken["curso_alterado"] += kept!=(path.read_bytes() if path.exists() else b"")
            points.append(dict(point,sondas=packed(rows),resolucion=dict(trabajo=work,sql_miles=sql)))
            before,rows,work,sql,uses = len(lived),[],0,0,[]
    return dict(semilla=order["seed"],configuracion=order["config"],brazo=arm,entradas=inputs.digest()["tareas"],huella_base=shared,
                sondas=dict(tipos=dict(Counter(kind for kind,_,_ in battery)),papel="".join(role(q,q.ops[-1]) for _,_,q in battery),
                            situacion="".join("-" if (c := q.tag["celda"]) is None else str(GRID.index(c)) for _,_,q in battery),
                            operacion=[q.ops[-1] if kind in TRACED else None for kind,_,q in battery]),
                puntos=points,claves=list(runner.keys),firmas=list(runner.marks),declara=runner.declares,
                fallos_traza=dict(runner.faults),violaciones={k:v for k,v in runner.broken.items() if v})


def launch(config, seed, arm, engine):
    """Ni la carpeta ni los argumentos dicen al motor qué semilla o brazo es."""
    with tempfile.TemporaryDirectory(prefix="sonda_") as folder:
        env = {k:v for k,v in os.environ.items() if not k.startswith("PYTHON")}
        env.update(PYTHONHASHSEED="0",PYTHONDONTWRITEBYTECODE="1",PYTHONUTF8="1")
        order = json.dumps(dict(config=config,seed=seed,brazo=arm,engine=engine,folder=folder))
        done = subprocess.run([sys.executable,"-s","-P",str(HERE/"pilot.py"),"--brazo"],input=order,cwd=folder,
                              env=env,capture_output=True,text=True,encoding="utf-8",timeout=source.SECONDS)
        if done.returncode:
            raise RuntimeError(f"{config}, {arm}, semilla {seed}:\n{done.stderr[-3000:]}")
        return json.loads(done.stdout)


# --- Medidas. Nada de aquí en adelante consulta un motor. ---

def spans(run):
    """Posiciones de cada tipo de sonda."""
    found,at = {},0
    for kind,count in run["sondas"]["tipos"].items():
        found[kind] = range(at,at+count)
        at += count
    return found


def favourable(row, i):
    return row["favor"][i] is not None and row["favor"][i]>=.5


def cause(run, history, kind, i):
    """Por qué falló una sonda en el último punto de `history`. El orden es el del protocolo.

    `history` son pares (corrida, punto): una rama continúa los puntos de su tronco.
    """
    asked,point = run["sondas"],history[-1][1]
    row,strict,where = point["sondas"],spans(run)["estricta"],spans(run)[kind]
    if row["firma"][i] is not None and any(row["firma"][j]==row["firma"][i] and asked["papel"][j]!=asked["papel"][i] for j in strict):
        return "representacion"
    if favourable(row,i):
        return "no_usada"
    if row["consultada"][i]=="0" and any(asked["situacion"][j]==asked["situacion"][i] and favourable(row,j) for j in strict):
        return "no_consultada"
    for past,old in reversed(history[:-1]):  # La última vez que habló a favor.
        if kind in spans(past) and favourable(old["sondas"],j := spans(past)[kind][i-where[0]]):
            key = old["sondas"]["relacion"][j]
            key = None if key is None else past["claves"][key]
            if key in stored(run,point):
                return "inaccesible"
            return "desaparecida" if any(key in stored(r,p) for r,p in history[:-1]) else "evidencia_caducada"
    return "no_adquirida"


def stored(run, point):
    return {run["claves"][r[0]] for r in point["memoria"]["relaciones"]}


def measures(run, trunk=None):
    """Una lista por medida, con un valor por punto. `None` si la medida no existe ahí."""
    where,asked,table = spans(run),run["sondas"],[]
    past = [(trunk,p) for p in trunk["puntos"] if p["dosis"]<=FORK] if trunk else []
    work = sum(p["practica"]["trabajo"] for _,p in past)
    seen = [stored(r,p) for r,p in past]
    for n,point in enumerate(run["puntos"]):
        row,memory,lived = point["sondas"],point["memoria"],point["practica"]
        history = past+[(run,p) for p in run["puntos"][:n+1]]
        share = lambda flags: mean(flags) if (flags := list(flags)) else None
        hit = lambda kind: [int(row["acierto"][i]) for i in where[kind]]
        found = {}
        for kind,places in where.items():
            found[f"trabajo.{kind}"] = share(row["trabajo"][i] for i in places)
            found[f"ventaja.{kind}"] = share(row["ventaja"][i] for i in places)
            if kind=="desconocida":
                continue
            found[f"acierto.{kind}"] = share(hit(kind))
            if kind!="excepcion":  # La otra apertura, o una acción que no estaba en la escena.
                found[f"otra.{kind}"] = share(row["papel"][i] not in ("-",asked["papel"][i]) for i in places)
                found[f"ajena.{kind}"] = share(row["papel"][i]=="-" for i in places)
        for c in range(4):
            found[f"acierto.estricta.situacion{c}"] = share(int(row["acierto"][i]) for i in where["estricta"] if asked["situacion"][i]==str(c))
        for c,name in enumerate(("contexto_quieto","contexto_alterna")):
            found[f"acierto.estricta.{name}"] = share(int(row["acierto"][i]) for i in where["estricta"] if int(asked["situacion"][i])//2==c)
        if "renombrada" in where:
            found["equivalencia"] = share(row["papel"][a]==row["papel"][b] for a,b in zip(where["estricta"],where["renombrada"]))
        if "desconocida" in where:
            found["separacion"] = found["ventaja.estricta"]-found["ventaja.desconocida"]
        if "excepcion" in where:
            found["discriminacion"] = share(a and b for a,b in zip(hit("ancla"),hit("excepcion")))
        if "encadenada" in where:
            found["uso_superior"] = share(row["nivel"][i]=="2" for i in where["encadenada"])
        for kind in TRACED:
            if kind in where:  # Qué queda de la operación correcta cuando se falla.
                left = [memory["rastro"][asked["operacion"][i]] for i in where[kind] if row["acierto"][i]=="0"]
                found[f"fallo_con_rastro.{kind}"] = sum(any(x) for x in left)/len(where[kind])
                found[f"fallo_sin_rastro.{kind}"] = sum(not any(x) for x in left)/len(where[kind])
        work += lived["trabajo"]
        now,before = stored(run,point),seen[-1] if seen else set()
        ever = set().union(*seen)
        recent = [sum(r[k] for r in memory["relaciones"]) for k in (4,5)]
        found |= {"practica.trabajo_acumulado":work,"practica.errores_por_escena":lived["errores"]/lived["escenas"] if lived["escenas"] else None,
                  "practica.completas":lived["completas"]/lived["escenas"] if lived["escenas"] else None,
                  "practica.primer_intento":share(map(int,lived["primeros"])),"resolucion.trabajo":point["resolucion"]["trabajo"],
                  "memoria.objetos":memory["objetos"],"memoria.pasos":memory["pasos"],"memoria.referencias":memory["referencias"]}
        if run["declara"]:
            found |= {"relaciones.total":len(memory["relaciones"]),"relaciones.con_diferencias":sum(r[6] for r in memory["relaciones"]),
                      "relaciones.superiores":sum(r[7] for r in memory["relaciones"]),
                      "relaciones.nuevas":len(now-ever),"relaciones.perdidas":len(before-now),"relaciones.reaparecidas":len((now & ever)-before),
                      "relaciones.evidencia_favorable":recent[0]/recent[1] if recent[1] else None,
                      "disponible.estricta":share(favourable(row,i) for i in where["estricta"]),
                      "usada.estricta":share(row["usada"][i]=="1" for i in where["estricta"]),
                      "colision":share(any(row["firma"][j]==row["firma"][i] and asked["papel"][j]!=asked["papel"][i] for j in where["estricta"])
                                       for i in where["estricta"])}
            for kind in OPENINGS:
                if kind in where:
                    told = Counter(cause(run,history,kind,i) for i in where[kind] if row["acierto"][i]=="0")
                    found |= {f"causa.{kind}.{c}":told[c]/len(where[kind]) for c in CAUSES}
        seen.append(now)
        table.append({k:round(v,4) if isinstance(v,float) else v for k,v in found.items()})
    return {k:[t.get(k) for t in table] for k in dict.fromkeys(k for t in table for k in t)}


def summarize(runs, seeds):
    """brazo -> motor -> puntos y medidas. Cada medida es una matriz [punto][semilla]."""
    by = {(r["brazo"],r["configuracion"],r["semilla"]):r for r in runs}
    found = {}
    for arm in ARMS:
        for config in CONFIGS:
            told = [measures(by[arm,config,s],by[BRANCHES[arm][0],config,s] if arm in BRANCHES else None) for s in seeds]
            points = [dict(fase=p["fase"],dosis=p["dosis"],cobertura=p["cobertura"]) for p in by[arm,config,seeds[0]]["puntos"]]
            names = dict.fromkeys(k for t in told for k in t)
            found.setdefault(arm,{})[config] = dict(puntos=points,medidas={
                k:[[t[k][n] if k in t else None for t in told] for n in range(len(points))] for k in names})
    return found


class Table:
    """Lee el resumen por brazo, dosis y medida. Devuelve un valor por semilla."""

    def __init__(self, summary):
        self.summary = summary

    def at(self, arm, measure, dose, config="actual", phase=None):
        """Con varias dosis, la media de ellas en cada semilla."""
        side = self.summary[arm][config]
        phase = phase or side["puntos"][0]["fase"]
        doses = dose if isinstance(dose,tuple) else (dose,)
        rows = [side["medidas"][measure][n] for n,p in enumerate(side["puntos"]) if p["fase"]==phase and p["dosis"] in doses]
        if len(rows)!=len(doses):
            raise KeyError((arm,phase,dose))
        return [mean(column) for column in zip(*rows)]

    def curve(self, arm, measure, config="actual"):
        return self.summary[arm][config]["medidas"][measure]


def regime(at):
    """Régimen de una curva media de tronco, dada como dosis -> valor."""
    first = next((d for d in at if at[d]>=.75),None)
    change = round(mean((at[24],at[32]))-mean((at[8],at[12])),4)
    name = ("adquirida" if all(at[d]>=.65 for d in at if d>first) else "inestable") if first is not None else (
        "en_curso" if change>=.10 else "regresion" if change<=-.10 else "estancada")
    return dict(regimen=name,alcanza=first,cambio_tardio=change,maximo=max(at.values()),final=at[DOSES[-1]])


def regimes(table):
    """Régimen por tronco, motor y tipo, con la causa mayoritaria de los fallos tardíos."""
    found = {}
    for arm in TRUNKS:
        for config in CONFIGS:
            for kind in KINDS[arm]:
                if kind=="desconocida":
                    continue
                told = regime(dict(zip(asked_at(arm),map(mean,table.curve(arm,f"acierto.{kind}",config)),strict=True)))
                if f"causa.{kind}.{CAUSES[0]}" in table.summary[arm][config]["medidas"]:
                    late = {c:mean(table.at(arm,f"causa.{kind}.{c}",(24,32),config)) for c in CAUSES}
                    top = max(late,key=late.get)
                    told |= dict(causas=late,causa_mayoritaria=top if 2*late[top]>sum(late.values()) else None)
                    if arm=="diversa":
                        told["lectura"] = reading(told)
                found.setdefault(arm,{}).setdefault(config,{})[kind] = told
    return found


def reading(told):
    """Lectura conjunta del protocolo, solo para `diversa`."""
    if told["regimen"] in ("adquirida","en_curso"):
        return "transitorio"
    if told["regimen"] in ("inestable","regresion"):
        return "retencion"
    return "compatible_con_limite" if told["causa_mayoritaria"] in ("representacion","no_usada","no_consultada") else "sin_decidir"


def jumps(curve):
    """Intervalos de una curva que cumplen las cuatro condiciones de una transición."""
    span = max(curve)-min(curve)
    return [i for i in range(len(curve)-1) if curve[i+1]-curve[i]>=max(.375,.6*span)
            and all(v<=curve[i]+.125 for v in curve[:i]) and all(v>=curve[i+1]-.125 for v in curve[i+2:])]


def false_alarm(first, last, count=2000):
    """Frecuencia del criterio en curvas graduales con el mismo principio y el mismo final."""
    rng,n = Random(f"transicion/{first}/{last}"),len(DOSES)
    ramp = [first+(last-first)*i/(n-1) for i in range(n)]
    return round(sum(bool(jumps([sum(rng.random()<p for _ in range(4))/4 for p in ramp])) for _ in range(count))/count,4)


BEFORE = ("disponible.estricta","relaciones.con_diferencias","relaciones.nuevas","ventaja.estricta","practica.errores_por_escena")


def transitions(table, seeds):
    """Candidatos por motor y semilla en `diversa`, la curva densa, con lo que ocurría antes."""
    found = {}
    for arm in ("diversa",):
        for config in CONFIGS:
            side = table.summary[arm][config]
            curves = list(zip(*side["medidas"]["acierto.estricta"]))
            told = []
            for seed,(n,curve) in zip(seeds,enumerate(curves)):
                for i in jumps(curve):
                    window = [k for k in (i-1,i,i+1) if k>=0]
                    past = {m:[side["medidas"][m][k][n] for k in window] for m in BEFORE if m in side["medidas"]}
                    ready = past.get("disponible.estricta",())
                    told.append(dict(semilla=seed,desde=DOSES[i],hasta=DOSES[i+1],antes=curve[i],despues=curve[i+1],
                                     puntos=[DOSES[k] for k in window],antecedentes=past,
                                     transformaciones=[side["puntos"][k]["cobertura"]["transformaciones"] for k in window],
                                     precursor=len(ready)==3 and ready[1]-ready[0]>=.25))
            found.setdefault(arm,{})[config] = dict(candidatos=told,semillas=len({t["semilla"] for t in told}),
                                                    falsa_alarma=false_alarm(mean(c[0] for c in curves),mean(c[-1] for c in curves)))
    return found


def judge(table, moved, runs):
    """Cada criterio por separado, sobre el motor actual."""
    at = table.at

    def gap(one, other, floor):
        return borrowed.margin([a-b for a,b in zip(one,other,strict=True)],floor)

    def level(values, floor):
        return dict(cumple=mean(values)>=floor,media=mean(values),minimo=floor,por_semilla=values)

    def near(one, other, limit, below=False, above=False):
        """Tolerancia sobre la media. `below` o `above` limitan solo ese lado."""
        shift = mean(a-b for a,b in zip(one,other,strict=True))
        return dict(cumple=(above or shift>=-limit) and (below or shift<=limit),media=shift,tolerancia=limit)

    def every(**parts):
        return dict(cumple=all(p["cumple"] for p in parts.values()),**parts)
    top,strict = DOSES[-1],"acierto.estricta"
    full = at("diversa",strict,top)
    most = -(-len(full)*6//8)
    pairs = {}
    for r in runs:
        pairs.setdefault((r["brazo"],r["semilla"]),{})[r["configuracion"]] = r
    differ = sum(p["actual"]["entradas"]!=p["referencia"]["entradas"] for p in pairs.values())
    broken = sum(sum(r["violaciones"].values()) for r in runs)
    apart = sum(r["huella_base"]!=pairs[BRANCHES[r["brazo"]][0],r["semilla"]][r["configuracion"]]["huella_base"]
                for r in runs if r["brazo"] in BRANCHES)
    faults = dict(sum((Counter(r["fallos_traza"]) for r in runs if r["declara"]),Counter()))
    told = [r["declara"] for r in runs if r["configuracion"]=="actual"]
    spent = {part:{c:sum(p[part]["trabajo"] for r in runs if r["configuracion"]==c for p in r["puntos"]) for c in CONFIGS}
             for part in ("practica","resolucion")}
    total = round(sum(v["actual"] for v in spent.values())/sum(v["referencia"] for v in spent.values()),3)
    # En `bloques`, el contexto vivido al final de cada tramo de ocho unidades.
    side = {True:[],False:[]}
    for n,dose in enumerate(SAME):
        side[bool(n%2)].append(dose)
    names = {True:"acierto.estricta.contexto_quieto",False:"acierto.estricta.contexto_alterna"}
    ended = [mean(v) for v in zip(*(at("bloques",names[last],d) for last,doses in side.items() for d in doses))]
    other = [mean(v) for v in zip(*(at("bloques",names[not last],d) for last,doses in side.items() for d in doses))]
    jump = moved["diversa"]["actual"]
    upper = sum(v>0 for v in at("cadena","uso_superior",LATER,phase="cadena"))
    chain = lambda arm,dose: at(arm,"acierto.encadenada",dose,phase="cadena")
    solved = at("diversa","trabajo.estricta",top),at("diversa","trabajo.estricta",4)
    return dict(
        L1_adquisicion=every(nivel=level(full,.75),antes_despues=gap(full,at("diversa",strict,0),.25),
                             frente_a_local=gap(full,at("local",strict,top),.25),
                             frente_a_referencia=gap(full,at("diversa",strict,top,"referencia"),.20)),
        L2_dosis=gap(at("diversa",strict,(24,32)),at("diversa",strict,(4,6)),.15),
        L3_novedad=every(**{f"diversa_{d}":gap(at("diversa",strict,d),at("repetida",strict,d),.20) for d in (16,32)},
                         superficial=near(at("superficial",strict,top),at("repetida",strict,top),.10)),
        L4_transformaciones=every(no_vivido=gap(at("diversa",names[False],top),at("estrecha",names[False],top),.25),
                                  vivido=near(at("estrecha",names[True],top),at("diversa",names[True],top),.10,below=True)),
        L5_frecuencia=every(nivel=level(at("frecuente","acierto.excepcion",top),.75),
                            frente_a_rara=gap(at("frecuente","acierto.excepcion",top),at("rara","acierto.excepcion",top),.15),
                            regla=near(at("frecuente",strict,top),full,.10,below=True)),
        L6_distribucion=every(**{f"{arm}_{kind}":near(at(arm,f"acierto.{kind}",SAME),at("frecuente",f"acierto.{kind}",SAME),.10)
                                 for arm in ("inicio","final") for kind in ("excepcion","estricta")}),
        L7_alternancia=every(orden=near(at("bloques",strict,SAME),at("diversa",strict,SAME),.10),
                             recencia=near(ended,other,.15,above=True)),
        L8_contracasos=every(**{f"{k}_nivel":level(at("diversa",f"acierto.{k}",top),.75) for k in ("contexto","transformacion")},
                             **{f"{k}_dosis":gap(at("diversa",f"acierto.{k}",top),at("diversa",f"acierto.{k}",4),.25)
                                for k in ("contexto","transformacion")}),
        L9_renombrado=every(nivel=level(at("diversa","acierto.renombrada",top),.75),equivalencia=level(at("diversa","equivalencia",top),.90)),
        L10_retencion=every(**{k:near(at("relleno",f"acierto.{k}",TOP,phase="relleno"),at("diversa",f"acierto.{k}",FORK),.10,below=True)
                               for k in ("estricta","identica")}),
        L11_revision=every(cambio=level(at("inversion","otra.estricta",TOP,phase="inversion"),.60),
                           retorno=level(at("inversion",strict,TOP,phase="retorno"),.60),
                           ahorro=gap(at("inversion",strict,(1,2),phase="retorno"),at("diversa",strict,(1,2)),.15)),
        L12_composicion=every(nivel=level(chain("cadena",TOP),.75),
                              frente_a_local=gap(chain("cadena",(1,2)),chain("cadena_local",(1,2)),.15),
                              frente_a_vacia=gap(chain("cadena",(1,2)),chain("cadena_vacia",(1,2)),.15),
                              uso_superior=dict(cumple=upper>=most,semillas=upper,minimo=most)),
        L13_composicion_lejana=every(nivel=level(at("compuesta","acierto.compuesta",TOP,phase="compuesta"),.75),
                                     frente_a_referencia=gap(at("compuesta","acierto.compuesta",TOP,phase="compuesta"),
                                                             at("compuesta","acierto.compuesta",TOP,"referencia","compuesta"),.20)),
        L14_representacion=every(cambios=dict(cumple=max(at("diversa","colision",top))==0,media=mean(at("diversa","colision",top))),
                                 valores=dict(cumple=min(at("valores","colision",top))==1,media=mean(at("valores","colision",top))),
                                 techo=dict(cumple=mean(at("valores",strict,top))<=.60,media=mean(at("valores",strict,top)),maximo=.60)),
        L15_coste=every(resolver=dict(cumple=mean(solved[0])<=mean(solved[1]),despues=mean(solved[0]),antes=mean(solved[1])),
                        total=dict(cumple=total<=1.25,razon=total,margen=1.25,partes=spent)),
        L16_transicion=dict(cumple=jump["semillas"]>=most and jump["falsa_alarma"]<=.05,semillas=jump["semillas"],minimo=most,
                            falsa_alarma=jump["falsa_alarma"]),
        L17_traza=dict(cumple=all(told) and not faults,declara=all(told),fallos=faults),
        L18_integridad=dict(cumple=not (differ or broken or apart),entradas_distintas=differ,violaciones=broken,bases_distintas=apart))


# --- La ejecución. ---

def published():
    return json.loads((SOURCE/"results.json").read_text(encoding="utf-8"))


def instrument(known=None):
    """Identidad de todo lo que mide. Lo prestado debe ser lo publicado."""
    known,found = (known or published())["instrumento"],base.instrument()
    if found["differentiation/pilot.py"]!=known["differentiation/pilot.py"]:
        raise RuntimeError("El instrumento de experiments/differentiation no es el publicado")
    return dict({k:v for k,v in found.items() if k!="differentiation/PROTOCOL.md"},
                **{f"learning_dynamics/{n}":borrowed.normal_hash(HERE/n) for n in ("pilot.py","PROTOCOL.md")})


def prepare(folder, known=None):
    """Copias de ambos motores. Deben ser exactamente los de la evaluación anterior."""
    engines,known = base.prepare(folder),(known or published())["motores"]
    for config in CONFIGS:
        if engines[config]["sha256"]!=known[config]["sha256"]:
            raise RuntimeError(f"El motor {config} no es el publicado")
    return engines


def analyse(runs, seeds):
    """Todo lo derivado. Se puede rehacer desde `corridas` sin motores."""
    summary = summarize(runs,seeds)
    table = Table(summary)
    moved = transitions(table,seeds)
    return dict(criterios=judge(table,moved,runs),regimenes=regimes(table),transiciones=moved,resumen=summary)


def run(seeds):
    """Ambos motores en los mismos brazos."""
    known = published()
    own = instrument(known)
    with tempfile.TemporaryDirectory(prefix="motores_") as folder:
        engines = prepare(Path(folder),known)
        jobs = [(c,s,arm,engines[c]["ruta"]) for s in seeds for arm in ARMS for c in CONFIGS]
        with ThreadPoolExecutor(WORKERS) as pool:
            runs = list(pool.map(lambda job: launch(*job),jobs))
    return json.loads(json.dumps(dict(
        semillas=list(seeds),motores={c:{k:v for k,v in e.items() if k!="ruta"} for c,e in engines.items()},
        instrumento=own,limite=source.LIMIT,
        diseno=dict(dosis=DOSES,dosis_dispersas=SPARSE,dosis_ramas=LATER,bifurcacion=FORK,troncos=TRUNKS,ramas=BRANCHES,sondas=KINDS,
                    situaciones=[f"contexto {'quieto' if m else 'alterna'}, señalada {'primera' if s else 'segunda'}" for m,s in GRID]),
        **analyse(runs,seeds),corridas=runs)))


def main():
    parser = argparse.ArgumentParser(description="Dinámica del aprendizaje, evaluación pareada")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--ensayo",action="store_true",help="semilla de depuración, no guarda nada")
    mode.add_argument("--reservas",action="store_true",help="semillas reservadas, exige orden expresa del usuario")
    mode.add_argument("--brazo",action="store_true",help=argparse.SUPPRESS)
    parser.add_argument("--check",action="store_true",help="con --reservas, repite y compara sin escribir")
    args = parser.parse_args()
    if args.check and not args.reservas:
        parser.error("--check acompaña a --reservas")
    if args.brazo:
        print(json.dumps(observe(json.loads(sys.stdin.read())),ensure_ascii=False))
        return 0
    if args.ensayo:
        result = run((DEBUG,))
        print(json.dumps({k:v for k,v in result.items() if k not in ("corridas","resumen")},ensure_ascii=False,indent=1))
        return 0
    if args.check!=RESULTS.exists():
        parser.error("No hay results.json que comprobar" if args.check else "results.json ya existe y no se sobrescribe")
    result = run(RESERVED)
    if args.check:
        same = source.stable_part(result)==source.stable_part(json.loads(RESULTS.read_text(encoding="utf-8")))
        print("Idéntico" if same else "DIFERENTE")
        return 0 if same else 1
    with RESULTS.open("x",encoding="utf-8",newline="\n") as file:
        file.write("{\n"+",\n".join(f"{json.dumps(k)}:{json.dumps(v,ensure_ascii=False,separators=(',',':'))}" for k,v in result.items())+"\n}\n")
    print(json.dumps(result["criterios"],ensure_ascii=False,indent=1))
    return 0


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
