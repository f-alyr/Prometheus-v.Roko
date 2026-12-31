"""Where do the published lives lose the right answer? Observation only.

Method in METHOD.md. Run with:
    py -3.12 experiments/diagnostics/diagnose.py --ensayo    debug seed, stores nothing
    py -3.12 experiments/diagnostics/diagnose.py             lives 160-167, creates results.json
    py -3.12 experiments/diagnostics/diagnose.py --check     repeats and compares, stores nothing

The controller, the worlds and the engines are those of experiments/integration. Observers wrap
them in the memory of each process, return what they received and read SQLite on their own
connection. Every life must be equal to the published one, or nothing is stored.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import copy
import hashlib
import importlib.util
import json
from math import log
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent/"integration"
RESULTS = HERE/"results.json"
MEMORY,REPEATS = 64,4  # Window and repetitions of one exact state, as the engine keeps them.
LOTS = 10**9


def load_pilot():
    spec = importlib.util.spec_from_file_location("integration_pilot",SOURCE/"pilot.py")
    sys.modules[spec.name] = module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --- Observers of one life, in its own process. ---

class Watch:
    """Truth of every episode, what is kept of it, and what each decision could read."""

    def __init__(self, config, path):
        self.joint,self.path = config=="integrado",path
        self.log,self.rows,self.gone,self.starts = {},[],[],{}
        self.first = {}      # Condition -> first attempts, right or wrong, in autonomous phases.
        self.phase = self.db = self.row = self.life = None
        self.tables = ("m10_episode","m12_transition",*(("m13_step",) if self.joint else ()))
        self.kept = {t:set() for t in self.tables}

    # Reading, always on a separate connection.

    def query(self, sql, *args):
        if self.db is None:
            self.db = sqlite3.connect(self.path.as_uri()+"?mode=ro",uri=True)
        return self.db.execute(sql,args).fetchall()

    def ids(self, table):
        field = "id" if table=="m10_episode" else "episode"
        return {i for i, in self.query(f"""SELECT {field} FROM {table}
            WHERE ctx='tareas' AND family='query' AND {field} IS NOT NULL""")}

    def readable(self, action, last):
        """Episodes of this action that the engine loads to read it here."""
        if self.joint:  # The contrast: same action, same previous operation, known consequence.
            return [e for e in sorted(self.kept["m13_step"]) if (x := self.log[e])["action"]==action
                    and x["last"]==last and x["local"] is not None]
        found,count = [],Counter()
        for e in sorted(self.kept["m10_episode"],reverse=True):
            x = self.log[e]
            if x["action"]==action:
                count[x["state"]] += 1
                if count[x["state"]]<=REPEATS:
                    found.append(e)
        return found[::-1]

    def good(self, key, actions):
        return [e for e,x in self.log.items() if x["key"]==key and x["accepted"] and x["action"] in actions]

    # Phases and tasks.

    def begin_phase(self, phase, life):
        self.phase,self.life,self.number = phase,life,-1
        domain = life.domains["A"]
        own = set(domain.actions)-{domain.close}
        kept = [self.log[e] for e in self.kept["m13_step" if self.joint else "m10_episode"]]
        normal = conditions(domain)
        marks = ",".join("?"*len(own))
        latest = max((e for e,x in self.log.items() if x["domain"]=="A"),default=0)
        start = dict(
            ventana=dict(Counter(f"{x['domain']}.{'aceptado' if x['accepted'] else 'rechazado'}" for x in kept)),
            conservadas=sum(any(x["key"]==k and x["accepted"] for x in kept) for k in normal),
            dominadas=sum(map(self.mastered,normal)),
            desde_A=sum(e>latest for e in self.log))
        start["pares_A"] = self.query(f"SELECT count(*) FROM m11_pair WHERE ctx='tareas' AND action IN ({marks})",*own)[0][0]
        if self.joint:
            objects = [(a,json.loads(r)) for a,r in self.query("SELECT action,recent FROM m13_object WHERE ctx='tareas'")]
            alive = [(a,[ok for e,ok,_ in r if e in self.kept["m13_step"]]) for a,r in objects]
            solved = [json.dumps(domain.solve(f,False,False)) for f in (False,True)]
            done = [json.dumps(json.loads(o)) for o, in self.query("SELECT ops FROM m13_task WHERE ctx='tareas' AND outcome=1")]
            start.update(
                objetos=len(objects),objetos_A=sum(a in own for a,_ in objects),
                objetos_A_vivos=sum(a in own and bool(r) for a,r in alive),
                objetos_A_utiles=sum(a in own and (1+sum(r))/(2+len(r))>=.75 for a,r in alive),
                tareas_guardadas=self.query("SELECT count(*) FROM m13_task WHERE ctx='tareas'")[0][0],
                tareas_A_resueltas=sum(o in solved for o in done))
        self.starts[phase] = start

    def mastered(self, key):
        return self.first.get(key,[])[-2:]==[True,True]

    def begin_task(self, task, ledger, taught):
        self.task,self.ledger,self.taught = task,ledger,taught
        self.number,self.fresh,self.rejected = self.number+1,True,set()

    # One decision and its outcome.

    def decided(self, choice, spent, proposal):
        task,key,right = self.task,self.task.key(),self.task.correct()
        parts = dict(primer_orden=spent["eleccion"],reflexion=spent["reflexion"],segundo_orden=spent["segundo_orden"])
        if self.joint:
            joint = choice["integration"]
            parts.update({f"capa.{k}":v for k,v in joint["work"].items() if k!="total"})
            if tuple(joint["prefix"])!=tuple(task.prefix):
                raise RuntimeError("El prefijo del motor no es el de la tarea")
        if sum(parts.values())!=sum(spent.values()):
            raise RuntimeError("Trabajo sin atribuir")
        last,action = task.prefix[-1] if task.prefix else "",choice["action"]
        self.row = row = dict(fase=self.phase,tarea=self.number,paso=len(task.prefix),tipo=task.kind(),clave=key,
                              ultimo=last,accion=action,primero=self.fresh,bien=action in right,partes=parts,
                              ensenanza=self.taught)
        self.rows.append(row)
        if self.taught:
            return
        readings = choice["integration"]["readings"] if self.joint else choice["predictions"]
        vetoed = choice["integration"]["vetoed"] if self.joint else {}
        best = max(sorted(right),key=lambda a: (a not in vetoed,readings[a]["progress"]) if a in readings else (False,0))
        seen = self.good(key,right)
        stored = set().union(*(self.kept[t] for t in self.tables if t!="m12_transition"))
        reach = set().union(*(self.readable(a,last) for a in right))
        row.update(vista=bool(seen),disponible=any(e in stored for e in seen),accesible=any(e in reach for e in seen),
                   dominada=self.mastered(key),repetida=action in self.rejected,vetos=len(vetoed),
                   correcta_vetada=best in vetoed,motivo=vetoed.get(best),
                   reencuentro=self.fresh and not any(r["clave"]==key and r["fase"]==self.phase and r is not row
                                                      for r in self.rows))
        if not row["bien"]:
            row["causa"] = cause(readings,vetoed,best,action)
            row["tasa_elegida"] = level(readings[action]["rate"])
            row["rechazo_recordado"] = any(self.log[e]["key"]==key and not self.log[e]["accepted"]
                                           for e in self.readable(action,last))
            read = [self.log[e]["key"] for e in self.readable(action,last)]
            row["evidencia_elegida"] = "sin_filas" if not read else "propia" if key in read else "ajena"
            if row["causa"]=="no_ejecutada":
                row["mecanismo"] = self.mechanism(choice,action,proposal)
            elif row["causa"]=="empate":
                costs = [readings[a]["cost"] for a in (action,best)]
                row["mecanismo"] = "coste" if None not in costs and costs[0]<costs[1] else "orden"
        if row["tipo"]=="variacion":
            self.variation(row,choice,best,last)
        elif row["tipo"]=="excepcion":
            self.exception(row,choice,best,last)
        elif row["tipo"] in ("tramo","sin_solucion"):
            names = {v:k for k,v in task.graph.n.items()}
            moves = {**{m:f"m{i}" for i,m in enumerate(task.graph.m)},task.graph.close:"cierre"}
            sources = lambda a: "+".join(sorted(x.get("source","primer_orden") for x in readings[a]["attention"])
                                         if self.joint else ["primer_orden"]) or "ninguna"
            row.update(nodo=names[task.at],elegida=moves[action],
                       reflexion="correcta" if proposal in right else "ninguna" if proposal is None else "otra",
                       fuentes=f"{sources(action)} > {sources(best)}")

    def mechanism(self, choice, action, proposal):
        """Which rule executed something else than the best reading."""
        if not self.joint and action==proposal and choice["reflection"]["base_action"]!=action:
            return "reflexion"
        if not self.joint and choice["intervention"]["applied"]:
            return "criterio"
        competition = (choice["integration"] if self.joint else choice)["competition"]
        return "inhibicion" if competition[0]["action"]==action else "coste"

    def variation(self, row, choice, best, last):
        domain,fits = self.task.domain,self.task.fits
        other = next(v for v in domain.variants if v!=best)
        mine,rival = ([self.log[e] for e in self.readable(a,last)] for a in (best,other))
        key = row["clave"]
        opposite = (*key[:3],("condicion",not fits))
        won = any(x["key"]==key and x["accepted"] for x in mine)
        lost = (any(x["key"]==key and not x["accepted"] for x in rival) or
                any(x["key"]==opposite and not x["accepted"] for x in mine))
        row.update(eleccion=self.name(row["accion"],best,other),
                   contraste="contraste" if won and lost else "solo_exito" if won else "ninguno",
                   filas=len(mine)+len(rival),otra_ley=any(x["key"][2]==2 and x["key"][1]!=key[1] for x in mine+rival))
        if self.joint:
            i,j,_ = domain.decisive
            k,l,_ = domain.distractor
            region = domain.regions[i]
            trait = f"d.{region}.{domain.traits[i][j]}"
            shadow = f"d.{domain.regions[k]}.{domain.traits[k][l]}"
            found = [choice["integration"]["evidence"][a] for a in (best,other)]
            opened = {o["region"] for x in found for o in x["opened"]}
            path = {p[0] for x in found for p in x["path"]}
            measured = [self.gain(a,last,trait,(region,)) for a in (best,other)]
            row.update(abierta="decisiva" if region in opened else "otra" if opened else "ninguna",
                       camino="decisivo" if trait in path else "distractor" if shadow in path else
                              "otro" if path else "vacio",
                       ganancia=max((m[0] for m in measured),key=("pura","bajo_umbral","sobre_umbral").index),
                       candidatos=max(m[1] for m in measured))

    def exception(self, row, choice, best, last):
        domain = self.task.domain
        usual = domain.steps[domain.shape[0]]
        pool = [self.log[e] for e in self.readable(usual,last)]
        missed = [x for x in pool if x["key"]==row["clave"] and not x["accepted"]]
        row.update(eleccion=self.name(row["accion"],best,None) if row["accion"]!=usual else "frecuente",
                   frecuente="sin_filas" if not pool else "solo_exitos" if all(x["accepted"] for x in pool) else "mixta",
                   fallo_raro_visible=bool(missed))
        if self.joint:
            joint = choice["integration"]
            path = {p[0] for a in (best,usual) for p in joint["evidence"][a]["path"]}
            row.update(camino_raro=f"s.{domain.rare}" in path,frecuente_vetada=usual in joint["vetoed"],
                       ganancia=self.gain(usual,last,f"s.{domain.rare}",())[0])

    def name(self, action, best, other):
        domain = self.task.domain
        return ("correcta" if action==best else "otra_variante" if action==other else
                "paso_comun" if action in domain.steps else "variante" if action in domain.variants else
                "excepcion" if action==domain.exception else "cierre" if action==domain.close else "nunca_valida")

    def gain(self, action, last, trait, regions):
        """Whether the kept rows distinguish by this trait enough for the engine's own threshold.

        It measures the evidence with the engine's pure functions, after the choice was made.
        """
        from micro_cognitive_engine import integration as layer
        from micro_cognitive_engine.associative import Meter
        meter,book = Meter(LOTS),layer.Contents(self.db)
        view = lambda s,r,p: layer.Integration._view(layer.Step(json.loads(s),json.loads(r),tuple(json.loads(p))),
                                                     regions,book,meter)
        rows = [(frozenset(view(s,r,p).items()),bool(ok),c) for s,r,p,ok,c in self.query("""SELECT signals,refs,prefix,
            local,cost FROM m13_step WHERE ctx='tareas' AND action=? AND local IS NOT NULL AND
            COALESCE(json_extract(prefix,'$[#-1]'),'')=? ORDER BY episode""",action,last)]
        if len({ok for _,ok,_ in rows})<2:
            return "pura",0
        now, = self.query("SELECT signals,refs,prefix FROM m13_step WHERE ctx='tareas' AND episode IS NULL ORDER BY choice DESC LIMIT 1")
        found = layer.contrast({**view(*now),layer.RECENT:True},rows,meter)
        enough = trait in found and found[trait][0]>log(1+len(found))
        return "sobre_umbral" if enough else "bajo_umbral",len(found)

    def learned(self, choice, outcome, spent, before):
        task,row = before["task"],self.row
        row["partes"]["aprendizaje"] = sum(spent.values())
        new, = self.query("""SELECT id,action,signals FROM m10_episode WHERE ctx='tareas' ORDER BY id DESC LIMIT 1""")
        key = row["clave"]
        exact = self.query("SELECT signals,refs,prefix FROM m13_step WHERE episode=?",new[0])[0] if self.joint else None
        self.log[new[0]] = dict(key=key,domain=key[0],action=new[1],accepted=outcome.accepted,last=row["ultimo"],
                                local=True if outcome.progress else None if outcome.accepted else False,
                                state=new[2],exact=exact,fase=self.phase)
        for table in self.tables:
            whole,now = self.kept[table]|{new[0]},self.ids(table)
            for e in whole-now:
                if len(now)!=MEMORY:
                    raise RuntimeError("Borrado sin haber llenado la ventana")
                x = self.log[e]
                same = {"m10_episode":("action","state"),"m13_step":("action","exact")}.get(table)
                age = 1+sum(i>e and all(self.log[i][f]==x[f] for f in same) for i in whole) if same else 0
                self.gone.append(dict(tabla=table,origen=x["domain"],aceptado=x["accepted"],desplaza=self.phase,
                                      regla="repeticion" if age>REPEATS else "antiguedad"))
            self.kept[table] = now
        if not self.taught and row["primero"]:
            self.first.setdefault(key,[]).append(row["bien"])
        self.fresh = outcome.accepted
        self.rejected = set() if outcome.accepted else self.rejected|{row["accion"]}
        assert task is self.task


def conditions(domain):
    """The seven conditions of a normal task under the original law."""
    return [(domain.name,False,0,"comun"),(domain.name,False,1,"comun"),
            *((domain.name,False,2,("condicion",f)) for f in (False,True)),
            *((domain.name,False,at,("excepcion",False)) for at in (3,4,5))]


def level(rate):
    return "ninguna" if rate is None else "cero" if rate<=0 else "uno" if rate>=1 else "mixta"


def cause(readings, vetoed, best, action):
    """First cause that holds. The order is fixed in METHOD.md."""
    mine,chosen = readings[best],readings[action]
    if best in vetoed:
        return "veto"
    if mine["rate"] is None:
        return "sin_lectura"
    if mine["progress"]>chosen["progress"]:
        return "no_ejecutada"
    if mine["progress"]==chosen["progress"]:
        return "empate"
    return dict(cero="solo_fracasos",mixta="mezcla",uno="rival")[level(mine["rate"])]


def observe_life(order):
    """`pilot.live` with observers around it. They only exist in this process."""
    pilot = load_pilot()
    world,adapter = pilot.sibling("world"),pilot.sibling("adapter")
    watch = Watch(order["config"],Path(order["folder"])/"vida.sqlite")
    agent,held = adapter.AGENTS[order["config"]],{}
    perform,tasks,deficit = pilot.perform,world.Life.tasks,pilot.Evaluator.deficit
    decide,observe,start = agent.decide,agent.observe,agent.__init__

    def opened(this, path):
        start(this,path)
        if held:
            return
        from micro_cognitive_engine.metacognition import Regulation
        reflect = held["reflect"] = Regulation.reflect

        def reflected(self, *args, **options):
            trace = reflect(self,*args,**options)
            held["proposal"] = trace["selected"]["steps"][0] if trace["selected"] else None
            return trace
        Regulation.reflect = reflected

    def performed(task, this, ledger, evaluator, capabilities, taught, inputs):
        watch.begin_task(task,ledger,taught)
        return perform(task,this,ledger,evaluator,capabilities,taught,inputs)

    def phased(life, phase):
        watch.begin_phase(phase,life)
        return tasks(life,phase)

    def spent(action, *args):
        before = dict(watch.ledger.work)
        result = action(*args)
        return result,{k:v-before[k] for k,v in watch.ledger.work.items()}

    def decided(this, view, only=None):
        held["proposal"] = None
        choice,work = spent(decide,this,view,only)
        watch.decided(choice,work,held["proposal"])
        return choice

    def observed(this, choice, outcome):
        result,work = spent(observe,this,choice,outcome)
        watch.learned(choice,outcome,work,dict(task=watch.task))
        return result

    def labelled(self, key, correct, action, predicted):
        watch.row["etiqueta"] = label = deficit(self,key,correct,action,predicted)
        if label.startswith("informacion")==watch.row["disponible"]:
            raise RuntimeError("La disponibilidad observada contradice la etiqueta original")
        return label

    pilot.perform,world.Life.tasks,pilot.Evaluator.deficit = performed,phased,labelled
    agent.__init__,agent.decide,agent.observe = opened,decided,observed
    life = pilot.live(**order)
    recount(life,watch.rows)
    return dict(vida=life,diagnostico=aggregate(watch,life),rutas=routes(watch.rows))


def recount(life, rows):
    """The observers must add up to every task that the original controller reported."""
    for phase,data in life["fases"].items():
        for i,task in enumerate(data.get("tareas",())):
            mine = [r for r in rows if r["fase"]==phase and r["tarea"]==i]
            free = [r for r in mine if not r["ensenanza"]]
            first = [r for r in free if r["primero"]]
            pairs = [(sum(sum(r["partes"].values()) for r in mine),task["trabajo"]),(len(free),task.get("decisiones",0)),
                     (dict(Counter(r["etiqueta"] for r in free if not r["bien"])),task["errores"])]
            for kind in {r["tipo"] for r in free}:
                pairs += [(sum(r["tipo"]==kind for r in first),task[f"primero_{kind}"]),
                          (sum(r["tipo"]==kind and r["bien"] for r in first),task.get(f"primero_bien_{kind}",0))]
            if any(a!=b for a,b in pairs):
                raise RuntimeError(f"Recuento distinto en {phase}, tarea {i}: {pairs}")


# --- Aggregation. Only counts leave the process. ---

def tally(rows, *fields):
    """Nested counts, in the order of the fields."""
    if not fields:
        return len(rows)
    groups = {}
    for r in rows:
        value = r.get(fields[0])  # By type: 0 and False are equal as keys.
        name = "-" if value is None else ("no","si")[value] if isinstance(value,bool) else str(value)
        groups.setdefault(name,[]).append(r)
    return {k:tally(g,*fields[1:]) for k,g in sorted(groups.items())}


def cost(rows):
    """Work by stage, and by kind of attempt."""
    groups = dict(primero_bien=[r for r in rows if r["primero"] and r["bien"]],
                  primero_mal=[r for r in rows if r["primero"] and not r["bien"]],
                  reintento=[r for r in rows if not r["primero"]])
    return {name:dict(decisiones=len(g),etapas=dict(sum((Counter(r["partes"]) for r in g),Counter())))
            for name,g in groups.items()}


def aggregate(watch, life):
    free = [r for r in watch.rows if not r["ensenanza"]]
    first,errors = [r for r in free if r["primero"]],[r for r in free if not r["bien"]]
    kind = lambda rows,*names: [r for r in rows if r["tipo"] in names]
    back = [r for r in free if r["reencuentro"] and r["fase"] in ("retorno_A","retencion_A")]
    clean = {}
    for r in free:
        clean.setdefault((r["fase"],r["tarea"]),[]).append(r["bien"])
    ends = {(r["fase"],r["tarea"]):r for r in free}  # The last decision of each task.
    failed = [r for (p,i),r in ends.items() if life["fases"][p]["tareas"][i]["resultado"]=="fracaso"]
    vary,rare,road = kind(first,"variacion"),kind(first,"excepcion"),kind(free,"tramo","sin_solucion")
    return dict(
        perdida=dict(
            borrados=tally(watch.gone,"tabla","origen","regla","aceptado"),
            desplaza_A=tally([g for g in watch.gone if g["origen"]=="A"],"tabla","aceptado","desplaza"),
            al_empezar=watch.starts,
            tareas_sin_error={p:sum(all(v) for (q,_),v in clean.items() if q==p) for p in dict.fromkeys(q for q,_ in clean)},
            reencuentro=tally(back,"fase","tipo","dominada","disponible","accesible","bien")),
        variacion=dict(
            primeros=tally(vary,"fase","bien"),eleccion=tally(vary,"eleccion"),
            por_contraste=tally(vary,"contraste","eleccion"),acceso=tally(vary,"disponible","accesible","bien"),
            otra_ley=tally(vary,"otra_ley","bien"),vetada=tally(vary,"correcta_vetada","bien"),
            abierta=tally(vary,"abierta","camino","bien"),ganancia=tally(vary,"ganancia","camino","bien"),
            intentos=tally(kind(free,"variacion"),"primero","repetida","bien"),
            medidas={g:dict(decisiones=len(rows),filas=sum(r["filas"] for r in rows),candidatos=sum(r["candidatos"] for r in rows))
                     for g in ("pura","bajo_umbral","sobre_umbral") if (rows := [r for r in vary if r.get("ganancia")==g])}),
        excepcion=dict(
            eleccion=tally(rare,"eleccion"),acceso=tally(rare,"vista","disponible","accesible","bien"),
            frecuente=tally(rare,"frecuente","fallo_raro_visible","eleccion"),
            vetos=tally(rare,"correcta_vetada","frecuente_vetada","bien"),camino=tally(rare,"camino_raro","bien"),
            ganancia=tally(rare,"ganancia","eleccion"),
            reintentos=tally([r for r in kind(free,"excepcion") if not r["primero"]],"repetida","bien")),
        errores=dict(
            por_etiqueta=tally(errors,"etiqueta","tipo"),causas=tally(errors,"etiqueta","causa"),
            causa_tipo=tally([r for r in errors if r["etiqueta"]=="representacion"],"tipo","causa"),
            causa_acceso=tally([r for r in errors if r["etiqueta"]=="representacion"],"causa","accesible"),
            olvido=tally([r for r in errors if r["etiqueta"]=="informacion.olvidada"],"fase","tipo"),
            elegida=tally([r for r in errors if r["etiqueta"]=="representacion"],"causa","tasa_elegida"),
            rechazo=tally(errors,"etiqueta","rechazo_recordado"),mecanismo=tally(errors,"causa","mecanismo"),
            repeticion=tally(errors,"primero","repetida"),
            vetadas=tally([r for r in errors if r["correcta_vetada"]],"motivo","tipo","paso","primero"),
            evidencia_elegida=tally(errors,"etiqueta","causa","evidencia_elegida"),
            fracasos=tally(failed,"tipo","bien","correcta_vetada"),
            primeros=tally([r for r in errors if r["primero"]],"etiqueta","causa")),
        rutas=dict(coste=cost(road),aciertos=tally(road,"fase","primero","bien"),
                   errores=tally([r for r in road if not r["bien"]],"fase","primero","causa","reflexion"),
                   detalle=tally([r for r in road if r["primero"] and not r["bien"]],"fase","nodo","elegida","fuentes","causa","mecanismo","evidencia_elegida"),
                   dependen=tally([r for r in road if r["primero"]],"reflexion","bien")),
        coste_procedimientos=cost(kind(free,"comun","variacion","excepcion","bloqueo")))


def routes(rows):
    """First attempts in routes, to pair both engines in the same task, step and node."""
    return {f"{r['fase']}|{r['tarea']}|{r['paso']}|{r['nodo']}":r["bien"] for r in rows
            if not r["ensenanza"] and r["primero"] and "nodo" in r}


def total(parts):
    """Sum equal shapes recursively."""
    parts = [p for p in parts if p is not None]
    if not isinstance(parts[0],dict):
        return sum(parts)
    return {k:total([p.get(k) for p in parts]) for k in sorted({k for p in parts for k in p})}


# --- Parent process. It never imports an engine. ---

def launch(config, seed, engine):
    """As `pilot.launch`, with this file as the child."""
    with tempfile.TemporaryDirectory(prefix="vida_") as folder:
        env = {k:v for k,v in os.environ.items() if not k.startswith("PYTHON")}
        env.update(PYTHONHASHSEED="0",PYTHONDONTWRITEBYTECODE="1",PYTHONUTF8="1")
        order = json.dumps(dict(config=config,seed=seed,engine=engine,folder=folder))
        done = subprocess.run([sys.executable,"-s","-P",str(HERE/"diagnose.py"),"--vida"],input=order,cwd=folder,
                              env=env,capture_output=True,text=True,encoding="utf-8",timeout=1800)
        if done.returncode:
            raise RuntimeError(f"{config}, semilla {seed}:\n{done.stderr[-3000:]}")
        return json.loads(done.stdout)


def normal_hash(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def measure(pilot, seeds, original):
    """Every life, observed. `original` gives the reference life of a pair (config, seed)."""
    with tempfile.TemporaryDirectory(prefix="motores_") as folder:
        engines = pilot.prepare(Path(folder))
        jobs = [(c,s,engines[c]["ruta"]) for s in seeds for c in pilot.CONFIGS]
        with ThreadPoolExecutor(pilot.WORKERS) as pool:
            observed,plain = (pool.map(lambda job,f=f: f(*job),jobs) for f in (launch,original))
            lives,references = list(observed),list(plain)
        for (c,s,_),life,reference in zip(jobs,lives,references):
            if pilot.stable_part(life["vida"])!=pilot.stable_part(reference):
                raise RuntimeError(f"La vida observada difiere de la original: {c}, semilla {s}")
    pairs = Counter()
    for old,new in zip(lives[::2],lives[1::2]):
        for step in old["rutas"].keys()|new["rutas"].keys():
            say = {True:"bien",False:"mal",None:"no_alcanzado"}
            pairs[f"estable {say[old['rutas'].get(step)]}, integrado {say[new['rutas'].get(step)]}"] += 1
    decisions = lambda life: sum(r.get("decisiones",0) for f in life["vida"]["fases"].values() for r in f.get("tareas",()))
    return json.loads(json.dumps(dict(
        verificacion=dict(vidas_identicas=len(lives),motores={c:e["sha256"] for c,e in engines.items()},
                          decisiones={c:sum(decisions(l) for (d,*_),l in zip(jobs,lives) if d==c) for c in pilot.CONFIGS}),
        totales={c:total([l["diagnostico"] for (d,*_),l in zip(jobs,lives) if d==c]) for c in pilot.CONFIGS},
        rutas_pareadas=dict(sorted(pairs.items())),
        semillas=[dict(semilla=s,configuracion=c,**l["diagnostico"]) for (c,s,_),l in zip(jobs,lives)])))


def main():
    parser = argparse.ArgumentParser(description="Diagnóstico de la integración, solo de lectura")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--ensayo",action="store_true",help="semilla de depuración, no guarda nada")
    mode.add_argument("--check",action="store_true",help="repite y compara, no guarda nada")
    mode.add_argument("--vida",action="store_true",help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.vida:
        print(json.dumps(observe_life(json.loads(sys.stdin.read())),ensure_ascii=False))
        return 0
    pilot = load_pilot()
    if args.ensayo:  # The reference is the same life without observers.
        result = measure(pilot,(pilot.DEBUG,),pilot.launch)
        print(json.dumps({k:v for k,v in result.items() if k!="semillas"},ensure_ascii=False,indent=1))
        return 0
    if args.check!=RESULTS.exists():
        parser.error("No hay results.json que comprobar" if args.check else "results.json ya existe y no se sobrescribe")
    published = json.loads(pilot.RESULTS.read_text(encoding="utf-8"))
    known = {(l["configuracion"],l["semilla"]):l for l in published["vidas"]}
    result = measure(pilot,pilot.RESERVED,lambda config,seed,_: known[config,seed])
    if result["verificacion"]["motores"]!={c:m["sha256"] for c,m in published["motores"].items()}:
        raise RuntimeError("Los motores no son los publicados")
    if published["instrumento"]!={n:normal_hash(SOURCE/n) for n in published["instrumento"]}:
        raise RuntimeError("El instrumento original no es el publicado")
    result["verificacion"].update(datos=normal_hash(pilot.RESULTS),diagnose=normal_hash(HERE/"diagnose.py"))
    if args.check:
        same = result==json.loads(RESULTS.read_text(encoding="utf-8"))
        print("Idéntico" if same else "DIFERENTE")
        return 0 if same else 1
    with RESULTS.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(result,file,ensure_ascii=False,indent=1)
    print(json.dumps(result["verificacion"],ensure_ascii=False,indent=1))
    return 0


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
