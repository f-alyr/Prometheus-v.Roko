"""Can the engine find, in its own experience, what it must keep to rebuild its trajectories?

Protocol in PROTOCOL.md. Run with:
    py -3.12 experiments/reconstruction/crystallization/pilot.py --ensayo [--check]     debug seed only
    py -3.12 experiments/reconstruction/crystallization/pilot.py --reservas [--check]   held-out seeds
Walk, contrast, vetoes and waking arms are those of the previous pilots, unmodified. Selection only
reads lived experience. Reduced memories are answered by a process that never saw the original.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
from random import Random
import shutil
import sqlite3
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
import zlib

HERE = Path(__file__).resolve().parent


def _previous():
    """The pilot of phase A under its own name: every file is called pilot.py."""
    name = "sufficiency_for_crystallization"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name,HERE.parent/"sufficiency"/"pilot.py")
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules[name]


sp = _previous()
pl,rc,rp,ip = sp.pl,sp.rc,sp.rp,sp.ip

SEEDS,DEBUG = tuple(range(140,148)),106
WORKERS,SECONDS = 4,360
REPLICAS,RELATIONS = 5,pl.RELATIONS
MAIN,SMALL = 16,8          # Expansions. 16 exhaust this frontier: what is measured is the content, not the order.
REHEARSED = 4              # Latest experiences rehearsed per trajectory and outcome.
SCENES,DRAWS,PAGE = 2,3,512
FAILURES,NOVEL = 6,3       # Experiences lived after reloading: the change and the new fragment.
HORIZONS,HORIZON = (10,100,1000,10_000),1000
WHOLE = dict(B1="control",B2="provisional",B3="latencia")  # Condition -> waking arm that lived it.
RANDOM = tuple(f"B6_{i}" for i in range(DRAWS))
REDUCED = ("B4","B5",*RANDOM,"B7","mutilada")
CONDITIONS = (*WHOLE,"B4","B5","B6","B7","mutilada")
SOLVABLE = ("habitual","conocida","rara","sintesis","alternativa","multiple")
HOPELESS = ("excepcion","sin_salida","inconexa")
LATER = ("cambio","fragmento_nuevo","conocida_despues")


# --- World: ground truth. The engine only receives signals and the operations that happened. ---

class World(pl.World):
    def __init__(self, seed, relation, replica):
        self.rng = rng = Random(f"cristalizacion/{seed}/{relation}/{replica}")
        self.relation = relation
        name = lambda: ip.ref.label(rng)
        self.n = n = {k:name() for k in "S d1 d2 m p h q G r K p1 v V u U Z far".split()}
        self.signals = [name() for _ in range(6)]
        order = rng.sample(self.signals,6)
        self.scope,(self.sq,self.sp,self.sx),self.noise = order[:2],order[2:5],order[5:]
        self.codes = rng.sample([(a,b) for a in (False,True) for b in (False,True)],4)
        self.good = {s:rng.random()<.5 for s in (self.sq,self.sp,self.sx)}
        self.laws = {}
        for route in ("S d1 d2","S m d2","S p h q G","S r K","S p1 G","m G","S v V","S far","u U","K Z"):
            route = route.split()
            self.laws.update({(n[a],n[b]):None for a,b in zip(route,route[1:])})
        self.laws.update({(n["q"],n["G"]):self.sq,(n["p1"],n["G"]):self.sp,(n["r"],n["K"]):self.sx,
                          (n["m"],n["G"]):pl.VETO})
        self.episodes = []
        often,seldom = (lambda: self.times(True)),(lambda: self.times(False))
        self.lived("S d1 d2",8,scope=0)
        # Whole trajectories and, in other experiences, the pieces that they share.
        for route,times in (("S d1",2),("d1 d2",2),("S m d2",often()),("S m",2),("m d2",2),("S p h",often()),("S p",2),
                            ("p h",2),("h q G",often()),("h q",2),("S r K",often()),("S r",2),("r K",3),("S p1",often()),
                            ("m G",2),("S v V",2),("S far",seldom()),("u U",2)):
            self.lived(route,times)
        for node,signal in (("q",self.sq),("p1",self.sp)):
            self.pairs(node,signal)
        self.lived("r K",3,holds=False)  # The infrequent exception.
        rng.shuffle(self.episodes)
        self.source = {(n["h"],n["q"]),(n["q"],n["G"])}

    def lived(self, route, times, scope=None, holds=True):
        """One trajectory several times. The laws, not the caller, decide how each one ends."""
        nodes = tuple(self.n[k] for k in route.split())
        law = self.laws[nodes[-2:]]
        for _ in range(times):
            signals = self.scene(self.rng.randrange(4) if scope is None else scope)
            if law in self.good:
                signals[law] = self.good[law] is holds
            self.episodes.append(sp.episode(self,nodes,signals))

    def changed(self):
        """The same world once the usual procedure has stopped working."""
        other = copy.copy(self)
        other.laws = {**self.laws,(self.n["d1"],self.n["d2"]):pl.VETO}
        return other

    def examine(self, tag):
        """Hidden questions: (kind, scope, moment, problem). Another generator, never the one of the life."""
        rng,out = Random(f"cristalizacion/{tag}/preguntas"),[]
        any_ = {}
        kinds = dict(habitual=("d2",any_),conocida=("K",{self.sx:True}),rara=("V",any_),
                     sintesis=("G",{self.sq:True,self.sp:False}),alternativa=("G",{self.sq:False,self.sp:True}),
                     multiple=("G",{self.sq:True,self.sp:True}),excepcion=("K",{self.sx:False}),
                     sin_salida=("G",{self.sq:False,self.sp:False}),inconexa=("U",any_),
                     cambio=("d2",any_),fragmento_nuevo=("Z",{self.sx:True}),conocida_despues=("K",{self.sx:True}))
        for kind,(goal,wanted) in kinds.items():
            for scope in (0,1) if kind in SOLVABLE else (0,):
                for _ in range(SCENES):
                    signals = sp.scene(self,rng,scope,**{s:self.good[s] is holds for s,holds in wanted.items()})
                    out.append((kind,scope,"despues" if kind in LATER else "antes",
                                pl.Problem(kind,signals,self.n[goal],kind not in HOPELESS)))
        rng.shuffle(out)
        return out

    def aftermath(self, tag):
        """What is lived after reloading: failures of the usual procedure and one new fragment."""
        rng,n,now = Random(f"cristalizacion/{tag}/despues"),self.n,[]
        for i in range(FAILURES):
            now.append((sp.scene(self,rng,rng.randrange(4)),(n["d1"],n["d2"],pl.FAIL)))
        for i in range(NOVEL):
            now.append((sp.scene(self,rng,rng.randrange(4)),(n["K"],n["Z"],rc.END)))
        rng.shuffle(now)
        return now


# --- What is stored. An element is one experience, or one signal of one trajectory. ---

def path_of(ops):
    return ops[:-1]


def keep(lives, gone=(), cells=()):
    """The experiences that remain, without the signals released from their trajectory."""
    return [(i,{k:v for k,v in s.items() if (path_of(ops),k) not in cells},ops) for i,s,ops in lives if i not in gone]


def logical(lives):
    return sum(len(str(i))+len(json.dumps(s).encode())+len(json.dumps(ops).encode()) for i,s,ops in lives)


def imprint(lives):
    """Identity of what a memory contains, in its order and without its identifiers."""
    return hashlib.sha256(json.dumps([(s,ops) for _,s,ops in lives]).encode()).hexdigest()


EXTRA = dict(provisional=("p_objeto","id INTEGER PRIMARY KEY,nivel TEXT,tras TEXT,condiciones TEXT,sigue TEXT,"
                          "estado TEXT,aciertos INTEGER,fallos INTEGER,ultimos TEXT,frontera TEXT"),
             latencia=("p_fuerza","nivel TEXT,tras TEXT,rasgo TEXT,valor INTEGER,aciertos INTEGER,fallos INTEGER,"
                       "PRIMARY KEY(nivel,tras,rasgo,valor)"))


def archive(path, mind, operator):
    """A file with only what is needed to live again. The same schema for every condition."""
    db = sqlite3.connect(path)
    db.execute(f"PRAGMA page_size={PAGE}")
    db.execute("CREATE TABLE p_episodio(id INTEGER PRIMARY KEY,senales TEXT,operaciones TEXT)")
    db.executemany("INSERT INTO p_episodio VALUES(?,?,?)",
                   mind.log.form.engine.db.execute("SELECT * FROM p_episodio ORDER BY id"))
    if operator in EXTRA:
        table,columns = EXTRA[operator]
        rows = mind.arm.engine.db.execute(f"SELECT * FROM {table}").fetchall()
        db.execute(f"CREATE TABLE {table}({columns})")
        db.executemany(f"INSERT INTO {table} VALUES({','.join('?'*len(rows[0]))})",rows)
    db.commit()
    db.execute("VACUUM")
    db.close()


def carve(source, target, gone, cells):
    """Physical deletion in a copy. Returns the size of the file before and after compacting it."""
    shutil.copyfile(source,target)
    db = sqlite3.connect(target)
    rows = [(i,json.loads(s),tuple(json.loads(o))) for i,s,o in db.execute("SELECT * FROM p_episodio ORDER BY id")]
    left = keep(rows,gone,cells)
    db.executemany("DELETE FROM p_episodio WHERE id=?",[(i,) for i in sorted(gone)])
    db.executemany("UPDATE p_episodio SET senales=? WHERE id=?",[(json.dumps(s),i) for i,s,_ in left])
    db.commit()
    before = Path(target).stat().st_size
    db.execute("VACUUM")
    db.close()
    return before,Path(target).stat().st_size


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# --- Selection. It receives experiences and a shell of the engine. Never a world. ---

class Watch(pl.Motor):
    """The same engine, noting which nodes an answer consulted."""

    def __init__(self, mind):
        super().__init__(mind)
        self.used = set()

    def look(self, signals, route):
        self.used.add(route[-1])
        return super().look(signals,route)

    def supported(self, signals, link):
        self.used.add(link[1])
        return super().supported(signals,link)


def remembering(shell, lives):
    """The engine as if only these experiences existed. Nothing stored changes."""
    after = defaultdict(list)
    for i,signals,ops in lives:
        for k,op in enumerate(ops):
            state,group = rc.describe(rc.NAMES,signals,ops[:k])
            after[rc.NAMES,group].append((json.dumps(state,sort_keys=True),op,i))
    shell.log.after = after
    return Watch(shell)


def rehearse(motor, experience):
    """Rebuild a lived success from its start and its goal, or recognise a lived failure."""
    signals,ops = experience
    motor.used = set()
    if ops[-1]==rc.END:
        last = pl.cut(motor.search(signals,ops[0],ops[-2]),MAIN)
        return bool(last["acepta"]),last["trabajo"],motor.used
    link = ops[-3:-1]
    verdict,work = motor.supported(signals,link)
    return link in motor.closed or verdict!="apoyado",work,motor.used


class Selection:
    """Omission trials: what can be excluded without losing what could be rebuilt before?"""

    def __init__(self, shell, lives):
        self.shell,self.lives,self.gone,self.cells = shell,lives,set(),set()
        self.work,self.trials = 0,0
        latest = defaultdict(list)
        for _,signals,ops in lives:
            latest[ops].append((signals,ops))
        motor,self.targets,self.lost = remembering(shell,lives),[],0
        for ops in sorted(latest):
            for experience in latest[ops][-REHEARSED:]:
                ok,work,used = rehearse(motor,experience)
                self.work += work
                if ok:
                    self.targets.append([experience,used])
                else:
                    self.lost += 1  # It could not do this with everything: nothing to preserve.

    def holds(self, gone, cells, touched):
        """Repeat only the rehearsals that consulted what is being excluded."""
        self.trials += 1
        left = keep(self.lives,self.gone|gone,self.cells|cells)
        self.work += len(left)
        motor,news = remembering(self.shell,left),[]
        for i,(experience,used) in enumerate(self.targets):
            if used & touched:
                ok,work,now = rehearse(motor,experience)
                self.work += work
                if not ok:
                    self.targets.insert(0,self.targets.pop(i))  # What failed last is tried first.
                    return False
                news.append((i,now))
        for i,now in news:
            self.targets[i][1] = now
        return True

    def release(self, items, kind):
        """Exclude the whole group. If something is lost, try with each half."""
        if not items:
            return
        if kind=="cells":
            gone,cells,touched = set(),set(items),{node for path,_ in items for node in path}
        else:
            gone,cells = set(items),set()
            touched = {node for i,_,ops in self.lives if i in gone for node in ops}
        if self.holds(gone,cells,touched):
            self.gone |= gone
            self.cells |= cells
        elif len(items)>1:
            half = len(items)//2
            self.release(items[:half],kind)
            self.release(items[half:],kind)

    def run(self):
        of = defaultdict(list)
        for i,signals,ops in self.lives:
            of[path_of(ops)].append(i)
        names = sorted({k for _,s,_ in self.lives for k in s})
        paths = sorted(of,key=lambda p: (-len(p),p))
        self.release([(p,k) for k in names for p in paths],"cells")
        for path in paths:
            self.release(of[path],"gone")
        return self


# --- Controls with the same kinds of element and never fewer bytes than the crystal. ---

def shrink(lives, ids, cells, count, floor):
    """Release in the given order: as many experiences as the crystal, then signals, then the rest."""
    gone,out = set(),set()

    def attempt(more_gone, more_cells):
        if logical(keep(lives,gone|more_gone,out|more_cells))>=floor:
            gone.update(more_gone)
            out.update(more_cells)
    for i in ids[:count]:
        attempt({i},set())
    for c in cells:
        attempt(set(),{c})
    for i in ids[count:]:
        attempt({i},set())
    return gone,out


def elements(lives):
    return [i for i,_,_ in lives],sorted({(path_of(ops),k) for _,s,ops in lives for k in s})


def by_frequency(lives, count, floor):
    """Least recurrent first: trajectories by how often they were lived, signals by how stable they were."""
    ids,cells = elements(lives)
    often,values = Counter(path_of(ops) for _,_,ops in lives),defaultdict(Counter)
    path = {i:path_of(ops) for i,_,ops in lives}
    for _,s,ops in lives:
        for k,v in s.items():
            values[path_of(ops),k][v] += 1
    stable = lambda c: max(values[c].values())/sum(values[c].values())
    return shrink(lives,sorted(ids,key=lambda i: (often[path[i]],i)),sorted(cells,key=lambda c: (stable(c),often[c[0]],c)),
                  count,floor)


def by_chance(lives, count, floor, rng):
    ids,cells = elements(lives)
    return shrink(lives,rng.sample(ids,len(ids)),rng.sample(cells,len(cells)),count,floor)


def by_quota(lives, floor):
    """The latest of each trajectory and outcome in turns, without signals: a rule that rehearses nothing."""
    of = defaultdict(list)
    for i,_,ops in lives:
        of[ops].append(i)
    turns = sorted((len(ids)-1-k,ops,i) for ops,ids in of.items() for k,i in enumerate(ids))
    kept,cells = set(),set(elements(lives)[1])
    for _,_,i in turns:
        if logical(keep([x for x in lives if x[0] in kept],(),cells))>=floor:
            break
        kept.add(i)
    return {i for i,_,_ in lives if i not in kept},cells


# --- Stage 1: live, select and write the copies. ---

def spent(mind):
    return mind.cost.total()+mind.log.form.cost.total()


def shut(mind):
    for db in pl.databases(mind):
        db.close()


def born(operator):
    return rc.Mind(operator,rc.Log(ip.Form("explicita",0)))


def forge(job):
    """Everything that happens with the original at hand. Returns files with opaque names."""
    seed,relation,replica,folder = job
    clock,world = perf_counter(),World(seed,relation,replica)
    tag,out = f"{seed}/{relation}/{replica}",{}
    file = lambda name: str(Path(folder)/f"{hashlib.sha256(f'{tag}/{name}'.encode()).hexdigest()[:20]}.sqlite")
    lives = [(i+1,s,ops) for i,(s,ops) in enumerate(world.episodes)]
    minds = {}
    for name,operator in WHOLE.items():
        mind = minds[name] = born(operator)
        pl.acquire(mind,world.episodes)
        archive(file(name),mind,operator)
        out[name] = dict(archivo=file(name),operador=operator,huella=imprint(lives),adquisicion=spent(mind),
                         identificar=0,escribir=0,ensayos=0,nativo=sum(rp.on_disk(db) for db in pl.databases(mind)),
                         **sizes(file(name),lives))
    source,learning = file("B1"),out["B1"]["adquisicion"]
    mark = digest(source)
    start = perf_counter()
    chosen = Selection(minds["B1"],lives).run()
    selecting = perf_counter()-start
    floor,count = logical(keep(lives,chosen.gone,chosen.cells)),len(chosen.gone)
    cuts = dict(B4=by_frequency(lives,count,floor),B5=(chosen.gone,chosen.cells),B7=by_quota(lives,floor),
                **{name:by_chance(lives,count,floor,Random(f"cristalizacion/{tag}/{name}")) for name in RANDOM})
    # Only the evaluator knows what the source of the synthesis is.
    cuts["mutilada"] = (chosen.gone|{i for i,_,ops in lives if world.source & set(zip(ops,ops[1:]))},chosen.cells)
    untouched = digest(source)==mark  # Excluding and choosing did not write.
    for name,(gone,cells) in cuts.items():
        left = keep(lives,gone,cells)
        loose,_ = carve(source,file(name),gone,cells)
        own = name in ("B5","mutilada")
        out[name] = dict(archivo=file(name),operador="control",huella=imprint(left),adquisicion=learning,
                         identificar=chosen.work if own else 2*len(lives),
                         escribir=sum(1+len(s)+len(ops) for _,s,ops in left),ensayos=chosen.trials if own else 0,
                         sin_compactar=loose,**sizes(file(name),left))
    often = Counter(path_of(ops) for _,_,ops in lives)
    rare = [i for i,_,ops in lives if often[path_of(ops)]<=2]
    # Truth of the evaluator, after choosing: does what remains match the laws?
    kept_cells = [c for c in elements(lives)[1] if c not in chosen.cells]
    law = lambda path: {world.laws[x] for x in zip(path,path[1:])} & set(world.good)
    facts = dict(decisivas=sum(any(k==s for _,k in kept_cells) for s in world.good)/len(world.good),
                 senales_justificadas=sum(k in law(path) for path,k in kept_cells)/max(1,len(kept_cells)),integro=untouched and digest(source)==mark,ventana=max(len(r) for g,r in _groups(lives).items() if g),
                 no_reconstruia=chosen.lost,ensayadas=len(chosen.targets),segundos_seleccion=selecting,
                 celdas=len(elements(lives)[1]),celdas_fuera=len(chosen.cells),
                 raros_conservados=sum(i not in chosen.gone for i in rare)/len(rare),
                 frecuentes_conservados=sum(i not in chosen.gone for i,_,_ in lives if i not in rare)/(len(lives)-len(rare)))
    for mind in minds.values():
        shut(mind)
    return dict(mundo=(seed,relation,replica),memorias=out,hechos=facts,proceso=perf_counter()-clock)


def _groups(lives):
    out = defaultdict(list)
    for i,_,ops in lives:
        for k in range(len(ops)):
            out[ops[k-1] if k else ""].append(i)
    return out


def sizes(path, lives):
    raw = json.dumps([(s,ops) for _,s,ops in lives]).encode()
    size = Path(path).stat().st_size
    db = sqlite3.connect(path)
    extra = sum(len(str(v).encode()) for t,_ in EXTRA.values()
                if db.execute("SELECT 1 FROM sqlite_master WHERE name=?",(t,)).fetchone()
                for row in db.execute(f"SELECT * FROM {t}") for v in row)
    db.close()
    return dict(logicos=logical(lives)+extra,archivo_bytes=size,zlib=len(zlib.compress(raw,9)),experiencias=len(lives),
                senales=sum(len(s) for _,s,_ in lives))


# --- Stages 2 and 3: a process that only receives a file and opaque questions. ---

def revive(path, operator):
    """Rebuild a mind from its file, with the tables that its arm left there."""
    db = sqlite3.connect(path)
    mind = born(operator)
    rows = [(i,json.loads(s),tuple(json.loads(o))) for i,s,o in db.execute("SELECT * FROM p_episodio ORDER BY id")]
    for _,signals,ops in rows:
        mind.log.add(signals,ops)
    if operator=="provisional":
        for i,level,after,cond,value,status,hits,misses,recent,border in db.execute("SELECT * FROM p_objeto ORDER BY id"):
            o = rc.Object(i,(level,after),json.loads(cond),value,status,hits,misses,json.loads(recent),
                          {(k,v) for k,v in json.loads(border)})
            mind.index[o.group,json.dumps(o.conditions,sort_keys=True),value] = o
            mind.active[o.group].append(o)
            mind.save(o)
    if operator=="latencia":
        for level,after,trait,value,right,wrong in db.execute("SELECT * FROM p_fuerza").fetchall():
            mind.strength[(level,after),trait,bool(value)] = [right,wrong]
            mind.write("INSERT OR REPLACE INTO p_fuerza VALUES(?,?,?,?,?,?)",[(level,after,trait,value,right,wrong)])
    db.close()
    return mind,rows


def respond(motor, operator, question):
    """The usual walk, for both budgets. The arm with objects first chains its predictions."""
    ask = question.signals,question.start,question.goal
    first = motor.wake(*ask) if operator=="provisional" else dict(acepta=None,trabajo=0)
    steps = [] if first["acepta"] else motor.search(*ask)
    out = {}
    for limit in (MAIN,SMALL):
        last = pl.cut(steps,limit)
        out[limit] = first["acepta"] or last["acepta"],first["trabajo"]+last["trabajo"]
    return out


def consult(job):
    """No world, no condition, no other memory: a path, the arm that wrote it and what it is asked."""
    path,operator,questions,later,more = job
    mind,rows = revive(path,operator)
    mark,motor = pl.fingerprint(mind),pl.Motor(mind)
    answers = {q.id:respond(motor,operator,q) for q in questions}
    same = pl.fingerprint(mind)==mark
    start = spent(mind)
    pl.acquire(mind,later)
    learning,motor = spent(mind)-start,pl.Motor(mind)
    answers |= {q.id:respond(motor,operator,q) for q in more}
    shut(mind)
    return dict(huella=imprint(rows),igual=same,respuestas=answers,aprender_despues=learning,
                caminos=[ops for _,_,ops in rows])


# --- Stage 4: the evaluator judges answers already given. ---

def inside(route, ops):
    return any(ops[i:i+len(route)]==route for i in range(len(ops)-len(route)+1))


def grade(world, posed, made, found):
    """One memory: a row per question and budget."""
    after,rows = world.changed(),[]
    stored = [path_of(tuple(o)) for o in found["caminos"]]
    for i,(kind,scope,moment,problem) in enumerate(posed):
        truth = after if moment=="despues" else world
        for limit,(route,work) in found["respuestas"][i].items():
            valid = bool(route) and truth.execute(route,problem)
            rows.append(dict(id=i,tipo=kind,ambito=scope,limite=limit,resuelto=valid,falsa=bool(route) and not valid,
                             abstiene=not route,ruta=route,trabajo=work,
                             compuesta=None if not valid else not any(inside(tuple(route),o) for o in stored)))
    lived = {path_of(ops) for _,ops in world.episodes if ops[-1]==rc.END and len(ops)>3}
    return rows,sum(not any(inside(p,o) for o in stored) for p in lived)/len(lived)


rate = sp.rate


def summary(rows, about, base):
    """One condition in one seed."""
    at = lambda limit,*kinds,scope=0: [r for r in rows if r["limite"]==limit and r["ambito"]==scope and r["tipo"] in kinds]
    same = lambda r,b: (r["resuelto"],r["falsa"])==(b["resuelto"],b["falsa"])
    now = [r for r in rows if r["limite"]==MAIN and r["tipo"] not in LATER]
    solved = sum(r["resuelto"] for r in now)
    size = lambda key: rate(about,key)
    fixed,each = size("adquisicion")+size("identificar")+size("escribir"),rate(now,"trabajo")
    main = [r for r in rows if r["limite"]==MAIN]
    return dict(
        principal=rate(at(MAIN,*SOLVABLE)),principal_8=rate(at(SMALL,*SOLVABLE)),
        tipos={k:rate(at(MAIN,k)) for k in SOLVABLE},
        excepcion=round((rate(at(MAIN,"conocida"))+rate(at(MAIN,"excepcion"),"abstiene"))/2,4),
        abstencion={k:rate(at(MAIN,k),"abstiene") for k in HOPELESS},sintesis_abstiene=rate(at(MAIN,"sintesis"),"abstiene"),
        falsas=rate(now,"falsa"),otro_ambito=rate(at(MAIN,*SOLVABLE,scope=1)),
        fragmento_nuevo=rate(at(MAIN,"fragmento_nuevo")),cambio=rate(at(MAIN,"cambio")),
        obsoleta=rate(at(MAIN,"cambio"),"falsa"),conocida_despues=rate(at(MAIN,"conocida_despues")),
        equivalente=round(sum(same(r,b) for r,b in zip(main,base))/len(main),4),
        misma_ruta=rate([dict(x=r["ruta"]==b["ruta"]) for r,b in zip(main,base) if r["resuelto"] and b["resuelto"]],"x"),
        compuesta=rate(now,"compuesta"),soltadas=size("soltadas"),
        bytes={k:size(k) for k in ("logicos","archivo_bytes","sin_compactar","zlib")},
        contenido={k:size(k) for k in ("experiencias","senales")},
        coste=dict({k:size(k) for k in ("adquisicion","identificar","escribir","ensayos","aprender_despues")},consulta=each,
                   consulta_por_solucion=round(sum(r["trabajo"] for r in now)/solved,1) if solved else None,
                   acumulado={str(h):round(fixed+h*each) for h in HORIZONS}))


def judge(by, facts, about):
    """Criteria of the protocol. Each one is judged on its own."""
    def get(name, *path):
        out = []
        for seed in by:
            node = seed[name]
            for key in path:
                node = node[key]
            out.append(node)
        return out
    holds = lambda metric,margin=.05: rp.keeps(get("B5",metric),get("B1",metric),margin)
    ratio = lambda key: [a/b for a,b in zip(get("B5","bytes",key),get("B1","bytes",key))]
    below = lambda values,limit: dict(abre=max(values)<=limit,razon=ip.mean(values),peor=round(max(values),3))
    long_ = lambda name: ip.mean(get(name,"coste","acumulado",str(HORIZON)))
    extra = ip.mean([a-b for a,b in zip(get("B5","falsas"),get("B1","falsas"))])
    mute = ip.mean(get("mutilada","sintesis_abstiene"))
    kept = holds("principal")
    named = {
        "0_hay_competencia":dict(completa=dict(abre=ip.mean(get("B1","principal"))>=.70,valor=ip.mean(get("B1","principal")))),
        "1_compresion":dict(logica=below(ratio("logicos"),.5),archivo=below(ratio("archivo_bytes"),.6)),
        "2_conserva":dict(principal=kept),
        "3_supera_azar":dict(principal=ip.advantage(get("B5","principal"),get("B6","principal"),.10)),
        "4_supera_frecuencia":dict(principal=ip.advantage(get("B5","principal"),get("B4","principal"),.10)),
        "5_excepciones":dict(excepcion=holds("excepcion")),
        "6_se_abstiene":dict(falsas=dict(abre=extra<=.02,diferencia=extra),mutilada=dict(abre=mute>=.95,valor=mute)),
        "7_transfiere":dict(otro_ambito=holds("otro_ambito"),fragmento_nuevo=holds("fragmento_nuevo")),
        "8_se_recupera":dict(cambio=holds("cambio")),
        "9_reconstruye":dict(suelta=dict(abre=ip.mean(get("B5","soltadas"))>=.5,valor=ip.mean(get("B5","soltadas"))),conserva=kept),
        "10_se_amortiza":dict(horizonte=dict(abre=long_("B5")<long_("B1"),razon=round(long_("B5")/long_("B1"),3)))}
    out = {k:dict(abre=all(x["abre"] for x in v.values()),criterios=v) for k,v in named.items()}
    checks = dict(original_intacto=all(f["integro"] for f in facts),
                  huellas_iguales=all(m["huella_recargada"]==m["huella"] for m in about),
                  consultar_no_cambia=all(m["igual"] for m in about),
                  controles_no_menores=all(m["no_menor"] for m in about),
                  dentro_de_la_ventana=max(f["ventana"] for f in facts)<=pl.MEMORY,
                  sin_fuente_no_hay_sintesis=not any(get("mutilada","tipos","sintesis")))
    out["control"] = dict(abre=all(checks.values()),criterios=checks)
    saving = ip.mean(get("B1","coste","consulta"))-ip.mean(get("B5","coste","consulta"))
    price = ip.mean(get("B5","coste","identificar"))+ip.mean(get("B5","coste","escribir"))
    out["lectura"] = dict(razon_zlib=ip.mean(ratio("zlib")),consultas_para_amortizar=round(price/saving) if saving>0 else None,
                          frente_a_cuota=ip.advantage(get("B5","principal"),get("B7","principal"),.05),
                          excepcion_frente_a_frecuencia=ip.advantage(get("B5","excepcion"),get("B4","excepcion"),.05))
    return out


# --- Run: three pools, so that no process that answers has seen what was removed. ---

def stage(function, jobs, workers):
    pool = ProcessPoolExecutor(workers)
    try:
        return list(pool.map(function,jobs,timeout=SECONDS,chunksize=max(1,len(jobs)//(workers*8))))
    finally:
        pool.shutdown(wait=True,cancel_futures=True)


def run(seeds, workers=WORKERS):
    clock,jobs = perf_counter(),[(s,r,i) for s in seeds for r in RELATIONS for i in range(REPLICAS)]
    worlds = {j:World(*j) for j in jobs}
    posed = {j:w.examine("/".join(map(str,j))) for j,w in worlds.items()}
    with TemporaryDirectory() as folder:
        made = stage(forge,[(*j,folder) for j in jobs],workers)
        built = perf_counter()
        found = {}
        for names in (tuple(WHOLE),REDUCED):
            asked = []
            for m in made:
                world = worlds[m["mundo"]]
                ask = [(q[2],sp.Question(i,q[3].signals,world.n["S"],q[3].goal)) for i,q in enumerate(posed[m["mundo"]])]
                first,more = ([q for t,q in ask if t==when] for when in ("antes","despues"))
                later = world.aftermath("/".join(map(str,m["mundo"])))
                asked += [((m["mundo"],c),(m["memorias"][c]["archivo"],m["memorias"][c]["operador"],first,later,more))
                          for c in names]
            found.update(zip([k for k,_ in asked],stage(consult,[x for _,x in asked],workers)))
            for _,x in asked:
                Path(x[0]).unlink()  # The reduced ones are asked when the whole ones no longer exist.
    rows,about = defaultdict(list),defaultdict(list)
    for m in made:
        floor = m["memorias"]["B5"]["logicos"]
        for name,info in m["memorias"].items():
            got,label = found[m["mundo"],name],"B6" if name in RANDOM else name
            graded,loose = grade(worlds[m["mundo"]],posed[m["mundo"]],info,got)
            seed,relation,_ = m["mundo"]
            rows[seed,label] += [dict(r,relacion=relation) for r in graded]
            about[seed,label].append(dict({k:v for k,v in info.items() if k!="archivo"},relacion=relation,soltadas=loose,
                                          sin_compactar=info.get("sin_compactar",info["archivo_bytes"]),
                                          huella_recargada=got["huella"],igual=got["igual"],
                                          aprender_despues=got["aprender_despues"],
                                          no_menor=name=="mutilada" or info["logicos"]>=floor))

    def gather(seed, name, relation=None):
        pick = lambda table,key: [x for x in table[seed,key] if relation in (None,x["relacion"])]
        base = [r for r in pick(rows,"B1") if r["limite"]==MAIN]
        if name=="B6":  # Its draws come one after another inside each world.
            each = len(base)//sum(m["mundo"][0]==seed and relation in (None,m["mundo"][1]) for m in made)
            base = [r for i in range(0,len(base),each) for _ in RANDOM for r in base[i:i+each]]
        return summary(pick(rows,name),pick(about,name),base)
    by = [{c:gather(s,c) for c in CONDITIONS} for s in seeds]
    facts,seconds = [m["hechos"] for m in made],perf_counter()-clock
    split = {r:{c:{k:pl.mean([gather(s,c,r)[k] for s in seeds]) for k in ("principal","excepcion","cambio")}
                for c in CONDITIONS} for r in RELATIONS}
    timing = "segundos_seleccion"
    return dict(semillas=list(seeds),replicas=REPLICAS,criterios=judge(by,facts,[a for v in about.values() for a in v]),
                media=pl.mean(by),por_relacion=split,por_semilla={str(s):v for s,v in zip(seeds,by)},
                seleccion=pl.mean([{k:v for k,v in f.items() if k not in ("integro",timing)} for f in facts]),
                medidas=dict(segundos_total=round(seconds,2),dentro_de_presupuesto=seconds<=SECONDS,
                             segundos_forja=round(built-clock,2),segundos_seleccion=round(sum(f[timing] for f in facts),2),
                             segundos_de_proceso=round(sum(m["proceso"] for m in made),2),memorias=len(found),
                             nativo_B1=pl.mean([m["memorias"]["B1"]["nativo"] for m in made])))


def table(report):
    """Only for reading a rehearsal."""
    line = "{:<10}"+"{:>9}"*14
    print(line.format("","princ","p8","sintes","rara","excep","falsas","ambito","nuevo","cambio","obsol","suelta","logicos","archivo","consulta"))
    for name,m in report["media"].items():
        print(line.format(name,*(f"{x:.3f}" if x<=1 else f"{x:.0f}" for x in (
            m["principal"],m["principal_8"],m["tipos"]["sintesis"],m["tipos"]["rara"],m["excepcion"],m["falsas"],
            m["otro_ambito"],m["fragmento_nuevo"],m["cambio"],m["obsoleta"],m["soltadas"],m["bytes"]["logicos"],
            m["bytes"]["archivo_bytes"],m["coste"]["consulta"]))))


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
    print(json.dumps(dict(criterios=report["criterios"],seleccion=report["seleccion"],medidas=report["medidas"]),ensure_ascii=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main(sys.argv[1:]))
